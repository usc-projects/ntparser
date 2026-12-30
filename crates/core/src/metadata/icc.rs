//! ICC color profile handling.
//!
//! This module provides ICC profile structures for color management
//! and color space transformations, following ICC.1:2010 specification.

use std::fmt;

/// ICC color profile.
#[derive(Debug, Clone, PartialEq, serde::Deserialize, serde::Serialize)]
pub struct IccProfile {
    /// Profile identifier.
    pub id: String,
    /// Profile class.
    pub class: Option<IccProfileClass>,
    /// Color space.
    pub color_space: Option<IccColorSpace>,
    /// Connection space (PCS).
    pub pc: Option<IccColorSpace>,
    /// Manufacturer.
    pub manufacturer: Option<String>,
    /// Model number.
    pub model: Option<String>,
    /// Profile description.
    pub description: Option<String>,
    /// Software.
    pub software: Option<String>,
    /// Copyright.
    pub copyright: Option<String>,
    /// Created date/time.
    pub created: Option<String>,
    /// Profile flags.
    pub flags: Option<IccProfileFlags>,
    /// Device manufacturer.
    pub device_manufacturer: Option<String>,
    /// Device model.
    pub device_model: Option<String>,
    /// Media type.
    pub media_type: Option<String>,
    /// Illuminant.
    pub illuminant: Option<IccIlluminant>,
    /// Raw profile data size.
    pub raw_size: Option<usize>,
}

impl fmt::Display for IccProfile {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        if let Some(ref desc) = self.description {
            write!(f, "{}", desc)
        } else {
            write!(f, "ICC Profile ({})", self.id)
        }
    }
}

impl IccProfile {
    /// Create a new ICC profile with basic info.
    pub fn new(id: impl Into<String>) -> Self {
        Self {
            id: id.into(),
            class: None,
            color_space: None,
            pc: None,
            manufacturer: None,
            model: None,
            description: None,
            software: None,
            copyright: None,
            created: None,
            flags: None,
            device_manufacturer: None,
            device_model: None,
            media_type: None,
            illuminant: None,
            raw_size: None,
        }
    }

    /// Check if this is a printer profile.
    pub fn is_printer_profile(&self) -> bool {
        matches!(self.class, Some(IccProfileClass::OutputDevice))
    }

    /// Check if this is a camera/capture device profile.
    pub fn is_capture_device_profile(&self) -> bool {
        matches!(self.class, Some(IccProfileClass::InputDevice))
    }

    /// Check if this is a display profile.
    pub fn is_display_profile(&self) -> bool {
        matches!(self.class, Some(IccProfileClass::DisplayDevice))
    }

    /// Check if this is a color management profile.
    pub fn is_color_management(&self) -> bool {
        matches!(
            self.class,
            Some(IccProfileClass::ColorSpace) | Some(IccProfileClass::AbstractProfile)
        )
    }
}

impl Default for IccProfile {
    fn default() -> Self {
        Self::new("default")
    }
}

/// ICC profile class according to ICC.1:2010 specification.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub enum IccProfileClass {
    /// Input device profile (camera, scanner).
    InputDevice,
    /// Output device profile (printer).
    OutputDevice,
    /// Display device profile (monitor).
    DisplayDevice,
    /// Color space conversion profile.
    ColorSpace,
    /// Abstract profile (for device link or abstract space).
    AbstractProfile,
    /// Named color profile.
    NamedColor,
}

impl fmt::Display for IccProfileClass {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            IccProfileClass::InputDevice => write!(f, "Input Device Profile"),
            IccProfileClass::OutputDevice => write!(f, "Output Device Profile"),
            IccProfileClass::DisplayDevice => write!(f, "Display Device Profile"),
            IccProfileClass::ColorSpace => write!(f, "Color Space Profile"),
            IccProfileClass::AbstractProfile => write!(f, "Abstract Profile"),
            IccProfileClass::NamedColor => write!(f, "Named Color Profile"),
        }
    }
}

/// ICC color space.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub enum IccColorSpace {
    /// Grayscale.
    Gray,
    /// RGB.
    Rgb,
    /// CMYK.
    Cmyk,
    /// YUV.
    Yuv,
    /// Lab (L*a*b*).
    Lab,
    /// CMYK with 8 bits per channel.
    Cmyk8,
    /// CMYK with 16 bits per channel.
    Cmyk16,
    /// Unknown or uncharacterized.
    Unknown,
}

impl fmt::Display for IccColorSpace {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            IccColorSpace::Gray => write!(f, "Gray"),
            IccColorSpace::Rgb => write!(f, "RGB"),
            IccColorSpace::Cmyk => write!(f, "CMYK"),
            IccColorSpace::Yuv => write!(f, "YUV"),
            IccColorSpace::Lab => write!(f, "Lab"),
            IccColorSpace::Cmyk8 => write!(f, "CMYK8"),
            IccColorSpace::Cmyk16 => write!(f, "CMYK16"),
            IccColorSpace::Unknown => write!(f, "Unknown"),
        }
    }
}

/// ICC profile flags.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub struct IccProfileFlags {
    /// Not to be embedded.
    pub embed_not: bool,
    /// Can be embedded.
    pub can_be_embedded: bool,
    /// Uses embedded profile.
    pub uses_embedded: bool,
}

impl Default for IccProfileFlags {
    fn default() -> Self {
        Self {
            embed_not: false,
            can_be_embedded: true,
            uses_embedded: true,
        }
    }
}

/// ICC illuminant type.
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd, serde::Deserialize, serde::Serialize)]
pub enum IccIlluminant {
    /// D50 (5000K).
    D50,
    /// D55 (5500K).
    D55,
    /// D65 (6500K).
    D65,
    /// D75 (7500K).
    D75,
    /// Custom specified by chromaticity coordinates.
    Custom { x: f64, y: f64 },
    /// Unknown.
    Unknown,
}

impl fmt::Display for IccIlluminant {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            IccIlluminant::D50 => write!(f, "D50"),
            IccIlluminant::D55 => write!(f, "D55"),
            IccIlluminant::D65 => write!(f, "D65"),
            IccIlluminant::D75 => write!(f, "D75"),
            IccIlluminant::Custom { x, y } => write!(f, "Custom({:.4},{:.4})", x, y),
            IccIlluminant::Unknown => write!(f, "Unknown"),
        }
    }
}

/// Error type for ICC profile operations.
#[derive(Debug, Clone)]
pub struct IccProfileError(());
