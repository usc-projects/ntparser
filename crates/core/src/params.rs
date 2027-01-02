//! The UAO-style parameter schema and factory-default injection.
//!
//! Python ntparser has two related but distinct mechanisms:
//! - UAO describes allowed radio values, display labels, default values and UI actions.
//! - injvs injects missing factory values into the loaded configuration.
//!
//! This module preserves those roles without tying the schema to a GUI toolkit.

use serde_json::{Map, Value};
use std::fmt;
use thiserror::Error;

/// Declarative metadata for a choice that may trigger an action in the frontend.
#[derive(Debug, Clone, PartialEq)]
pub struct ParameterAction {
    pub callback: String,
    pub arguments: Vec<Value>,
}

/// Leaf choice from a UAO-style parameter tree.
#[derive(Debug, Clone, PartialEq)]
pub struct ParameterChoice {
    pub label: String,
    pub action: Option<ParameterAction>,
}

/// An entry in a parameter node: either a nested node or a leaf choice.
#[derive(Debug, Clone, PartialEq)]
pub enum ParameterValue {
    Node(ParameterNode),
    Choice(ParameterChoice),
}

/// Ordered UAO-like node.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct ParameterNode {
    entries: Vec<(String, ParameterValue)>,
    default_key: Option<String>,
}

#[derive(Debug, Error)]
pub enum ParameterSchemaError {
    #[error("parameter schema node at {path} must be an object")]
    ExpectedObject { path: String },
    #[error("parameter choice at {path} must be a two-item array [label, action]")]
    InvalidChoice { path: String },
    #[error("parameter choice label at {path} must be a string")]
    InvalidLabel { path: String },
    #[error("parameter action at {path} must be null, a callback string, or an array")]
    InvalidAction { path: String },
    #[error("parameter action callback at {path} must be a string")]
    InvalidCallback { path: String },
    #[error("factory defaults root must be an object")]
    InvalidDefaultsRoot,
}

/// Radio-group schema matching the public behavior of Python's rbs UAO.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct ParameterSchema {
    groups: ParameterNode,
}

impl ParameterNode {
    /// Build a node from the JSON representation used by the Rust defaults data.
    ///
    /// Keys ending in :d identify the default. The marker is removed from the
    /// exposed key name, matching the Python implementation.
    pub fn from_value(value: &Value) -> Result<Self, ParameterSchemaError> {
        Self::from_value_at(value, "root")
    }

    fn from_value_at(value: &Value, path: &str) -> Result<Self, ParameterSchemaError> {
        let object = value
            .as_object()
            .ok_or_else(|| ParameterSchemaError::ExpectedObject {
                path: path.to_owned(),
            })?;

        let mut node = Self::default();

        for (raw_key, raw_value) in object {
            let key = raw_key.replace(":d", "");
            if raw_key.contains(":d") {
                node.default_key = Some(key.clone());
            }

            let child_path = format!("{path}.{key}");
            let child = if raw_value.is_object() {
                ParameterValue::Node(Self::from_value_at(raw_value, &child_path)?)
            } else {
                ParameterValue::Choice(parse_choice(raw_value, &child_path)?)
            };

            node.entries.push((key, child));
        }

        Ok(node)
    }

    /// Iterate over exposed keys in their declaration order.
    pub fn iter(&self) -> impl Iterator<Item = &str> {
        self.entries.iter().map(|(key, _)| key.as_str())
    }

    /// Return the default key, equivalent to Python's str(UAO_node).
    pub fn default_key(&self) -> Option<&str> {
        self.default_key.as_deref()
    }

    /// Retrieve a child value by key.
    pub fn get(&self, key: &str) -> Option<&ParameterValue> {
        self.entries
            .iter()
            .find(|(candidate, _)| candidate == key)
            .map(|(_, value)| value)
    }

    /// Equivalent to Python get_items().
    pub fn get_items(&self) -> impl Iterator<Item = &ParameterValue> {
        self.entries.iter().map(|(_, value)| value)
    }

    pub fn len(&self) -> usize {
        self.entries.len()
    }

    pub fn is_empty(&self) -> bool {
        self.entries.is_empty()
    }

    /// Collect the declared defaults of direct child nodes.
    pub fn default_values(&self) -> Map<String, Value> {
        let mut values = Map::new();
        for (key, value) in &self.entries {
            if let ParameterValue::Node(node) = value {
                if let Some(default) = node.default_key() {
                    values.insert(key.clone(), Value::String(default.to_owned()));
                }
            }
        }
        values
    }

    /// Validate a value against this node. Unknown/false values fall back to
    /// the declared default. A node without a default returns None.
    pub fn validate(&self, value: &str) -> Option<String> {
        if self.entries.iter().any(|(key, _)| key == value) {
            Some(value.to_owned())
        } else {
            self.default_key().map(str::to_owned)
        }
    }
}

impl fmt::Display for ParameterNode {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self.default_key() {
            Some(default) => formatter.write_str(default),
            None => Ok(()),
        }
    }
}

impl ParameterSchema {
    pub fn from_value(value: &Value) -> Result<Self, ParameterSchemaError> {
        Ok(Self {
            groups: ParameterNode::from_value(value)?,
        })
    }

    pub fn groups(&self) -> &ParameterNode {
        &self.groups
    }

    /// Return the validated value, or None for an unknown parameter group.
    pub fn validate(&self, group_name: &str, value: &str) -> Option<String> {
        match self.groups.get(group_name)? {
            ParameterValue::Node(node) => node.validate(value),
            ParameterValue::Choice(_) => None,
        }
    }

    /// Apply the old validator behavior to a complete settings document:
    /// only known radio groups remain, and invalid values return to defaults.
    pub fn validate_config(&self, config: &mut Value) -> Result<(), ParameterSchemaError> {
        let root = config
            .as_object_mut()
            .ok_or(ParameterSchemaError::InvalidDefaultsRoot)?;

        let default_radios = self.groups.default_values();
        let radios_value = root.remove("radios");

        let validated = match radios_value {
            Some(Value::Object(radios)) => {
                let mut validated = Map::new();
                for (group, raw_value) in radios {
                    let value = raw_value.as_str().unwrap_or("");
                    if let Some(value) = self.validate(&group, value) {
                        validated.insert(group, Value::String(value));
                    }
                }
                validated
            }
            Some(_) | None => default_radios,
        };

        root.insert("radios".to_owned(), Value::Object(validated));
        Ok(())
    }
}

fn parse_choice(value: &Value, path: &str) -> Result<ParameterChoice, ParameterSchemaError> {
    let pair = value
        .as_array()
        .filter(|array| array.len() == 2)
        .ok_or_else(|| ParameterSchemaError::InvalidChoice {
            path: path.to_owned(),
        })?;

    let label = pair[0]
        .as_str()
        .ok_or_else(|| ParameterSchemaError::InvalidLabel {
            path: path.to_owned(),
        })?
        .to_owned();

    let action = match &pair[1] {
        Value::Null => None,
        Value::String(callback) => Some(ParameterAction {
            callback: callback.clone(),
            arguments: Vec::new(),
        }),
        Value::Array(parts) => {
            let callback = parts.first().and_then(Value::as_str).ok_or_else(|| {
                ParameterSchemaError::InvalidCallback {
                    path: path.to_owned(),
                }
            })?;
            Some(ParameterAction {
                callback: callback.to_owned(),
                arguments: parts.iter().skip(1).cloned().collect(),
            })
        }
        _ => {
            return Err(ParameterSchemaError::InvalidAction {
                path: path.to_owned(),
            });
        }
    };

    Ok(ParameterChoice { label, action })
}

/// The embedded factory defaults are canonical initial values for ntparser.
pub fn factory_defaults() -> Result<Value, serde_json::Error> {
    serde_json::from_str(include_str!("../data/defaults.json"))
}

/// Return the factory configuration document.
pub fn factory_config() -> Result<Value, ParameterSchemaError> {
    let data = factory_defaults().map_err(|_| ParameterSchemaError::InvalidDefaultsRoot)?;
    data.get("factory_defaults")
        .cloned()
        .ok_or(ParameterSchemaError::InvalidDefaultsRoot)
}

/// Inject missing values from the factory document without overwriting values
/// already provided by the user. This mirrors the recursive Python injvs.
pub fn inject_missing(current: &mut Value, defaults: &Value) {
    let (Some(current_object), Some(default_object)) =
        (current.as_object_mut(), defaults.as_object())
    else {
        return;
    };

    for (key, default_value) in default_object {
        if let Some(current_value) = current_object.get_mut(key) {
            inject_missing(current_value, default_value);
        } else {
            current_object.insert(key.clone(), default_value.clone());
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn schema() -> ParameterSchema {
        let data = factory_defaults().expect("embedded defaults JSON should parse");
        ParameterSchema::from_value(&data["radio_groups"]).expect("radio schema should parse")
    }

    #[test]
    fn uao_exposes_keys_default_and_get_items() {
        let schema = schema();
        let node = match schema.groups().get("target_size").expect("group exists") {
            ParameterValue::Node(node) => node,
            _ => panic!("target_size must be a node"),
        };

        let keys: Vec<_> = node.iter().collect();
        assert_eq!(
            keys,
            vec!["500px", "600px", "700px", "800px", "source", "custom"]
        );
        assert_eq!(node.default_key(), Some("500px"));
        assert_eq!(node.to_string(), "500px");
        assert_eq!(node.len(), 6);
        assert_eq!(node.get_items().count(), 6);
    }

    #[test]
    fn validates_known_values_and_falls_back_to_default() {
        let schema = schema();

        assert_eq!(
            schema.validate("upload_format", "png"),
            Some("png".to_owned())
        );
        assert_eq!(
            schema.validate("upload_format", ""),
            Some("auto".to_owned())
        );
        assert_eq!(
            schema.validate("upload_format", "jpeg-xl"),
            Some("auto".to_owned())
        );
        assert_eq!(schema.validate("unknown_group", "x"), None);
    }

    #[test]
    fn preserves_ui_labels_and_actions_as_data() {
        let schema = schema();
        let group = match schema.groups().get("structure_savepath").unwrap() {
            ParameterValue::Node(node) => node,
            _ => panic!("structure_savepath must be a node"),
        };

        let custom = match group.get("custom_path").unwrap() {
            ParameterValue::Choice(choice) => choice,
            _ => panic!("custom_path must be a leaf choice"),
        };

        assert_eq!(custom.label, "Custom <r:structure_savepath:custom_path>");
        let action = custom.action.as_ref().expect("custom path has an action");
        assert_eq!(action.callback, "on_saveto");
        assert_eq!(action.arguments, vec![json!("structure"), json!(true)]);
    }

    #[test]
    fn malformed_radio_section_is_replaced_with_group_defaults() {
        let schema = schema();
        let mut config = json!({"radios": false});

        schema
            .validate_config(&mut config)
            .expect("config should validate");
        assert_eq!(config["radios"]["upload_format"], "auto");
        assert_eq!(config["radios"]["structure_autoclean"], "on");
        assert_eq!(config["radios"].as_object().unwrap().len(), 16);
    }

    #[test]
    fn validator_filters_unknown_groups_and_invalid_values() {
        let schema = schema();
        let mut config = json!({
            "radios": {
                "upload_format": "invalid",
                "target_size": "700px",
                "foreign_setting": "anything",
                "cue_control": false
            },
            "gui": {"last_path": "C:/Music"}
        });

        schema
            .validate_config(&mut config)
            .expect("config should validate");
        assert_eq!(config["radios"]["upload_format"], "auto");
        assert_eq!(config["radios"]["target_size"], "700px");
        assert_eq!(config["radios"]["cue_control"], "on");
        assert!(config["radios"].get("foreign_setting").is_none());
        assert_eq!(config["gui"]["last_path"], "C:/Music");
    }

    #[test]
    fn injvs_injects_missing_defaults_without_overwriting_user_values() {
        let defaults = factory_config().expect("factory config should exist");
        let mut current = json!({
            "radios": {
                "upload_format": "png"
            },
            "gui": {
                "last_path": "D:/Audio",
                "window_geometry": "1200x800"
            },
            "uploader": {
                "jpeg_quality": 91
            },
            "custom_section": {"retain": true}
        });

        inject_missing(&mut current, &defaults);
        assert_eq!(current["radios"]["upload_format"], "png");
        assert_eq!(current["radios"]["cue_control"], "on");
        assert_eq!(current["gui"]["last_path"], "D:/Audio");
        assert_eq!(current["gui"]["window_geometry"], "1200x800");
        assert_eq!(current["uploader"]["jpeg_quality"], 91);
        assert_eq!(current["uploader"]["png_compression"], 9);
        assert_eq!(current["custom_section"]["retain"], true);
    }

    #[test]
    fn factory_defaults_match_the_python_configuration_groups() {
        let defaults = factory_config().expect("factory config should exist");
        let radios = defaults["radios"]
            .as_object()
            .expect("radio defaults object");
        assert_eq!(radios.len(), 16);
        assert_eq!(defaults["gui"]["window_geometry"], "800x500");
        assert_eq!(defaults["uploader"]["jpeg_quality"], 85);
        assert_eq!(defaults["uploader"]["png_compression"], 9);
    }
}
