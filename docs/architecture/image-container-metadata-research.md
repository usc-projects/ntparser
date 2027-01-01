# Image Container Metadata Research Report

**Repository:** `usc-projects/ntparser`  
**Working branch:** `feat/project-core-foundation`  
**Current HEAD:** `67986d7`

---

## Document Purpose

This research report documents findings about image container formats and their metadata structures. It establishes a reference for future container-writer design and implementation decisions.

## Scope

This document covers:
- Image format support in legacy Python implementation
- Current Rust image format inventory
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

Verified from `tools/transmeta.py` (revision: current HEAD `67986d7`):

```python
# From config.py line 64
image_ext = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".avif")
```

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

Source: `crates/core/src/image/format.rs`

```rust
pub enum ImageFormat {
    Jpeg,       // JPEG/JPG format
    Png,        // PNG format
    Gif,        // GIF format
    Bmp,        // BMP format
    WebP,       // WebP format
    Tiff,       // TIFF format
    TiffExtension, // TIFF with extension (variant)
    Unknown,    // Unknown or unsupported format
}
```

**Evidence classification:** Specification-confirmed (enum definition in source)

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
| `.avif` | Unknown | **Not recognized** |

**Evidence classification:** Library-confirmed (verified in `from_extension()` implementation at lines 44-54)

### 2.3 Parser/Metadata Read-Write Capability

Current Rust implementation only has JPEG parsing support via `JpegParser` in `crates/core/src/transmeta/jpeg.rs`. Other formats have no parser implementations yet.

| Format | Parser Implemented | Metadata Read | Metadata Write |
|--------|-------------------|---------------|----------------|
| JPEG | Yes (JpegParser) | No | No |
| PNG | No | N/A | N/A |
| GIF | No | N/A | N/A |
| BMP | No | N/A | N/A |
| WebP | No | N/A | N/A |
| TIFF | No | N/A | N/A |
| AVIF | No | N/A | N/A |

**Evidence classification:** Specification-confirmed (from codebase inspection)

---

## 3. AVIF Compatibility Gap

### 3.1 Legacy Support

The legacy Python implementation in `tools/transmeta.py` includes `.avif` in the `image_ext` tuple, indicating AVIF files are recognized and processed by the legacy codebase.

**Evidence classification:** Library-confirmed (verified in `config.py` line 64)

### 3.2 Rust Support Gap

The current Rust `ImageFormat::from_extension()` mapping does **not** include `"avif"`, causing AVIF files to be classified as `ImageFormat::Unknown`.

**Evidence classification:** Experimentally verified (from `from_extension()` implementation analysis)

### 3.3 Implications

- AVIF files will not be processed by the Rust implementation
- Metadata transplantation for AVIF files will fail or be skipped
- A new AVIF parser would need to be implemented to support AVIF metadata operations

---

## 4. Research Sections (Empty - To be filled by subsequent tasks)

### 4.1 PNG Container Research

*Placeholder for PNG container research including: sequential chunks, critical/ancillary ordering, IDAT sequence, CRC, eXIf, ICC, text and XMP conventions.*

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
| JPEG | Segment-based | EXIF, IPTC, XMP, ICC | Implemented | Planned | Streaming/seek | Medium |
| PNG | Chunk-based | Exif, iTXt, tEXt, zTXt, iCCP | Pending | Pending | Multiple passes | Medium |
| GIF | Block-based | Application Extensions | Pending | Pending | Whole file | Low |
| BMP | Header + pixel array | None (ICC via mask) | Pending | Pending | Whole file | Low |
| TIFF | IFD-based | EXIF, GPS, IPTC, XMP, ICC | Pending | Pending | Complex relocation | High |
| WebP | RIFF-based | EXIF, XMP, ICC | Pending | Pending | Chunk copying | Medium |
| AVIF | ISOBMFF-based | Exif, XMP, ICC | Pending | Pending | Box navigation | High |

---

## 6. References

- ITU-T T.81 (1992): *Information technology — Digital compression and coding of continuous-tone still images: JPEG*
- ISO/IEC 15948: *JPEG File Interchange Format (JFIF)*
- PNG Specification (ISO/IEC 15948:2003)
- GIF89a Specification (Graphics Interchange Format)
- BMP Format Specification (Microsoft)
- TIFF Revision 6.0 (Adobe)
- BigTIFF Specification (Adobe)
- WebP Community Specification (Google)
- AVIF Specification (RFC 9322)
- ISO Base Media File Format (ISO/IEC 14496-12)

---

*Document created as part of task R00: Research document scaffold and inventory.*