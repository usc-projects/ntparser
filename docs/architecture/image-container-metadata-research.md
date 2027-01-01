# Image Container Metadata Research Report

**Repository:** `usc-projects/ntparser`
**Working branch:** `feat/project-core-foundation`
**Source baseline revision:** `67986d7`

---

## Document Purpose

This research report documents findings about image container formats and their metadata structures. It establishes a reference for future container-writer design and implementation decisions.

## Scope

This document covers:
- Image format support in legacy Python configuration
- Current Rust image format inventory from source inspection
- Cross-format comparison templates
- Research sections for PNG, GIF, BMP, Classic TIFF, BigTIFF, WebP, AVIF, and Exiv2/PyExiv2 capability audit

## Non-goals

- Format-specific research details (deferred to individual research tasks)
- Writer implementation or metadata structure changes
- Dependency additions or parser modifications

## Evidence Classification

All findings in this document are classified using the following labels:

| Label | Definition |
|-------|------------|
| **Specification-confirmed** | Supported by a cited normative specification and relevant clause or page |
| **Library-confirmed** | Verified in the source of a named library version |
| **Experimentally verified** | Supported by a reproducible test or fixture and its method/result |
| **Not yet verified** | An assumption, unresolved claim, or research gap |

---

## 1. Legacy Image Extension Inventory

Verified from `config.py`, line 64:

```python
# From config.py line 64
image_ext = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".avif")
```

This is the configured extension list used by the legacy Python implementation. This tuple declares which file extensions are treated as image files, but does not itself prove decoder support or successful metadata transfer for every listed format.

| Extension | Format | Notes |
|-----------|--------|-------|
| `.jpg` | JPEG | Primary JPEG extension |
| `.jpeg` | JPEG | Alternative JPEG extension |
| `.png` | PNG | Lossless image format |
| `.gif` | GIF | Animated or static graphics |
| `.bmp` | BMP | Windows bitmap format |
| `.tif` | TIFF | Classic TIFF extension |
| `.tiff` | TIFF | Alternative TIFF extension |
| `.webp` | WebP | Google's compressed format |
| `.avif` | AVIF | AV1 Image File Format |

**Evidence classification:** Library-confirmed (verified in `config.py` at line 64)

---

## 2. Current Rust Inventory

### 2.1 ImageFormat Enum Variants

Source: `crates/core/src/image/format.rs` (reviewed at revision `67986d7`):

```rust
pub enum ImageFormat {
    Jpeg,           // JPEG/JPG format
    Png,            // PNG format
    Gif,            // GIF format
    Bmp,            // BMP format
    WebP,           // WebP format
    Tiff,           // TIFF format
    TiffExtension,  // TIFF with extension (variant)
    Unknown,        // Unknown or unsupported format
}
```

**Evidence classification:** Library-confirmed (source inspection)

### 2.2 Extensions Recognized by `from_extension()`

```rust
pub fn from_extension(ext: &str) -> Self {
    match ext.to_ascii_lowercase().as_str() {
        "jpg" | "jpeg" => ImageFormat::Jpeg,
        "png" => ImageFormat::Png,
        "gif" => ImageFormat::Gif,
        "bmp" => ImageFormat::Bmp,
        "webp" => ImageFormat::WebP,
        "tif" | "tiff" => ImageFormat::Tiff,
        _ => ImageFormat::Unknown,
    }
}
```

| Extension | Recognized Format | Notes |
|-----------|-------------------|-------|
| `.jpg` | Jpeg | Yes |
| `.jpeg` | Jpeg | Yes |
| `.png` | Png | Yes |
| `.gif` | Gif | Yes |
| `.bmp` | Bmp | Yes |
| `.tif` | Tiff | Yes |
| `.tiff` | Tiff | Yes |
| `.webp` | WebP | Yes |
| `.avif` | Unknown | **Not recognized**; `TiffExtension` variant exists in enum but is not returned by `from_extension()` |

**Evidence classification:** Library-confirmed (source inspection at revision `67986d7`)

### 2.3 JPEG Structural Parser

`crates/core/src/transmeta/jpeg.rs` contains a marker-level parser (`JpegParser`) that validates JPEG header structure. The `parse()` method:
- validates SOI;
- parses header markers up to the first SOS;
- validates SOS structure;
- reports `sos_offset` and `header_end`.

It returns immediately after validating the first SOS segment and does not traverse entropy-coded data or continue parsing through EOI. This is a **structural parser** that locates segment offsets for the transmeta operation. It does not extract or write metadata.

**Evidence classification:** Library-confirmed (source inspection)

### 2.4 JPEG Metadata Models and Traits

The crate defines data models for image metadata families and declares traits for metadata operations:

- `Exif` data model exists
- `Iptc` data model exists
- `Xmp` data model exists
- `IccProfile` data model exists
- `MetadataReader` trait declared
- `MetadataWriter` trait declared

**Evidence classification:** Library-confirmed (source inspection)

### 2.5 Metadata File I/O Status

**Legacy Python:** `tools/transmeta.py` uses PyExiv2 calls for EXIF, IPTC and XMP reads and modifications. This confirms the calls exist in the legacy code path; it does not infer successful support for every extension.

**Rust:** The crate defines metadata models and `MetadataReader` / `MetadataWriter` traits. PyExiv2 calls are present in the legacy Python code path. Their successful operation for each image format has not yet been verified. The Rust crate does not yet provide file-level metadata reader/writer implementations; `copy_metadata()` remains a placeholder returning `UnsupportedType`.

**Evidence classification:** Library-confirmed (source inspection)

---

## 3. AVIF Compatibility Gap

### 3.1 Legacy Extension Declaration

The legacy Python `config.py` includes `.avif` in the `image_ext` tuple, indicating AVIF files are declared as supported image extensions.

**Evidence classification:** Library-confirmed (verified in `config.py` at line 64)

### 3.2 Rust Extension Recognition Gap

The Rust `ImageFormat::from_extension()` mapping does **not** include `"avif"`, causing AVIF files to be classified as `ImageFormat::Unknown`.

**Evidence classification:** Library-confirmed (from `from_extension()` implementation at revision `67986d7`)

### 3.3 Unverified Downstream Behaviour

Whether legacy PyExiv2 successfully reads or writes AVIF metadata is **not yet verified**. Whether Rust end-to-end processing would fail or skip AVIF files is **not yet verified**.

**Evidence classification:** Not yet verified

---

## 4. Research Sections (Empty - To be filled by subsequent tasks)

### 4.1 PNG Container Research

**Source:** W3C Recommendation *Portable Network Graphics (PNG) Specification (Third Edition)*, 24 June 2025. URL: https://www.w3.org/TR/2025/REC-png-3-20250624/

#### 4.1.1 Datastream and Chunk Structure

**PNG Signature**
The first eight bytes of every PNG datastream are fixed:
```
89 50 4E 47 0D 0A 1A 0A
```
This signature differentiates PNG from other datastream types and enables early detection of transmission errors. **Specification-confirmed** (§5.2 PNG signature).

**Chunk Layout**
Each chunk consists of four fields:
- **Length** (4 bytes, PNG four-byte unsigned integer): Number of bytes in the data field only (not including length, type, or CRC). Maximum value is 231-1 bytes. Zero length is valid. **Specification-confirmed** (§5.3 Chunk layout).
- **Chunk Type** (4 bytes): ASCII letters 'A'–'Z' and 'a'–'z'. Each byte's bit 5 determines a property bit. **Specification-confirmed** (§5.4 Chunk naming conventions).
- **Chunk Data** (Length bytes): Content specific to chunk type, may be empty.
- **CRC** (4 bytes): CRC calculated on chunk type and chunk data (not including Length field). Always present. **Specification-confirmed** (§5.5 CRC algorithm).

**Chunk Type Property Bits**
| Bit | Position | Value (uppercase) | Value (lowercase) | Meaning |
|-----|----------|-------------------|-------------------|---------|
| 5 of byte 1 | Ancillary bit | 0 (critical) | 1 (ancillary) | Critical chunks required for display; ancillary optional |
| 5 of byte 2 | Private bit | 0 (public) | 1 (private) | Public reserved for W3C; private for applications |
| 5 of byte 3 | Reserved bit | 0 | 3 | All chunk names shall have uppercase third letter |
| 5 of byte 4 | Safe-to-copy bit | 0 (unsafe) | 1 (safe) | For PNG editors: whether unrecognized chunks may be copied when modifying image data | **Specification-confirmed** (§5.4).

#### 4.1.2 Chunk Ordering and Unknown Chunks

**Mandatory Critical Chunks**
| Chunk | Order | Multiple | Notes |
|-------|-------|----------|-------|
| IHDR | First | No | Image header; must precede all other chunks |
| PLTE | Before first IDAT | No | Palette; required for color type 3, optional for 2 and 6 |
| IDAT | After PLTE (if present) | Yes | Image data; must be consecutive |
| IEND | Last | No | Image trailer; empty data field | **Specification-confirmed** (§5.6 Chunk ordering, §11.2 Critical chunks).

**Consecutive IDAT Requirement**
Multiple IDAT chunks shall appear consecutively with no other intervening chunks. The concatenated contents of all IDAT data fields form a single zlib datastream. IDAT chunk boundaries are arbitrary and have no semantic significance within the zlib stream. **Specification-confirmed** (§10.2, §11.2.3 IDAT).

**Unknown Chunk Handling**
- **Unknown critical chunks** (ancillary bit = 0): Fatal error for decoders extracting the image. Must indicate inability to safely interpret. **Specification-confirmed** (§13.5 Chunking).
- **Unknown ancillary chunks** (ancillary bit = 1): May be safely ignored. **Specification-confirmed** (§13.5).
- **Safe-to-copy bit rules** (§14.2):
  - If safe-to-copy = 1: Chunk may be copied regardless of modifications to image data
  - If safe-to-copy = 0: Chunk must not be copied if any critical chunk is modified
  - PNG editors must preserve unknown safe-to-copy chunks; may relocate relative to other ancillary chunks
  - Unknown unsafe-to-copy ancillary chunks must preserve position relative to critical chunks **Specification-confirmed** (§14.2 Behavior of PNG editors).

**Ancillary Chunk Ordering Constraints**
Standard ancillary chunks have specific ordering requirements relative to critical chunks:
- Color space chunks (cHRM, gAMA, iCCP, cICP, mDCV, cLLI, sRGB, sBIT): Before first IDAT
- Transparency (tRNS): After PLTE; before first IDAT
- eXIf: Before first IDAT
- pHYs: Before first IDAT
- sPLT: Before first IDAT
- bKGD, hIST: After PLTE; before first IDAT
- tIME: No ordering constraint
- iTXt, tEXt, zTXt: No ordering constraint
- acTL: Before first IDAT (APNG)
- fcTL: Before IDAT (first frame) or after IDAT (subsequent frames)
- fdAT: After IDAT (APNG) **Specification-confirmed** (§5.6, Table 7).

#### 4.1.3 Metadata-Related Chunks

**eXIf Chunk (Section 11.3.4.5)**
- Type: `eXIf` (hex: 65 58 49 66)
- Purpose: Embeds Exif profile data from CIPA DC-008 specification
- Payload: TIFF-structured Exif data (without JPEG APP1 marker, length, "Exif" ID, NULL, and padding)
- Placement: Before first IDAT
- Multiplicity: Maximum one per datastream
- Relationship to JPEG APP1 Exif: In JPEG, Exif is in APP1 marker; in PNG, it's in eXIf chunk. The TIFF structure is the same. **Specification-confirmed** (§11.3.4.5).
- Decoder validation: First bytes must be "II" (little-endian) or "MM" (big-endian), followed by 16-bit integer 42 **Specification-confirmed** (§11.3.4.5).

**iCCP Chunk (Section 11.3.2.3)**
- Type: `iCCP` (hex: 69 43 43 50)
- Payload layout: Profile name (1-79 bytes, null-terminated) + Compression method (1 byte) + Compressed profile (zlib/deflate)
- Color-space constraints: Profile shall be RGB for color images (types 2, 3, 6) or greyscale for greyscale images (types 0, 4)
- Placement: Before first IDAT
- Multiplicity: At most one recommended; should not appear with sRGB chunk
- Interaction with sRGB/cICP: iCCP takes precedence over sRGB; cICP takes precedence over iCCP (lowest priority number wins per color chunk precedence table) **Specification-confirmed** (§11.3.2.3, Table 1).

**tEXt, zTXt, iTXt Chunks (Section 11.3.3)**
- **tEXt** (hex: 74 45 58 74): Keyword (1-79 bytes) + null + Latin-1 text (uncompressed)
- **zTXt** (hex: 7A 54 58 74): Keyword + null + compression method (0) + zlib-compressed text
- **iTXt** (hex: 69 54 58 74): Keyword + null + compression flag (0/1) + compression method + language tag (BCP47) + null + translated keyword + null + UTF-8 text
- Keywords predefined: Title, Author, Description, Copyright, Creation Time, Software, Disclaimer, Warning, Source, Comment, XML:com.adobe.xmp, Collection
- XMP representation: The `XML:com.adobe.xmp` keyword contains XMP data. Recommended to use iTXt with compression flag = 0, empty language tag, and empty translated keyword. **Specification-confirmed** (§11.3.3, Table 21).
- **No dedicated IPTC chunk** is defined by the PNG specification. IPTC data would need to be stored in text chunks or eXIf (which uses TIFF structure that can contain IPTC data). **Not yet verified** whether any library implements IPTC-in-PNG.

#### 4.1.4 Preservation and Bounded-I/O Implications

**Preservation Table**

| Chunk Category | Can be copied byte-for-byte | CRC needs recalculation | Notes |
|----------------|----------------------------|------------------------|-------|
| IHDR | No | Yes | Header must not change for simple metadata operation |
| PLTE | Yes (if unchanged) | Yes | Palette data preserved |
| IDAT | No | N/A | Image data; should remain unchanged for metadata-only operations |
| IEND | Yes | Yes | Empty data; CRC is fixed |
| eXIf | Yes (if unchanged) | Yes | Exif data preserved |
| iCCP | Yes (if unchanged) | Yes | Compressed ICC profile preserved |
| tEXt/zTXt/iTXt | Yes (if unchanged) | Yes | Textual data preserved |
| pHYs, cHRM, gAMA, sRGB, cICP, mDCV, cLLI, sBIT | Yes (if unchanged) | Yes | Color metadata preserved |
| tRNS, bKGD, hIST | Yes (if unchanged) | Yes | Transparency/palette metadata preserved |
| tIME | No (may be updated) | Yes | Timestamp may be modified |
| Unknown safe-to-copy ancillary | Yes | Yes | Per §14.2 rules |
| Unknown unsafe-to-copy ancillary | Conditional | Conditional | Copy only if critical chunks unchanged |

**IDAT Datastream Preservation**
The IDAT data represents a single zlib datastream split across consecutive chunks. For metadata-only operations:
- The concatenated IDAT datastream should be preserved unchanged
- Individual IDAT chunk boundaries do not need to be preserved
- A writer could merge all IDAT data into a single chunk for output
- Decompression must be avoided for simple metadata copying

**Bounded-Memory Strategy**
A bounded-memory metadata editor for PNG can use:
1. **Sequential chunk scanning**: Read chunks one at a time with fixed-size buffers
2. **Two-pass approach**: First pass validates and identifies chunks to preserve; second pass writes output
3. **Temporary output file**: Write new datastream to temporary location; rename after success
4. **Streaming CRC**: Calculate CRC incrementally using standard algorithm (§5.5)
5. **Insert points**: Unknown safe-to-copy chunks before IDAT may be copied to output as encountered
6. **IDAT preservation**: Copy IDAT chunks unchanged until first metadata chunk; after modifying metadata, copy remaining IDAT and IEND
7. **Unknown chunk preservation**: Track position ranges between critical chunks; unknown safe-to-copy chunks in these ranges may be repositioned only within the same range

Example bounded-memory strategy:
1. Read IHDR (validate, write to output, calculate CRC)
2. Scan ancillary chunks before IDAT:
   - If recognized metadata chunk: update/copy appropriately
   - If unknown safe-to-copy: buffer or write with position constraints
   - If unknown unsafe-to-copy: buffer for later placement
3. Copy IDAT chunks unchanged (track start/end)
4. Write modified ancillary chunks before IDAT
5. Write any buffered unknown chunks
6. Copy remaining IDAT and IEND
7. Calculate final CRC for IEND and any other modified chunks

**Complexity Assessment**: Medium. Requires understanding chunk ordering rules, CRC calculation, and proper handling of unknown chunks. The safe-to-copy mechanism simplifies preservation of unrecognized data. **Not yet verified** (requires implementation).

#### 4.1.5 Evidence Summary

| Finding | Classification |
|---------|----------------|
| PNG signature bytes | Specification-confirmed |
| Chunk layout (Length, Type, Data, CRC) | Specification-confirmed |
| Chunk type property bits (ancillary, private, reserved, safe-to-copy) | Specification-confirmed |
| Critical chunk ordering (IHDR, PLTE, IDAT, IEND) | Specification-confirmed |
| Consecutive IDAT requirement | Specification-confirmed |
| CRC calculation scope (type + data, excludes length) | Specification-confirmed |
| Unknown critical chunk = fatal error | Specification-confirmed |
| Unknown ancillary chunk may be ignored | Specification-confirmed |
| Safe-to-copy rules for image data modification | Specification-confirmed |
| eXIf chunk: TIFF Exif payload, single instance, before IDAT | Specification-confirmed |
| iCCP chunk: profile name, compression, RGB/greyscale constraints | Specification-confirmed |
| tEXt/zTXt/iTXt: keyword, encodings, compression | Specification-confirmed |
| XMP via `XML:com.adobe.xmp` keyword | Specification-confirmed |
| No standardized IPTC chunk in PNG | Not yet verified |
| IDAT concatenation semantics | Specification-confirmed |
| Bounded-memory strategy feasibility | Not yet verified |

### 4.2 GIF Container Research

*Placeholder for GIF container research including: logical screen, tables, image blocks, extension records, sub-block termination, comments/application extensions, animation and metadata scope.*

### 4.3 BMP Container Research

*Placeholder for BMP container research including: DIB header variants, pixel offset, masks/palettes, V4/V5 fields, ICC profile offsets and placement, plus actual non-ICC metadata conventions.*

### 4.4 Classic TIFF Research

*Placeholder for classic TIFF research including: IFDs, entries, inline values and offsets, next-IFD/SubIFD links, EXIF/GPS, IPTC/XMP/ICC tags, strips/tiles, multipage files and relocation implications.*

### 4.5 BigTIFF Research

*Placeholder for BigTIFF research including: BigTIFF version, wider counts/offsets/lengths and the exact differences a writer must handle.*

### 4.6 WebP Container Research

*Placeholder for WebP container research including: RIFF chunks, lengths, padding, VP8X feature flags, image/animation chunks, ICCP/EXIF/XMP, ordering and unknown-chunk preservation.*

### 4.7 AVIF Container Research

*Placeholder for AVIF container research including: ISOBMFF/HEIF boxes and item model, iloc extents/construction methods, metadata items, mdat/idat, primary/auxiliary images and relocation implications.*

### 4.8 Exiv2/PyExiv2 Capability Audit

*Placeholder for Exiv2/PyExiv2 capability audit to be added in task R08.*

---

## 5. Cross-Format Comparison Matrix Template

| Format | Container Type | Metadata Families | Parser Status | Writer Status | Bounded Memory Strategy | Complexity |
|--------|---------------|-------------------|---------------|---------------|------------------------|------------|
| JPEG | Pending | Pending | Implemented — structural parsing through first SOS | Pending | Pending | Pending |
| PNG | Sequential chunks with CRC | EXIF (eXIf), ICC (iCCP), XMP (iTXt), IPTC (none), text (tEXt/zTXt/iTXt) | Pending | Pending | Streaming: chunk-by-chunk scan, fixed buffers, temp output | Medium |
| GIF | Pending | Pending | Pending | Pending | Pending | Pending |
| BMP | Pending | Pending | Pending | Pending | Pending | Pending |
| Classic TIFF | Pending | Pending | Pending | Pending | Pending | Pending |
| BigTIFF | Pending | Pending | Pending | Pending | Pending | Pending |
| WebP | Pending | Pending | Pending | Pending | Pending | Pending |
| AVIF | Pending | Pending | Pending | Pending | Pending | Pending |

---

## 6. References

| Reference | Status |
|-----------|--------|
| ITU-T T.81 (1992): *Information technology — Digital compression and coding of continuous-tone still images: JPEG* | Citation needed: clause/ page for specific findings |
| ITU-T T.871 / ISO/IEC 10918-5:2013: *JFIF* | Needs verification: exact specification document |
| W3C Recommendation *Portable Network Graphics (PNG) Specification (Third Edition)* (24 June 2025) | Specification-confirmed: §§ 5.2, 5.3, 5.4, 5.5, 5.6, 11.2, 11.3.2.3 (iCCP), 11.3.3 (text), 11.3.4.5 (eXIf), 14.2 (safe-to-copy), 15.3.4 (PNG editor conformance) |
| GIF89a Specification (Graphics Interchange Format) | Needs verification: version |
| BMP Format Specification (Microsoft) | Needs verification: version |
| TIFF Revision 6.0 (Adobe) | Needs verification: exact location |
| BigTIFF Specification (Adobe) | Needs verification: exact document |
| WebP Community Specification (Google) | Needs verification: version |
| AOMedia AV1 Image File Format (AVIF) | Needs verification: specification document |
| ISO Base Media File Format (ISO/IEC 14496-12) | Needs verification: version and clause |
| CIPA DC-008-Translation-2019-E: *Exchangeable image file format for digital still cameras: Exif Version 2.32* | Reference: eXIf payload structure |
| ISO/IEC 15948: *PNG Specification* (2003) | See also W3C Recommendation 2025; do not conflate editions |
| ISO/IEC 16384-1: *Extensible Metadata Platform (XMP) Specification Part 1* | Reference: XMP in iTXt keyword `XML:com.adobe.xmp` |
| BCP 47 (RFC 5646): *Tags for Identifying Languages* | Reference: iTXt language tag format |

---

*Document created as part of task R00: Research document scaffold and inventory.*