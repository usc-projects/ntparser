//! JPEG Transmeta container layer for safe metadata replacement.
//!
//! This module provides a JPEG parser for identifying the SOS (Start of Scan)
//! marker position, enabling safe metadata replacement operations.
//!
//! ## Architecture
//!
//! The JPEG container layer works by:
//! 1. Parsing JPEG markers to find the SOS (Start of Scan) marker
//! 2. Replacing segments before SOS with new metadata
//! 3. Preserving all data after SOS (entropy-coded data, EOI)
//!
//! ## Key Types
//!
//! - [`JpegParser`]: Parses JPEG structure and identifies the SOS marker position
//! - [`JpegHeader`]: Parsed JPEG header structure with SOS offsets
//! - [`JpegMarker`]: Enumeration of JPEG marker codes
//! - [`JpegSegment`]: Represents a JPEG marker segment
//! - [`JpegSegmentKind`]: Kind classification of JPEG marker segments

mod error;
mod jpeg;

pub use error::{JpegError, JpegErrorKind};
pub use jpeg::{
    parse_jpeg_bytes, JpegHeader, JpegMarker, JpegParser, JpegSegment, JpegSegmentKind,
};
