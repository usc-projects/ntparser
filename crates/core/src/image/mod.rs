//! Image processing subsystem for ntparser.
//!
//! This module provides format detection, color profile handling,
//! and image analysis capabilities for processing release material.

mod format;
mod profile;

pub use format::{ImageFormat, ImageProperties, ColorMode, Transparency};
pub use profile::{ICCProfile, ColorProfileError};