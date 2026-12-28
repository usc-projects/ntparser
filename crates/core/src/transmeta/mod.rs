//! Transmeta - Transfer metadata between images.
//!
//! This module provides efficient metadata transfer between image files
//! using streaming processing for JPEG files. The approach:
//! - Parse JPEG structure to find segment boundaries
//! - Replace metadata segments while preserving image data
//! - Stream unchanged data in chunks to bound memory usage

mod jpeg;
mod format;

pub use jpeg::{JpegTransmeta, JpegSegment, JpegMarker};
pub use format::{ImageTransmeta, TransmetaError, TransmetaResult};