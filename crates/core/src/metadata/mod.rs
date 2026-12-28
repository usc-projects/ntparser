//! Metadata subsystem for image metadata handling.
//!
//! This module provides EXIF, IPTC, XMP, and ICC metadata handling
//! for processing image files in release materials.

mod error;
mod exif;
mod iptc;
mod xmp;
mod icc;
mod transaction;

pub use error::{MetadataError, MetadataErrorKind};
pub use exif::{ExifData, ExifTag, ExifValue};
pub use iptc::{IptcData, IptcTag};
pub use xmp::{XmpData, XmpProperty};
pub use icc::{IccProfile, IccProfileError};
pub use transaction::{MetadataTransaction, CopyOptions};

use std::path::Path;

/// Type of metadata to operate on.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub enum MetadataKind {
    /// EXIF metadata
    Exif,
    /// IPTC metadata
    Iptc,
    /// XMP metadata
    Xmp,
    /// ICC color profile
    Icc,
}

impl std::fmt::Display for MetadataKind {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            MetadataKind::Exif => write!(f, "EXIF"),
            MetadataKind::Iptc => write!(f, "IPTC"),
            MetadataKind::Xmp => write!(f, "XMP"),
            MetadataKind::Icc => write!(f, "ICC"),
        }
    }
}

/// Read-only view of image metadata.
#[derive(Debug, Clone)]
pub struct MetadataView {
    /// EXIF data
    pub exif: Option<ExifData>,
    /// IPTC data
    pub iptc: Option<IptcData>,
    /// XMP data
    pub xmp: Option<XmpData>,
    /// ICC profile
    pub icc: Option<icc::IccProfile>,
}

impl MetadataView {
    /// Create an empty metadata view.
    pub fn empty() -> Self {
        Self {
            exif: None,
            iptc: None,
            xmp: None,
            icc: None,
        }
    }
}

impl Default for MetadataView {
    fn default() -> Self {
        Self::empty()
    }
}

/// Trait for reading metadata from a file.
pub trait MetadataReader {
    /// Read metadata from the given file path.
    fn read_metadata(path: impl AsRef<Path>) -> Result<Option<MetadataView>, MetadataError>;
}

/// Trait for writing metadata to a file.
pub trait MetadataWriter {
    /// Write metadata to the given file path.
    fn write_metadata(
        path: impl AsRef<Path>,
        transaction: &MetadataTransaction,
    ) -> Result<(), MetadataError>;
}

/// Copy metadata from source to destination.
pub fn copy_metadata(
    source: impl AsRef<Path>,
    dest: impl AsRef<Path>,
    options: CopyOptions,
) -> Result<(), MetadataError> {
    let view = MetadataReader::read_metadata(&source)?;
    match view {
        Some(view) => MetadataWriter::write_metadata(&dest, &MetadataTransaction::from_view(view, options))?,
        None => return Err(MetadataError::InvalidFormat("No metadata found in source".to_string())),
    }
    Ok(())
}