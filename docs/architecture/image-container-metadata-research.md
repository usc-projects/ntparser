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
| JPEG | Pending | Pending | Implemented — structural parsing through first SOS | Pending | Pending | Pending |
| PNG | Pending | Pending | Pending | Pending | Pending | Pending |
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
| ISO/IEC 15948: *PNG Specification* | Needs verification: version and clause |
| GIF89a Specification (Graphics Interchange Format) | Needs verification: version |
| BMP Format Specification (Microsoft) | Needs verification: version |
| TIFF Revision 6.0 (Adobe) | Needs verification: exact location |
| BigTIFF Specification (Adobe) | Needs verification: exact document |
| WebP Community Specification (Google) | Needs verification: version |
| AOMedia AV1 Image File Format (AVIF) | Needs verification: specification document |
| ISO Base Media File Format (ISO/IEC 14496-12) | Needs verification: version and clause |

---

*Document created as part of task R00: Research document scaffold and inventory.*