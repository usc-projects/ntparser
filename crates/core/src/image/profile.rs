//! Color profile handling (ICC profiles).

use std::fmt;

/// ICC color profile.
#[derive(Debug, Clone, PartialEq, serde::Deserialize, serde::Serialize)]
pub struct ICCProfile {
    /// Profile identifier.
    pub id: String,
    /// Profile created date.
    pub created: Option<String>,
    /// Profile class.
    pub class: Option<String>,
    /// Color space.
    pub color_space: Option<String>,
    /// Connection space.
    pub connection_space: Option<String>,
    /// Manufacturer.
    pub manufacturer: Option<String>,
    /// Model.
    pub model: Option<String>,
    /// Profile description.
    pub description: Option<String>,
    /// Device manufacturer.
    pub device_manufacturer: Option<String>,
    /// Device model.
    pub device_model: Option<String>,
    /// Copyright.
    pub copyright: Option<String>,
}

impl fmt::Display for ICCProfile {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        if let Some(ref desc) = self.description {
            write!(f, "{}", desc)
        } else {
            write!(f, "ICC Profile ({})", self.id)
        }
    }
}

impl ICCProfile {
    /// Create a new ICC profile with basic info.
    pub fn new(id: impl Into<String>) -> Self {
        Self {
            id: id.into(),
            created: None,
            class: None,
            color_space: None,
            connection_space: None,
            manufacturer: None,
            model: None,
            description: None,
            device_manufacturer: None,
            device_model: None,
            copyright: None,
        }
    }

    /// Check if this is a printer profile.
    pub fn is_printer_profile(&self) -> bool {
        self.class.as_deref() == Some("Input Device Profile")
            || self.class.as_deref() == Some("Output Device Profile")
            || self.class.as_deref() == Some("Display Profile")
    }

    /// Check if this is a working space profile.
    pub fn is_working_space(&self) -> bool {
        self.class.as_deref() == Some("Color Space Profile")
    }
}

/// Error type for color profile operations.
#[derive(Debug, Clone)]
pub enum ColorProfileError {
    /// I/O error.
    Io(String),
    /// Profile parsing error.
    InvalidProfile(String),
    /// Profile not found.
    NoProfile,
    /// Profile size mismatch.
    SizeMismatch { expected: usize, actual: usize },
}

impl fmt::Display for ColorProfileError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ColorProfileError::Io(msg) => write!(f, "I/O error: {}", msg),
            ColorProfileError::InvalidProfile(msg) => write!(f, "Invalid ICC profile: {}", msg),
            ColorProfileError::NoProfile => write!(f, "No ICC profile found in image"),
            ColorProfileError::SizeMismatch { expected, actual } => {
                write!(
                    f,
                    "Profile size mismatch: expected {}, got {}",
                    expected, actual
                )
            }
        }
    }
}

impl std::error::Error for ColorProfileError {}

impl From<std::io::Error> for ColorProfileError {
    fn from(err: std::io::Error) -> Self {
        ColorProfileError::Io(err.to_string())
    }
}

/// Error type for image I/O operations.
#[derive(Debug, Clone)]
#[allow(dead_code)]
pub enum IOError {
    /// I/O error.
    Io(String),
    /// Unsupported image format.
    UnsupportedFormat,
    /// Invalid image data.
    InvalidData(String),
}

impl fmt::Display for IOError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            IOError::Io(msg) => write!(f, "I/O error: {}", msg),
            IOError::UnsupportedFormat => write!(f, "Unsupported image format"),
            IOError::InvalidData(msg) => write!(f, "Invalid image data: {}", msg),
        }
    }
}

impl std::error::Error for IOError {}

impl From<std::io::Error> for IOError {
    fn from(err: std::io::Error) -> Self {
        IOError::Io(err.to_string())
    }
}
