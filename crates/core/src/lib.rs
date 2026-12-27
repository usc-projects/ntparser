//! Shared, UI-independent functionality for ntparser.
//!
//! This crate deliberately starts with the persistent project format and
//! version contract. GUI and CLI frontends must use these shared operations
//! rather than maintaining separate project parsers.

pub mod project;
pub mod version;
pub mod ztx;

pub use project::{MergeOptions, MergeReport, ProjectDocument, ProjectError, ProjectPath, ProjectSummary};
pub use version::Version;
