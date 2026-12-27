//! Reader, writer and non-destructive merge logic for ntparser project JSON.

use serde_json::{Map, Value};
use std::collections::HashSet;
use std::fs::{self, File};
use std::io::{BufRead, BufReader, Read, Write};
use std::path::{Path, PathBuf};
use tempfile::NamedTempFile;
use thiserror::Error;

/// The exact first-line marker used by existing project files.
pub const STRUCTURE_MARKER: &str = "###NTPARSER-STRUCTURE###";

#[derive(Debug, Error)]
pub enum ProjectError {
    #[error(transparent)]
    Io(#[from] std::io::Error),
    #[error(transparent)]
    Json(#[from] serde_json::Error),
    #[error("invalid project header: expected {expected:?}, found {actual:?}")]
    InvalidHeader {
        expected: &'static str,
        actual: String,
    },
    #[error("project JSON root must be an object")]
    InvalidRoot,
    #[error("cannot atomically replace {destination}: {source}")]
    Persist {
        destination: PathBuf,
        #[source]
        source: std::io::Error,
    },
}

/// A path in the logical project tree. It is deliberately independent from
/// filesystem paths: moving a node in the project does not move files on disk.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Default)]
pub struct ProjectPath(pub Vec<String>);

impl ProjectPath {
    pub fn new(parts: impl IntoIterator<Item = impl Into<String>>) -> Self {
        Self(parts.into_iter().map(Into::into).collect())
    }

    pub fn as_slice(&self) -> &[String] {
        &self.0
    }
}

#[derive(Debug, Clone, Default)]
pub struct MergeOptions {
    /// Existing release paths explicitly selected for refresh.
    ///
    /// An existing release is never overwritten merely because it appeared in
    /// a new scan. A selected update overlays incoming fields while preserving
    /// unknown fields that are present only in the existing project.
    pub update_existing: HashSet<ProjectPath>,

    /// Allow selected updates to replace releases protected by parsed=1.
    /// This option has no effect on releases that were not explicitly selected.
    pub ignore_parsed_lock: bool,
}

#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct MergeReport {
    pub added_releases: Vec<ProjectPath>,
    pub updated_releases: Vec<ProjectPath>,
    pub preserved_releases: Vec<ProjectPath>,
    pub protected_parsed_releases: Vec<ProjectPath>,
}

impl MergeReport {
    pub fn added_count(&self) -> usize {
        self.added_releases.len()
    }

    pub fn updated_count(&self) -> usize {
        self.updated_releases.len()
    }

    pub fn preserved_count(&self) -> usize {
        self.preserved_releases.len()
    }

    pub fn protected_count(&self) -> usize {
        self.protected_parsed_releases.len()
    }
}

#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct ProjectSummary {
    pub top_level_nodes: usize,
    pub releases: usize,
    pub parsed_releases: usize,
    pub audio_files: usize,
    pub covers: usize,
    pub artwork: usize,
    pub spectrums: usize,
    pub text_documents: usize,
}

impl ProjectSummary {
    pub fn total_media_files(&self) -> usize {
        self.audio_files + self.covers + self.artwork + self.spectrums
    }
}

/// A project is kept as a generic JSON object to preserve fields which a
/// particular Rust module does not yet understand.
#[derive(Debug, Clone, PartialEq)]
pub struct ProjectDocument {
    root: Map<String, Value>,
}

impl ProjectDocument {
    pub fn new(value: Value) -> Result<Self, ProjectError> {
        let root = value.as_object().cloned().ok_or(ProjectError::InvalidRoot)?;
        Ok(Self { root })
    }

    pub fn root(&self) -> &Map<String, Value> {
        &self.root
    }

    pub fn root_mut(&mut self) -> &mut Map<String, Value> {
        &mut self.root
    }

    pub fn into_value(self) -> Value {
        Value::Object(self.root)
    }

    /// Read an existing structure file. The marker must be the first line;
    /// the remaining bytes are parsed as UTF-8 JSON.
    pub fn from_reader<R: BufRead>(mut reader: R) -> Result<Self, ProjectError> {
        let mut marker = String::new();
        reader.read_line(&mut marker)?;
        let marker = marker.trim_end_matches(|character| character == '\r' || character == '\n');

        if marker != STRUCTURE_MARKER {
            return Err(ProjectError::InvalidHeader {
                expected: STRUCTURE_MARKER,
                actual: marker.to_owned(),
            });
        }

        let mut json_bytes = Vec::new();
        reader.read_to_end(&mut json_bytes)?;
        let root: Value = serde_json::from_slice(&json_bytes)?;
        Self::new(root)
    }

    pub fn from_path(path: impl AsRef<Path>) -> Result<Self, ProjectError> {
        let file = File::open(path)?;
        Self::from_reader(BufReader::new(file))
    }

    /// Write the same marker-plus-JSON representation used by Python ntparser.
    pub fn write_to<W: Write>(&self, mut writer: W) -> Result<(), ProjectError> {
        writer.write_all(STRUCTURE_MARKER.as_bytes())?;
        writer.write_all(b"\n")?;
        serde_json::to_writer_pretty(&mut writer, &self.root)?;
        writer.write_all(b"\n")?;
        Ok(())
    }

    /// Save through a temporary file in the destination directory. The current
    /// destination remains intact until the complete replacement is ready.
    pub fn save_atomic(&self, path: impl AsRef<Path>) -> Result<(), ProjectError> {
        let path = path.as_ref();
        let parent = path
            .parent()
            .filter(|parent| !parent.as_os_str().is_empty())
            .unwrap_or_else(|| Path::new("."));

        fs::create_dir_all(parent)?;
        let mut temporary = NamedTempFile::new_in(parent)?;
        self.write_to(temporary.as_file_mut())?;
        temporary.as_file_mut().flush()?;
        temporary.as_file().sync_all()?;

        temporary
            .persist(path)
            .map_err(|error| ProjectError::Persist {
                destination: path.to_path_buf(),
                source: error.error,
            })?;

        Ok(())
    }

    /// Merge a fresh scan into this project without silently replacing
    /// existing releases or deleting nodes absent from the current scan.
    pub fn merge_scan(
        &mut self,
        scan: &ProjectDocument,
        options: &MergeOptions,
    ) -> MergeReport {
        let mut report = MergeReport::default();
        let mut destination = std::mem::take(&mut self.root);

        merge_object(
            &mut destination,
            &scan.root,
            &mut Vec::new(),
            options,
            &mut report,
        );

        self.root = destination;
        report
    }

    pub fn summary(&self) -> ProjectSummary {
        let mut summary = ProjectSummary {
            top_level_nodes: self.root.len(),
            ..ProjectSummary::default()
        };

        for value in self.root.values() {
            summarize_value(value, &mut summary);
        }

        summary
    }
}

fn is_release_node(value: &Value) -> bool {
    value
        .as_object()
        .and_then(|object| object.get("audio"))
        .is_some_and(Value::is_array)
}

fn is_parsed_locked(value: &Value) -> bool {
    value
        .as_object()
        .and_then(|object| object.get("parsed"))
        .is_some_and(|parsed| parsed.as_bool() == Some(true) || parsed.as_i64() == Some(1))
}

fn merge_object(
    destination: &mut Map<String, Value>,
    incoming: &Map<String, Value>,
    path: &mut Vec<String>,
    options: &MergeOptions,
    report: &mut MergeReport,
) {
    for (key, incoming_value) in incoming {
        path.push(key.clone());

        if let Some(destination_value) = destination.get_mut(key) {
            merge_value(
                destination_value,
                incoming_value,
                path,
                options,
                report,
            );
        } else {
            collect_release_paths(incoming_value, path, &mut report.added_releases);
            destination.insert(key.clone(), incoming_value.clone());
        }

        path.pop();
    }
}

fn merge_value(
    destination: &mut Value,
    incoming: &Value,
    path: &mut Vec<String>,
    options: &MergeOptions,
    report: &mut MergeReport,
) {
    if is_release_node(destination) && is_release_node(incoming) {
        let project_path = ProjectPath(path.clone());
        let selected = options.update_existing.contains(&project_path);

        if is_parsed_locked(destination) && !options.ignore_parsed_lock {
            report.protected_parsed_releases.push(project_path);
            return;
        }

        if selected {
            overlay_preserving_unknown(destination, incoming);
            report.updated_releases.push(project_path);
        } else {
            report.preserved_releases.push(project_path);
        }
        return;
    }

    if let (Some(destination_object), Some(incoming_object)) =
        (destination.as_object_mut(), incoming.as_object())
    {
        merge_object(
            destination_object,
            incoming_object,
            path,
            options,
            report,
        );
    }
}

fn overlay_preserving_unknown(destination: &mut Value, incoming: &Value) {
    if let (Some(destination_object), Some(incoming_object)) =
        (destination.as_object_mut(), incoming.as_object())
    {
        for (key, incoming_value) in incoming_object {
            if let Some(destination_value) = destination_object.get_mut(key) {
                overlay_preserving_unknown(destination_value, incoming_value);
            } else {
                destination_object.insert(key.clone(), incoming_value.clone());
            }
        }
    } else {
        *destination = incoming.clone();
    }
}

fn collect_release_paths(value: &Value, path: &mut Vec<String>, output: &mut Vec<ProjectPath>) {
    if is_release_node(value) {
        output.push(ProjectPath(path.clone()));
        return;
    }

    if let Some(object) = value.as_object() {
        for (key, child) in object {
            path.push(key.clone());
            collect_release_paths(child, path, output);
            path.pop();
        }
    }
}

fn summarize_value(value: &Value, summary: &mut ProjectSummary) {
    if is_release_node(value) {
        summary.releases += 1;

        if is_parsed_locked(value) {
            summary.parsed_releases += 1;
        }

        if let Some(object) = value.as_object() {
            summary.audio_files += array_len(object.get("audio"));
            summary.covers += array_len(object.get("covers"));
            summary.artwork += array_len(object.get("artwork"));
            summary.spectrums += array_len(object.get("specs"));
            summary.text_documents += array_len(object.get("texts"));
        }
    }

    match value {
        Value::Object(object) => {
            for child in object.values() {
                summarize_value(child, summary);
            }
        }
        Value::Array(array) => {
            for child in array {
                summarize_value(child, summary);
            }
        }
        _ => {}
    }
}

fn array_len(value: Option<&Value>) -> usize {
    value.and_then(Value::as_array).map_or(0, Vec::len)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    use std::io::Cursor;

    fn release(title: &str, parsed: bool) -> Value {
        json!({
            "audio": ["01 - Track.flac"],
            "metadata": [{"title": title}],
            "parsed": if parsed { 1 } else { 0 },
            "covers": ["cover.jpg"],
            "texts": ["rip.log"]
        })
    }

    fn project(value: Value) -> ProjectDocument {
        ProjectDocument::new(value).expect("test data root should be an object")
    }

    #[test]
    fn reads_and_writes_legacy_project_header() {
        let original = format!(
            "{STRUCTURE_MARKER}\n{}",
            json!({"Release": release("Example", true)})
        );

        let parsed = ProjectDocument::from_reader(Cursor::new(original.as_bytes()))
            .expect("legacy project should parse");

        let mut encoded = Vec::new();
        parsed.write_to(&mut encoded).expect("project should serialize");

        let reparsed = ProjectDocument::from_reader(Cursor::new(encoded))
            .expect("serialized project should parse again");
        assert_eq!(parsed, reparsed);
    }

    #[test]
    fn rejects_wrong_header_and_non_object_roots() {
        let wrong_header = ProjectDocument::from_reader(Cursor::new(b"{}"));
        assert!(matches!(
            wrong_header,
            Err(ProjectError::InvalidHeader { .. })
        ));

        let invalid_root = format!("{STRUCTURE_MARKER}\n[]");
        assert!(matches!(
            ProjectDocument::from_reader(Cursor::new(invalid_root)),
            Err(ProjectError::InvalidRoot)
        ));
    }

    #[test]
    fn merge_adds_new_releases_and_preserves_existing_nodes() {
        let mut existing = project(json!({
            "Collection": {
                "Existing": release("User version", false),
                "Absent from scan": release("Keep me", false)
            }
        }));
        let scanned = project(json!({
            "Collection": {
                "Existing": release("Fresh scan version", false),
                "New release": release("New title", false)
            }
        }));

        let report = existing.merge_scan(&scanned, &MergeOptions::default());

        assert_eq!(
            existing.root()["Collection"]["Existing"]["metadata"][0]["title"],
            "User version"
        );
        assert_eq!(
            existing.root()["Collection"]["Absent from scan"]["metadata"][0]["title"],
            "Keep me"
        );
        assert_eq!(
            existing.root()["Collection"]["New release"]["metadata"][0]["title"],
            "New title"
        );
        assert_eq!(report.added_count(), 1);
        assert_eq!(report.preserved_count(), 1);
        assert!(report.updated_releases.is_empty());
    }

    #[test]
    fn selected_update_preserves_unknown_fields() {
        let mut existing = project(json!({
            "Collection": {
                "Existing": {
                    "audio": ["01.flac"],
                    "metadata": [{"title": "Old"}],
                    "parsed": 0,
                    "user_note": "keep this custom field"
                }
            }
        }));
        let scanned = project(json!({
            "Collection": {
                "Existing": {
                    "audio": ["01.flac", "02.flac"],
                    "metadata": [{"title": "Updated"}],
                    "parsed": 1
                }
            }
        }));

        let mut options = MergeOptions::default();
        options.update_existing.insert(ProjectPath::new(["Collection", "Existing"]));

        let report = existing.merge_scan(&scanned, &options);

        assert_eq!(
            existing.root()["Collection"]["Existing"]["metadata"][0]["title"],
            "Updated"
        );
        assert_eq!(
            existing.root()["Collection"]["Existing"]["user_note"],
            "keep this custom field"
        );
        assert_eq!(report.updated_count(), 1);
    }

    #[test]
    fn parsed_lock_blocks_selected_update_until_explicitly_ignored() {
        let mut existing = project(json!({
            "Collection": {
                "Parsed": release("Locked value", true)
            }
        }));
        let scanned = project(json!({
            "Collection": {
                "Parsed": release("Incoming value", true)
            }
        }));

        let path = ProjectPath::new(["Collection", "Parsed"]);
        let mut options = MergeOptions::default();
        options.update_existing.insert(path);

        let report = existing.merge_scan(&scanned, &options);
        assert_eq!(
            existing.root()["Collection"]["Parsed"]["metadata"][0]["title"],
            "Locked value"
        );
        assert_eq!(report.protected_count(), 1);

        options.ignore_parsed_lock = true;
        let report = existing.merge_scan(&scanned, &options);
        assert_eq!(
            existing.root()["Collection"]["Parsed"]["metadata"][0]["title"],
            "Incoming value"
        );
        assert_eq!(report.updated_count(), 1);
    }

    #[test]
    fn summary_counts_release_assets() {
        let value = json!({
            "Collection": {
                "A": {
                    "audio": ["a.flac", "b.flac"],
                    "covers": ["cover.jpg"],
                    "artwork": ["back.jpg", "disc.jpg"],
                    "specs": ["spectrum.png"],
                    "texts": ["rip.log", "notes.txt"],
                    "parsed": 1
                }
            }
        });

        let summary = project(value).summary();
        assert_eq!(summary.top_level_nodes, 1);
        assert_eq!(summary.releases, 1);
        assert_eq!(summary.parsed_releases, 1);
        assert_eq!(summary.audio_files, 2);
        assert_eq!(summary.covers, 1);
        assert_eq!(summary.artwork, 2);
        assert_eq!(summary.spectrums, 1);
        assert_eq!(summary.text_documents, 2);
    }

    #[test]
    fn save_atomic_replaces_an_existing_project_file() {
        let directory = tempfile::tempdir().expect("temp directory");
        let path = directory.path().join("project.json");
        fs::write(&path, "previous contents").expect("old file should be created");
        let document = project(json!({"Release": release("Saved", true)}));

        document.save_atomic(&path).expect("atomic save should work");
        let loaded = ProjectDocument::from_path(&path).expect("saved project should load");

        assert_eq!(loaded, document);
    }
}
