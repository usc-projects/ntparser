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
- **Length** (4 bytes, PNG four-byte unsigned integer): Number of bytes in the data field only (not including length, type, or CRC). The maximum value is 2<sup>31</sup> - 1 bytes. Zero length is valid. **Specification-confirmed** (§5.3 Chunk layout).
- **Chunk Type** (4 bytes): ASCII letters 'A'–'Z' and 'a'–'z'. Each byte's bit 5 determines a property bit. **Specification-confirmed** (§5.4 Chunk naming conventions).
- **Chunk Data** (Length bytes): Content specific to chunk type, may be empty.
- **CRC** (4 bytes): CRC calculated on chunk type and chunk data (not including Length field). Always present. **Specification-confirmed** (§5.5 CRC algorithm).

**Chunk Type Property Bits**
| Bit | Position | Value (uppercase) | Value (lowercase) | Meaning |
|-----|----------|-------------------|-------------------|---------|
| 5 of byte 1 | Ancillary bit | 0 (critical) | 1 (ancillary) | Critical chunks required for display; ancillary optional |
| 5 of byte 2 | Private bit | 0 (public) | 1 (private) | Public reserved for W3C; private for applications |
| 5 of byte 3 | Reserved bit | 0 | 1 | Uppercase third letter (conforming); lowercase is non-conforming to this PNG edition |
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

**Unknown Chunk Handling** (§14.2 Behavior of PNG editors)
- **Unknown critical chunks** (ancillary bit = 0): A PNG editor shall terminate on encountering an unrecognized critical chunk type, because there is no way to be certain that a valid datastream will result from modifying a datastream containing such a chunk. **Specification-confirmed** (§14.2).
- **Unknown ancillary chunks**:
  - **Safe-to-copy** (fourth-byte safe-to-copy property bit = 1): May be copied regardless of the extent of datastream modifications. Must not be moved from before IDAT to after IDAT or vice versa. Other reordering is permitted. **Specification-confirmed** (§14.2).
  - **Unsafe-to-copy** (fourth-byte safe-to-copy property bit = 0): Shall not be copied if any critical chunk has been added, modified, deleted, or reordered. If copied, it shall not be moved relative to any critical chunk; it may be reordered relative to other ancillary chunks between the same pair of critical chunks. **Specification-confirmed** (§14.2).
- When only ancillary chunks are modified, unknown ancillary chunks may still be copied. **Specification-confirmed** (§14.2).

**Ancillary Chunk Ordering Constraints**
Standard ancillary chunks have specific ordering requirements relative to critical chunks:
- Color space chunks (cHRM, cICP, gAMA, iCCP, mDCV, cLLI, sBIT, sRGB): Before PLTE and IDAT
- Transparency (tRNS): After PLTE; before first IDAT
- eXIf: Before first IDAT
- pHYs: Before first IDAT
- sPLT: Before first IDAT
- bKGD, hIST: After PLTE; before first IDAT
- tIME: No ordering constraint
- iTXt, tEXt, zTXt: No ordering constraint
- acTL: Before first IDAT (APNG)
- fcTL: One fcTL may occur before IDAT; all other fcTL chunks shall occur after IDAT.
- fdAT: After IDAT (APNG) **Specification-confirmed** (§5.6, Table 7).

#### 4.1.3 Metadata-Related Chunks

**eXIf Chunk (Section 11.3.4.5)**
- Type: `eXIf` (hex: 65 58 49 66)
- Purpose: Embeds Exif profile data from CIPA DC-008 specification
- Payload: TIFF-structured Exif data (without JPEG APP1 marker, length, "Exif" ID, NULL, and padding)
- Placement: Before IDAT
- Multiplicity: Maximum one per datastream
- Relationship to JPEG APP1 Exif: In JPEG, Exif is in APP1 marker; in PNG, it's in eXIf chunk. The TIFF structure is the same. **Specification-confirmed** (§11.3.4.5).
- **Decoder recommendation (§11.3.4.5.2):** Decoders should check the first four bytes for either 49 49 2A 00 (little-endian) or 4D 4D 00 2A (big-endian).

**iCCP Chunk (Section 11.3.2.3)**
- Type: `iCCP` (hex: 69 43 43 50)
- Payload layout: Profile name (1-79 bytes, null-terminated) + Compression method (1 byte) + Compressed profile (zlib/deflate)
- Color-space constraints: Profile shall be RGB for color images (types 2, 3, 6) or greyscale for greyscale images (types 0, 4)
- Placement: Before PLTE and IDAT
- Multiplicity: At most one per datastream (Table 7)
- Interaction with sRGB/cICP: The specification recommends that sRGB and iCCP should not appear simultaneously. Unless a cICP chunk exists, a PNG datastream should contain at most one embedded profile, whether specified explicitly with iCCP or implicitly with sRGB. **Specification-confirmed** (§11.3.2.3).
- Color-chunk precedence: cICP, when understood by the decoder, has the highest color-chunk precedence (Table 1). **Specification-confirmed** (§8.3, Table 1).

**tEXt, zTXt, iTXt Chunks (Section 11.3.3)**
- **tEXt** (hex: 74 45 58 74): Keyword (1-79 bytes) + null + Latin-1 text (uncompressed)
- **zTXt** (hex: 7A 54 58 74): Keyword + null + compression method (0) + zlib-compressed text
- **iTXt** (hex: 69 54 58 74): Keyword + null + compression flag (0/1) + compression method + language tag (BCP47) + null + translated keyword + null + UTF-8 text
- Keywords predefined: Title, Author, Description, Copyright, Creation Time, Software, Disclaimer, Warning, Source, Comment, XML:com.adobe.xmp, Collection
- XMP representation: The `XML:com.adobe.xmp` keyword contains XMP data. The specification recommends using iTXt with compression flag = 0, empty language tag, and empty translated keyword. **Specification-confirmed** (§11.3.3.1, §12.9).
- **No dedicated IPTC chunk** is defined by the PNG specification. Private or third-party storage conventions for IPTC data remain unverified. **Specification-confirmed** (PNG specification defines no IPTC-specific chunk).
- IPTC-in-TIFF embedding capability within eXIf payload remains unverified. **Not yet verified**.

#### 4.1.4 Preservation and Bounded-I/O Implications

**CRC Preservation Rule**
If a chunk's type and data are unchanged, its complete original bytes, including CRC, can be copied unchanged. If the chunk's type or data changes, CRC must be recalculated over the new type and data.

**Preservation Table**

| Chunk Category | May be copied byte-for-byte | CRC needs recalculation | Condition |
|----------------|----------------------------|------------------------|---------|
| IHDR | Yes (unchanged) | No | Preserve when not modifying header |
| PLTE | Yes (unchanged) | No | Preserve palette data |
| IDAT | Yes (unchanged) | No | Raw chunks can be copied byte-for-byte |
| IEND | Yes (unchanged) | No | Empty data; CRC is fixed |
| eXIf, iCCP, iTXt, tEXt, zTXt | Yes (unchanged) | No | Preserve when data unchanged |
| pHYs, cHRM, gAMA, sRGB, cICP, mDCV, cLLI, sBIT | Yes (unchanged) | No | Color metadata preserved |
| tRNS, bKGD, hIST | Yes (unchanged) | No | Transparency/palette metadata preserved |
| tIME | Yes (if image data unchanged) | No | §14.2: editors which do not change image data should not change tIME |
| Unknown safe-to-copy ancillary | Yes | No | §14.2: may be copied regardless of modifications |
| Unknown unsafe-to-copy ancillary | Conditional | No (if unchanged) | Copy eligibility follows §14.2; CRC is retained if type and data are unchanged, otherwise recalculated |

**IDAT Datastream Preservation** (§10.2)
Individual IDAT chunks may be preserved byte-for-byte unchanged, including their CRCs. The concatenation of IDAT data fields is one zlib datastream; boundaries have no semantic significance within that stream. A metadata-only operation should preserve each original IDAT chunk unchanged to avoid recompression.

**Ordered Output Structure**
For a bounded-memory PNG editor performing metadata-only changes:
1. PNG signature and IHDR
2. All required pre-IDAT chunks (including inserted/replaced metadata and permitted unknown safe-to-copy chunks)
3. **Every IDAT chunk, consecutively, with no intervening chunk**
4. All post-IDAT chunks in valid order (tIME, iTXt, tEXt, zTXt, etc.)
5. IEND

**Bounded-Memory Strategy** (§12.10.2, §14.2)
A bounded-memory metadata editor for PNG can use:
1. **Sequential chunk scanning**: Read chunks one at a time with fixed-size buffers; calculate CRC incrementally (§5.5)
2. **Temporary output file**: Write new datastream to temporary location; rename after success
3. **Two-pass approach**: First pass validates and identifies chunks; second pass writes output
4. **Unknown chunk buffering**: When position constraints require reordering, use temporary-file spooling for bounded-memory preservation of order
5. **IDAT preservation**: Copy IDAT chunks unchanged until first metadata chunk; continue copying all IDAT chunks consecutively before any post-IDAT chunks

Key principle: The output must maintain IDAT consecutively (§10.2). A metadata-only operation inserts or replaces ancillary chunks in their proper positions while copying all IDAT chunks unchanged.

**Complexity Assessment**: Medium. Requires understanding chunk ordering rules, CRC calculation, and proper handling of unknown chunks using safe-to-copy rules. **Not yet verified** (design implication, requires implementation).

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
| IPTC chunk: no dedicated standard chunk defined | Specification-confirmed |
| IPTC-in-TIFF embedding in eXIf payload | Not yet verified |
| IDAT concatenation semantics | Specification-confirmed |
| Bounded-memory strategy feasibility | Not yet verified |

### 4.2 GIF Container Research

#### 4.2.1 Data Stream Structure

**Header (§7)**
- Signature field: fixed byte sequence `'GIF'` (0x47 0x49 0x46)
- Version field: 3-byte identifier `'87a'` (0x38 0x37 0x61) or `'89a'` (0x38 0x39 0x61)
- Exactly one Header per Data Stream; must appear at the beginning
- **Specification-confirmed** (§7)

**Logical Screen Descriptor (§8)**
- 7 bytes total: Width (2), Height (2), Packed fields (1), Background Color Index (1), Pixel Aspect Ratio (1)
- Packed fields: Global Color Table Flag (bit 7), Color Resolution (bits 6-4), Sort Flag (bit 3), Size of Global Color Table (bits 2-0)
- Must appear immediately after Header
- **Specification-confirmed** (§8)

**Global Color Table (§10)**
- Optional; present only if Global Color Table Flag = 1
- Size = 3 × 2^(Size of Global Color Table + 1) bytes (RGB triplets)
- Immediately follows Logical Screen Descriptor when present
- At most one per Data Stream
- **Specification-confirmed** (§10)

**Grammar** (§B.2)
```
<GIF Data Stream> ::= Header <Logical Screen> <Data>* Trailer
<Logical Screen> ::= Logical Screen Descriptor [Global Color Table]
<Data> ::= <Graphic Block> | <Special-Purpose Block>
<Graphic Block> ::= [Graphic Control Extension] <Graphic-Rendering Block>
<Graphic-Rendering Block> ::= <Table-Based Image> | Plain Text Extension
<Table-Based Image> ::= Image Descriptor [Local Color Table] Image Data
<Special-Purpose Block> ::= Application Extension | Comment Extension
```
**Specification-confirmed** (§B. GIF Grammar)

**Trailer (§27)**
- Single byte: `0x3B`
- Marks end of Data Stream
- **Specification-confirmed** (§27)

All multi-byte numeric fields are little-endian (§D. Byte Ordering).

#### 4.2.2 Color Tables and Image Blocks

**Global vs Local Color Tables (§4)**
- Global Color Table: scope is the entire Data Stream
- Local Color Table: scope limited to the single image immediately following
- Local Color Table supersedes Global Color Table (decoder must save/restore Global)
- Both are optional; if neither present, decoder may use system color table
- **Specification-confirmed** (§4. About Color Tables)

**Color Table Size Calculation (§10, §21)**
- Formula: 3 × 2^(field value + 1) bytes
- Example: field value 0 → 6 bytes (2 colors), field value 7 → 768 bytes (256 colors)
- RGB triplets in order: Red 0, Green 0, Blue 0, Red 1, Green 1, Blue 1, ...

**Image Descriptor (§11)**
- Image Separator: `0x2C` (required)
- Image Left Position, Top Position (unsigned 2-byte little-endian)
- Image Width, Height (unsigned 2-byte little-endian)
- Packed fields: Local Color Table Flag (bit 7), Interlace Flag (bit 6), Sort Flag (bit 5), Reserved (bits 4-3), Size of Local Color Table (bits 2-0)
- Must fit within Logical Screen boundaries
- **Specification-confirmed** (§11)

**Image Data Structure (§22)**
- LZW Minimum Code Size (1 byte): initial code width
- Followed by data sub-blocks (0-255 bytes each, with length prefix)
- Terminated by zero-length sub-block (§5.2.1 Data Sub-blocks)
- **Specification-confirmed** (§22)

**LZW Compressed Data (§F)**
- LZW Minimum Code Size: initial code-size parameter; minimum is 2 (one-bit images use 2)
- Actual codes start at `minimum + 1` bits and grow up to 12 bits
- Clear code value: `2^minimum_code_size`; resets table
- End-of-Information (EOI) code value: `Clear code + 1`; terminates image data stream
- Interlacing: four-pass pattern (§E)
- Sub-block boundaries are packaging boundaries; the LZW byte stream can be reblocked into different sub-block sizes without recomputation
- Unchanged sub-block chains can be copied byte-for-byte without LZW decoding
- **Specification-confirmed** (§F Variable-Length-Code LZW Compression)

#### 4.2.3 Sub-blocks and Termination

**Data Sub-blocks (§5.2)**
- Structure: 1-byte size field (0-255) + payload bytes
- Size field counts payload bytes, not including itself
- Zero-length sub-block acts as terminator

**Terminator Rules**
- Each data sequence ends with 0x00 block
- Example: Image Data, Comment Extension, Plain Text Extension, Application Extension all use terminating 0x00
- Parser must consume complete sub-block chain before interpreting following block
- Truncated input or missing terminator is malformed

**Malformed Input Implications**
- Missing data bytes: data sub-block size exceeds stream length → malformed
- Missing terminator: unexpected EOF before 0x00 → malformed
- Invalid block length: size field = 0xFF but stream ends → malformed
- Premature trailer: Trailer (`0x3B`) may appear after any block; must not appear in middle of sub-block chain

**Specification-confirmed** (§5. Block Sizes, §5.2.1 Data Sub-blocks)

#### 4.2.4 Extensions and Scope

**Block Classification (§4)**
- Labels `0x00–0x7F`: Graphic-Rendering labels (excluding Trailer `0x3B`)
- Labels `0x80–0xF9`: Control labels
- Labels `0xFA–0xFF`: Special Purpose labels
- Header, Logical Screen Descriptor, and Trailer are Control blocks by classification but have their own structures (no single-byte label)

**Scope Rules**
- Control blocks have limited scope, restricted to block following them
- Graphic-Rendering blocks delimit scope for preceding Control blocks
- Special Purpose blocks are transparent; do not delimit scope
- **Specification-confirmed** (§4, §9 Blocks, Extensions and Scope)

**Graphic Control Extension (§23)**
- Label: `0xF9`
- Total 8 bytes: Extension Introducer (0x21), Label (0xF9), Block Size (0x04), 4 data bytes, Block Terminator (0x00)
- Packed fields: Reserved (bits 7-5), Disposal Method (bits 4-2), User Input Flag (bit 1), Transparent Color Flag (bit 0)
- Delay Time: 2-byte little-endian, hundredths of a second
- Transparent Color Index: 1 byte
- Scope: applies to the NEXT graphic-rendering block
- **Specification-confirmed** (§23)

**Disposal Methods (§23.4)**
- 0: No disposal specified (decoder not required to take action)
- 1: Do not dispose (graphic left in place)
- 2: Restore to background color
- 3: Restore to previous (decoder required to save area before rendering)
- 4-7: To be defined
- **Specification-confirmed** (§23.4 Disposal Method)

**Comment Extension (§24)**
- Label: `0xFE`
- Contains textual data in sub-blocks
- Optional; any number may appear
- Not part of rendered graphic; may be ignored or saved
- Not modified by other extensions
- **Specification-confirmed** (§24)

**Plain Text Extension (§25)**
- Label: `0x01`
- Fixed 12 data bytes: Grid Left/Top Position (2×2-byte), Grid Width/Height (2×2-byte), Cell Width/Height (2-byte), Foreground/Background Color Index (2-byte)
- Plus: Extension Introducer, Label, Block Size byte, data sub-blocks, Block Terminator
- Contains text data in sub-blocks
- Graphic-Rendering block; scope delimiting for Control blocks
- Requires Global Color Table available
- **Specification-confirmed** (§25)

**Application Extension (§26)**
- Label: `0xFF`
- Fixed 11-byte Application Identification: 8-byte Application Identifier + 3-byte Authentication Code
- Followed by application data sub-blocks
- Block Terminator required
- Application defines payload semantics; extension block has no inherent scope
- **Specification-confirmed** (§26)

#### 4.2.5 Version Compatibility

**GIF87a vs GIF89a Features**
- GIF87a provides: Header, Logical Screen, Global Color Table, Image Descriptor, Local Color Table, Image Data (LZW)
- GIF89a adds: Graphic Control Extension, Comment Extension, Plain Text Extension, Application Extension
- A Header with version `'87a'` must not be interpreted as supporting GIF89a extensions
- The Header version identifies the **minimum decoder capabilities required** by the stream (§2)
- Encoders should use the earliest version covering all blocks in the stream (§2)
- **Specification-confirmed** (§2 Version Numbers)

GIF89a **does not define an animation model**. The specification states (§D. Conventions):

> "Animation - The Graphics Interchange Format is not intended as a platform for animation, even though it can be done in a limited way."

**Multiple Images in a Stream (§11.3)**
- Data Stream may contain unlimited images via repeated Image Descriptors
- GCE is optional; if present, it applies to the NEXT Graphic-Rendering block
- **Specification-confirmed** (§11.3)

**NETSCAPE2.0 Looping Extension**
- Not part of the GIF89a specification
- Widely used application convention: Application Identifier = "NETSCAPE2.0", Authentication Code = 0x00 0x00 0x00
- Payload sub-block: 0x03 0x01 [2-byte loop count] 0x00
- Loop count = 0 means infinite loop
- Demonstrated in Google Wuffs GIF decoder (GitHub: github.com/google/wuffs/blob/main/std/gif/decode_gif.wuffs)
- This is an **application convention**, not a feature defined by GIF89a
- **Library-confirmed**: loop count recognition, 16-bit count, zero=infinite

**Animation vs Multiple Images**
- GIF streams contain multiple discrete images with timing
- No universal, fully specified animation timeline (no frame rate, synchronization, or sequencing guarantees)
- Decoders interpret timing per application requirements
- **Specification-confirmed** (animation is not defined by the standard)

#### 4.2.6 Metadata Scope

**What GIF89a Defines**
- Comment Extension: arbitrary textual data (unstructured)
- Plain Text Extension: preformatted text with rendering parameters (structured for display, not general metadata)
- Application Extension: application-defined payload (semantics defined by the application)

**What GIF89a Does NOT Define**
- No EXIF, IPTC, XMP, or ICC profile structures specified
- No dedicated metadata chunks for these formats
- **Specification-confirmed** (comparison: PNG defines eXIf, iCCP, iTXt; GIF defines none of these)

**Application Extension for Metadata**
- Can carry arbitrary application-specific data
- Semantics defined by the application that registered the identifier
- Not standardized metadata families; interpretation requires external knowledge
- **Not yet verified** for any specific metadata standard

#### 4.2.7 Preservation and Bounded-I/O Implications

**Preservation Table**

| Block Category | May be copied byte-for-byte | CRC needs recalculation | Condition |
|----------------|----------------------------|------------------------|---------|
| Header | Yes (unchanged) | N/A | 6 bytes, fixed signature/version |
| Logical Screen Descriptor | Yes (unchanged) | N/A | 7 bytes; dimension changes require re-encoding |
| Global Color Table | Yes (unchanged) | N/A | Copy all RGB triplets; size change requires table rebuild |
| Image Descriptor | Yes (unchanged) | N/A | 10 bytes; position/dimensions affect rendering |
| LZW Minimum Code Size | Yes (unchanged) | N/A | Must match image data requirements |
| Image Data Sub-blocks | Yes (unchanged sub-block sequence) | N/A | Entire sub-block chain (including terminators) can be preserved unchanged; may be reblocked into new sub-block sizes without recomputation |
| GCE (Graphic Control Extension) | Yes (unchanged) | N/A | 8 bytes total; delay/transparency changes require rewrite |
| Comment Extension | Yes (unchanged) | N/A | Sub-block chain + terminator; content can be preserved |
| Application Extension | Yes (if payload unchanged) | N/A | 11-byte header + data sub-blocks + terminator; moving may affect application semantics |
| Plain Text Extension | Yes (unchanged) | N/A | 12 data bytes + header + sub-blocks + terminator; position affects rendering |
| Local Color Table | Yes (unchanged) | N/A | Copy all RGB triplets; scope limited to following image |
| Trailer | Yes (unchanged) | N/A | Single byte 0x3B |

**Key Differences from PNG**
- GIF has no per-block CRC or checksum (N/A)
- Preservation relies on byte-for-byte copy of sub-block chains
- LZW byte stream may be reblocked into new sub-block sizes without decompression
- Application Extensions may require semantic understanding before moving

**Bounded-Memory Strategy**
- **Sequential block parsing:** Read block label (1 byte for extensions, 0x2C for Image Descriptor, 0x3B for Trailer)
- **Fixed-size buffers:** 258 bytes for sub-block length/payload (max 255 + 1 length byte)
- **Direct copying or skipping:** Sub-block chains can be skipped by reading size bytes until 0x00 terminator
- **Preserving image-data sub-blocks:** Must copy entire sub-block sequence unchanged. LZW can be decoded incrementally using a bounded dictionary (up to 4096 entries) without expanding the entire frame in memory.
- **Preserving palette and GCE scope:** Copy blocks exactly; GCE scope is the next graphic-rendering block
- **Temporary-file spooling:** When output order requires staging (e.g., inserting extensions), build destination in temp file and replace only after successful completion
- **No CRC recalculation:** GIF has no checksum; byte copy is always valid for unchanged data
- **Application Extension caution:** Unknown Application Extensions must not be moved or rewritten merely because outer structure is understood; application-specific semantics may depend on position or payload
- **Specification-confirmed**

### 4.2.8 Evidence Summary

| Finding | Status |
|---------|--------|
| Header: Signature 'GIF', version '87a' or '89a' | Specification-confirmed |
| Logical Screen Descriptor: 7-byte total, packed fields | Specification-confirmed |
| Global Color Table: optional, 3×2^(size+1) bytes, RGB triplets | Specification-confirmed |
| Image Descriptor: 10-byte fixed header, 2-byte little-endian dimensions | Specification-confirmed |
| Image Data: LZW minimum code size + sub-blocks terminated by 0x00 | Specification-confirmed |
| LZW Minimum Code Size: minimum 2, codes grow 3-12 bits | Specification-confirmed |
| Sub-block structure: 1-byte size (0-255), payload, zero-terminator | Specification-confirmed |
| Graphic Control Extension: label 0xF9, scope to next graphic | Specification-confirmed |
| GCE total size: 8 bytes ( Introducer, Label, Size, 4 data, Terminator) | Specification-confirmed |
| Disposal methods 0-3 for animation | Specification-confirmed |
| Comment Extension: label 0xFE, unstructured text | Specification-confirmed |
| Plain Text Extension: label 0x01, 12 data bytes | Specification-confirmed |
| Application Extension: 11-byte header, application-defined payload | Specification-confirmed |
| GIF87a base format; GIF89a adds extensions (GCE, Comment, Plain Text, Application) | Specification-confirmed |
| No EXIF/IPTC/XMP/ICC in GIF89a specification | Specification-confirmed |
| No CRC or checksum in GIF | Specification-confirmed |
| NETSCAPE2.0 looping: library-confirmed (Google Wuffs) | Library-confirmed |
| GIF Parser Status (Rust): Not implemented | Library-confirmed |
| GIF Writer Status (Rust): Not implemented | Library-confirmed |

### 4.2.8 Project Inventory Evidence

**Legacy Python config (config.py line 64):**
```python
image_ext = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".avif")
```
**.gif is explicitly in the legacy extension tuple.**

**Rust ImageFormat (crates/core/src/image/format.rs revision `67986d7`):**
```rust
pub enum ImageFormat {
    ...
    Gif,
    ...
}

impl ImageFormat {
    pub fn from_extension(ext: &str) -> Self {
        match ext.to_ascii_lowercase().as_str() {
            ...
            "gif" => ImageFormat::Gif,
            ...
        }
    }
}
```
**ImageFormat::Gif exists and maps "gif" extension.** Parser and writer are Not implemented; format detection is separate from I/O capability.

**Note:** No inference should be drawn from the extension list or format enum regarding successful GIF metadata transfer through PyExiv2.

### 4.3 BMP Container Research

#### 4.3.1 File Structure Overview

**BMP File Header (14 bytes)**
- Signature: `'BM'` (0x42 0x4D) at offset 0
- bfSize: 4-byte unsigned integer, total file size in bytes
- bfReserved1: 2 bytes (must be 0)
- bfReserved2: 2 bytes (must be 0)
- bfOffBits: 4-byte unsigned integer, offset to pixel data from file start
- **Specification-confirmed** (Microsoft BMP Specification)

**Data Layout**
```
<BMP File> ::= <File Header> <DIB Header> [Color Table] <Pixel Data>
```

- File Header: Always 14 bytes
- DIB Header: Variable size; identifies the format version
- Color Table: Optional; present when BitCount <= 24 and biClrUsed or compression requires it
- Pixel Data: Located at offset bfOffBits; size = biSizeImage (or calculated from dimensions/bits)

#### 4.3.2 DIB Header Variants

The DIB Header identifies the format version by its biSize field.

**Standard Microsoft Structures (documented in Windows SDK):**

| Header Type | biSize (bytes) | Total Size | Year | Notes |
|-------------|----------------|------------|------|-------|
| BITMAPINFOHEADER | 40 | 40 | 1990 | Baseline; masks after header if BI_BITFIELDS |
| BITMAPV4INFOHEADER | 108 | 108 | 1996 | Color space fields; masks in header or after |
| BITMAPV5INFOHEADER | 124 | 124 | 1996 | Extends V4 with ICC profile support |

**Historical Microsoft Extensions (non-standard, undocumented by current SDK):**

When biSize = 40, some applications emit extended headers with masks at offsets 40-52 or 40-56. These are **ambiguous historical variants**:

| Extension | Observed Total | Masks Offset | Notes |
|-----------|---------------|--------------|-------|
| BITMAPV2INFOHEADER variant | 52 | 40-52 | RGB masks (3 fields) |
| BITMAPV3INFOHEADER variant | 56 | 40-56 | RGBA masks (4 fields) |

**Critical Distinction:** When biSize = 40, the DIB header is defined as **exactly 40 bytes**. The additional 12 or 16 bytes found in V2/V3 variants are **external payload**, NOT part of the DIB header proper. They must be detected by examining the file structure after header_end.

**header_end** is defined as: `header_end = DIB_start + biSize`. For biSize = 40, header_end = DIB_start + 40. Any additional bytes (masks, extensions) exist after header_end.

**Safe Behavior for Ambiguous Cases:** Historical V2/V3 extensions cannot be distinguished from external masks by inspection alone. When ambiguity exists:
- Parse only the confirmed 40-byte header first
- Detect BI_BITFIELDS by examining biCompression value
- Do not assume mask presence without explicit confirmation
- Report as "historical extension or external masks" when ambiguous

**Specification-confirmed** (Microsoft Windows SDK, BITMAPINFOHEADER documentation)

##### BITMAPINFOHEADER (40 bytes, §4.1)
Standard header for all BMP versions:

| Offset | Field | Type | Description |
|--------|-------|------|-------------|
| 0 | biSize | uint32 | Header size (must be 40) |
| 4 | biWidth | int32 | Image width in pixels (signed for top-down) |
| 8 | biHeight | int32 | Image height in pixels (positive = bottom-up, negative = top-down) |
| 12 | biPlanes | uint16 | Number of color planes (must be 1) |
| 14 | biBitCount | uint16 | Bits per pixel: 1, 4, 8, 16, 24, or 32 |
| 16 | biCompression | uint32 | Compression type (0=RGB, 1=RLE8, 2=RLE4, 3=BITFIELDS, 4=JPEG, 5=PNG) |
| 20 | biSizeImage | uint32 | Image data size in bytes (0 for uncompressed) |
| 24 | biXPelsPerMeter | int32 | Horizontal resolution, pixels per meter |
| 28 | biYPelsPerMeter | int32 | Vertical resolution, pixels per meter |
| 32 | biClrUsed | uint32 | Number of colors in color table |
| 36 | biClrImportant | uint32 | Number of important colors (0 = all) |

**Specification-confirmed** (Microsoft BMP Specification, BITMAPINFOHEADER)

##### BITMAPV2/V3 Headers (Historical Extensions)

Extends BITMAPINFOHEADER with color masks. These are historical extensions not documented in current Microsoft SDK:

| Offset | Field | Type | Description |
|--------|-------|------|-------------|
| 40 | bmiRedMask | uint32 | Red channel mask (for 16/32-bit formats) |
| 44 | bmiGreenMask | uint32 | Green channel mask |
| 48 | bmiBlueMask | uint32 | Blue channel mask |
| 52 | bmiAlphaMask | uint32 | Alpha channel mask (V3 only) |

Total size: 52 bytes (V2 without alpha), 56 bytes (V3 with alpha).

**Not specification-confirmed** - historical extension observed in some BMP encoders.

##### BITMAPV4 Header (108 bytes, §4.3)
Extends BITMAPINFOHEADER with color space and gamma fields. The masks at offsets 40-52 are **defined fields within the header itself**, not external regions:

| Offset | Field | Type | Description |
|--------|-------|------|-------------|
| 40 | bmiRedMask | uint32 | Red channel mask (optional) |
| 44 | bmiGreenMask | uint32 | Green channel mask |
| 48 | bmiBlueMask | uint32 | Blue channel mask |
| 52 | bmiAlphaMask | uint32 | Alpha channel mask |
| 56 | bV4CSType | uint32 | Color space type (0=RGB, 0x73524742=sRGB, etc.) |
| 60 | bV4Endpoints | CIEXYZTRIPLE | Red/Green/Blue primary chromaticities (3 × CIEXYZ = 36 bytes) |
| 96 | bV4GammaRed | FXPT2DOT30 | Signed fixed-point (2 int bits, 30 frac bits); value = raw / 2^30 |
| 100 | bV4GammaGreen | FXPT2DOT30 | Green gamma correction |
| 104 | bV4GammaBlue | FXPT2DOT30 | Blue gamma correction |

Note: BITMAPV4 does NOT include ICC profile fields. That was added in V5. Masks are integral header fields, not external regions.

**Specification-confirmed** (Microsoft BMP Specification, BITMAPV4INFOHEADER)

##### BITMAPV5 Header (124 bytes, §4.4)
Extends BITMAPV4 with ICC profile support:

| Offset | Field | Type | Description |
|--------|-------|------|-------------|
| 108 | bmiIntent | uint32 | Rendering intent (0-4) |
| 112 | bmiProfileData | uint32 | Offset to ICC profile data, from start of DIB header |
| 116 | bmiProfileSize | uint32 | Size of ICC profile data in bytes |
| 120 | bmiReserved | uint32 | Reserved (must be 0) |

Additional fields from V4 end at offset 108; V5 adds 16 more bytes to reach 124.

**Specification-confirmed** (Microsoft BMP Specification, BITMAPV5INFOHEADER)

#### 4.3.3 Color Table Structure

The Color Table is optional. Presence is determined by:

| Condition | Color Table Present? |
|-----------|---------------------|
| biBitCount <= 8 | Yes, unless biCompression is JPEG (4) or PNG (5) |
| biBitCount in {16, 24, 32} | Usually No (true-color formats); **may** have Color Table in non-standard files |
| biCompression = RLE8/RLE4 | **Yes** (indexed format requires palette for color mapping) |
| biClrUsed > 0 | Exactly biClrUsed entries if > 0 |
| biClrUsed = 0 | Default: 2^biBitCount entries for biBitCount <= 8 |

**Color Table Entry (4 bytes each)**
- Blue: 1 byte
- Green: 1 byte  
- Red: 1 byte
- Reserved: 1 byte (must be 0)

**Position Calculation:** Color Table starts immediately after:

1. The DIB header (header_end = DIB_start + biSize)
2. Any external masks (if biCompression = BI_BITFIELDS with masks after header)

Therefore: `color_table_start = MAX(header_end, masks_end_external)` when external masks are present.

Color Table extent: `color_table_end = color_table_start + 4 × entries` (entries from biClrUsed or default). Maximum 256 entries (1024 bytes).

**Specification-confirmed** (Microsoft BMP Specification, Color Table)

Indexed formats (biBitCount = 1, 4, 8, RLE8/RLE4) use the Color Table to map indices to RGB colors. True-color formats typically do not use Color Table, but non-standard files may include unused palette data.

#### 4.3.4 Pixel Data Organization

**Row Alignment (Scan Lines)**
- Each scan line is padded to 4-byte boundary
- Padding bytes are at end of row, value doesn't matter
- Row size = ((biWidth × biBitCount + 31) ÷ 32) × 4 bytes

**Storage Order**
- **biHeight positive**: Bottom-up; first pixel in file is lower-left
- **biHeight negative**: Top-down; first pixel in file is upper-left
- **Pixel order**: Left-to-right within each row

**biCompression = 3 (BI_BITFIELDS) Mask Locations**

Masks defining channel positions exist in three distinct configurations. The parser determines the actual configuration by examining the header structure:

**Case 1: 40-byte BITMAPINFOHEADER with external masks**
Masks occupy bytes 40-52 (RGB) or 40-56 (RGBA) **after** the standard 40-byte header. This is the standard interpretation: masks are NOT Color Table entries.

**Case 2: Historical V2/V3 extensions (non-standard)**
Masks are embedded as external payload after the 40-byte header (not part of DIB header proper). Total structure extends to 52 or 56 bytes. This configuration is ambiguous with Case 1; detection requires contextual analysis.

**Case 3: BITMAPV4/V5 headers**
Masks (and other extensions) are defined fields within the header itself at offsets 40-52 (or 40-56).

**Standard 16-bit masks:**
- RGB 565: Red 0xF800, Green 0x07E0, Blue 0x001F
- RGBA 555: Red 0x7C00, Green 0x03E0, Blue 0x001F, Alpha 0x8000

**Standard 32-bit masks:**
- RGBA 8888: Red 0x00FF0000, Green 0x0000FF00, Blue 0x000000FF, Alpha 0xFF000000

**Specification-confirmed** (Microsoft BMP Specification, Pixel Data)

#### 4.3.5 ICC Profile Handling

**V5 ICC Profile Location**
- bmiProfileData: Offset **from start of BITMAPV5HEADER** (the DIB header's first byte)
- bmiProfileSize: Size of the embedded ICC profile in bytes
- Per Microsoft BITMAPV5INFOHEADER specification, the ICC profile is stored **after the color table** (if present) at file position `DIB_start + bmiProfileData`

**Position Validation (Independent Region Checks)**

Each region must be checked independently for overlaps and file bounds:

1. `DIB_start = file_start + 14` (after 14-byte File Header)
2. `header_end = DIB_start + biSize` (DIB header extent; biSize defines total header size including V4/V5 fields)
3. **Masks region** (case-dependent):
   - For BITMAPINFOHEADER with BI_BITFIELDS: masks are external at 40-52 or 40-56
   - For BITMAPV4/V5: masks are **header fields** at offsets 40-52 (included in biSize)
   - For V2/V3 historical extensions: masks may be *external* after header or interpreted as historical extension payload
4. **Color Table region** (if biBitCount <= 8 and not JPEG/PNG):
   - `color_table_start = MAX(header_end, masks_end_external)` (only when masks are external; V4/V5 have no external masks)
   - `color_table_end = color_table_start + 4 × entries` (entries from biClrUsed or default)
5. **ICC Profile region** (V5 only):
   - `profile_start = DIB_start + bmiProfileData`
   - `profile_end = profile_start + bmiProfileSize`

**V5 Layout Requirements (per Microsoft documentation):**
- ICC profile follows the color table when present (`profile_start >= color_table_end`)
- ICC profile MUST be located before `bfOffBits` (`profile_end <= bfOffBits`)
- No other structural elements are permitted between color table and pixel data in standard V5

**Overlap Detection Rules**
- Each region must be checked for overlap with all other regions
- Profile must NOT extend beyond `bfOffBits`
- For ambiguous V2/V3 cases: masks may be *external* (between header_end and color_table_start) or interpreted as historical extension payload

**V4 Color Space Flags**
- bV4CSType: Color space indicator (0=RGB, 0x73524742="sRGB", etc.)
- CIEXYZTRIPLE at offset 60: contains three CIEXYZ structures (Red, Green, Blue) defining primary chromaticities
- bV4Gamma: Fixed-point FXPT2DOT30 format (signed 2 integer bits, 30 fractional bits; value = raw / 2^30)

**Specification-confirmed** (Microsoft BMP Specification, BITMAPV5INFOHEADER)
**Not yet verified**: ICC profile embedding conventions in V2/V3 or post-pixel-data locations

#### 4.3.6 Non-ICC Metadata Conventions

**Resolution Metadata**
- biXPelsPerMeter, biYPelsPerMeter: Horizontal and vertical resolution
- DPI = pixelsPerMeter × 2.54 / 100 (conversion factor)
- Resolution stored in DIB Header; no separate chunk structure

**Color Space Indicators**
- bmiColorSpace field in V4/V5 indicates color space
- Common values: 0 (RGB), 0x73524742 ('sRGB'), 0x45434350 ('MSFTsRGB')
- Not standardized; implementations use proprietary codes

**Comment/Annotation Data**
- BMP specification does not define standard comment or annotation storage
- Applications may embed data after pixel data or in reserved fields
- No standardized chunk structure like PNG or TIFF

**Specification-confirmed** (Microsoft BMP Specification, BITMAP structures)
**Not yet verified**: Application-specific metadata conventions in BMP files

#### 4.3.7 Preservation and Bounded-I/O Implications

**Preservation Table**

| Data Section | May be copied byte-for-byte | Conditions/Notes |
|--------------|----------------------------|------------------|
| File Header | Yes | 14 bytes; bfSize must be updated if content changes |
| DIB Header (by version) | Yes | Must match version; biSizeImage, bfSize may need updates |
| Color Table | Yes (unchanged) | 4 bytes × entries, present when biBitCount <= 8; entries = biClrUsed or 2^biBitCount if biClrUsed=0 |
| Pixel Data | Yes (unchanged) | Requires correct row alignment; biSizeImage field must match |
| ICC Profile (V5) | Yes (unchanged) | From (DIB_start + bmiProfileData) to (profile_start + bmiProfileSize) |
| Unknown data after pixel data | Yes (unchanged) | May be application-specific |

**Key Differences from PNG/GIF**
- No CRC or checksum protection for any section
- Single fixed offset for pixel data (bfOffBits)
- No chunk structure; no ordered sections
- ICC profile is V5-specific field, not a separate extension block
- Color tables are optional; 24/32-bit images don't need them

**Bounded-Memory Strategy**
- **Fixed-size buffers:** 40 bytes for INFOHEADER/V2/V3 (biSize=40), 108 for V4, 124 for V5
- **Two-pass approach:** First pass reads header to determine structure, second pass processes pixel data
- **Offset calculation with overflow checks:** For each region, verify bounds before computing offsets
- **Pixel data size for uncompressed formats:** If biSizeImage == 0, calculate:
  ```
  row_stride = ((abs(biWidth) * biBitCount + 31) >> 3) & ~3  // DWORD-aligned
  image_size = row_stride * abs(biHeight)  // Use checked arithmetic
  ```
- **Region validation:** Check for overlaps between: DIB header, masks (if any), Color Table (if any), ICC profile (V5), pixel data
- **bfOffBits validation:** Verify pixel data starts at bfOffBits and is >= all preceding region ends
- **ICC profile copying:** Read bmiProfileSize bytes from (DIB_start + bmiProfileData); validate profile_end <= bfOffBits
- **Temporary-file spooling:** Required when inserting/removing data that shifts all subsequent offsets
- **biSizeImage and bfSize updates:** Required whenever content is modified

**Complexity Assessment**: Medium. Requires understanding multiple DIB header variants, offset calculations, and version-specific field parsing. ICC profile handling adds complexity for V5 files. **Not yet verified** (design implication, requires implementation).

#### 4.3.8 Evidence Summary

| Finding | Classification |
|---------|----------------|
| BMP File Header: 14 bytes, starts with 'BM' | Specification-confirmed |
| bfOffBits: offset to pixel data from file start | Specification-confirmed |
| DIB Header biSize identifies version (40, 108, 124 bytes) | Specification-confirmed |
| BITMAPINFOHEADER: 40 bytes, baseline format | Specification-confirmed |
| BITMAPV2/V3: Historical extensions (52/56 bytes total); biSize=40 with extended masks | Not specification-confirmed (historical extension) |
| BITMAPV4INFOHEADER: 108 bytes, color space fields | Specification-confirmed |
| BITMAPV5INFOHEADER: 124 bytes, ICC profile support | Specification-confirmed |
| biWidth: can be signed (negative = top-down) | Specification-confirmed |
| biHeight: positive (bottom-up) or negative (top-down) | Specification-confirmed |
| biBitCount: 1, 4, 8, 16, 24, or 32 | Specification-confirmed |
| biCompression: 0=RGB, 1=RLE8, 2=RLE4, 3=BITFIELDS, 4=JPEG, 5=PNG | Specification-confirmed |
| biXPelsPerMeter, biYPelsPerMeter: resolution in pixels/meter | Specification-confirmed |
| biClrUsed/biClrImportant: color table count | Specification-confirmed |
| Color Table: 4 bytes per entry (BGRX), present for indexed formats | Specification-confirmed |
| Pixel row alignment: padded to 4-byte boundary | Specification-confirmed |
| BI_BITFIELDS (INFOHEADER): external masks after 40-byte header | Specification-confirmed |
| BI_BITFIELDS masks (V4/V5): header fields at offsets 40-52 | Specification-confirmed |
| V5 ICC profile: offset from DIB start, follows color table, must be before bfOffBits | Specification-confirmed |
| bV4Gamma: FXPT2DOT30 fixed-point (2 int bits, 30 frac bits) | Specification-confirmed |
| No CRC or checksum in BMP | Specification-confirmed |
| No EXIF/IPTC/XMP in BMP specification | Specification-confirmed |
| BMP Parser/Writer Status (Rust): Not implemented | Library-confirmed |
| ICC profile handling requires offset validation | Design implication |

### 4.4 Classic TIFF Research

TIFF (Tagged Image File Format) Revision 6.0 defines a flexible, extensible container for raster image data and associated metadata. The format is tag-based, with each piece of metadata stored as an IFD entry.

#### 4.4.1 File Structure Overview

**Image File Header (8 bytes)**

| Bytes | Field | Type | Description |
|-------|-------|------|-------------|
| 0-1 | Byte Order | 2 bytes | `"II"` (0x49 0x49) for little-endian, `"MM"` (0x4D 0x4D) for big-endian |
| 2-3 | Magic Number | 2 bytes | Always 42 (0x00 0x2A in little-endian, 0x2A 0x00 in big-endian) |
| 4-7 | First IFD Offset | 4 bytes | Byte offset to the first Image File Directory from file start |

**Specification-confirmed** (TIFF Revision 6.0, §2 Image File Header)

**Directory Offset Interpretation**: The IFD may appear anywhere in the file, even after the image data. Readers must follow pointers wherever they lead.

#### 4.4.2 Image File Directory (IFD) Structure

An **IFD** is a directory of metadata entries:

| Offset | Field | Type | Description |
|--------|-------|------|-------------|
| 0 | Entry Count | uint16 | Number of directory entries in this IFD |
| 2 | Entry 0 | 12 bytes | First IFD entry (tag, type, count, value/offset) |
| ... | Entry N | 12 bytes each | Subsequent entries, sorted by tag in ascending order |
| 2 + 12×N | Next IFD Offset | uint32 | Byte offset to next IFD, or 0 if none |

**IFD Entry (12 bytes)**

| Offset | Field | Type | Description |
|--------|-------|------|-------------|
| 0 | Tag | uint16 | Identifies the field (e.g., 256=ImageWidth, 257=ImageLength) |
| 2 | Type | uint16 | Data type (1=BYTE, 2=ASCII, 3=SHORT, 4=LONG, 5=RATIONAL, etc.) |
| 4 | Count | uint32 | Number of values of the specified type |
| 8 | Value/Offset | uint32 | Value if fits in 4 bytes, otherwise offset to value |

**Specification-confirmed** (TIFF Revision 6.0, §2 IFD Entry)

**Value/Offset Rule**: Values that fit in 4 bytes are stored directly in the Value/Offset field. Larger values are stored at the file offset specified. ASCII strings include the terminating NUL byte in the count.

#### 4.4.3 Data Types

| Type ID | Name | Size | Description |
|---------|------|------|-------------|
| 1 | BYTE | 1 byte | 8-bit unsigned integer |
| 2 | ASCII | 1 byte | 7-bit ASCII, NUL-terminated |
| 3 | SHORT | 2 bytes | 16-bit unsigned integer |
| 4 | LONG | 4 bytes | 32-bit unsigned integer |
| 5 | RATIONAL | 8 bytes | Two LONGs: numerator / denominator |
| 6 | SBYTE | 1 byte | 8-bit signed integer |
| 7 | UNDEFINED | 1 byte | 8-bit byte with application-defined meaning |
| 8 | SSHORT | 2 bytes | 16-bit signed integer |
| 9 | SLONG | 4 bytes | 32-bit signed integer |
| 10 | SRATIONAL | 8 bytes | Two SLONGs: numerator / denominator |
| 11 | FLOAT | 4 bytes | Single-precision IEEE float |
| 12 | DOUBLE | 8 bytes | Double-precision IEEE float |
| 13 | IFD | 4 bytes | Offset to another IFD |

**Specification-confirmed** (TIFF Revision 6.0, §2 Fields and Values)

#### 4.4.4 Image Organization: Strips vs Tiles

**Strip Organization (default)**

| Tag | Hex | Name | Purpose |
|-----|-----|------|---------|
| 273 | 0x111 | StripOffsets | Byte offset(s) of strip data |
| 278 | 0x116 | RowsPerStrip | Rows per strip (default: 2³²-1 = all in one strip) |
| 279 | 0x117 | StripByteCounts | Byte count(s) of each compressed strip |

**Number of strips**: `StripsPerImage = floor((ImageLength + RowsPerStrip - 1) / RowsPerStrip)`

**Tile Organization (Section 15 of TIFF 6.0)**

Tiling replaces strip fields with:

| Tag | Hex | Name | Purpose |
|-----|-----|------|---------|
| 322 | 0x142 | TileWidth | Width of each tile in pixels |
| 323 | 0x143 | TileLength | Height of each tile in pixels |
| 324 | 0x144 | TileOffsets | Byte offset(s) of tile data |
| 325 | 0x145 | TileByteCounts | Byte count(s) of each tile |

**Important**: When tiling is used, strip fields MUST NOT be present. Files using tiles will not be readable by TIFF readers that only understand strip organization.

**Specification-confirmed** (TIFF Revision 6.0, §§ 9, 15)

**Recommended tile size**: 4K to 32K bytes before compression for optimal compatibility.

**Tile padding**: Boundary tiles are padded to tile dimensions. Padding values are ignored by readers (only defined pixels displayed).

#### 4.4.5 Compression Types

| Value | Name | Description |
|-------|------|-------------|
| 1 | None (uncompressed) | Packed rows, byte-aligned; rows padded to BYTE boundary (SHORT/LONG if 16/32-bit samples) |
| 2 | CCITT 1D (Group 3) | 1-bit bilevel, modified Huffman, each row starts on byte |
| 3 | T4 (Group 3 fax) | CCITT T.4 two-dimensional coding |
| 4 | T6 (Group 4 fax) | CCITT T.6 two-dimensional coding |
| 5 | LZW | Lempel-Ziv-Welch, 9-12 bit codes, each strip coded separately |
| 6 | JPEG (old) | Legacy JPEG style (discouraged) |
| 7 | JPEG (new) | Each strip/tile is a JPEG stream |
| 8 | Deflate | zlib-per-strip/tile compression |
| 32773 | PackBits | Apple byte-oriented run-length encoding |

**Specification-confirmed** (TIFF Revision 6.0, §9 Compression)

**Baseline TIFF**: Requires compression = 1 or 32773 for most image types.

#### 4.4.6 Image Dimensions and Layout

**Key Fields**:

| Tag | Hex | Name | Type | Notes |
|-----|-----|------|------|-------|
| 256 | 0x100 | ImageWidth | SHORT or LONG | Image width in pixels |
| 257 | 0x101 | ImageLength | SHORT or LONG | Image height in pixels (rows) |
| 258 | 0x102 | BitsPerSample | SHORT (N times) | Bits per component per pixel |
| 259 | 0x103 | Compression | SHORT | See table above |
| 262 | 0x106 | PhotometricInterpretation | SHORT | Color space interpretation |
| 277 | 0x115 | SamplesPerPixel | SHORT | Number of components per pixel |
| 284 | 0x11C | PlanarConfiguration | SHORT | 1=chunky, 2=planar |

**PlanarConfiguration 1 (chunky)**: Components interleaved per pixel (RGBRGB...)

**PlanarConfiguration 2 (planar)**: Each component in separate plane. StripOffsets/ByteCounts arranged as SamplesPerPixel rows of StripsPerImage columns.

**Specification-confirmed** (TIFF Revision 6.0, §§ 6, 7)

#### 4.4.7 Photometric Interpretation

| Value | Name | Format |
|-------|------|--------|
| 0 | WhiteIsZero | Bilevel/grey: 0=white |
| 1 | BlackIsZero | Bilevel/grey: 0=black |
| 2 | RGB | Red, Green, Blue interleaved |
| 3 | Palette color | Index into ColorMap |
| 4 | Transparency mask | 1-bit mask for another image |
| 5 | Separated | CMYK (ink coverage per component) |
| 6 | YCbCr | Luma + chroma components |
| 8 | CIE L*a*b* | 1976 LAB color space |
| 32803 | Colour filter array | Raw Bayer sensor data (TIFF/EP, DNG) |

**Specification-confirmed** (TIFF Revision 6.0, §§ 4-8)

#### 4.4.8 Metadata Tags (EXIF, GPS, IPTC, XMP, ICC)

**EXIF SubIFD**

| Tag | Hex | Name | Type | Purpose |
|-----|-----|------|------|---------|
| 34665 | 0x8769 | ExifIFD | LONG or IFD | Offset to EXIF sub-IFD |

**GPS IFD**

| Tag | Hex | Name | Type | Purpose |
|-----|-----|------|------|---------|
| 34853 | 0x8825 | GPSIFD | LONG or IFD | Offset to GPS sub-IFD |

**Key EXIF Tags** (JEITA CP-3451):

| Tag | Name | Type | Description |
|-----|------|------|-------------|
| 33434 | ExposureTime | RATIONAL | Exposure time in seconds |
| 33437 | FNumber | RATIONAL | F-stop number |
| 34850 | ExposureProgram | SHORT | Exposure program (0=undefined, 1=manual, 2=normal, etc.) |
| 36864 | ExifVersion | BYTE | EXIF version number (e.g., 0232) |
| 36867 | DateTimeOriginal | ASCII | When picture was taken |
| 37378 | FocaLength | RATIONAL | Focal length in mm |
| 40960 | FlashpixVersion | BYTE | Flashpix version |
| 40961 | ColorSpace | SHORT | Color space (1=sRGB, 65535=uncalibrated) |

**GPS Tags**:

| Tag | Name | Type | Description |
|-----|------|------|-------------|
| 0 | GPSVersionID | BYTE[4] | GPS version |
| 1 | GPSLatitudeRef | ASCII | N/S |
| 2 | GPSLatitude | RATIONAL[3] | Degrees, minutes, seconds |
| 3 | GPSLongitudeRef | ASCII | E/W |
| 4 | GPSLongitude | RATIONAL[3] | Degrees, minutes, seconds |
| 6 | GPSAltitude | RATIONAL | Meters (0=above, 1=below) |
| 29 | GPSDateStamp | ASCII | UTC date YYYY:MM:DD |

**IPTC**

| Tag | Hex | Name | Type | Description |
|-----|-----|------|------|-------------|
| 33723 | 0x83BB | IPTC | UNDEFINED or LONG | IPTC-NAA metadata records (captions, keywords, credits) |

**XMP**

| Tag | Hex | Name | Type | Description |
|-----|-----|------|------|-------------|
| 700 | 0x2BC | XMP | BYTE | UTF-8 XML XMP packet |

**ICC Profile**

| Tag | Hex | Name | Type | Description |
|-----|-----|------|------|-------------|
| 34675 | 0x8773 | ICCProfile | UNDEFINED | Embedded ICC color profile data |

**Evidence classification**:
- EXIF/GPS tag numbers: **Specification-confirmed** (TIFF/EP, Exif 2.32)
- IPTC tag: **Specification-confirmed** (IPTC-NAA)
- XMP tag: **Library-confirmed** (Adobe XMP specification)
- ICC profile tag: **Specification-confirmed** (ICC profile embedding spec)

#### 4.4.9 Color Map (Palette Color Images)

For `PhotometricInterpretation = 3`, the ColorMap provides RGB triplets:

| Tag | Hex | Name | Type | Size | Description |
|-----|-----|------|------|------|-------------|
| 320 | 0x140 | ColorMap | SHORT | 3 × 2^BitsPerSample entries | Red/Green/Blue values, 16-bit each |

The ColorMap stores color values for palette-indexed images where each pixel is an index into this table.

**Specification-confirmed** (TIFF Revision 6.0, §5 Palette Color Images)

#### 4.4.10 SubIFDs and Multi-page Support

**SubIFDs (Reduced Resolution)**

| Tag | Hex | Name | Type | Notes |
|-----|-----|------|------|-------|
| 330 | 0x14A | SubIFDs | LONG or IFD (type 13) | Offsets to child IFDs, usually reduced-resolution versions |

**Multi-page Files**: Multiple images stored as separate IFDs linked via Next IFD Offset chain. Each IFD defines a distinct image/subfile. Baseline TIFF readers need only read the first IFD.

**NewSubFileType Tag**: Tag 273 can indicate subfile types (thumbnail, mask, etc.) via bit flags.

**Specification-confirmed** (TIFF Revision 6.0, §2 Multiple Images)

#### 4.4.11 Byte Order and Endianness

All multi-byte values follow the byte order specified in the header (bytes 0-1):

- `"II"` (little-endian): Least significant byte first
- `"MM"` (big-endian): Most significant byte first

**Important**: When reading values that span byte boundaries differently (e.g., 3-byte values), alignment rules apply. The specification does not require word alignment for 16-bit or 32-bit values.

**Specification-confirmed** (TIFF Revision 6.0, Appendix D Byte Order)

#### 4.4.12 Preserved/Bounded-Memory Strategy

**Two-Pass Layout Analysis**:

1. **First pass**: Read File Header, follow IFD pointers recursively to build metadata map
2. **Second pass**: Read IFD entries, determine which fit inline (≤4 bytes) vs offset location
3. **Image data**: Locate via StripOffsets or TileOffsets, verify against StripByteCounts/TileByteCounts

**Key Implementation Challenges**:

- IFD chain can be arbitrarily long; each offset is relative to file start
- Values >4 bytes require additional reads at specified offsets
- SubIFDs create recursive pointer structures
- Multi-page files require traversing entire IFD chain

**Preservation Strategy**:

- Copy all IFD entries byte-for-byte when data unchanged
- Preserve IFD ordering (ascending by tag)
- Update IFD chain offsets when inserting/deleting entries
- Handle SubIFD pointers appropriately for relocated data

**Complexity Assessment**: Medium. Requires understanding recursive IFD traversal, offset calculations, and multiple pointer chains. SubIFDs and multi-page files add complexity. **Not yet verified** (design implication, requires implementation).

#### 4.4.13 Evidence Summary

| Finding | Classification |
|---------|----------------|
| File Header: 8 bytes (byte order, magic=42, first IFD offset) | Specification-confirmed |
| IFD structure: count, 12-byte entries, next IFD offset | Specification-confirmed |
| IFD Entry: Tag (2), Type (2), Count (4), Value/Offset (4) | Specification-confirmed |
| Data types: BYTE, ASCII, SHORT, LONG, RATIONAL, etc. | Specification-confirmed |
| Strip organization: StripOffsets, RowsPerStrip, StripByteCounts | Specification-confirmed |
| Tile organization: TileWidth, TileLength, TileOffsets, TileByteCounts | Specification-confirmed |
| Strips and tiles are mutually exclusive | Specification-confirmed |
| Compression types 1 (None), 5 (LZW), 32773 (PackBits) | Specification-confirmed |
| ImageWidth, ImageLength, BitsPerSample, SamplesPerPixel | Specification-confirmed |
| PhotometricInterpretation values (0=WhiteIsZero, 1=BlackIsZero, 2=RGB, etc.) | Specification-confirmed |
| PlanarConfiguration 1=chunky, 2=planar | Specification-confirmed |
| EXIF via ExifIFD tag (34665) | Specification-confirmed |
| GPS via GPSIFD tag (34853) | Specification-confirmed |
| IPTC via tag (33723) | Specification-confirmed |
| XMP via tag (700) | Library-confirmed |
| ICC Profile via tag (34675) | Specification-confirmed |
| SubIFDs for reduced resolution (tag 330) | Specification-confirmed |
| Multi-page via IFD chain | Specification-confirmed |
| Byte order endianness (II=LE, MM=BE) | Specification-confirmed |
| ColorMap for palette images (tag 320) | Specification-confirmed |
| TIFF Parser/Writer Status (Rust): Not implemented | Library-confirmed |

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
| PNG | Sequential chunks with CRC | EXIF (eXIf), ICC (iCCP), XMP (iTXt), IPTC (no dedicated standard chunk), text (tEXt/zTXt/iTXt) | Not implemented | Not implemented | Streaming: chunk-by-chunk scan, fixed buffers, temp output spooling; design implication | Not yet verified |
| GIF | Fixed blocks with data sub-blocks; no checksum | No dedicated metadata chunks; Comment Extension (text); Application Extension (application-defined); Plain Text Extension (rendered text) | Not implemented | Not implemented | Sequential: read blocks, skip/copy sub-block chains, spool output in temp file for order changes; no CRC handling | Medium |
| BMP | DIB headers (40/52/56/108/124 bytes), pixel offset, color masks, ICC profile (V5 only) | No EXIF/IPTC/XMP; ICC (V5); resolution (DIB fields); color space (V4/V5) | Not implemented | Not implemented | Two-pass: read header to determine variant, copy pixel data by offset; ICC via V5 fields; requires offset updates for modifications | Medium |
| Classic TIFF | IFDs, entries with value/offset rules, SubIFDs, EXIF/GPS/IPTC/XMP/ICC tags, strips/tiles, multi-page | EXIF (ExifIFD), GPS (GPSIFD), IPTC (tag 33723), XMP (tag 700), ICC (tag 34675); also ColorMap, SubIFDs | Not implemented | Not implemented | Two-pass: traverse IFD chain reading entries; copy values inline or by offset; handle SubIFD pointers; preserve IFD ordering; requires offset relocation for modifications | Medium-High |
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
| GIF89a Specification *Graphics Interchange Format (sm), Version 89a* (31 July 1990) | Specification-confirmed: §§ 4 (color tables), 5 (block sizes), 7 (Header), 8 (Logical Screen Descriptor), 10 (Global Color Table), 11 (Image Descriptor), 22 (Image Data), 23 (Graphic Control Extension), 24 (Comment Extension), 25 (Plain Text Extension), 26 (Application Extension), 27 (Trailer), A (Quick Reference), B (Grammar), D (Conventions), E (Interlaced Images), F (LZW Compression) |
| Google *Wuffs* GIF decoder (decode_gif.wuffs) | Library-confirmed: NETSCAPE2.0 loop count recognition and interpretation |
| Microsoft Windows SDK: *Bitmap Image Formats* (latest) | Specification-confirmed: BITMAPINFOHEADER (40 bytes), BITMAPV4INFOHEADER (108 bytes), BITMAPV5INFOHEADER (124 bytes) |
| Historical BMP Extensions (V2/V3) | Not specification-confirmed (historical Microsoft extensions, biSize=40 with 52/56-byte total) |
| TIFF Revision 6.0 (Adobe) | Specification-confirmed: §§ 2 (File Header, IFD Entry), 4-8 (Image Types), 9 (Compression), 15 (Tiled Images) |
| BigTIFF Specification (Adobe) | Needs verification: exact document |
| WebP Community Specification (Google) | Needs verification: version |
| OpenCV BMP I/O Library | Library-confirmed: BMP format support; ICC profile handling **requires specific version verification** |
| AOMedia AV1 Image File Format (AVIF) | Needs verification: specification document |
| ISO Base Media File Format (ISO/IEC 14496-12) | Needs verification: version and clause |
| CIPA DC-008-Translation-2019-E: *Exchangeable image file format for digital still cameras: Exif Version 2.32* | Reference: eXIf payload structure |
| ISO/IEC 15948: *PNG Specification* (2003) | See also W3C Recommendation 2025; do not conflate editions |
| ISO 16684-1:2019: *Graphic technology — Extensible Metadata Platform (XMP) — Part 1: Data model, serialization and core properties* | Reference: XMP data model and serialization; PNG-specific embedding in §11.3.3 |
| BCP 47 (RFC 5646): *Tags for Identifying Languages* | Reference: iTXt language tag format |

---

*Document created as part of task R00: Research document scaffold and inventory.*