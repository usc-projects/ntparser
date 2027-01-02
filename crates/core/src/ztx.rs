//! Compatibility encoder for the legacy ztx: project-document payload.

use base64::engine::general_purpose::STANDARD;
use base64::Engine as _;
use flate2::read::ZlibDecoder;
use flate2::write::ZlibEncoder;
use flate2::Compression;
use std::io::{Read, Write};
use thiserror::Error;

const PREFIX: &str = "ztx:";

#[derive(Debug, Error)]
pub enum ZtxError {
    #[error("ztx payload must start with the ztx: prefix")]
    MissingPrefix,
    #[error("invalid Base64 data in ztx payload: {0}")]
    Base64(#[from] base64::DecodeError),
    #[error("invalid Zlib stream in ztx payload: {0}")]
    Compression(#[from] std::io::Error),
}

/// Decode Base64(Zlib(UTF-8)) payloads used by existing ntparser projects.
pub fn decode(payload: &str) -> Result<String, ZtxError> {
    let encoded = payload
        .strip_prefix(PREFIX)
        .ok_or(ZtxError::MissingPrefix)?;
    let compressed = STANDARD.decode(encoded)?;
    let mut decoder = ZlibDecoder::new(compressed.as_slice());
    let mut decoded = String::new();
    decoder.read_to_string(&mut decoded)?;
    Ok(decoded)
}

/// Encode a UTF-8 string using the existing ztx: + Base64 + Zlib format.
pub fn encode(text: &str) -> Result<String, ZtxError> {
    let mut encoder = ZlibEncoder::new(Vec::new(), Compression::default());
    encoder.write_all(text.as_bytes())?;
    let compressed = encoder.finish()?;
    Ok(format!("{PREFIX}{}", STANDARD.encode(compressed)))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn round_trips_unicode_text() {
        let input = "Описание релиза\nArtist — Альбом\n日本語";
        let encoded = encode(input).expect("encode should work");
        assert!(encoded.starts_with(PREFIX));
        assert_eq!(decode(&encoded).expect("decode should work"), input);
    }

    #[test]
    fn rejects_missing_prefix() {
        assert!(matches!(decode("not-ztx"), Err(ZtxError::MissingPrefix)));
    }

    #[test]
    fn rejects_invalid_payload() {
        assert!(decode("ztx:not-base64!").is_err());
    }
}
