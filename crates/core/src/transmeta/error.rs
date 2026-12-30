//! JPEG transmeta error types.

use std::fmt;

/// Error type for JPEG transmeta operations.
#[derive(Debug, Clone)]
pub enum JpegError {
    /// I/O error.
    Io(String),
    /// Invalid JPEG format.
    InvalidFormat(String),
    /// Truncated or incomplete file.
    Truncated(String),
    /// Segment too large.
    SegmentTooLarge(String),
    /// SOS marker not found.
    MissingSos,
    /// Invalid marker.
    InvalidMarker(String),
    /// Permission denied.
    PermissionDenied(String),
    /// Segment not found.
    SegmentNotFound(String),
    /// Write error.
    WriteError(String),
}

impl fmt::Display for JpegError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            JpegError::Io(msg) => write!(f, "I/O error: {}", msg),
            JpegError::InvalidFormat(msg) => write!(f, "Invalid JPEG format: {}", msg),
            JpegError::Truncated(msg) => write!(f, "Truncated JPEG: {}", msg),
            JpegError::SegmentTooLarge(msg) => write!(f, "Segment too large: {}", msg),
            JpegError::MissingSos => write!(f, "SOS marker not found in JPEG"),
            JpegError::InvalidMarker(marker) => write!(f, "Invalid JPEG marker: {}", marker),
            JpegError::PermissionDenied(path) => write!(f, "Permission denied: {}", path),
            JpegError::SegmentNotFound(segment) => write!(f, "Segment not found: {}", segment),
            JpegError::WriteError(msg) => write!(f, "Write error: {}", msg),
        }
    }
}

impl std::error::Error for JpegError {}

impl From<std::io::Error> for JpegError {
    fn from(err: std::io::Error) -> Self {
        JpegError::Io(err.to_string())
    }
}

/// Kind of JPEG error.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub enum JpegErrorKind {
    /// No error.
    None,
    /// I/O operation failed.
    Io,
    /// Invalid JPEG format.
    InvalidFormat,
    /// File is truncated or incomplete.
    Truncated,
    /// Segment size exceeds maximum.
    SegmentTooLarge,
    /// SOS marker could not be located.
    MissingSos,
    /// Invalid or unexpected marker byte.
    InvalidMarker,
    /// Permission denied for file operation.
    PermissionDenied,
    /// Specified segment not found.
    SegmentNotFound,
    /// Write operation failed.
    WriteError,
    /// Other error.
    Other,
}

impl JpegError {
    /// Get the kind of this error.
    pub fn kind(&self) -> JpegErrorKind {
        match self {
            JpegError::Io(_) => JpegErrorKind::Io,
            JpegError::InvalidFormat(_) => JpegErrorKind::InvalidFormat,
            JpegError::Truncated(_) => JpegErrorKind::Truncated,
            JpegError::SegmentTooLarge(_) => JpegErrorKind::SegmentTooLarge,
            JpegError::MissingSos => JpegErrorKind::MissingSos,
            JpegError::InvalidMarker(_) => JpegErrorKind::InvalidMarker,
            JpegError::PermissionDenied(_) => JpegErrorKind::PermissionDenied,
            JpegError::SegmentNotFound(_) => JpegErrorKind::SegmentNotFound,
            JpegError::WriteError(_) => JpegErrorKind::WriteError,
        }
    }
}
