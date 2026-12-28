//! Metadata error types.

use std::fmt;

/// Error type for metadata operations.
#[derive(Debug, Clone)]
pub enum MetadataError {
    /// I/O error.
    Io(String),
    /// Invalid metadata format.
    InvalidFormat(String),
    /// Tag not found.
    TagNotFound(String),
    /// Unsupported metadata type.
    UnsupportedType(String),
    /// Parsing error.
    ParseError(String),
    /// Serialization error.
    SerializeError(String),
    /// Permission denied.
    PermissionDenied(String),
}

impl fmt::Display for MetadataError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            MetadataError::Io(msg) => write!(f, "I/O error: {}", msg),
            MetadataError::InvalidFormat(msg) => write!(f, "Invalid metadata format: {}", msg),
            MetadataError::TagNotFound(tag) => write!(f, "Tag not found: {}", tag),
            MetadataError::UnsupportedType(ty) => write!(f, "Unsupported metadata type: {}", ty),
            MetadataError::ParseError(msg) => write!(f, "Parse error: {}", msg),
            MetadataError::SerializeError(msg) => write!(f, "Serialization error: {}", msg),
            MetadataError::PermissionDenied(path) => write!(f, "Permission denied: {}", path),
        }
    }
}

impl std::error::Error for MetadataError {}

impl From<std::io::Error> for MetadataError {
    fn from(err: std::io::Error) -> Self {
        MetadataError::Io(err.to_string())
    }
}

/// Kind of metadata error.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub enum MetadataErrorKind {
    /// No error.
    None,
    /// I/O operation failed.
    Io,
    /// Invalid format.
    InvalidFormat,
    /// Tag not found.
    TagNotFound,
    /// Unsupported type.
    UnsupportedType,
    /// Parse error.
    ParseError,
    /// Serialization error.
    Serialize,
    /// Permission denied.
    PermissionDenied,
    /// Other error.
    Other,
}

impl MetadataError {
    /// Get the kind of this error.
    pub fn kind(&self) -> MetadataErrorKind {
        match self {
            MetadataError::Io(_) => MetadataErrorKind::Io,
            MetadataError::InvalidFormat(_) => MetadataErrorKind::InvalidFormat,
            MetadataError::TagNotFound(_) => MetadataErrorKind::TagNotFound,
            MetadataError::UnsupportedType(_) => MetadataErrorKind::UnsupportedType,
            MetadataError::ParseError(_) => MetadataErrorKind::ParseError,
            MetadataError::SerializeError(_) => MetadataErrorKind::Serialize,
            MetadataError::PermissionDenied(_) => MetadataErrorKind::PermissionDenied,
            MetadataError::InvalidFormat(_) => MetadataErrorKind::Other,
        }
    }
}