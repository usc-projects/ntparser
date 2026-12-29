//! JPEG Transmeta container layer for safe metadata replacement.
//!
//! This module provides a JPEG parser and streaming rewrite capability
//! for replacing metadata (EXIF, IPTC, XMP, ICC) without decoding
//! and re-encoding the image.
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
//! - [`JpegParser`]: Parses JPEG structure and identifies segments
//! - [`JpegSegment`]: Represents a JPEG marker segment
//! - [`JpegMarker`]: Enumeration of JPEG marker codes
//! - [`JpegHeader`]: Parsed JPEG header structure
//! - [`JpegWriter`]: Streaming writer for metadata replacement

mod error;
mod jpeg;

pub use error::{JpegError, JpegErrorKind};
pub use jpeg::{
    JpegHeader, JpegMarker, JpegParser, JpegSegment, JpegSegmentKind, JpegWriter,
};