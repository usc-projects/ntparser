# Contributing to ntparser

ntparser is a professional suite for collecting, inspecting, transforming and
organizing release material. The current Python implementation is the
behavioral reference while the native Rust application is developed.

## Project principles

- **Native Rust target.** The Rust application must not require Python or a
  Python runtime. Avoid external runtime dependencies when a suitable native
  implementation is practical.
- **Preserve useful behavior.** Port existing functionality deliberately.
  Do not carry forward weak algorithms or accidental implementation details
  merely because they exist in Python.
- **Responsive interface.** The GUI must never wait synchronously for
  long-running processing, network activity or file operations.
- **Observable tasks.** A task reports its current stage and operation,
  heartbeat/liveness, optional numeric progress, cancellation state and
  structured result or error.
- **File-level atomicity.** Independent files may be processed concurrently.
  Each destination file has one logical owner for its complete update, normally
  through a temporary file followed by atomic replacement. Do not split a
  multi-step update of one file between unrelated tasks.
- **Bounded memory.** Process large files as streams or chunks whenever full
  buffering does not materially improve correctness or speed.
- **Project compatibility.** Existing JSON project files remain first-class,
  editable user documents. Do not replace them with a database without a
  demonstrated need.
- **Deterministic foundations.** File discovery, parsing, validation,
  conversion, metadata handling and workflow control should be deterministic.
  Keep module responsibilities explicit.

## Architecture decisions

The current decisions and open implementation questions are documented in:

- docs/architecture/overview.md
- docs/architecture/task-execution.md
- docs/architecture/project-format.md

These documents describe target behavior. They do not imply that the Rust
implementation or GUI framework already exists.

### GUI and CLI

GUI and CLI are separate build targets. Do not use Windows console attachment
or allocation tricks to make one windowed binary behave as both. Select the GUI
framework only after prototypes have been compared for docking, detachable
panels, multiple monitors, graph editing and the intended professional
workflow.

### Modules and tasks

Modules communicate through typed data ports named IN, OUT and AUX.
Task lifecycle, heartbeat, progress, cancellation and errors belong to a
separate control/telemetry plane.

### Filesystem operations

Parallel writes to different files are allowed and should use a bounded worker
pool. A task that updates one destination must prepare the required data,
write a complete temporary result, and finalize it as one logical operation.
A failed or cancelled write must not expose a half-written destination.
Metadata replacement must preserve the original until the replacement is
complete. JPEG processing must stream the unchanged tail in chunks.

### Existing data and settings

- Keep the existing structure JSON format and the meaning of parsed.
- Preserve the ztx Base64/Zlib/UTF-8 document encoding.
- Port the UAO parameter-class automaton rather than replacing it with a
  plain collection of unrelated default values.
- Preserve configuration validation, recovery from backup, backup creation
  before changed settings are written, and safe log rotation.

### Metadata, images and audio

- Implement the required EXIF, IPTC, XMP and ICC functionality in Rust, using
  Exiv2 as the reference for behavior and format handling. Do not link the
  old Python wrapper as a runtime component.
- Evaluate image decoders, encoders, colour management and resampling against
  representative files. Preserve successful monochrome and alpha-utility
  checks. Do not port the current automatic filter heuristics without evidence
  that they improve output quality.
- Keep audio analysis out of the initial migration core, but design it as a
  future native ntparser subsystem that replaces external audio-check logs
  with spectral quality assessment.

## Repository structure and workflow

Do not assume that the current Cargo workspace or its dependency list is a
valid starting point: the existing manifest refers to missing crate
directories and contains copied project metadata. Establish the actual crate
layout as part of implementation, keeping each crate justified by a clear
responsibility.

The existing GitHub/GitLab workflows are not the project delivery baseline.
The earlier Python release process used PyBuilder. Build, test and release
automation should be designed around the real Rust targets after those targets
exist; workflow cleanup is not a prerequisite for core implementation.

For code changes:

1. Inspect the old implementation and document the behavior to preserve.
2. Implement one coherent component at a time.
3. Add focused unit, integration and regression tests.
4. Run formatting, tests and applicable builds locally.
5. Review the diff for scope, compatibility and accidental dependencies.
6. Report exactly which checks ran and which remain unavailable.

## Versioning

Use the established four-component format:

MAJOR.MINOR.REVISION.BUILD

The Rust migration must follow the same versioning rules used by the related
projects; do not create a separate ntparser scheme.

- MAJOR changes deliberately and resets MINOR and REVISION to zero.
- MINOR advances for significant user-facing functionality and resets
  REVISION to zero.
- REVISION advances for ordinary application-code changes.
- MINOR and REVISION carry at 99.
- BUILD increases with ordinary code and feature changes and never resets.
  A deliberate manual major bump preserves the current build counter.

For the Rust application, the full version belongs in the top-level VERSION
file; Cargo's package version contains the first three components. The shared
version helper/build tooling should implement the rules and keep binary
metadata, CLI output, manifests and release notes consistent. The lowercase
version file remains for the legacy Python build until that implementation is
retired.

Documentation-only changes do not advance the application version. Preserve
historical version entries and tags.

## Documentation and changelog

- Keep project and repository policy in this guide. Reserve `AGENTS.md` for
  general automated-agent instructions that apply independently of ntparser;
  do not put project-specific architecture, implementation, workflow,
  versioning or release rules there.
- Put architecture and implementation documentation under docs/architecture/.
- Keep conceptual architecture documentation in Russian, matching the
  project's working language; user-facing docs may use Russian as well.
- Label proposals and planned behavior clearly. Do not describe plans as
  implemented features.
- Preserve the established historical changelog format. Add entries for
  user-visible behavior changes when the application code changes; no entry is
  required for documentation-only work.

## Local working-copy preservation

The general agent rule in [AGENTS.md](AGENTS.md) protects user-owned local
changes, including uncommitted, untracked and ignored files. Project work must
follow it: do not restore, regenerate, replace, clean or delete pre-existing
local content merely because Git does not contain it. Preserve unknown changes
and ask before any operation that could discard them.
