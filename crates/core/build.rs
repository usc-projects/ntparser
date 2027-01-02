use std::env;
use std::fs;
use std::path::PathBuf;

fn main() {
    let manifest_dir = PathBuf::from(
        env::var_os("CARGO_MANIFEST_DIR").expect("CARGO_MANIFEST_DIR is set by Cargo"),
    );
    let version_path = manifest_dir.join("../../VERSION");

    println!("cargo:rerun-if-changed={}", version_path.display());

    let full_version = fs::read_to_string(&version_path)
        .unwrap_or_else(|error| panic!("cannot read {}: {error}", version_path.display()));
    let full_version = full_version.trim();

    let parts: Vec<&str> = full_version.split('.').collect();
    if parts.len() != 4
        || parts
            .iter()
            .any(|part| part.is_empty() || !part.bytes().all(|b| b.is_ascii_digit()))
    {
        panic!(
            "{} must contain MAJOR.MINOR.REVISION.BUILD, got {full_version:?}",
            version_path.display()
        );
    }

    let semver = parts[..3].join(".");
    let cargo_version = env::var("CARGO_PKG_VERSION").expect("CARGO_PKG_VERSION is set by Cargo");

    if semver != cargo_version {
        panic!(
            "Cargo package version {cargo_version} does not match the first three              components of VERSION ({semver})"
        );
    }

    println!("cargo:rustc-env=NTPARSER_FULL_VERSION={full_version}");
}
