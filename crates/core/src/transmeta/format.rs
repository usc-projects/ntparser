//! Transmeta format definitions.

use std::fmt;

/// Error type for transmeta operations.
#[derive(Debug, Clone)]
pub enum TransmetaError {
    /// I/O error.
    Io(String),
    /// Invalid JPEG format.
    InvalidJpeg(String),
    /// Marker not found.
    MarkerNotFound,
    /// Segment too large.
    SegmentTooLarge,
    /// Permission denied.
    PermissionDenied(String),
}

impl fmt::Display for TransmetaError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            TransmetaError::Io(msg) => write!(f, "I/O error: {}", msg),
            TransmetaError::InvalidJpeg(msg) => write!(f, "Invalid JPEG: {}", msg),
            TransmetaError::MarkerNotFound => write!(f, "Marker not found"),
            TransmetaError::SegmentTooLarge => write!(f, "Segment too large"),
            TransmetaError::PermissionDenied(path) => write!(f, "Permission denied: {}", path),
        }
    }
}

impl std::error::Error for TransmetaError {}

impl From<std::io::Error> for TransmetaError {
    fn from(err: std::io::Error) -> Self {
        TransmetaError::Io(err.to_string())
    }
}

/// Result type for transmeta operations.
pub type TransmetaResult<T> = Result<T, TransmetaError>;

/// Trait for image metadata transfer operations.
pub trait ImageTransmeta: Send + Sync {
    /// Copy EXIF, IPTC, XMP from source to destination.
    fn copy_metadata<P: AsRef<std::path::Path>>(
        source: P,
        dest: P,
    ) -> TransmetaResult<()>;

    /// Copy only EXIF metadata.
    fn copy_exif<P: AsRef<std::path::Path>>(source: P, dest: P) -> TransmetaResult<()>;

    /// Copy only IPTC metadata.
    fn copy_iptc<P: AsRef<std::path::Path>>(source: P, dest: P) -> TransmetaResult<()>;

    /// Copy only XMP metadata.
    fn copy_xmp<P: AsRef<std::path::Path>>(source: P, dest: P) -> TransmetaResult<()>;

    /// Copy only ICC profile.
    fn copy_icc<P: AsRef<std::path::Path>>(source: P, dest: P) -> TransmetaResult<()>;
}