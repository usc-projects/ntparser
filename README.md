<div align="center">

# ntparser

<img src="assets/icons/ntparser.svg" alt="ntparser logo" width="120">

**A native Rust application for collecting, analysing and preparing music-release and discography materials.**

![Version](https://img.shields.io/badge/version-0.13.0.185-blue.svg)
[![License: GPL v3 or later](https://img.shields.io/badge/License-GPLv3%2B-blue.svg)](LICENSE)

</div>

---

## Overview

ntparser scans local release folders, builds an editable representation of their
contents and prepares structured material for publication. It is designed for
single releases, multi-disc releases, collections and discographies.

The repository is being migrated from an established Python application to a
native Rust implementation. Python modules are temporary behavioural references,
not a permanent second implementation: each one is removed from the active tree
once its complete Rust replacement has been validated. The final legacy source
remains available in the last stable release archive. The native application is
intended to run without Python or a Python runtime.

## Features

The legacy application provides the following capabilities. They are part of
the migration scope; they are **not all available in the Rust implementation
yet**.

- **Release and collection discovery** — recursively scan directory trees,
  identify releases and preserve their hierarchy.
- **Audio metadata** — read audio tags, analyse CUE sheets and reconcile
  track, disc and release information.
- **Document recognition** — collect and classify rip logs, CUE sheets,
  verification reports, NFO files and other supporting text.
- **Artwork processing** — identify covers, scans, booklets, spectrograms and
  other images; inspect formats, colour modes, alpha channels and ICC profiles.
- **Image hosting workflow** — prepare images, upload them to supported hosts,
  preserve link ordering and reuse upload history to avoid unnecessary uploads.
- **Template-based BBCode** — generate release and collection descriptions from
  user-editable templates and metadata tags.
- **Metadata transfer** — the Transmeta utility transfers EXIF, IPTC and XMP
  metadata between images.
- **Editable project files** — save and reload the complete release tree,
  metadata, paths, image references and compressed text documents.

The Rust migration starts with the project-data layer and a separate CLI. Its
initial capabilities are described under [Status](#status).

## Status

The repository version is **0.13.0.185**. The last stable legacy Python
application is **0.12.0.182** (18 December 2026).

The initial Rust implementation currently provides:

- reading, validating and writing the legacy project JSON format, including
  its `###NTPARSER-STRUCTURE###` header;
- safe project summaries and non-destructive merging of newly scanned data;
- encoding and decoding `ztx:` payloads (Base64, Zlib and UTF-8);
- the UAO parameter schema, including defaults, allowed values, labels and
  interface-action descriptions;
- configuration default injection, radio-parameter validation and backup
  recovery;
- a standalone `ntparser-cli` target.

The current CLI supports project validation, project summaries, version output
and `ztx` decoding. Media parsing, image processing, metadata transfer,
uploading, BBCode generation and the native GUI remain migration work. Do not
interpret a feature in the Python reference application as proof that the
corresponding Rust feature is complete.

The long-term Rust design uses independent processing modules connected through
typed `IN`, `OUT` and `AUX` ports. Task execution and telemetry are separate
from the data-flow graph. GUI and CLI are separate build targets.

## Installation

There are no prebuilt native Rust release packages yet. Build the current
workspace from source with a recent Rust toolchain; the workspace declares its
minimum version in `Cargo.toml`.

```sh
git clone https://github.com/usc-projects/ntparser.git
cd ntparser
cargo build --workspace --locked
```

Run the test suite:

```sh
cargo test --workspace --locked
```

The current workspace builds the Rust core and CLI. It does not yet produce the
planned native GUI application.

## Linux compatibility

The native core and CLI are being developed in Rust, but a published operating
system and architecture support matrix has not yet been established. No Linux
binary package or glibc compatibility baseline is currently promised.

The legacy Python application has its own dependency and platform requirements.
Those requirements should not be inferred from the Rust workspace, or vice
versa. Platform support for each native release target will be documented only
after it has been built and tested on that target.

## Usage

### CLI

<img src="assets/icons/ntparser-cli.svg" alt="ntparser CLI key logo" width="72">

Run the CLI from the repository root:

```sh
cargo run -p ntparser-cli -- --version
cargo run -p ntparser-cli -- project validate path/to/project.json
cargo run -p ntparser-cli -- project summary path/to/project.json
cargo run -p ntparser-cli -- ztx decode '<ztx-payload>'
```

The CLI is a separate executable target. Its current command set is intentionally
small and does not imply that the full application pipeline has been ported.

### GUI

The native Rust GUI has not been implemented yet. The existing Python GUI is
retained in the repository as part of the legacy reference implementation; it
is not a Rust GUI target and is not a dependency of the native CLI.

## Documentation

- **[Documentation index (Russian)](docs/README.md)** — entry point to the
  project documentation.
- **[Rust architecture (Russian)](docs/architecture/overview.md)** — target
  architecture, module boundaries and design decisions.
- **[Task execution (Russian)](docs/architecture/task-execution.md)** —
  worker lifecycle, task state, cancellation and file-operation rules.
- **[Project format (Russian)](docs/architecture/project-format.md)** —
  project JSON structure, merge behaviour and configuration compatibility.
- **[Python behaviour inventory (Russian)](docs/architecture/python-behavior-inventory.md)**
  — inventory of the legacy implementation and migration requirements.
- **[Contributing](CONTRIBUTING.md)** — development, documentation, versioning
  and release policies.
- **[Agent instructions](AGENTS.md)** — general instructions for
  automated coding agents.

## License

ntparser is free software licensed under the **GNU General Public License
version 3.0 or later**. See [`LICENSE`](LICENSE).

When porting or adapting third-party implementation material, preserve the
applicable copyright notices, licence texts and provenance records. A
dependency's licence does not disappear because its source is incorporated
into this repository.

## Authors

- **Project concept, initial Python coding, country flags update** —
  Klorus X.
- **Python coding assistant** —
  Copilot (Microsoft).
- **Country flags list** —
  Pretender.
- **Rust product manager and maintainer** —
  Peter Sølvert.
- **Initial Rust migration foundation and repository documentation** —
  GPT-6 (OpenAI).
- **Rust coding and testing** —
  Laguna XS 2.1 (Poolside).

Contributors should be credited for accepted work in accordance with the
[contributor attribution policy](CONTRIBUTING.md#contributor-attribution).

## Icons

The repository includes two vector brand assets under `assets/icons/`:
`ntparser.svg` is the primary application logo and `ntparser-cli.svg` is the
key-mark variant for the CLI. Their original PNG source files are retained
alongside them. Preserve these assets and their README placements unless the
maintainer explicitly requests a branding change.

## Legal and responsible use

ntparser processes files and release material supplied by its user. The user
is responsible for having the right to access, modify, publish or upload that
material. Uploading files to an external image host is also subject to that
host's terms and applicable law.

ntparser does not grant rights to third-party recordings, artwork, text or
other material. The availability of a processing or upload feature must not be
treated as permission to use content without the required authorisation.

## Trademarks

Names of third-party software, formats, services and platforms mentioned in
this repository are used only to identify compatibility or functionality.
Their respective owners retain all trademark rights.

ntparser is an independent project and is not affiliated with, endorsed by or
sponsored by any third-party service or software vendor mentioned in its
documentation.
