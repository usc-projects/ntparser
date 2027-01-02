//! JPEG transmeta container parser.
//!
//! This module provides a read-only JPEG container parser that identifies
//! the location of the SOS (Start of Scan) marker for metadata replacement.
//!
//! ## Key Types
//!
//! - [`JpegParser`]: Parses JPEG structure and identifies the SOS marker position
//! - [`JpegHeader`]: Parsed JPEG header structure with SOS offsets
//! - [`JpegMarker`]: Enumeration of JPEG marker codes

use std::io::{Cursor, ErrorKind, Read, Seek, SeekFrom};

use super::error::JpegError;

/// JPEG marker codes.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub enum JpegMarker {
    /// Start of Image (SOI) - 0xFFD8
    Soi,
    /// End of Image (EOI) - 0xFFD9
    Eoi,
    /// Start of Scan (SOS) - 0xFFDA
    Sos,
    /// Define Quantization Table (DQT) - 0xFFDB
    Dqt,
    /// Define Huffman Table (DHT) - 0xFFC4
    Dht,
    /// Define Comment (COM) - 0xFFFE
    Com,
    /// Start of Frame (SOF) - 0xFFC0, 0xFFC1, 0xFFC2, etc.
    Sof,
    /// Driver (DRI) - 0xFFDD
    Dr,
    /// Temperature marker (TEM) - 0xFF01 (standalone)
    Tem,
    /// Interframe Restart Marker (RST) - 0xFFD0-0xFFD7
    Rst(u8),
    /// Application-specific markers (APPn) - 0xFFE0-0xFFEF
    App(u8),
    /// Other marker (unrecognized)
    Other(u16),
}

impl JpegMarker {
    /// Parse a JPEG marker from the given marker code.
    pub fn from_code(code: u16) -> Self {
        match code {
            0xD8 => JpegMarker::Soi,
            0xD9 => JpegMarker::Eoi,
            0xDA => JpegMarker::Sos,
            0xDB => JpegMarker::Dqt,
            0xC0..=0xC3 => JpegMarker::Sof,
            0xC4 => JpegMarker::Dht,
            0xC5..=0xC7 => JpegMarker::Sof, // SOF variants per user spec
            0xC8 => JpegMarker::Other(code), // Not SOF per user spec
            0xC9..=0xCB => JpegMarker::Sof, // SOF variants per user spec
            0xCC => JpegMarker::Other(code), // Not SOF per user spec
            0xCD..=0xCF => JpegMarker::Sof, // SOF variants per user spec
            0xD0..=0xD7 => JpegMarker::Rst((code & 0x07) as u8),
            0xDD => JpegMarker::Dr, // DRI (Define Restart Interval)
            0x01 => JpegMarker::Tem,
            0xE0..=0xEF => JpegMarker::App((code - 0xE0) as u8),
            0xFE => JpegMarker::Com, // COM (Comment)
            _ => JpegMarker::Other(code),
        }
    }

    /// Check if this marker is standalone (no length field follows).
    fn is_standalone(&self) -> bool {
        matches!(
            self,
            JpegMarker::Soi | JpegMarker::Eoi | JpegMarker::Rst(_) | JpegMarker::Tem
        )
    }
}

/// A JPEG marker segment.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct JpegSegment {
    /// The marker code (0xFFXX).
    pub marker: JpegMarker,
    /// Offset where the marker begins (including the 0xFF byte).
    pub offset: u64,
    /// Length of the segment including the 2-byte length field.
    /// For standalone markers, this is 0.
    pub length: u16,
}

impl JpegSegment {
    /// Check if this segment has a length field.
    pub fn has_length(&self) -> bool {
        !self.marker.is_standalone()
    }
}

/// Kind of JPEG marker segment.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub enum JpegSegmentKind {
    /// Start of Image marker.
    Soi,
    /// End of Image marker.
    Eoi,
    /// Start of Scan marker - begins entropy-coded data.
    Sos,
    /// Quantization Table definition.
    Dqt,
    /// Huffman Table definition.
    Dht,
    /// Start of Frame marker.
    Sof,
    /// Comment marker.
    Com,
    /// Application-specific marker (APP0-APP15).
    App,
    /// Driver (restart interval) marker.
    Dr,
    /// Temperature marker (TEM).
    Tem,
    /// RST marker (restart marker).
    Rst,
    /// Other application marker (JPG, etc.).
    Other,
}

/// Parsed JPEG header structure with SOS offsets.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct JpegHeader {
    /// Offset where the SOI marker begins.
    pub soi_offset: u64,
    /// Offset where the first SOS marker begins.
    pub sos_offset: u64,
    /// Offset immediately after the SOS segment (beginning of scan data).
    pub header_end: u64,
    /// Total number of segments parsed up to and including the SOS marker.
    /// This includes SOS itself but not SOI (which is validated separately).
    pub segment_count: usize,
}

/// Internal struct for marker info during parsing.
struct JpegMarkerInfo {
    marker: JpegMarker,
    offset: u64,
    #[allow(dead_code)]
    length: u16,
    #[allow(dead_code)]
    has_length: bool,
    /// End position of the segment (offset + 2 + length for segments with length field).
    /// For standalone markers, this is offset + 2.
    segment_end: u64,
}

impl JpegMarkerInfo {
    /// Convert an IO error to JpegError, distinguishing truncation from genuine I/O failures.
    /// UnexpectedEof is classified as Truncated, other errors as Io.
    fn io_error_to_jpeg(err: std::io::Error, context: &str) -> JpegError {
        if err.kind() == ErrorKind::UnexpectedEof {
            JpegError::Truncated(format!("truncated {}: {}", context, err))
        } else {
            JpegError::Io(format!("{}: {}", context, err))
        }
    }
}

/// JPEG parser for finding the SOS marker position.
pub struct JpegParser<R> {
    /// Reader for the JPEG data.
    reader: R,
}

impl<R: Read + Seek> JpegParser<R> {
    /// Create a new JPEG parser from a reader.
    ///
    /// This operates directly on the supplied reader without copying
    /// the entire file into memory.
    pub fn new(reader: R) -> Self {
        Self { reader }
    }

    /// Parse the JPEG and find the first SOS marker.
    pub fn parse(mut self) -> Result<JpegHeader, JpegError> {
        let soi_offset = Self::validate_soi(&mut self.reader)?;
        let mut position = soi_offset + 2; // Skip past SOI

        let mut segment_count = 0usize;

        loop {
            // Read the marker
            let (marker_info, sos_length) = Self::read_marker(&mut self.reader, position)?;

            match marker_info.marker {
                JpegMarker::Sos => {
                    // Validate SOS structure
                    let segment_end = Self::validate_sos_structure(
                        &mut self.reader,
                        marker_info.offset,
                        sos_length.expect("SOS should have length"),
                    )?;
                    // Return immediately upon finding SOS
                    return Ok(JpegHeader {
                        soi_offset,
                        sos_offset: marker_info.offset,
                        header_end: segment_end,
                        segment_count: segment_count + 1,
                    });
                }
                JpegMarker::Eoi => {
                    // EOI before SOS is invalid
                    return Err(JpegError::MissingSos);
                }
                JpegMarker::Soi => {
                    // Duplicate SOI is invalid
                    return Err(JpegError::InvalidFormat(
                        "duplicate SOI marker found".to_string(),
                    ));
                }
                JpegMarker::Rst(_) => {
                    // RST markers before SOS are invalid per T.81
                    // RST markers only appear in entropy-coded data after SOS
                    return Err(JpegError::InvalidFormat(
                        "RST marker found before SOS (restart markers only valid in entropy data)"
                            .to_string(),
                    ));
                }
                JpegMarker::Tem => {
                    // TEM marker before SOS is invalid (rare but can occur)
                    return Err(JpegError::InvalidFormat(
                        "TEM marker found before SOS".to_string(),
                    ));
                }
                _ => {
                    // Use cached segment_end for advancement
                    position = marker_info.segment_end;
                    segment_count += 1;
                }
            }
        }
    }

    /// Validate that the file starts with SOI marker at offset 0.
    fn validate_soi(reader: &mut R) -> Result<u64, JpegError> {
        reader
            .seek(SeekFrom::Start(0))
            .map_err(|e| JpegMarkerInfo::io_error_to_jpeg(e, "failed to seek to start"))?;
        let mut buf = [0u8; 2];
        reader
            .read_exact(&mut buf)
            .map_err(|e| JpegMarkerInfo::io_error_to_jpeg(e, "failed to read SOI marker"))?;

        if buf != [0xFF, 0xD8] {
            return Err(JpegError::InvalidFormat(format!(
                "Invalid SOI marker at offset 0: found {:02X} {:02X}",
                buf[0], buf[1]
            )));
        }

        Ok(0)
    }

    /// Read the marker at the given position, handling fill bytes.
    /// Returns marker info for standalone markers (SOI, EOI, RST, TEM, SOS) without reading segment data.
    /// For SOS, the segment is read and validated separately by validate_sos_structure.
    fn read_marker(reader: &mut R, pos: u64) -> Result<(JpegMarkerInfo, Option<u16>), JpegError> {
        reader
            .seek(SeekFrom::Start(pos))
            .map_err(|e| JpegMarkerInfo::io_error_to_jpeg(e, "failed to seek to marker"))?;

        // Read the marker prefix (FF and marker code)
        let mut buf = [0u8; 2];
        reader
            .read_exact(&mut buf)
            .map_err(|e| JpegMarkerInfo::io_error_to_jpeg(e, "failed to read marker prefix"))?;

        if buf[0] != 0xFF {
            return Err(JpegError::InvalidMarker(format!(
                "Expected 0xFF at offset {}, found 0x{:02X}",
                pos, buf[0]
            )));
        }

        // Reject FF 00 (byte-stuffing) as invalid marker in header
        if buf[1] == 0x00 {
            return Err(JpegError::InvalidMarker(format!(
                "Byte-stuffing 0xFF 0x00 at offset {} is not valid in JPEG header",
                pos
            )));
        }

        // Handle fill bytes (0xFF 0xFF)
        // If the second byte is also 0xFF, skip these fill bytes
        // and continue reading until we find a real marker
        if buf[1] == 0xFF {
            // Read more bytes until we find a non-0xFF byte
            // That byte will be the actual marker code
            let mut marker_byte = [0u8; 1];

            // Position of the most recent 0xFF we read
            // After reading buf (FF XX), cursor is at pos+2
            // We've read the initial 0xFF, so the last 0xFF position is pos+1
            let mut ff_pos = pos + 1;

            loop {
                reader.read_exact(&mut marker_byte).map_err(|e| {
                    JpegMarkerInfo::io_error_to_jpeg(e, "failed to read marker byte")
                })?;
                if marker_byte[0] != 0xFF {
                    // Found marker byte - it's the second byte of the marker
                    // The marker 0xFF XX starts at ff_pos (the 0xFF we tracked)
                    let marker_pos = ff_pos;
                    return Self::read_marker_length(reader, marker_pos, marker_byte[0]);
                }
                // Continue reading fill bytes - skip them
                // Update position of last 0xFF (we just read one at current position - 1)
                ff_pos = reader.stream_position().map_err(|e| {
                    JpegMarkerInfo::io_error_to_jpeg(e, "failed to get stream position")
                })? - 1;
            }
        } else {
            Self::read_marker_length(reader, pos, buf[1])
        }
    }

    /// Read the marker and its length field.
    /// Returns (JpegMarkerInfo, optional length) where length is provided for SOS validation.
    fn read_marker_length(
        reader: &mut R,
        marker_pos: u64,
        marker_byte: u8,
    ) -> Result<(JpegMarkerInfo, Option<u16>), JpegError> {
        // Reject FF 00 (byte-stuffing) as invalid marker in header
        if marker_byte == 0x00 {
            return Err(JpegError::InvalidMarker(format!(
                "Byte-stuffing 0xFF 0x00 at offset {} is not valid in JPEG header",
                marker_pos
            )));
        }

        let marker = JpegMarker::from_code(marker_byte as u16);

        // SOI, EOI, RST, and TEM markers are standalone (no length field)
        if marker == JpegMarker::Soi
            || marker == JpegMarker::Eoi
            || matches!(marker, JpegMarker::Rst(_) | JpegMarker::Tem)
        {
            return Ok((
                JpegMarkerInfo {
                    marker,
                    offset: marker_pos,
                    length: 0,
                    has_length: false,
                    segment_end: marker_pos + 2,
                },
                None,
            ));
        }

        // SOS needs special handling - read length but don't read rest of segment
        if marker == JpegMarker::Sos {
            // Read length (2 bytes, big-endian, includes length field itself)
            let mut len_buf = [0u8; 2];
            reader.read_exact(&mut len_buf).map_err(|e| {
                JpegMarkerInfo::io_error_to_jpeg(e, "failed to read marker length field")
            })?;

            let length = u16::from_be_bytes(len_buf);

            if length < 2 {
                return Err(JpegError::InvalidFormat(format!(
                    "invalid marker length {} at offset {}",
                    length, marker_pos
                )));
            }

            // For SOS, return the length so validate_sos_structure can read the segment
            let segment_end = marker_pos
                .checked_add(2)
                .and_then(|end| end.checked_add(length as u64))
                .ok_or_else(|| {
                    JpegError::SegmentTooLarge("segment length exceeds file size".to_string())
                })?;

            return Ok((
                JpegMarkerInfo {
                    marker,
                    offset: marker_pos,
                    length,
                    has_length: true,
                    segment_end,
                },
                Some(length),
            ));
        }

        // For other markers, read the full segment
        // Read length (2 bytes, big-endian, includes length field itself)
        let mut len_buf = [0u8; 2];
        reader.read_exact(&mut len_buf).map_err(|e| {
            JpegMarkerInfo::io_error_to_jpeg(e, "failed to read marker length field")
        })?;

        let length = u16::from_be_bytes(len_buf);

        // Validate length
        if length < 2 {
            return Err(JpegError::InvalidFormat(format!(
                "invalid marker length {} at offset {}",
                length, marker_pos
            )));
        }

        // For other markers, skip reading the segment (we don't need the content for finding SOS)
        // But we must validate the segment exists and isn't truncated

        // Check for truncated segment
        let file_size = Self::get_file_size(reader)?;
        let segment_end = marker_pos
            .checked_add(2)
            .and_then(|end| end.checked_add(length as u64))
            .ok_or_else(|| {
                JpegError::SegmentTooLarge("segment length exceeds file size".to_string())
            })?;

        if segment_end > file_size {
            return Err(JpegError::Truncated(
                "segment extends beyond file size".to_string(),
            ));
        }

        // Seek past the segment to the next marker position
        // We want our position to be at segment_end for the next iteration
        reader
            .seek(SeekFrom::Start(segment_end))
            .map_err(|e| JpegMarkerInfo::io_error_to_jpeg(e, "failed to seek past segment"))?;

        Ok((
            JpegMarkerInfo {
                marker,
                offset: marker_pos,
                length,
                has_length: true,
                segment_end,
            },
            None,
        ))
    }

    /// Validate SOS structure for proper Ns and Ls values.
    /// Returns the segment_end on success, or an error on validation failure.
    fn validate_sos_structure(
        reader: &mut R,
        marker_pos: u64,
        length: u16,
    ) -> Result<u64, JpegError> {
        // SOS minimum structure after length field:
        // - Ns (1 byte): number of components (1-4)
        // - Ns * 2 bytes: component selectors and successors
        // - Ss (1 byte): start of spectral selection
        // - Se (1 byte): end of spectral selection
        // - Ah/Al (1 byte): approximation bits
        // Total minimum: 1 + 2 + 3 = 6 bytes (but only after length field)
        // Minimum total length = 2 (length field) + 6 = 8 for Ns=1

        // Reject SOS lengths below 8 (minimum valid length for Ns=1)
        if length < 8 {
            return Err(JpegError::InvalidFormat(format!(
                "SOS marker length {} is below minimum 8 at offset {}",
                length, marker_pos
            )));
        }

        // Calculate the total payload size after the length field
        let payload_size = (length - 2) as usize;

        // Read Ns (number of components in scan)
        let mut ns_buf = [0u8; 1];
        reader
            .read_exact(&mut ns_buf)
            .map_err(|e| JpegMarkerInfo::io_error_to_jpeg(e, "failed to read SOS Ns field"))?;

        let ns = ns_buf[0];

        // Ns must be in range 1-4 per T.81
        if !(1..=4).contains(&ns) {
            return Err(JpegError::InvalidFormat(format!(
                "SOS marker Ns={} out of valid range 1-4 at offset {}",
                ns, marker_pos
            )));
        }

        // Calculate expected length: 2 (length field) + 1 (Ns) + 2*ns (component specs) + 3 (Ss, Se, Ah/Al)
        // Ls = 6 + 2*Ns per T.81
        let expected_length = 6 + 2 * ns as u16;

        if length != expected_length {
            return Err(JpegError::InvalidFormat(format!(
                "SOS marker length={} does not equal expected 6+2*Ns={} at offset {}",
                length, expected_length, marker_pos
            )));
        }

        // Read the remaining payload: (Ns * 2) component specs + Ss + Se + AhAl
        // Total remaining bytes = payload_size - 1 (for Ns)
        let remaining_bytes = payload_size - 1;
        if remaining_bytes > 0 {
            let mut payload = vec![0u8; remaining_bytes];
            reader
                .read_exact(&mut payload)
                .map_err(|e| JpegMarkerInfo::io_error_to_jpeg(e, "failed to read SOS payload"))?;
        }

        // Check for truncated segment
        let file_size = Self::get_file_size(reader)?;
        let segment_end = marker_pos + 2 + length as u64;

        if segment_end > file_size {
            return Err(JpegError::Truncated(
                "SOS segment extends beyond file size".to_string(),
            ));
        }

        Ok(segment_end)
    }

    /// Get the total file size.
    fn get_file_size(reader: &mut R) -> Result<u64, JpegError> {
        let current_pos = reader
            .stream_position()
            .map_err(|e| JpegMarkerInfo::io_error_to_jpeg(e, "failed to get stream position"))?;
        let size = reader.seek(SeekFrom::End(0)).map_err(|e| {
            JpegMarkerInfo::io_error_to_jpeg(e, "failed to seek to end for file size")
        })?;
        reader.seek(SeekFrom::Start(current_pos)).map_err(|e| {
            JpegMarkerInfo::io_error_to_jpeg(e, "failed to restore stream position")
        })?;
        Ok(size)
    }
}

impl JpegParser<Cursor<Vec<u8>>> {
    /// Create a new JPEG parser from bytes (convenience wrapper).
    pub fn from_bytes(data: Vec<u8>) -> Self {
        Self {
            reader: Cursor::new(data),
        }
    }
}

/// Parse JPEG header from a reader.
///
/// Returns the offsets needed for metadata replacement:
/// - `sos_offset`: Where the first SOS marker begins (0xFFDA)
/// - `header_end`: Offset immediately after the SOS segment
#[allow(dead_code)]
pub fn parse_jpeg<R: Read + Seek>(reader: R) -> Result<JpegHeader, JpegError> {
    JpegParser::new(reader).parse()
}

/// Parse JPEG header from bytes.
pub fn parse_jpeg_bytes(data: Vec<u8>) -> Result<JpegHeader, JpegError> {
    JpegParser::from_bytes(data).parse()
}

/// Parse JPEG header from a file path.
#[cfg(test)]
#[allow(dead_code)]
pub fn parse_jpeg_from_path(path: &std::path::Path) -> Result<JpegHeader, JpegError> {
    use std::fs::File;
    let file = File::open(path)
        .map_err(|e| JpegError::Io(format!("failed to open file {}: {}", path.display(), e)))?;

    parse_jpeg(file)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Cursor;
    use std::sync::atomic::{AtomicUsize, Ordering};
    use std::sync::Arc;

    #[test]
    fn test_parse_minimal_jpeg() {
        // Minimal JPEG: SOI, SOF2, SOS, EOI
        // SOF2 structure for Nf=1 (per T.81 Annex B):
        // - P: 1 byte
        // - Y: 2 bytes
        // - X: 2 bytes
        // - Nf: 1 byte
        // - For each component: Ci(1) + HiVi(1) + Tqi(1) = 3 bytes
        // Total payload: 9 bytes, Lf = 2 + 9 = 11
        //
        // SOI: offset 0
        // SOF2 at 2, ends at 2+2+11=15
        // SOS at 15, Ls=8, ends at 15+2+8=25
        let jpeg_data = [
            0xFF, 0xD8, // SOI at offset 0
            0xFF, 0xC2, // SOF2 at offset 2
            0x00, 0x0B, // Lf = 11 (2 length field + 9 payload)
            0x08, // P = 8 (precision)
            0x00, 0x01, // Y = 1 (height)
            0x00, 0x01, // X = 1 (width)
            0x01, // Nf = 1 (number of components)
            0x01, // Ci = 1 (component identifier)
            0x11, // HiVi = 0x11 (packed Hi and Vi)
            0x00, // Tqi = 0x00 (quantization table selector)
            0xFF, 0xDA, // SOS at offset 15
            0x00, 0x08, // Ls = 8 (6 + 2*1 = 8)
            0x01, // Ns = 1
            0x01, // Cs = 1
            0x11, // Tasse = 0x11
            0x00, // Ss
            0x3F, // Se
            0x00, // Ah/Al
            0xFF, 0xD9, // EOI at offset 25
        ];

        let cursor = Cursor::new(jpeg_data.to_vec());
        let result = parse_jpeg(cursor);

        assert!(result.is_ok());
        let header = result.unwrap();
        assert_eq!(header.soi_offset, 0);
        assert_eq!(header.sos_offset, 15);
        assert_eq!(header.header_end, 25);
    }

    #[test]
    fn test_invalid_soi() {
        // Invalid SOI marker
        let jpeg_data = [0xFF, 0xD9, 0xFF, 0xDA, 0x00, 0x08, 0x01, 0x00, 0x00];

        let cursor = Cursor::new(jpeg_data.to_vec());
        let result = parse_jpeg(cursor);

        assert!(result.is_err());
        match result.unwrap_err() {
            JpegError::InvalidFormat(msg) => assert!(msg.contains("Invalid SOI")),
            _ => panic!("Expected InvalidFormat error"),
        }
    }

    #[test]
    fn test_missing_sos() {
        // SOI + EOI but no SOS
        let jpeg_data = [
            0xFF, 0xD8, // SOI
            0xFF, 0xD9, // EOI
        ];

        let cursor = Cursor::new(jpeg_data.to_vec());
        let result = parse_jpeg(cursor);

        assert!(result.is_err());
        match result.unwrap_err() {
            JpegError::MissingSos => {}
            _ => panic!("Expected MissingSos error"),
        }
    }

    #[test]
    fn test_truncated_marker() {
        // SOI but no EOI - truncated
        let jpeg_data = [0xFF, 0xD8, 0xFF, 0xDA];

        let cursor = Cursor::new(jpeg_data.to_vec());
        let result = parse_jpeg(cursor);

        assert!(result.is_err());
        match result.unwrap_err() {
            JpegError::Truncated(_) => {}
            _ => panic!("Expected Truncated error"),
        }
    }

    /// Counting reader that tracks bytes read and positions seen
    /// Uses Arc<AtomicUsize> for shared state after parse completes
    struct CountingReader {
        inner: Cursor<Vec<u8>>,
        bytes_read: Arc<AtomicUsize>,
    }

    impl CountingReader {
        fn new(data: Vec<u8>) -> (Self, Arc<AtomicUsize>) {
            let bytes_read = Arc::new(AtomicUsize::new(0));
            let bytes_read_clone = bytes_read.clone();
            let reader = Self {
                inner: Cursor::new(data),
                bytes_read: bytes_read_clone,
            };
            (reader, bytes_read)
        }
    }

    impl Read for CountingReader {
        fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
            let n = self.inner.read(buf)?;
            self.bytes_read.fetch_add(n, Ordering::SeqCst);
            Ok(n)
        }

        fn read_exact(&mut self, buf: &mut [u8]) -> std::io::Result<()> {
            self.inner.read_exact(buf)?;
            self.bytes_read.fetch_add(buf.len(), Ordering::SeqCst);
            Ok(())
        }
    }

    impl Seek for CountingReader {
        fn seek(&mut self, pos: SeekFrom) -> std::io::Result<u64> {
            self.inner.seek(pos)
        }
    }

    /// Test that parsing with a counting_reader proves we don't read past SOS
    /// with a large entropy tail at the end
    #[test]
    fn counting_reader_does_not_read_past_sos() {
        // Create a JPEG with SOS at a known position, followed by a large entropy tail
        let mut jpeg_data = Vec::new();

        // SOI
        jpeg_data.extend_from_slice(&[0xFF, 0xD8]);

        // SOF2
        jpeg_data.extend_from_slice(&[
            0xFF, 0xC2, // SOF2 at offset 2
            0x00, 0x0B, // length = 11
            0x08, // precision
            0x00, 0x01, // height = 1
            0x00, 0x01, // width = 1
            0x01, // components = 1
            0x01, 0x11, 0x00, // component 1
        ]);

        // SOS
        jpeg_data.extend_from_slice(&[
            0xFF, 0xDA, // SOS at offset 15
            0x00, 0x08, // length = 8
            0x01, 0x01, 0x00, 0x00, 0x3F, 0x00, // SOS payload
        ]);

        // Large entropy tail (100 KB of entropy-like data)
        // In real JPEG, entropy data would not contain unescaped 0xFF 0x markers
        // We use 0x00 to avoid creating false markers
        let entropy_tail_size = 100 * 1024; // 100 KB
        let mut entropy_tail = vec![0x00u8; entropy_tail_size];

        // Add back-to-back 0xFF 0x00 pairs (escaped FF in entropy data)
        for i in (0..entropy_tail_size - 1).step_by(2) {
            entropy_tail[i] = 0xFF;
            entropy_tail[i + 1] = 0x00; // Escaped FF
        }

        // Create counting reader
        let mut all_data = jpeg_data.clone();
        all_data.extend_from_slice(&entropy_tail);

        let total_size = all_data.len();
        assert!(
            total_size > 100 * 1024,
            "Test file should be at least 100KB"
        );

        let (counting_reader, bytes_read_counter) = CountingReader::new(all_data);

        // Parse with counting reader
        let result = parse_jpeg(counting_reader);

        assert!(result.is_ok(), "Parsing should succeed");
        let header = result.unwrap();

        // Verify the SOS offset is correct
        assert_eq!(header.sos_offset, 15);
        assert_eq!(header.header_end, 25); // 15 + 2 + 8 = 25

        // The key assertion: we should NOT have read the entire file
        let bytes_read = bytes_read_counter.load(Ordering::SeqCst);
        // We should have read at most header_end + small buffer for file size checks
        // header_end = 25, plus maybe 2-4 reads for size calculation
        // So definitely less than 10KB, NOT the entire 100KB+ file
        assert!(
            bytes_read < total_size / 10,
            "Parser read {} bytes but file is {} bytes - should not read entire file!",
            bytes_read,
            total_size
        );
    }

    /// Test that parsing with a counting reader on a 500KB file proves bounded reading
    #[test]
    fn counting_reader_large_entropy_tail() {
        let mut jpeg_data = Vec::new();

        // SOI
        jpeg_data.extend_from_slice(&[0xFF, 0xD8]);

        // SOF2
        jpeg_data.extend_from_slice(&[
            0xFF, 0xC2, 0x00, 0x0B, 0x08, 0x00, 0x01, 0x00, 0x01, 0x01, 0x01, 0x11, 0x00,
        ]);

        // SOS
        jpeg_data.extend_from_slice(&[0xFF, 0xDA, 0x00, 0x08, 0x01, 0x01, 0x00, 0x00, 0x3F, 0x00]);

        // Large entropy tail (500 KB)
        let entropy_tail_size = 500 * 1024;
        let entropy_tail: Vec<u8> = (0..entropy_tail_size).map(|i| (i % 256) as u8).collect();

        // Create counting reader
        let mut all_data = jpeg_data.clone();
        all_data.extend_from_slice(&entropy_tail);

        let total_size = all_data.len();
        assert!(
            total_size > 400 * 1024,
            "Test file should be at least 400KB"
        );

        let (counting_reader, bytes_read_counter) = CountingReader::new(all_data);

        // Parse with counting reader
        let result = parse_jpeg(counting_reader);

        assert!(result.is_ok(), "Parsing should succeed");
        let header = result.unwrap();

        // Verify the SOS offset is correct
        assert_eq!(header.sos_offset, 15);
        assert_eq!(header.header_end, 25);

        // The key assertion: we should NOT have read the entire 500KB file
        let bytes_read = bytes_read_counter.load(Ordering::SeqCst);
        assert!(
            bytes_read < 10_000, // Much less than 500KB
            "Parser read {} bytes for a 500KB file - should not read entire entropy tail!",
            bytes_read
        );
    }

    /// Test that JpegParser::from_bytes() works as expected
    #[test]
    fn parser_from_bytes_direct() {
        let jpeg_data = [
            0xFF, 0xD8, // SOI
            0xFF, 0xC2, // SOF2
            0x00, 0x0B, 0x08, 0x00, 0x01, 0x00, 0x01, 0x01, 0x01, 0x11, 0x00, 0xFF,
            0xDA, // SOS
            0x00, 0x08, 0x01, 0x01, 0x00, 0x00, 0x3F, 0x00, 0xFF, 0xD9, // EOI
        ];

        let parser = JpegParser::from_bytes(jpeg_data.to_vec());
        let result = parser.parse();
        assert!(result.is_ok());
    }

    /// Test that from_bytes() still works as expected
    #[test]
    fn from_bytes_wrapper_works() {
        let jpeg_data = [
            0xFF, 0xD8, // SOI
            0xFF, 0xC2, // SOF2
            0x00, 0x0B, 0x08, 0x00, 0x01, 0x00, 0x01, 0x01, 0x01, 0x11, 0x00, 0xFF,
            0xDA, // SOS
            0x00, 0x08, 0x01, 0x01, 0x00, 0x00, 0x3F, 0x00, 0xFF, 0xD9, // EOI
        ];

        let result = parse_jpeg_bytes(jpeg_data.to_vec());
        assert!(result.is_ok());
    }
}
