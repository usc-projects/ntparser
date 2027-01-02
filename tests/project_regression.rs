//! Regression tests for ntparser project behavior.
//!
//! These tests verify that the Rust implementation correctly handles
//! project JSON files, matching the Python behavioral reference.

use ntparser_core::{MergeOptions, MergeReport, ProjectDocument, ProjectPath};
use std::io::Cursor;

/// Test that legacy project files with the STRUCTURE_MARKER can be read
#[test]
fn reads_legacy_project_with_structure_marker() {
    let json_content = r#"{"Release": {"audio": ["01 - Track.flac"], "metadata": [{"title": "Example"}]}}"#;
    let content = format!(
        "###NTPARSER-STRUCTURE###\n{}",
        json_content
    );

    let parsed = ProjectDocument::from_reader(Cursor::new(content.as_bytes()))
        .expect("legacy project should parse");

    assert!(parsed.root().contains_key("Release"));
}

/// Test merge behavior: new releases are added, existing ones are preserved
#[test]
fn merge_adds_new_releases_preserves_existing() {
    let existing_json = r#"{
        "Collection": {
            "Release A": {
                "audio": ["track1.flac"],
                "metadata": [{"title": "Original A"}],
                "parsed": 0
            }
        }
    }"#;

    let scanned_json = r#"{
        "Collection": {
            "Release A": {
                "audio": ["track1.flac", "track2.flac"],
                "metadata": [{"title": "Updated A"}],
                "parsed": 0
            },
            "Release B": {
                "audio": ["track3.flac"],
                "metadata": [{"title": "New Release"}],
                "parsed": 0
            }
        }
    }"#;

    let mut existing = ProjectDocument::new(
        serde_json::from_str(existing_json).expect("valid JSON")
    ).expect("existing should be valid project");

    let scanned = ProjectDocument::new(
        serde_json::from_str(scanned_json).expect("valid JSON")
    ).expect("scanned should be valid project");

    let report = existing.merge_scan(&scanned, &MergeOptions::default());

    // Release A should be preserved (not updated because not selected)
    assert_eq!(
        existing.root()["Collection"]["Release A"]["metadata"][0]["title"],
        "Original A"
    );

    // Release B should be added
    assert!(existing.root()["Collection"].get("Release B").is_some());

    assert_eq!(report.added_count(), 1);
    assert_eq!(report.preserved_count(), 1);
}

/// Test that parsed=1 blocks merge until explicitly allowed
#[test]
fn parsed_lock_blocks_merge_until_explicitly_overridden() {
    let existing_json = r#"{
        "Mycatalog": {
            "Locked Release": {
                "audio": ["track.flac"],
                "metadata": [{"title": "Original Title"}],
                "parsed": 1
            }
        }
    }"#;

    let scanned_json = r#"{
        "Mycatalog": {
            "Locked Release": {
                "audio": ["track.flac"],
                "metadata": [{"title": "New Title"}],
                "parsed": 1
            }
        }
    }"#;

    let mut existing = ProjectDocument::new(
        serde_json::from_str(existing_json).expect("valid JSON")
    ).expect("existing should be valid project");

    let scanned = ProjectDocument::new(
        serde_json::from_str(scanned_json).expect("valid JSON")
    ).expect("scanned should be valid project");

    // Without explicit selection, parsed=1 should block the update
    let path = ProjectPath::new(["Mycatalog", "Locked Release"]);
    let mut options = MergeOptions::default();
    options.update_existing.insert(path);

    let report = existing.merge_scan(&scanned, &options);

    // Title should remain unchanged
    assert_eq!(
        existing.root()["Mycatalog"]["Locked Release"]["metadata"][0]["title"],
        "Original Title"
    );

    assert_eq!(report.protected_count(), 1);

    // With ignore_parsed_lock, the update should succeed
    options.ignore_parsed_lock = true;
    let report = existing.merge_scan(&scanned, &options);

    assert_eq!(
        existing.root()["Mycatalog"]["Locked Release"]["metadata"][0]["title"],
        "New Title"
    );
    assert_eq!(report.updated_count(), 1);
}

/// Test that unknown fields are preserved during merge
#[test]
fn unknown_fields_preserved_during_merge() {
    let existing_json = r#"{
        "Release": {
            "audio": ["track.flac"],
            "metadata": [{"title": "Old"}],
            "user_custom_field": "should_be_preserved",
            "parsed": 0
        }
    }"#;

    let scanned_json = r#"{
        "Release": {
            "audio": ["track.flac", "track2.flac"],
            "metadata": [{"title": "Updated"}],
            "parsed": 0
        }
    }"#;

    let mut existing = ProjectDocument::new(
        serde_json::from_str(existing_json).expect("valid JSON")
    ).expect("existing should be valid project");

    let scanned = ProjectDocument::new(
        serde_json::from_str(scanned_json).expect("valid JSON")
    ).expect("scanned should be valid project");

    let path = ProjectPath::new(["Release"]);
    let mut options = MergeOptions::default();
    options.update_existing.insert(path);

    existing.merge_scan(&scanned, &options);

    // Unknown field should be preserved
    assert_eq!(
        existing.root()["Release"]["user_custom_field"],
        "should_be_preserved"
    );

    // Title should be updated
    assert_eq!(
        existing.root()["Release"]["metadata"][0]["title"],
        "Updated"
    );
}

/// Test project summary counts
#[test]
fn project_summary_counts_media_files_correctly() {
    let project_json = r#"{
        "Album": {
            "audio": ["01.flac", "02.flac", "03.flac"],
            "covers": ["cover.jpg"],
            "artwork": ["back.jpg", "booklet.jpg"],
            "specs": ["spectrum.png"],
            "texts": ["rip.log", "notes.txt", "covers.txt"],
            "parsed": 1
        }
    }"#;

    let project = ProjectDocument::new(
        serde_json::from_str(project_json).expect("valid JSON")
    ).expect("project should be valid");

    let summary = project.summary();

    assert_eq!(summary.top_level_nodes, 1);
    assert_eq!(summary.releases, 1);
    assert_eq!(summary.parsed_releases, 1);
    assert_eq!(summary.audio_files, 3);
    assert_eq!(summary.covers, 1);
    assert_eq!(summary.artwork, 2);
    assert_eq!(summary.spectrums, 1);
    assert_eq!(summary.text_documents, 3);
    assert_eq!(summary.total_media_files(), 7);
}

/// Test atomic file saving with marker
#[test]
fn atomic_save_preserves_marker_and_json() {
    use std::io::Cursor;

    let project = ProjectDocument::new(
        serde_json::json!({"Test": {"audio": ["test.flac"], "metadata": [{"title": "Test"}]}})
    ).expect("valid project");

    let mut encoded = Vec::new();
    project.write_to(&mut encoded).expect("should serialize");

    let content = String::from_utf8(encoded).expect("valid UTF-8");

    // Verify marker is first line
    assert!(content.starts_with("###NTPARSER-STRUCTURE###\n"));

    // Verify JSON follows marker
    let json_start = content.find('\n').unwrap() + 1;
    let json_part = &content[json_start..];
    let _: serde_json::Value = serde_json::from_str(json_part).expect("valid JSON after marker");
}