//! Shared, UI-independent functionality for ntparser.
//!
//! This crate deliberately starts with the persistent project format and
//! version contract. GUI and CLI frontends must use these shared operations
//! rather than maintaining separate project parsers.

pub mod config_store;
pub mod image;
pub mod metadata;
pub mod params;
pub mod project;
pub mod task;
pub mod transmeta;
pub mod version;
pub mod ztx;

pub use config_store::{
    ConfigLoadReport, ConfigLoadSource, ConfigSaveReport, ConfigStore, ConfigStoreError,
};
pub use image::{ColorMode, ICCProfile, ImageFormat, ImageProperties, Transparency};
pub use params::{
    factory_config, factory_defaults, inject_missing, ParameterAction, ParameterChoice,
    ParameterNode, ParameterSchema, ParameterSchemaError, ParameterValue,
};
pub use project::{
    MergeOptions, MergeReport, ProjectDocument, ProjectPath, ProjectSummary,
};
pub use task::{
    Heartbeat, HeartbeatReceiver, HeartbeatSender, TaskCancelMode, TaskConfig, TaskHandle, TaskId,
    TaskOptions, TaskResult, TaskStage, TaskState,
};
pub use version::Version;

// Re-export metadata types for convenience
pub use metadata::{
    CopyOptions, ExifData, ExifTag, ExifValue, GpsDirection, IccColorSpace,
    IccIlluminant, IccProfile, IccProfileClass, IccProfileFlags, IptcData, IptcTag, IptcValue,
    MetadataError, MetadataErrorKind, MetadataTransaction, MetadataView, XmpData, XmpProperty,
    XmpValue,
};