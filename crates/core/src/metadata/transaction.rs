//! Metadata transaction handling.
//!
//! This module provides transaction semantics for metadata operations,
//! including atomic updates and copy operations between files.

use super::{ExifData, IptcData, MetadataView, XmpData};
use std::path::PathBuf;

/// Options for metadata copy operations.
#[derive(Debug, Clone)]
pub struct CopyOptions {
    /// Copy EXIF data.
    pub copy_exif: bool,
    /// Copy IPTC data.
    pub copy_iptc: bool,
    /// Copy XMP data.
    pub copy_xmp: bool,
    /// Copy ICC profile.
    pub copy_icc: bool,
    /// Remove metadata not being copied.
    pub remove_others: bool,
}

impl Default for CopyOptions {
    fn default() -> Self {
        Self {
            copy_exif: true,
            copy_iptc: true,
            copy_xmp: true,
            copy_icc: true,
            remove_others: false,
        }
    }
}

impl CopyOptions {
    /// Create copy options that include all metadata.
    pub fn all() -> Self {
        Self::default()
    }

    /// Create copy options that exclude EXIF.
    pub fn without_exif() -> Self {
        Self {
            copy_exif: false,
            ..Self::default()
        }
    }

    /// Create copy options that exclude IPTC.
    pub fn without_iptc() -> Self {
        Self {
            copy_iptc: false,
            ..Self::default()
        }
    }

    /// Create copy options that exclude XMP.
    pub fn without_xmp() -> Self {
        Self {
            copy_xmp: false,
            ..Self::default()
        }
    }

    /// Create copy options that exclude ICC.
    pub fn without_icc() -> Self {
        Self {
            copy_icc: false,
            ..Self::default()
        }
    }
}

/// Metadata transaction for atomic operations.
#[derive(Debug, Clone)]
pub struct MetadataTransaction {
    /// Source path for validation.
    source: Option<PathBuf>,
    /// Destination path for atomicity.
    destination: Option<PathBuf>,
    /// EXIF data to write.
    exif: Option<ExifData>,
    /// IPTC data to write.
    iptc: Option<IptcData>,
    /// XMP data to write.
    xmp: Option<XmpData>,
    /// ICC profile to write.
    icc: Option<super::IccProfile>,
    /// Options controlling the transaction.
    options: CopyOptions,
}

impl MetadataTransaction {
    /// Create a new empty transaction.
    pub fn new() -> Self {
        Self {
            source: None,
            destination: None,
            exif: None,
            iptc: None,
            xmp: None,
            icc: None,
            options: CopyOptions::default(),
        }
    }

    /// Create a transaction from a metadata view.
    pub fn from_view(view: MetadataView, options: CopyOptions) -> Self {
        Self {
            source: None,
            destination: None,
            exif: view.exif,
            iptc: view.iptc,
            xmp: view.xmp,
            icc: view.icc,
            options,
        }
    }

    /// Set the source file path.
    pub fn with_source(mut self, source: impl Into<PathBuf>) -> Self {
        self.source = Some(source.into());
        self
    }

    /// Set the destination file path.
    pub fn with_destination(mut self, dest: impl Into<PathBuf>) -> Self {
        self.destination = Some(dest.into());
        self
    }

    /// Set EXIF data.
    pub fn with_exif(mut self, exif: ExifData) -> Self {
        self.exif = Some(exif);
        self
    }

    /// Set IPTC data.
    pub fn with_iptc(mut self, iptc: IptcData) -> Self {
        self.iptc = Some(iptc);
        self
    }

    /// Set XMP data.
    pub fn with_xmp(mut self, xmp: XmpData) -> Self {
        self.xmp = Some(xmp);
        self
    }

    /// Set ICC profile.
    pub fn with_icc(mut self, icc: super::IccProfile) -> Self {
        self.icc = Some(icc);
        self
    }

    /// Set copy options.
    pub fn with_options(mut self, options: CopyOptions) -> Self {
        self.options = options;
        self
    }

    /// Check if this transaction modifies EXIF.
    pub fn has_exif(&self) -> bool {
        self.options.copy_exif && self.exif.is_some()
    }

    /// Check if this transaction modifies IPTC.
    pub fn has_iptc(&self) -> bool {
        self.options.copy_iptc && self.iptc.is_some()
    }

    /// Check if this transaction modifies XMP.
    pub fn has_xmp(&self) -> bool {
        self.options.copy_xmp && self.xmp.is_some()
    }

    /// Check if this transaction modifies ICC.
    pub fn has_icc(&self) -> bool {
        self.options.copy_icc && self.icc.is_some()
    }

    /// Get the source path.
    pub fn source(&self) -> Option<&PathBuf> {
        self.source.as_ref()
    }

    /// Get the destination path.
    pub fn destination(&self) -> Option<&PathBuf> {
        self.destination.as_ref()
    }
}

impl Default for MetadataTransaction {
    fn default() -> Self {
        Self::new()
    }
}
