//! Persistent application configuration with default injection and recovery.
//!
//! The project JSON and the application settings file are separate documents.
//! This module owns only the settings file and its .bak recovery copy.

use crate::params::{
    factory_config, factory_defaults, inject_missing, ParameterSchema, ParameterSchemaError,
};
use serde_json::Value;
use std::fs::{self, File};
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use tempfile::NamedTempFile;
use thiserror::Error;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ConfigLoadSource {
    Primary,
    Backup,
    FactoryDefaults,
}

#[derive(Debug, Clone, PartialEq)]
pub struct ConfigLoadReport {
    pub settings: Value,
    pub source: ConfigLoadSource,
    pub backup_created: bool,
    pub primary_restored: bool,
    pub warnings: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ConfigSaveReport {
    pub changed: bool,
    pub primary_written: bool,
    pub backup_created: bool,
}

#[derive(Debug, Error)]
pub enum ConfigStoreError {
    #[error(transparent)]
    Io(#[from] std::io::Error),
    #[error(transparent)]
    Json(#[from] serde_json::Error),
    #[error(transparent)]
    Schema(#[from] ParameterSchemaError),
    #[error("settings root must be a JSON object")]
    InvalidRoot,
}

/// Owns one settings file and its sibling backup file.
#[derive(Debug, Clone)]
pub struct ConfigStore {
    primary_path: PathBuf,
    backup_path: PathBuf,
    defaults: Value,
    schema: ParameterSchema,
}

impl ConfigStore {
    /// Construct a store using the settings and radio schema ported from
    /// Python defaults.py / config.py.
    pub fn embedded(
        primary_path: impl Into<PathBuf>,
        backup_path: impl Into<PathBuf>,
    ) -> Result<Self, ConfigStoreError> {
        let source = factory_defaults()?;
        let schema = ParameterSchema::from_value(
            source
                .get("radio_groups")
                .ok_or(ConfigStoreError::InvalidRoot)?,
        )?;
        let defaults = factory_config()?;

        Ok(Self {
            primary_path: primary_path.into(),
            backup_path: backup_path.into(),
            defaults,
            schema,
        })
    }

    pub fn new(
        primary_path: impl Into<PathBuf>,
        backup_path: impl Into<PathBuf>,
        defaults: Value,
        schema: ParameterSchema,
    ) -> Result<Self, ConfigStoreError> {
        if !defaults.is_object() {
            return Err(ConfigStoreError::InvalidRoot);
        }

        Ok(Self {
            primary_path: primary_path.into(),
            backup_path: backup_path.into(),
            defaults,
            schema,
        })
    }

    pub fn primary_path(&self) -> &Path {
        &self.primary_path
    }

    pub fn backup_path(&self) -> &Path {
        &self.backup_path
    }

    /// Load the primary config, falling back to the backup and finally to
    /// embedded factory defaults. Valid settings are default-injected and
    /// radio values are checked before they reach the application.
    pub fn load(&self) -> Result<ConfigLoadReport, ConfigStoreError> {
        let mut warnings = Vec::new();

        if self.primary_path.exists() {
            match read_json_object(&self.primary_path) {
                Ok(mut settings) => {
                    self.normalize(&mut settings)?;

                    let mut backup_created = false;
                    if !self.backup_path.exists() {
                        match copy_atomic(&self.primary_path, &self.backup_path) {
                            Ok(()) => backup_created = true,
                            Err(error) => warnings.push(format!(
                                "Could not create the initial config backup: {error}"
                            )),
                        }
                    }

                    return Ok(ConfigLoadReport {
                        settings,
                        source: ConfigLoadSource::Primary,
                        backup_created,
                        primary_restored: false,
                        warnings,
                    });
                }
                Err(error) => warnings.push(format!("Primary config could not be loaded: {error}")),
            }
        } else {
            warnings.push("Primary config does not exist.".to_owned());
        }

        if self.backup_path.exists() {
            match read_json_object(&self.backup_path) {
                Ok(mut settings) => {
                    self.normalize(&mut settings)?;

                    let mut primary_restored = false;
                    match copy_atomic(&self.backup_path, &self.primary_path) {
                        Ok(()) => primary_restored = true,
                        Err(error) => warnings.push(format!(
                            "Could not restore primary config from backup: {error}"
                        )),
                    }

                    return Ok(ConfigLoadReport {
                        settings,
                        source: ConfigLoadSource::Backup,
                        backup_created: false,
                        primary_restored,
                        warnings,
                    });
                }
                Err(error) => warnings.push(format!("Backup config could not be loaded: {error}")),
            }
        } else {
            warnings.push("Config backup does not exist.".to_owned());
        }

        let mut settings = self.defaults.clone();
        self.schema.validate_config(&mut settings)?;

        Ok(ConfigLoadReport {
            settings,
            source: ConfigLoadSource::FactoryDefaults,
            backup_created: false,
            primary_restored: false,
            warnings,
        })
    }

    /// Save settings after default injection and radio validation.
    ///
    /// If the contents changed, the existing primary file is atomically copied
    /// to the backup before the new settings replace it. Unchanged settings are
    /// not rewritten; if their backup is missing, the current primary is backed
    /// up once, matching the old Python behavior.
    pub fn save(&self, settings: &Value) -> Result<ConfigSaveReport, ConfigStoreError> {
        let mut normalized = settings.clone();
        self.normalize(&mut normalized)?;

        let previous = if self.primary_path.exists() {
            read_json_object(&self.primary_path).ok()
        } else {
            None
        };

        if previous.as_ref() == Some(&normalized) {
            let mut backup_created = false;
            if !self.backup_path.exists() {
                copy_atomic(&self.primary_path, &self.backup_path)?;
                backup_created = true;
            }

            return Ok(ConfigSaveReport {
                changed: false,
                primary_written: false,
                backup_created,
            });
        }

        let mut backup_created = false;
        if self.primary_path.exists() {
            // Preserve the old bytes even if the old JSON is damaged.
            copy_atomic(&self.primary_path, &self.backup_path)?;
            backup_created = true;
        }

        write_json_atomic(&self.primary_path, &normalized)?;

        Ok(ConfigSaveReport {
            changed: true,
            primary_written: true,
            backup_created,
        })
    }

    fn normalize(&self, settings: &mut Value) -> Result<(), ConfigStoreError> {
        if !settings.is_object() {
            return Err(ConfigStoreError::InvalidRoot);
        }

        inject_missing(settings, &self.defaults);
        self.schema.validate_config(settings)?;
        Ok(())
    }
}

fn read_json_object(path: &Path) -> Result<Value, String> {
    let bytes = fs::read(path).map_err(|error| error.to_string())?;
    let value: Value = serde_json::from_slice(&bytes).map_err(|error| error.to_string())?;

    if !value.is_object() {
        return Err("settings root is not an object".to_owned());
    }

    Ok(value)
}

/// Copy a file using a same-directory temporary file and a final replace.
/// The source file remains untouched throughout the operation.
fn copy_atomic(source: &Path, destination: &Path) -> std::io::Result<()> {
    let parent = destination
        .parent()
        .filter(|parent| !parent.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."));
    fs::create_dir_all(parent)?;

    let mut input = File::open(source)?;
    let mut temporary = NamedTempFile::new_in(parent)?;
    let mut buffer = [0_u8; 1024 * 1024];

    loop {
        let count = input.read(&mut buffer)?;
        if count == 0 {
            break;
        }
        temporary.write_all(&buffer[..count])?;
    }

    temporary.flush()?;
    temporary.as_file().sync_all()?;
    temporary
        .persist(destination)
        .map_err(|error| error.error)?;

    Ok(())
}

fn write_json_atomic(destination: &Path, value: &Value) -> std::io::Result<()> {
    let parent = destination
        .parent()
        .filter(|parent| !parent.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."));
    fs::create_dir_all(parent)?;

    let mut temporary = NamedTempFile::new_in(parent)?;
    serde_json::to_writer_pretty(temporary.as_file_mut(), value).map_err(std::io::Error::other)?;
    temporary.write_all(b"\n")?;
    temporary.flush()?;
    temporary.as_file().sync_all()?;
    temporary
        .persist(destination)
        .map_err(|error| error.error)?;

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::params::{factory_config, factory_defaults, ParameterSchema};
    use serde_json::json;

    fn store(directory: &Path) -> ConfigStore {
        ConfigStore::embedded(
            directory.join("config.json"),
            directory.join("config.json.bak"),
        )
        .expect("embedded config store should initialize")
    }

    #[test]
    fn first_run_uses_factory_defaults_without_failing() {
        let directory = tempfile::tempdir().expect("temporary directory");
        let report = store(directory.path())
            .load()
            .expect("factory defaults load");

        assert_eq!(report.source, ConfigLoadSource::FactoryDefaults);
        assert_eq!(report.settings["radios"]["parsing_control"], "on");
        assert_eq!(report.settings["gui"]["window_geometry"], "800x500");
        assert_eq!(report.settings["uploader"]["jpeg_quality"], 85);
        assert!(!report.backup_created);
    }

    #[test]
    fn valid_primary_is_default_injected_and_backed_up_once() {
        let directory = tempfile::tempdir().expect("temporary directory");
        let settings_path = directory.path().join("config.json");
        fs::write(
            &settings_path,
            r#"{"radios":{"upload_format":"png"},"gui":{"last_path":"E:/Music"}}"#,
        )
        .expect("write config");

        let report = store(directory.path())
            .load()
            .expect("valid config should load");

        assert_eq!(report.source, ConfigLoadSource::Primary);
        assert!(report.backup_created);
        assert_eq!(report.settings["radios"]["upload_format"], "png");
        assert_eq!(report.settings["radios"]["parsing_control"], "on");
        assert_eq!(report.settings["gui"]["last_path"], "E:/Music");
        assert!(directory.path().join("config.json.bak").exists());
    }

    #[test]
    fn corrupted_primary_is_restored_from_a_valid_backup() {
        let directory = tempfile::tempdir().expect("temporary directory");
        let primary = directory.path().join("config.json");
        let backup = directory.path().join("config.json.bak");
        fs::write(&primary, "{broken").expect("write damaged primary");
        fs::write(
            &backup,
            r#"{"radios":{"upload_format":"jpeg"},"gui":{"last_path":"F:/Audio"}}"#,
        )
        .expect("write valid backup");

        let report = store(directory.path()).load().expect("backup should load");

        assert_eq!(report.source, ConfigLoadSource::Backup);
        assert!(report.primary_restored);
        assert_eq!(report.settings["radios"]["upload_format"], "jpeg");
        assert_eq!(
            fs::read_to_string(primary).unwrap(),
            fs::read_to_string(backup).unwrap()
        );
    }

    #[test]
    fn damaged_primary_and_backup_fall_back_to_factory_defaults() {
        let directory = tempfile::tempdir().expect("temporary directory");
        fs::write(directory.path().join("config.json"), "{broken").unwrap();
        fs::write(directory.path().join("config.json.bak"), "[]").unwrap();

        let report = store(directory.path()).load().expect("factory fallback");

        assert_eq!(report.source, ConfigLoadSource::FactoryDefaults);
        assert_eq!(report.settings["radios"]["upload_format"], "auto");
        assert_eq!(report.warnings.len(), 2);
    }

    #[test]
    fn save_backs_up_old_config_before_replacing_it() {
        let directory = tempfile::tempdir().expect("temporary directory");
        let config_store = store(directory.path());
        let mut initial = factory_config().expect("factory defaults");

        initial["gui"]["last_path"] = json!("C:/Music");
        let first = config_store.save(&initial).expect("first config save");
        assert!(first.changed);
        assert!(!first.backup_created);

        let mut changed = initial.clone();
        changed["gui"]["last_path"] = json!("D:/Music");
        let second = config_store.save(&changed).expect("updated config save");

        assert!(second.changed);
        assert!(second.backup_created);
        let backup: Value =
            serde_json::from_slice(&fs::read(config_store.backup_path()).expect("read backup"))
                .expect("old config backup is valid JSON");
        assert_eq!(backup["gui"]["last_path"], "C:/Music");

        let loaded = config_store.load().expect("new config should load");
        assert_eq!(loaded.settings["gui"]["last_path"], "D:/Music");
    }

    #[test]
    fn unchanged_config_is_not_rewritten_and_missing_backup_is_created() {
        let directory = tempfile::tempdir().expect("temporary directory");
        let config_store = store(directory.path());
        let settings = factory_config().expect("factory defaults");

        config_store.save(&settings).expect("first save");
        let report = config_store.save(&settings).expect("unchanged save");
        assert!(!report.changed);
        assert!(!report.primary_written);
        assert!(report.backup_created);

        let report = config_store.save(&settings).expect("second unchanged save");
        assert!(!report.changed);
        assert!(!report.primary_written);
        assert!(!report.backup_created);
    }

    #[test]
    fn schema_and_factory_default_files_remain_consistent() {
        let raw = factory_defaults().expect("embedded schema");
        let schema = ParameterSchema::from_value(&raw["radio_groups"]).expect("schema");
        let mut config = raw["factory_defaults"].clone();
        schema
            .validate_config(&mut config)
            .expect("factory settings validate");
        assert_eq!(config["radios"].as_object().unwrap().len(), 16);
    }
}
