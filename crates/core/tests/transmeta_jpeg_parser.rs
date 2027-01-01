//! Integration tests for JPEG transmeta parser.
//!
//! These tests verify the JPEG container parser correctly identifies
//! the SOS marker position for metadata replacement.

use ntparser_core::transmeta::{parse_jpeg_bytes, JpegError, JpegParser};

/// Helper to create a minimal valid JPEG with SOS
fn make_minimal_jpeg() -> Vec<u8> {
    // SOI, SOF2, SOS, EOI
    vec![
        0xFF, 0xD8, // SOI at offset 0
        0xFF, 0xC2, // SOF2 at offset 2
        0x00, 0x0B, // length = 11
        0x08, // precision
        0x00, 0x01, // height = 1
        0x00, 0x01, // width = 1
        0x01, // components = 1
        0x01, 0x11, 0x00, // component 1
        0xFF, 0xDA, // SOS at offset 15
        0x00, 0x08, // length = 8
        0x01, // selectors = 1
        0x01, // component 1
        0x00, // Ss, Se
        0x00, 0x3F, // Ah, Al
        0x00, // spectral selection
        0xFF, 0xD9, // EOI at offset 25
    ]
}

#[test]
fn minimal_valid_jpeg_with_sos() {
    let data = make_minimal_jpeg();
    let result = parse_jpeg_bytes(data);

    assert!(result.is_ok());
    let header = result.unwrap();
    assert_eq!(header.soi_offset, 0);
    assert_eq!(header.sos_offset, 15);
    assert_eq!(header.header_end, 25);
    assert_eq!(header.segment_count, 2); // SOF2 + SOS
}

#[test]
fn app_segment_before_sos() {
    // SOI, APP0, SOF, SOS, EOI
    let mut data = vec![
        0xFF, 0xD8, // SOI at offset 0
    ];

    // APP0 marker with minimal JFIF header
    let app0: Vec<u8> = vec![
        0xFF, 0xE0, // APP0
        0x00, 0x10, // length = 16
        0x4A, 0x46, 0x49, 0x46, 0x00, // "JFIF\0"
        0x01, 0x01, // version
        0x00, // units
        0x00, 0x01, // X density
        0x00, 0x01, // Y density
        0x00, 0x00, // thumbnail
    ];
    data.extend(app0);

    // SOF2
    data.extend(vec![
        0xFF, 0xC2, // SOF2
        0x00, 0x0B, // length = 11
        0x08, // precision
        0x00, 0x01, // height = 1
        0x00, 0x01, // width = 1
        0x01, // components = 1
        0x01, 0x11, 0x00, // component 1
    ]);

    // SOS
    data.extend(vec![
        0xFF, 0xDA, // SOS
        0x00, 0x08, // length = 8
        0x01, // selectors = 1
        0x01, // component 1
        0x00, // Ss, Se
        0x00, 0x3F, // Ah, Al
        0x00, // spectral selection
    ]);

    // EOI
    data.extend(vec![0xFF, 0xD9]);

    let result = parse_jpeg_bytes(data);
    assert!(result.is_ok());
    let header = result.unwrap();

    assert_eq!(header.soi_offset, 0);
    assert!(header.sos_offset > header.soi_offset);
    assert!(header.header_end > header.sos_offset);
    assert_eq!(header.segment_count, 3); // APP0 + SOF2 + SOS
}

#[test]
fn dqt_and_dht_segments_before_sos() {
    // SOI, DQT, DHT, SOF, SOS, EOI
    let data = {
        let buf = vec![
            0xFF, 0xD8, // SOI at offset 0
            0xFF, 0xDB, // DQT
            0x00, 0x43, // length = 67
            0x00, // table ID 0, 8-bit precision
            // 64 quantization values (zeros for simplicity)
            0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10,
            0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10,
            0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10,
            0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10,
            0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0xFF, 0xC4, // DHT
            0x00, 0x1F, // length = 31
            0x00, // DC table 0
            0x00, 0x01, 0x05, 0x01, 0x01, 0x01, 0x01, 0x01, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B,
            0xFF, 0xC2, // SOF2
            0x00, 0x0B, // length = 11
            0x08, // precision
            0x00, 0x01, // height = 1
            0x00, 0x01, // width = 1
            0x01, // components = 1
            0x01, 0x11, 0x00, // component 1
            0xFF, 0xDA, // SOS
            0x00, 0x08, // length = 8
            0x01, // selectors = 1
            0x01, // component 1
            0x00, // Ss, Se
            0x00, 0x3F, // Ah, Al
            0x00, // spectral selection
            0xFF, 0xD9, // EOI
        ];
        buf
    };

    let result = parse_jpeg_bytes(data);
    assert!(result.is_ok());
    let header = result.unwrap();
    assert!(header.segment_count >= 4); // DQT + DHT + SOF2 + SOS
}

#[test]
fn marker_fill_bytes() {
    // SOI, fill bytes (FF FF), SOF, SOS, EOI
    let data = [
        0xFF, 0xD8, // SOI at offset 0
        0xFF, 0xFF, // fill byte
        0xFF, 0xFF, // fill byte
        0xFF, 0xFF, // fill byte
        0xFF, 0xC2, // SOF2 at offset 6
        0x00, 0x0B, // length = 11
        0x08, // precision
        0x00, 0x01, // height = 1
        0x00, 0x01, // width = 1
        0x01, // components = 1
        0x01, 0x11, 0x00, // component 1
        0xFF, 0xDA, // SOS at offset 18
        0x00, 0x08, // length = 8
        0x01, // selectors = 1
        0x01, // component 1
        0x00, // Ss, Se
        0x00, 0x3F, // Ah, Al
        0x00, // spectral selection
        0xFF, 0xFF, // fill byte in entropy data
        0xFF, 0xD9, // EOI at offset 28
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    assert!(result.is_ok());
    let header = result.unwrap();
    assert_eq!(header.soi_offset, 0);
    assert!(header.sos_offset >= 6);
    assert!(header.header_end > header.sos_offset);
}

#[test]
fn rst_before_sos_returns_error() {
    // SOI, RST0, RST1, RST2 before SOS - should be invalid per T.81
    // RST markers only appear in entropy-coded data after SOS
    let data = [
        0xFF, 0xD8, // SOI at offset 0
        0xFF, 0xD0, // RST0 at offset 2 (standalone)
        0xFF, 0xD1, // RST1 at offset 4 (standalone)
        0xFF, 0xD2, // RST2 at offset 6 (standalone)
        0xFF, 0xC2, // SOF2 at offset 8
        0x00, 0x0B, // length = 11
        0x08, // precision
        0x00, 0x01, // height = 1
        0x00, 0x01, // width = 1
        0x01, // components = 1
        0x01, 0x11, 0x00, // component 1
        0xFF, 0xDA, // SOS at offset 20
        0x00, 0x08, // length = 8
        0x01, // selectors = 1
        0x01, // component 1
        0x00, // Ss, Se
        0x00, 0x3F, // Ah, Al
        0x00, // spectral selection
        0xFF, 0xD9, // EOI at offset 30
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    assert!(result.is_err(), "RST markers before SOS should be rejected");
    let err = result.unwrap_err();
    assert!(
        matches!(err, JpegError::InvalidFormat(_)),
        "Expected InvalidFormat error, got {:?}",
        err
    );
}

#[test]
fn sos_segment_length_and_offsets() {
    // Test precise SOS segment boundaries
    // For Ns=2, expected length = 6 + 2*2 = 10 bytes
    let data = [
        0xFF, 0xD8, // SOI at offset 0
        0xFF, 0xDA, // SOS at offset 2
        0x00, 0x0A, // length = 10 (matches 6+2*2)
        0x02, // Ns = 2 (number of components)
        0x01, 0x11, // component 1: selector=1, Tasse=0x11
        0x02, 0x11, // component 2: selector=2, Tasse=0x11
        0x00, // Ss
        0x3F, // Se
        0x00, // Ah/Al
        0xFF, 0xD9, // EOI at offset 14
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    assert!(result.is_ok());
    let header = result.unwrap();
    assert_eq!(header.soi_offset, 0);
    assert_eq!(header.sos_offset, 2);
    // header_end = sos_offset + 2 (marker) + length = 2 + 2 + 10 = 14
    assert_eq!(header.header_end, 14);
    assert_eq!(header.segment_count, 1); // SOS only
}

#[test]
fn entropy_data_containing_ff00() {
    // Test that FF 00 sequences in entropy data don't confuse the parser
    let data = [
        0xFF, 0xD8, // SOI at offset 0
        0xFF, 0xC2, // SOF2 at offset 2
        0x00, 0x0B, // length = 11
        0x08, 0x00, 0x01, 0x00, 0x01, 0x01, 0x01, 0x11, 0x00, 0xFF, 0xDA, // SOS at offset 15
        0x00, 0x08, // length = 8
        0x01, 0x01, 0x00, 0x00, 0x3F, 0x00,
        // Entropy-coded data containing FF 00 (which is NOT a marker)
        0xFF, 0x00, // This is entropy data, not a marker
        0xFF, 0x00, // This is entropy data, not a marker
        0xFF, 0x00, // This is entropy data, not a marker
        0xFF, 0xD9, // EOI - actual marker at offset 26
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    assert!(
        result.is_ok(),
        "Parser should stop at first SOS and not parse entropy data"
    );
    let header = result.unwrap();
    assert_eq!(header.sos_offset, 15);
    assert_eq!(header.header_end, 25); // After SOS segment
}

#[test]
fn entropy_data_containing_marker_like_sequences() {
    // Test that marker-like byte sequences in entropy data are not mistaken for markers
    let data = [
        0xFF, 0xD8, // SOI at offset 0
        0xFF, 0xC2, // SOF2 at offset 2
        0x00, 0x0B, 0x08, 0x00, 0x01, 0x00, 0x01, 0x01, 0x01, 0x11, 0x00, 0xFF,
        0xDA, // SOS at offset 15
        0x00, 0x08, // length = 8
        0x01, 0x01, 0x00, 0x00, 0x3F, 0x00,
        // Entropy data with FF D8 (SOI-like) and FF D9 (EOI-like) bytes
        // These are escaped in JPEG entropy coding as FF 00 XX
        0xFF, 0x00, 0xD8, // FF followed by 0x00 (escaped), then 0xD8
        0xFF, 0x00, 0xD9, // FF followed by 0x00 (escaped), then 0xD9
        0xFF, 0x00, 0xDA, // FF followed by 0x00 (escaped), then 0xDA
    ];

    // The parser should have already found SOS and stopped
    let result = parse_jpeg_bytes(data.to_vec());
    assert!(result.is_ok());
    let header = result.unwrap();
    assert!(header.sos_offset < 20);
}

#[test]
fn truncated_marker() {
    // SOI but no EOI - marker truncated
    let data = [0xFF, 0xD8, 0xFF, 0xDA, 0x00];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for truncated input");
    assert!(matches!(err, JpegError::Truncated(_)));
}

#[test]
fn truncated_length_field() {
    // Valid SOI, then truncated length field
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0xC2, // SOF2 marker
        0x00, // Only one byte of length
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for truncated length field");
    assert!(matches!(err, JpegError::Truncated(_)));
}

#[test]
fn truncated_segment_payload() {
    // Valid SOI, valid length, but truncated segment
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0xC2, // SOF2
        0x00, 0x10, // length = 16 (claims 16 bytes following)
        0x08, 0x00, 0x01, // Only 3 bytes of payload, rest missing
        0xFF, 0xD9, // EOI
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for truncated segment");
    assert!(matches!(err, JpegError::Truncated(_)));
}

#[test]
fn invalid_segment_length_zero() {
    // Segment with length = 0 or 1 (invalid)
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0xC2, // SOF2
        0x00, 0x00, // length = 0 (invalid)
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for invalid segment length");
    assert!(matches!(err, JpegError::InvalidFormat(_)));
}

#[test]
fn invalid_segment_length_one() {
    // Segment with length = 1 (invalid, must be at least 2)
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0xC2, // SOF2
        0x00, 0x01, // length = 1 (invalid)
        0x00, // one data byte
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for invalid segment length");
    assert!(matches!(err, JpegError::InvalidFormat(_)));
}

#[test]
fn invalid_soi() {
    // File doesn't start with SOI
    let data = [
        0xFF, 0xD9, // EOI - wrong first marker
        0xFF, 0xDA, // SOS
        0x00, 0x08, 0x01, 0x01, 0x00, 0x00, 0x3F, 0x00,
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for invalid SOI");
    assert!(matches!(err, JpegError::InvalidFormat(_)));
}

#[test]
fn unexpected_marker_after_soi() {
    // SOI but then we get an unexpected non-jpeg marker pattern
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0x01, // Unescaped 0x01 (invalid marker)
    ];

    // 0x01 is a valid marker byte (TEM), but treated as "Other"
    // It has a length field, so should be handled correctly
    let result = parse_jpeg_bytes(data.to_vec());
    // This should either succeed (treating 0x01 as a segment) or fail appropriately
    assert!(result.is_err());
}

#[test]
fn eoi_before_sos_missing_sos_error() {
    // EOI appears before SOS - should be MissingSos error
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0xD9, // EOI at offset 2
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected MissingSos error");
    assert!(matches!(err, JpegError::MissingSos));
}

#[test]
fn duplicate_soi_error() {
    // Two SOI markers with EOI before second SOI
    // The parser will return MissingSos when it sees EOI before SOS
    let data = [
        0xFF, 0xD8, // First SOI
        0xFF, 0xD9, // EOI
        0xFF, 0xD8, // Second SOI - invalid
        0xFF, 0xDA, // SOS
        0x00, 0x08, 0x01, 0x01, 0x00, 0x00, 0x3F, 0x00,
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for invalid JPEG");
    match err {
        JpegError::MissingSos => {} // EOI before SOS triggers this error
        _ => panic!("Expected MissingSos error, got {:?}", err),
    }
}

#[test]
fn large_header_exceeds_64k() {
    // Create a JPEG where the cumulative header size exceeds 64 KiB
    // but individual segments are valid
    let mut data = vec![0xFFu8, 0xD8]; // SOI at offset 0

    // Add many small APP segments to exceed 64 KiB
    // Each APP0 segment is minimal: 0xFF 0xE0 + length(2) + 10 bytes data = 14 bytes
    // We need more than 64 KiB / 14 ≈ 4681 segments to exceed 64 KiB

    for _i in 0..5000 {
        data.push(0xFF);
        data.push(0xE0);
        data.push(0x00);
        data.push(0x10);
        // JFIF header bytes
        data.extend(&[
            0x4A, 0x46, 0x49, 0x46, 0x00, // "JFIF\0"
            0x01, 0x01, // version
            0x00, // units
            0x00, 0x01, // X density
            0x00, 0x01, // Y density
            0x00, 0x00, // thumbnail
        ]);
    }

    // Add SOF2 with correct length for single component
    // For Nf=1: Ls = 2 (length) + 1(P) + 2(H) + 2(W) + 1(Nf) + 3(Cs+HiVi+Tq) = 11 bytes
    data.extend(&[
        0xFF, 0xC2, // SOF2
        0x00,
        0x0B, // length = 11 (precision + height + width + Nf + 1 component = 9 bytes payload + 2 length)
        0x08, // precision = 8
        0x00, 0x01, // height = 1
        0x00, 0x01, // width = 1
        0x01, // Nf = 1
        0x01, 0x11, 0x00, // component 1: Cs=1, HiVi=0x11, Tq=0x00
    ]);

    // Add SOS with correct length
    data.extend(&[
        0xFF, 0xDA, // SOS
        0x00, 0x08, // length = 8 (for Ns=1: 6+2*1 = 8)
        0x01, // Ns = 1
        0x01, 0x11, // component 1: selector=1, Tasse=0x11
        0x00, // Ss
        0x3F, // Se
        0x00, // Ah/Al
    ]);

    let result = parse_jpeg_bytes(data);
    assert!(result.is_ok());
    let header = result.unwrap();
    // After 5000 APP0 segments (5000 * 14 = 70000 bytes), SOF2 at 70000 + 2 = 70002
    // SOF2 length 11, so SOS at 70002 + 2 + 11 = 70015
    assert!(header.sos_offset > 64 * 1024); // SOS is beyond 64 KiB
}

#[test]
fn jfif_app0_segment() {
    // Test parsing a proper JFIF APP0 segment
    let data = [
        0xFF, 0xD8, // SOI at offset 0
        0xFF, 0xE0, // APP0 at offset 2
        0x00, 0x10, // length = 16 (2 length + 14 data)
        0x4A, 0x46, 0x49, 0x46, 0x00, // "JFIF\0" (5 bytes)
        0x01, 0x01, // version 1.1 (2 bytes)
        0x00, // aspect ratio units = 0 (1 byte)
        0x00, 0x01, // X density = 1 (2 bytes)
        0x00, 0x01, // Y density = 1 (2 bytes)
        0x00, 0x00, // thumbnail = none (2 bytes)
        // Total APP0 payload: 5+2+1+2+2+2 = 14 bytes after length field
        // APP0 ends at: 2 + 2 + 16 = 20
        0xFF, 0xC0, // SOF0 at offset 20
        0x00, 0x0B, // length = 11 (2 length + 9 payload)
        0x08, // precision = 8
        0x00, 0x20, // height = 32
        0x00, 0x20, // width = 32
        0x01, // components = 1
        0x22, 0x11,
        0x11, // component 1: Ci=0x22 (component identifier), HiVi=0x11 (packed sampling factors), Tqi=0x11 (quantization table selector)
        // SOF0 ends at: 20 + 2 + 11 = 33
        0xFF, 0xDA, // SOS at offset 33
        0x00, 0x08, // length = 8 (for Ns=1: 6+2*1 = 8)
        0x01, // Ns = 1
        0x01, 0x11, // component 1: selector=1, Tasse=0x11
        0x00, // Ss
        0x3F, // Se
        0x00, // Ah/Al
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    assert!(result.is_ok());
    let header = result.unwrap();
    assert_eq!(header.soi_offset, 0);
    assert!(header.sos_offset >= 20); // SOS after APP0 + SOF0
    assert!(header.header_end > header.sos_offset);
    assert_eq!(header.segment_count, 3); // APP0 + SOF0 + SOS
}

#[test]
fn com_segment_before_sos() {
    // Test comment segment before SOS
    let data = [
        0xFF, 0xD8, // SOI at offset 0 (2 bytes)
        0xFF, 0xFE, // COM (comment) at offset 2 (2 bytes)
        0x00, 0x0E, // length = 14 (2 length + 12 payload = 14) (2 bytes)
        b'H', b'e', b'l', b'l', b'o', b',', // comment content (Hello,) (6 bytes)
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, // 6 padding bytes to make 12 total (6 bytes)
        // COM ends at: 2 + 2 + 14 = 18
        0xFF, 0xC2, // SOF2 at offset 18 (2 bytes)
        0x00, 0x0B, // length = 11 (2 length + 9 payload) (2 bytes)
        0x08, // precision = 8 (1 byte)
        0x00, 0x01, // height = 1 (2 bytes)
        0x00, 0x01, // width = 1 (2 bytes)
        0x01, // Nf = 1 (1 byte)
        0x01, 0x11, 0x00, // component 1: Ci=1 (selector), HiVi=0x11, Tqi=0x00 (2 bytes)
        // SOF2 ends at: 18 + 2 + 11 = 31
        0xFF, 0xDA, // SOS at offset 31 (2 bytes)
        0x00, 0x08, // length = 8 (6 + 2*1 = 8) (2 bytes)
        0x01, // Ns = 1 (1 byte)
        0x01, 0x11, // component 1: selector=1, Tasse=0x11 (2 bytes)
        0x00, // Ss (1 byte)
        0x3F, // Se (1 byte)
        0x00, // Ah/Al (1 byte)
              // SOS ends at: 31 + 2 + 8 = 41
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    assert!(result.is_ok());
    let header = result.unwrap();
    assert_eq!(header.segment_count, 3); // COM + SOF2 + SOS
}

#[test]
fn sof_variants() {
    // Test different SOF marker variants (SOF0, SOF1, SOF2, SOF3)
    // For Nf=1 component: SOF payload = 1(prec) + 2(h) + 2(w) + 1(Nf) + 3(comp) = 9 bytes
    // So SOF length should be 11 (2 + 9)
    let sof_markers = [0xC0u8, 0xC1u8, 0xC2u8, 0xC3u8];

    for &sof_marker in &sof_markers {
        // SOI (2 bytes) + SOF marker (2) + SOF length (2) + SOF payload (9) = 15 bytes
        // SOS at offset 15
        let data = [
            0xFF, 0xD8, // SOI at offset 0
            0xFF, sof_marker, // SOF at offset 2
            0x00,
            0x0B, // length = 11 (precision + height + width + Nf + 1 component = 9 bytes payload + 2 length)
            0x08, // precision = 8
            0x00, 0x01, // height = 1
            0x00, 0x01, // width = 1
            0x01, // Nf = 1
            0x01, 0x11, 0x00, // component 1: Ci=1 (selector), HiVi=0x11, Tqi=0x00
            0xFF, 0xDA, // SOS at offset 15
            0x00, 0x08, // length = 8 (for Ns=1: 6+2*1 = 8)
            0x01, // Ns = 1
            0x01, 0x11, // component 1: selector=1, Tasse=0x11
            0x00, // Ss
            0x3F, // Se
            0x00, // Ah/Al
        ];

        let result = parse_jpeg_bytes(data.to_vec());
        assert!(result.is_ok(), "Failed for SOF marker 0x{:02X}", sof_marker);
        let header = result.unwrap();
        assert!(header.segment_count >= 2);
    }
}

/// Test single fill-byte pair immediately before SOF marker
/// Sequence: FF FF C2 (one fill byte + SOF2 marker)
/// After fix: ff_pos = pos + 1 correctly positions the marker
#[test]
fn fill_bytes_single_pair() {
    // Structure with single fill-byte pair FF FF followed by C2 marker:
    // Offset 0-1: SOI (FF D8)
    // Offset 2-3: Fill byte pair (FF FF)
    // Offset 4-5: SOF2 marker (FF C2) - marker starts at offset 4
    // After fix: parser finds marker at offset 4 (the FF in FF C2)
    // SOF2 length = 11, so SOS at 4 + 2 + 11 = 17
    // SOS length = 8, so header_end at 17 + 2 + 8 = 27
    let data = [
        0xFF, 0xD8, // SOI at offset 0
        0xFF, 0xFF, // fill byte - parser will look for marker starting from position 3
        0xFF, 0xC2, // SOF2 - marker starts at offset 4
        0x00, 0x0B, // length = 11 (Cs + Tq + HiVi = 3 bytes component)
        0x08, // P = 8
        0x00, 0x01, // height = 1
        0x00, 0x01, // width = 1
        0x01, // Nf = 1
        0x01, 0x11, 0x00, // component: Ci=1 (selector), HiVi=0x11, Tqi=0x00
        0xFF, 0xDA, // SOS at offset 17
        0x00, 0x08, // length = 8
        0x01, 0x01, 0x00, 0x00, 0x3F, 0x00, // SOS payload
        0xFF, 0xD9, // EOI at offset 27
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    assert!(result.is_ok(), "Parsing should succeed");
    let header = result.unwrap();
    assert_eq!(header.soi_offset, 0);
    assert_eq!(header.sos_offset, 17);
    assert_eq!(header.header_end, 27);
    assert_eq!(header.segment_count, 2); // SOF2 + SOS
}

/// Test multiple consecutive fill-byte pairs
/// Verifies fill-byte handling across multiple pairs
#[test]
fn fill_bytes_multiple_pairs() {
    // SOI, 3 fill-byte pairs (6 bytes), then SOF2, SOS, EOI
    // With fix: marker detection correctly finds SOF2 after fill bytes
    let data = [
        0xFF, 0xD8, // SOI at offset 0
        0xFF, 0xFF, // fill byte (positions 2-3)
        0xFF, 0xFF, // fill byte (positions 4-5)
        0xFF, 0xFF, // fill byte (positions 6-7)
        0xFF, 0xC2, // SOF2 marker (FF C2 at positions 8-9)
        0x00, 0x0B, // length = 11
        0x08, 0x00, 0x01, 0x00, 0x01, 0x01, 0x01, 0x11, 0x00, // SOF2 payload (9 bytes)
        0xFF, 0xDA, // SOS at positions 21-22
        0x00, 0x08, // length = 8
        0x01, 0x01, 0x00, 0x00, 0x3F, 0x00, // SOS payload
        0xFF, 0xD9, // EOI at positions 31-32
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    assert!(result.is_ok(), "Parsing should succeed");
    let header = result.unwrap();
    assert_eq!(header.soi_offset, 0);
    // SOF2 marker at position 8, length 2+11=13
    // SOF2 segment ends at 8 + 2 + 11 = 21
    // SOS at offset 21, length 2+8=10
    assert_eq!(header.sos_offset, 21);
    assert_eq!(header.header_end, 31); // 21 + 2 + 8 = 31
    assert_eq!(header.segment_count, 2); // SOF2 + SOS
}

/// Test exact marker offset calculation with fill bytes
/// Verifies ff_pos calculation: after reading FF XX, cursor is at pos+2,
/// but the marker 0xFF should be at position pos+1 for the first byte
#[test]
fn marker_offset_with_fill_bytes() {
    // Build a JPEG with exact structure:
    // Offset 0: SOI (FF D8)
    // Offset 2-9: 8 fill bytes (4 pairs)
    // Offset 10: SOF2 (FF C2) with length 2+11=13 bytes
    // Offset 23: SOS (FF DA) with length 2+8=10 bytes
    // Offset 33: EOI (FF D9)

    let data = [
        0xFF, 0xD8, // SOI at offset 0
        // 8 fill bytes (4 pairs) - positions 2-9
        0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xC2, // SOF2 at offset 10
        0x00, 0x0B, // length = 11
        0x08, 0x00, 0x01, 0x00, 0x01, 0x01, 0x01, 0x11, 0x00, // SOF2 payload (9 bytes)
        0xFF, 0xDA, // SOS at offset 23
        0x00, 0x08, // length = 8
        0x01, 0x01, 0x00, 0x00, 0x3F, 0x00, // SOS payload
        0xFF, 0xD9, // EOI at offset 33
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    assert!(result.is_ok(), "Parsing should succeed");
    let header = result.unwrap();
    // Verify exact offsets
    assert_eq!(header.soi_offset, 0);
    // SOF2 marker at 10, length 2+11=13, so next marker at 23
    assert_eq!(header.sos_offset, 23);
    // SOS length 2+8=10, so header_end at 33
    assert_eq!(header.header_end, 33);
    assert_eq!(header.segment_count, 2); // SOF2 + SOS
}

/// Test long sequence of fill bytes before SOF marker
/// Verifies parser correctly handles long runs of 0xFF 0xFF pairs
#[test]
fn fill_bytes_long_sequence() {
    // SOI, then 10 fill-byte pairs (20 bytes), then SOF2, SOS, EOI
    let mut data = vec![0xFF, 0xD8]; // SOI at offset 0

    // 10 fill-byte pairs (20 bytes: positions 2-21)
    for _ in 0..10 {
        data.push(0xFF);
        data.push(0xFF);
    }

    // SOF2 at offset 22
    data.extend([
        0xFF, 0xC2, // SOF2
        0x00, 0x0B, // length = 11
        0x08, 0x00, 0x01, 0x00, 0x01, 0x01, 0x01, 0x11, 0x00, // SOF2 payload
    ]);

    // SOS at offset 35
    data.extend([
        0xFF, 0xDA, // SOS
        0x00, 0x08, // length = 8
        0x01, 0x01, 0x00, 0x00, 0x3F, 0x00, // SOS payload
    ]);

    // EOI at offset 45
    data.extend([0xFF, 0xD9]);

    let result = parse_jpeg_bytes(data.clone());
    assert!(result.is_ok(), "Parsing should succeed");
    let header = result.unwrap();
    assert_eq!(header.soi_offset, 0);
    // SOF2 at 22, length 2+11=13, so SOS at 35
    assert_eq!(header.sos_offset, 35);
    // SOS length 2+8=10, so header_end at 45
    assert_eq!(header.header_end, 45);
    assert_eq!(header.segment_count, 2); // SOF2 + SOS
}

// ============================================================================
// J03: Truncation and error semantics tests
// ============================================================================

/// Test that truncated SOI marker returns Truncated error
#[test]
fn truncated_soi_returns_truncated() {
    // Only one byte - SOI is FF D8, we're truncated after FF
    let data = [0xFF];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for truncated SOI");
    assert!(
        matches!(err, JpegError::Truncated(_)),
        "Expected Truncated error, got {:?}",
        err
    );
}

/// Test that truncated marker prefix (single 0xFF) returns Truncated error
#[test]
fn truncated_marker_prefix_returns_truncated() {
    // SOI, then truncated marker (only 0xFF, missing marker byte)
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, // Truncated marker - only the prefix, no marker byte
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for truncated marker prefix");
    assert!(
        matches!(err, JpegError::Truncated(_)),
        "Expected Truncated error, got {:?}",
        err
    );
}

/// Test that truncated fill-byte sequence returns Truncated error
#[test]
fn truncated_fill_byte_sequence_returns_truncated() {
    // SOI, fill byte (FF FF), then another 0xFF but EOF before marker byte
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0xFF, // fill byte
        0xFF, // Another 0xFF but EOF - truncated fill byte sequence
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for truncated fill-byte sequence");
    assert!(
        matches!(err, JpegError::Truncated(_)),
        "Expected Truncated error, got {:?}",
        err
    );
}

/// Test that truncated marker length field returns Truncated error
#[test]
fn truncated_marker_length_returns_truncated() {
    // SOI followed by SOF2 with only one byte of length
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0xC2, // SOF2 marker
        0x00, // Only one byte of length field (needs 2)
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for truncated marker length");
    assert!(
        matches!(err, JpegError::Truncated(_)),
        "Expected Truncated error, got {:?}",
        err
    );
}

/// Test that segment extending beyond file size returns Truncated error
#[test]
fn segment_extends_beyond_file_returns_truncated() {
    // SOI, SOF2 with length claiming more bytes than available
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0xC2, // SOF2
        0x00, 0xFF, // length = 255 (claims 253 bytes of payload following)
        0x08, 0x00, 0x01, 0x00, 0x01, // Only a few payload bytes, rest truncated
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for segment extending beyond file");
    assert!(
        matches!(err, JpegError::Truncated(_)),
        "Expected Truncated error, got {:?}",
        err
    );
}

/// Test that non-EOF I/O error is classified as Io, not Truncated
#[test]
fn non_eof_io_error_returns_io() {
    use std::io::{Cursor, ErrorKind};

    /// Custom reader that produces a specific non-EOF I/O error on read_exact
    struct ErrorFailingReader {
        inner: Cursor<Vec<u8>>,
        fail_on_read_exact: bool,
    }

    impl ErrorFailingReader {
        fn new(data: Vec<u8>, fail_on_read_exact: bool) -> Self {
            Self {
                inner: Cursor::new(data),
                fail_on_read_exact,
            }
        }
    }

    impl std::io::Read for ErrorFailingReader {
        fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
            self.inner.read(buf)
        }

        fn read_exact(&mut self, buf: &mut [u8]) -> std::io::Result<()> {
            if self.fail_on_read_exact {
                // Simulate a non-EOF, non-truncated I/O error
                return Err(std::io::Error::new(
                    ErrorKind::PermissionDenied,
                    "simulated I/O failure (e.g., read-only filesystem)",
                ));
            }
            self.inner.read_exact(buf)
        }
    }

    impl std::io::Seek for ErrorFailingReader {
        fn seek(&mut self, pos: std::io::SeekFrom) -> std::io::Result<u64> {
            self.inner.seek(pos)
        }

        fn stream_position(&mut self) -> std::io::Result<u64> {
            self.inner.stream_position()
        }
    }

    // Create valid JPEG data but configure reader to fail on I/O operations
    let jpeg_data = vec![
        0xFF, 0xD8, // SOI
        0xFF, 0xC2, // SOF2
        0x00, 0x0B, 0x08, 0x00, 0x01, 0x00, 0x01, 0x01, 0x01, 0x11, 0x00, 0xFF, 0xDA, // SOS
        0x00, 0x08, 0x01, 0x01, 0x00, 0x00, 0x3F, 0x00,
    ];

    // Fail on read_exact - simulates a genuine I/O error
    let reader = ErrorFailingReader::new(jpeg_data, true);

    let result = JpegParser::new(reader).parse();
    let err = result.expect_err("Expected an I/O error");

    // Verify it's an Io error, not a Truncated error
    assert!(
        matches!(err, JpegError::Io(_)),
        "Expected Io error for non-EOF I/O failure, got {:?}",
        err
    );
}

/// Test truncated data before fill bytes returns Truncated
#[test]
fn truncated_marker_after_fill_bytes_returns_truncated() {
    // SOI, fill byte, then truncated SOF2 marker
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0xFF, // fill byte
        0xFF, 0xC2, // SOF2 at offset 4
        0x00, // Truncated length field (only 1 byte)
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected an error for truncated marker after fill bytes");
    assert!(
        matches!(err, JpegError::Truncated(_)),
        "Expected Truncated error, got {:?}",
        err
    );
}

// ============================================================================
// J04: Additional regression tests
// ============================================================================

/// Test that FF 00 (byte-stuffing) directly after 0xFF is rejected as InvalidMarker
#[test]
fn ff_00_rejected_directly() {
    // SOI, then FF 00 in header position
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0x00, // Invalid marker (byte-stuffing in header)
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected error for FF 00 marker");
    match err {
        JpegError::InvalidMarker(msg) => {
            assert!(msg.contains("byte-stuffing") || msg.contains("0x00"));
        }
        _ => panic!("Expected InvalidMarker error, got {:?}", err),
    }
}

/// Test that FF 00 after fill bytes is rejected as InvalidMarker
#[test]
fn ff_00_rejected_after_fill_bytes() {
    // SOI, fill bytes, then FF 00 (byte-stuffing) in header position
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0xFF, // fill byte
        0xFF, 0xFF, // fill byte
        0xFF, 0x00, // Invalid marker (byte-stuffing after fill bytes)
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected error for FF 00 marker after fill bytes");
    match err {
        JpegError::InvalidMarker(msg) => {
            assert!(msg.contains("byte-stuffing") || msg.contains("0x00"));
        }
        _ => panic!("Expected InvalidMarker error, got {:?}", err),
    }
}

/// Test that SOS length below 8 is rejected before reading Ns
#[test]
fn sos_length_below_minimum() {
    // SOI, then SOS with invalid length = 6 (below minimum 8)
    let data = [
        0xFF, 0xD8, // SOI
        0xFF, 0xDA, // SOS
        0x00, 0x06, // length = 6 (below minimum)
        0x01, // Ns = 1
        0x01, // component
        0x00, // Ss
        0x3F, // Se
        0x00, // Ah/Al
    ];

    let result = parse_jpeg_bytes(data.to_vec());
    let err = result.expect_err("Expected error for SOS length below 8");
    match err {
        JpegError::InvalidFormat(msg) => {
            assert!(msg.contains("below minimum"));
        }
        _ => panic!("Expected InvalidFormat error, got {:?}", err),
    }
}

/// Test that COM marker (0xFE) is classified correctly
#[test]
fn com_marker_classification() {
    use ntparser_core::transmeta::JpegMarker;

    // Test COM marker classification
    let marker = JpegMarker::from_code(0xFE);
    assert_eq!(marker, JpegMarker::Com, "0xFE should be classified as COM");
}

/// Test SOF marker classification coverage
#[test]
fn sof_variants_complete_coverage() {
    use ntparser_core::transmeta::JpegMarker;

    // C0-C3 should be SOF
    for code in [0xC0u16, 0xC1u16, 0xC2u16, 0xC3u16] {
        let marker = JpegMarker::from_code(code);
        assert_eq!(marker, JpegMarker::Sof, "0x{:02X} should be SOF", code);
    }

    // C5-C7 should be SOF (not Other/DAC/etc)
    for code in [0xC5u16, 0xC6u16, 0xC7u16] {
        let marker = JpegMarker::from_code(code);
        assert_eq!(marker, JpegMarker::Sof, "0x{:02X} should be SOF", code);
    }

    // C8 should NOT be SOF
    let marker = JpegMarker::from_code(0xC8);
    assert!(marker != JpegMarker::Sof, "0xC8 should NOT be SOF");

    // C9-CB should be SOF
    for code in [0xC9u16, 0xCAu16, 0xCBu16] {
        let marker = JpegMarker::from_code(code);
        assert_eq!(marker, JpegMarker::Sof, "0x{:02X} should be SOF", code);
    }

    // CC should NOT be SOF
    let marker = JpegMarker::from_code(0xCC);
    assert!(marker != JpegMarker::Sof, "0xCC should NOT be SOF");

    // CD-CF should be SOF
    for code in [0xCDu16, 0xCEu16, 0xCFu16] {
        let marker = JpegMarker::from_code(code);
        assert_eq!(marker, JpegMarker::Sof, "0x{:02X} should be SOF", code);
    }
}
