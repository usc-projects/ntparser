//! EXIF metadata handling.
//!
//! This module provides EXIF data structures and operations,
//! following the Exif2 specification for format handling.

use std::collections::BTreeMap;
use std::fmt;

/// EXIF tag identification.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, serde::Deserialize, serde::Serialize)]
pub enum ExifTag {
    /// Image width.
    ImageWidth,
    /// Image height.
    ImageHeight,
    /// Bit depth.
    BitDepth,
    /// Color space.
    ColorSpace,
    /// Orientation.
    Orientation,
    /// GPS latitude.
    GPSLatitude,
    /// GPS longitude.
    GPSLongitude,
    /// Date/time.
    DateTime,
    /// Camera make.
    Make,
    /// Camera model.
    Model,
    /// Software.
    Software,
    /// User comment.
    UserComment,
    /// Copyright.
    Copyright,
    /// Unknown tag (custom extension).
    Unknown(String),
}

impl fmt::Display for ExifTag {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ExifTag::ImageWidth => write!(f, "ImageWidth"),
            ExifTag::ImageHeight => write!(f, "ImageHeight"),
            ExifTag::BitDepth => write!(f, "BitDepth"),
            ExifTag::ColorSpace => write!(f, "ColorSpace"),
            ExifTag::Orientation => write!(f, "Orientation"),
            ExifTag::GPSLatitude => write!(f, "GPSLatitude"),
            ExifTag::GPSLongitude => write!(f, "GPSLongitude"),
            ExifTag::DateTime => write!(f, "DateTime"),
            ExifTag::Make => write!(f, "Make"),
            ExifTag::Model => write!(f, "Model"),
            ExifTag::Software => write!(f, "Software"),
            ExifTag::UserComment => write!(f, "UserComment"),
            ExifTag::Copyright => write!(f, "Copyright"),
            ExifTag::Unknown(tag) => write!(f, "Unknown:{}", tag),
        }
    }
}

/// EXIF tag value.
#[derive(Debug, Clone, PartialEq, serde::Deserialize, serde::Serialize)]
pub enum ExifValue {
    /// String value.
    String(String),
    /// Integer value.
    Integer(i64),
    /// Rational value (fraction).
    Rational { numerator: i64, denominator: i64 },
    /// Date/time string.
    DateTime {
        year: i32,
        month: u32,
        day: u32,
        hour: u32,
        minute: u32,
        second: u32,
    },
    /// GPS coordinate.
    GpsCoordinate {
        degrees: f64,
        direction: GpsDirection,
    },
    /// Binary data.
    Binary(Vec<u8>),
    /// No value (null).
    None,
}

impl fmt::Display for ExifValue {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ExifValue::String(s) => write!(f, "{}", s),
            ExifValue::Integer(i) => write!(f, "{}", i),
            ExifValue::Rational {
                numerator,
                denominator,
            } => {
                write!(f, "{}/{}", numerator, denominator)
            }
            ExifValue::DateTime {
                year,
                month,
                day,
                hour,
                minute,
                second,
            } => {
                write!(
                    f,
                    "{:04}:{:02}:{:02} {:02}:{:02}:{:02}",
                    year, month, day, hour, minute, second
                )
            }
            ExifValue::GpsCoordinate { degrees, direction } => {
                write!(
                    f,
                    "{:.6} {}",
                    degrees,
                    match direction {
                        GpsDirection::North => "N",
                        GpsDirection::South => "S",
                        GpsDirection::East => "E",
                        GpsDirection::West => "W",
                    }
                )
            }
            ExifValue::Binary(b) => write!(f, "<{} bytes>", b.len()),
            ExifValue::None => write!(f, ""),
        }
    }
}

/// GPS direction.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub enum GpsDirection {
    North,
    South,
    East,
    West,
}

/// EXIF metadata container.
#[derive(Debug, Clone, Default, PartialEq, serde::Deserialize, serde::Serialize)]
pub struct ExifData {
    /// Tag-value pairs.
    tags: BTreeMap<ExifTag, ExifValue>,
}

impl ExifData {
    /// Create an empty EXIF data container.
    pub fn new() -> Self {
        Self::default()
    }

    /// Get a tag value.
    pub fn get(&self, tag: &ExifTag) -> Option<&ExifValue> {
        self.tags.get(tag)
    }

    /// Set a tag value.
    pub fn set(&mut self, tag: ExifTag, value: ExifValue) {
        self.tags.insert(tag, value);
    }

    /// Remove a tag.
    pub fn remove(&mut self, tag: &ExifTag) -> Option<ExifValue> {
        self.tags.remove(tag)
    }

    /// Iterate over all tags.
    pub fn iter(&self) -> impl Iterator<Item = (&ExifTag, &ExifValue)> {
        self.tags.iter()
    }

    /// Check if this EXIF data is empty.
    pub fn is_empty(&self) -> bool {
        self.tags.is_empty()
    }

    /// Get the number of tags.
    pub fn len(&self) -> usize {
        self.tags.len()
    }
}

/// Error type for ICC profile operations.
#[derive(Debug, Clone)]
#[allow(dead_code)]
pub struct IccProfileError(());
