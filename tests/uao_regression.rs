//! Regression tests for UAO (Universal Assignment Object) parameter automaton.
//!
//! These tests verify that the Rust implementation correctly handles
//! the parameter schema and validation behavior matching Python's defaults.py

use ntparser_core::{factory_config, factory_defaults, ParameterNode, ParameterSchema};

/// Test that parameter schema contains expected radio groups
#[test]
fn parameter_schema_contains_all_radio_groups() {
    let defaults = factory_config().expect("factory config should exist");
    let schema = ParameterSchema::from_value(&defaults["radio_groups"]).expect("radio schema should parse");

    // Verify all expected radio groups exist
    let radios: Vec<_> = schema.keys().collect();
    let expected_groups = [
        "structure_autoclean",
        "structure_autosave",
        "structure_savepath",
        "bbcode_autosave",
        "bbcode_savepath",
        "target_size",
        "upload_format",
        "prefilter",
        "link_type",
        "individual_mode",
        "cue_control",
        "numbering_control",
        "parsing_control",
        "downloader_savepath",
        "reuploader_autoclean",
        "reupload_getapic",
    ];

    for group in expected_groups {
        assert!(
            schema.validate(group, "").is_some(),
            "Missing or invalid radio group: {group}"
        );
    }
}

/// Test that default values match Python defaults
#[test]
fn default_values_match_python_defaults() {
    let defaults = factory_defaults().expect("embedded defaults should exist");

    // Check radios defaults from Python defaults.py
    assert_eq!(
        defaults["radios"]["parsing_control"],
        "on",
        "parsing_control default should be 'on'"
    );
    assert_eq!(
        defaults["radios"]["cue_control"],
        "on",
        "cue_control default should be 'on'"
    );
    assert_eq!(
        defaults["radios"]["target_size"],
        "500px",
        "target_size default should be '500px'"
    );
    assert_eq!(
        defaults["radios"]["upload_format"],
        "auto",
        "upload_format default should be 'auto'"
    );
    assert_eq!(
        defaults["radios"]["structure_autoclean"],
        "off",
        "structure_autoclean default should be 'off'"
    );

    // Check gui defaults
    assert_eq!(
        defaults["gui"]["window_geometry"],
        "800x500",
        "window_geometry default mismatch"
    );

    // Check uploader defaults
    assert_eq!(
        defaults["uploader"]["jpeg_quality"],
        85,
        "jpeg_quality default should be 85"
    );
}

/// Test radio group validation - valid values pass through
#[test]
fn validates_known_values() {
    let defaults = factory_config().expect("factory config should exist");
    let schema = ParameterSchema::from_value(&defaults["radio_groups"]).expect("schema should parse");

    // target_size valid values
    assert_eq!(schema.validate("target_size", "500px"), Some("500px".to_owned()));
    assert_eq!(schema.validate("target_size", "600px"), Some("600px".to_owned()));
    assert_eq!(schema.validate("target_size", "700px"), Some("700px".to_owned()));
    assert_eq!(schema.validate("target_size", "800px"), Some("800px".to_owned()));
    assert_eq!(schema.validate("target_size", "source"), Some("source".to_owned()));
    assert_eq!(schema.validate("target_size", "custom"), Some("custom".to_owned()));

    // upload_format valid values
    assert_eq!(schema.validate("upload_format", "jpeg"), Some("jpeg".to_owned()));
    assert_eq!(schema.validate("upload_format", "png"), Some("png".to_owned()));
    assert_eq!(schema.validate("upload_format", "gif"), Some("gif".to_owned()));
    assert_eq!(schema.validate("upload_format", "bmp"), Some("bmp".to_owned()));
    assert_eq!(schema.validate("upload_format", "auto"), Some("auto".to_owned()));
}

/// Test radio group validation - invalid values return default
#[test]
fn invalid_values_return_default() {
    let defaults = factory_config().expect("factory config should exist");
    let schema = ParameterSchema::from_value(&defaults["radio_groups"]).expect("schema should parse");

    // target_size invalid values should return default "500px"
    assert_eq!(schema.validate("target_size", "invalid"), Some("500px".to_owned()));
    assert_eq!(schema.validate("target_size", ""), Some("500px".to_owned()));
    assert_eq!(schema.validate("target_size", "jpeg-xl"), Some("500px".to_owned()));

    // upload_format invalid values should return default "auto"
    assert_eq!(schema.validate("upload_format", "webp"), Some("auto".to_owned()));
    assert_eq!(schema.validate("upload_format", "tiff"), Some("auto".to_owned()));
}

/// Test unknown radio groups return None (for filtering)
#[test]
fn unknown_groups_return_none() {
    let defaults = factory_config().expect("factory config should exist");
    let schema = ParameterSchema::from_value(&defaults["radio_groups"]).expect("schema should parse");

    // Unknown groups should be filtered out
    assert_eq!(schema.validate("unknown_group", "value"), None);
    assert_eq!(schema.validate("nonexistent", "anything"), None);
}

/// Test config validation with radio groups
#[test]
fn config_validation_filters_unknown_groups() {
    let defaults = factory_config().expect("factory config should exist");

    let mut config = defaults.clone();
    config["radios"] = serde_json::json!({
        "upload_format": "png",
        "unknown_setting": "some_value",
        "another_unknown": 123
    });

    let schema = ParameterSchema::from_value(&defaults["radio_groups"]).expect("schema should parse");
    let result = schema
        .validate_config(&mut config)
        .expect("config should validate");

    // unknown_setting should be filtered out
    assert!(
        !result["radios"].get("unknown_setting").is_some(),
        "Unknown group 'unknown_setting' should be filtered"
    );
    assert!(
        !result["radios"].get("another_unknown").is_some(),
        "Unknown group 'another_unknown' should be filtered"
    );

    // valid settings should remain
    assert_eq!(result["radios"]["upload_format"], "png");
}

/// Test that nested structures preserve structure
#[test]
fn nested_structures_have_correct_keys() {
    let defaults = factory_config().expect("factory config should exist");
    let schema = ParameterSchema::from_value(&defaults["radio_groups"]).expect("schema should parse");

    let target_size = schema.validate("target_size", "custom");
    assert_eq!(target_size, Some("custom".to_owned()));

    // structure_savepath has nested options
    let savepath = schema.validate("structure_savepath", "default_path");
    assert_eq!(savepath, Some("default_path".to_owned()));
}