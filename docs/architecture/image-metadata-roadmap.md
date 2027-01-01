# Image Metadata Container Work Roadmap

Repository: `usc-projects/ntparser`  
Working branch: `feat/project-core-foundation`

## Purpose

Replace the current image-metadata copying approach with format-aware container handling that uses bounded memory.

The implementation must not assume that every format can be edited by replacing a fixed prefix. Each format has its own container structure. A file can still be processed with bounded memory when the correct method requires seeking, multiple passes, offset relocation, or rebuilding through a temporary file.

This roadmap is deliberately split into small, independently reviewable tasks. **An agent must execute only the single task explicitly assigned to it. It must not continue to the next task automatically.**

## Principles and constraints

1. **Bounded memory:** production paths must not load an entire image into a `Vec<u8>`. Use fixed-size buffers and copy large payloads in chunks.
2. **Streaming does not mean one pass:** `Read + Seek`, multiple passes, temporary output files, checksum recalculation, and offset relocation are valid approaches.
3. **Preserve image data:** when metadata changes do not require image recompression, preserve compressed/pixel payload bytes unchanged wherever the format permits it.
4. **Preserve unknown data:** retain unrecognized chunks, extensions, tags, and properties unless the format specification requires otherwise.
5. **Separate layers:** distinguish container structure from EXIF, IPTC, XMP, and ICC data encoding. Do not assume every format standardizes every metadata family.
6. **Evidence before conclusions:** distinguish specification-confirmed behaviour, library implementation, experimental verification, and unverified assumptions.
7. **Small changes:** one task, one clear outcome, focused tests or evidence, and one separate commit. No unrelated refactoring.
8. **Safe file replacement:** future writers must build output separately and replace the destination only after successful completion. Never leave a partially rewritten destination.
9. **Scope protection:** do not modify any `AGENTS.md`, CI workflow, version file, Python implementation, or unrelated subsystem unless a later task explicitly requires it.
10. Preserve pre-existing local changes, including untracked files. Do not reset, clean, or overwrite them.

## Baseline notes

The following observations describe the branch snapshot reviewed for this roadmap (PR #2, commit `db78ba9`). Reinspect the current branch before implementing each task; do not assume the code is unchanged.

- The current JPEG parser owns `Cursor<Vec<u8>>` and its generic constructor reads the complete input with `read_to_end()`.
- The parser has a nominal 64 KiB header-size field, but it is not an effective limit. The 64 KiB value is an intentional legacy buffer capacity and must not become a cumulative header-size limit.
- The current standalone-marker classification does not include TEM.
- The parser's segment-end validation and reported SOS boundary use inconsistent offset calculations.
- Legacy Python supports `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.tif`, `.tiff`, `.webp`, and `.avif`. The Rust `ImageFormat` inventory did not include AVIF at the reviewed snapshot.
- Legacy `tools/transmeta.py` handles JPEG using a 65,536-byte prefix and chunked tail copy. Non-JPEG formats use whole-file `read_bytes()` / `write_bytes()`. The latter is an implementation choice; it is not evidence that those formats require whole-file buffering.
- The JPEG 64 KiB capacity is intentional: 32 KiB was sufficient for the tested files, with 64 KiB retained as a deliberate 2× safety margin. It is not a maximum header size.

## Work sequence

### Track A — Make the JPEG parser reliable

These tasks are code changes. Complete and review each task before starting the next.

| ID | Task | Scope and completion gate |
|---|---|---|
| **J01** | Generic bounded-I/O reader | Make `JpegParser` operate on its supplied `Read + Seek` reader without copying the file into memory. Keep `from_bytes()` as a convenience wrapper. Prove with a counting reader and a large entropy tail that parsing does not read beyond the first SOS segment. Do not broaden this task into a full marker-grammar rewrite. |
| **J02** | Marker grammar and offsets | Correct marker traversal: fill bytes, standalone SOI/EOI/TEM/RST markers, length-bearing markers, unknown markers, and the documented marker-offset convention. Make all segment-end calculations consistent and checked. Add focused exact-offset tests. |
| **J03** | Truncation and error semantics | Distinguish malformed structure, truncated input, invalid lengths, I/O failures, and missing SOS. Ensure unexpected EOF is reported as truncation. Add focused negative tests without weakening existing assertions. |
| **J04** | JPEG parser regression audit | Review the parser and its complete test matrix against the JPEG requirements. Fix only parser/test defects. Run the required workspace checks, report actual results, and commit the final parser state. No JPEG writer in this task. |

**J01–J04 gate:** all parser tests and the project validation commands must pass before any writer work begins.

### Track B — Research container formats one at a time

Research tasks are documentation-only. Each task adds its findings to the shared report:

`docs/architecture/image-container-metadata-research.md`

Do not implement writers, change metadata structures, or add dependencies during this track.

| ID | Task | Required focus |
|---|---|---|
| **R00** | Research document scaffold and inventory | Create the report skeleton, record the legacy extension list and current Rust-format inventory, and establish evidence labels and a reference section. Explicitly record the AVIF compatibility discrepancy. |
| **R01** | PNG container research | Sequential chunks, critical/ancillary ordering, IDAT sequence, CRC, eXIf, ICC, text and XMP conventions; determine which data can be copied unchanged. |
| **R02** | GIF container research | Logical screen, tables, image blocks, extension records, sub-block termination, comments/application extensions, animation and metadata scope. |
| **R03** | BMP container research | DIB header variants, pixel offset, masks/palettes, V4/V5 fields, ICC profile offsets and placement, plus actual non-ICC metadata conventions. |
| **R04** | Classic TIFF research | IFDs, entries, inline values and offsets, next-IFD/SubIFD links, EXIF/GPS, IPTC/XMP/ICC tags, strips/tiles, multipage files and relocation implications. |
| **R05** | BigTIFF research | BigTIFF version, wider counts/offsets/lengths and the exact differences a writer must handle. Do not assume classic TIFF support covers BigTIFF. |
| **R06** | WebP container research | RIFF chunks, lengths, padding, VP8X feature flags, image/animation chunks, ICCP/EXIF/XMP, ordering and unknown-chunk preservation. |
| **R07** | AVIF container research | ISOBMFF/HEIF boxes and item model, iloc extents/construction methods, metadata items, mdat/idat, primary/auxiliary images and relocation implications. No AVIF implementation. |
| **R08** | Exiv2/PyExiv2 capability audit | For each format and metadata family, distinguish read support, write support, in-memory behaviour, container rebuilding and payload preservation. Use the actual upstream version/source where possible. |
| **R09** | Cross-format synthesis | Complete the comparison matrix, classify each format by implementation complexity, identify confirmed versus unverified claims, and recommend a justified implementation order. |

Each research task must cover only its named format or subject. It must cite primary specifications or upstream implementation sources and label claims as specification-confirmed, library-confirmed, experimentally verified, or not yet verified.

### Track C — Design before implementing writers

Do not start this track until Track B is complete and reviewed.

| ID | Task | Scope and completion gate |
|---|---|---|
| **D01** | Streaming container-writer design | Define the shared I/O and safe-replacement principles without forcing every format into one parser/writer abstraction. Specify bounded buffers, temporary-file handling, multi-pass processing, checksums, offset relocation, unknown-data preservation and failure recovery. No format writer implementation. |
| **D02** | Format implementation plan | Select the first writer based on the research evidence. Define its supported variants, metadata families, explicit exclusions, test fixtures and byte-preservation guarantees. Do not schedule every format as if their complexity were equal. |

### Track D — Implement writers incrementally

This track is intentionally not pre-specified as one large implementation task. After D02, create one task per chosen format and, where needed, one task per major container variant.

Every writer task must define:
- exact supported container variants and metadata families;
- bounded-memory read/write strategy;
- all length, checksum, flag, index and offset updates;
- preservation rules for image payload and unknown data;
- malformed-input and interruption behaviour;
- unit/integration tests with representative fixtures;
- validation commands and a separate commit.

Do not combine multiple format writers in one agent task. Do not integrate all metadata families at once unless the format's design and tests justify that scope.

## Per-task execution protocol

For every assigned task:

1. Re-read the relevant current source and documentation; treat the roadmap as sequencing guidance, not a substitute for inspecting the branch.
2. State the exact files expected to change before editing.
3. Implement only the assigned task and its focused tests/documentation.
4. Run the validations specified for that task and report command output/results accurately.
5. Review the diff for accidental changes, especially unrelated files and pre-existing user changes.
6. Commit the task separately. Do not amend commits, force-push, or rewrite history.
7. Stop and report. Wait for review and a new task assignment.

If the task reveals a prerequisite or contradiction, stop and report the finding instead of silently expanding scope.

## Immediate next task

**Assign R00: Research document scaffold and inventory.**

J01–J04 are complete. R00 is now the active task. R01 follows only after R00 review.

Do not assign any other task in the same agent request.

## Out of scope until explicitly scheduled

- JPEG metadata writer or head-transplant implementation.
- Any non-JPEG writer.
- Changes to `metadata::copy_metadata()` or metadata transaction behaviour.
- New format support in Rust, including AVIF.
- Python implementation changes or Python retirement.
- Dependency additions, version/changelog changes, CI fixes, or AGENTS changes.
- GUI, CLI, or unrelated project refactoring.
