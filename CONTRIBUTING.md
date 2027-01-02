# Contributing to ntparser

Thanks for your interest in ntparser. Contributions from human developers and
AI agents are welcome.

## Project overview

ntparser collects, analyses and prepares local music-release and discography
materials. The repository contains an established Python application and an
ongoing migration to a native Rust implementation.

The Python implementation is the behavioural reference during migration. New
native application functionality belongs in Rust; the delivered Rust
application must not require Python or a Python runtime.

The current Cargo workspace contains:

- `crates/core` — shared Rust logic, project data, parameter definitions and
  configuration handling.
- `crates/cli` — the separate `ntparser-cli` executable and command-line
  interface.

A native GUI target is planned but has not yet been added to the workspace.
When implemented, it must remain a separate build target from the CLI.

## Legacy Python retirement policy

Python source is retained only as a temporary behavioural reference during the
migration. The active repository must not become a permanent dual
implementation.

Retire each legacy module independently, but only after all of its required
behaviour has been implemented in Rust and covered by regression tests against
representative legacy inputs and outputs. Before deletion, migrate or remove
all callers, imports, build hooks and dependencies that refer to that module.
Confirm that no remaining Python component depends on it.

Once those conditions are met, delete the obsolete Python module and its
Python-only dependencies from the active repository in the same focused
change. Do not leave old and new implementations side by side, and do not
create an in-repository archive by default: the final legacy source is preserved
in the last stable release. Keep modules that have not yet been migrated,
including the standalone audio analyser, until their own native replacements
are complete and verified.

The lowercase `version` file belongs to the legacy Python build. Keep it only
while that build remains active; remove it when the Python application and its
remaining build path are fully retired.

## Shared project principles

- **Rust-native application.** Do not introduce a Python runtime or a Python
  wrapper as a dependency of the delivered native application. Prefer
  established Rust libraries where they meet the requirements.
- **Preserve behaviour deliberately.** Inspect the legacy implementation and
  its real inputs and outputs. Preserve useful, relied-upon behaviour, but do
  not reproduce weak algorithms, accidental bugs or arbitrary implementation
  details just because they exist in Python.
- **Deterministic foundations.** If a result can be established reliably by
  ordinary code, establish it deterministically. File discovery, parsing,
  validation, calculations, freshness checks, format conversion, provenance,
  budgets and workflow control must not depend on AI.
- **Separation of concerns.** Keep project data, metadata, image processing,
  audio analysis, network services, task execution, CLI and GUI responsibilities
  behind explicit interfaces.
- **Responsive interface.** Never block the GUI thread with network requests,
  parsing, image processing, database work or long-running file operations.
- **Observable tasks.** Every active task must expose its stage and current
  operation, liveness heartbeat, optional numeric progress, cancellation
  status and structured result or error.
- **Bounded concurrency.** Parallelise independent work where it helps, but
  bound worker counts and resource use. Do not introduce a global filesystem
  lock merely to simplify task coordination.
- **File-level atomicity.** Each destination file has one logical owner for its
  complete update. Prepare the full replacement in a temporary file and
  finalize it atomically where the platform permits. Independent destinations
  may be processed concurrently.
- **Bounded memory.** Stream large media and metadata payloads in chunks when
  full buffering does not materially improve correctness or performance.
- **Project compatibility.** Existing JSON project files are first-class,
  editable user documents. Do not replace the canonical project format with a
  database without a demonstrated requirement.
- **Verifiable behaviour.** Add focused unit, integration and regression tests
  for bug fixes and changes to persistent formats or observable behaviour.

## Architecture decisions

The current decisions and open implementation questions are documented in:

- [Rust architecture](docs/architecture/overview.md)
- [Task execution](docs/architecture/task-execution.md)
- [Project format](docs/architecture/project-format.md)
- [Legacy behaviour inventory](docs/architecture/python-behavior-inventory.md)

These pages describe the intended architecture as well as implemented
components. They must clearly distinguish the two.

### GUI and CLI

GUI and CLI are separate build targets. Do not use Windows `AttachConsole`,
`AllocConsole` or equivalent runtime tricks to make one windowed binary behave
as both a GUI and a CLI application.

The CLI is the first native executable target. Select a GUI framework only
after prototypes have been compared against the actual application needs:
docking, detachable panels across multiple monitors, responsive graph editing,
typed module connections and a possible rack-style workspace. Do not select a
framework merely because another project uses it.

### Modules and tasks

Processing modules are independent units. They communicate through typed data
ports named `IN`, `OUT` and `AUX`; they are not restricted to a single
linear pipeline.

Task control is a separate plane. The task supervisor and task context report
liveness, current stage, optional progress, cancellation requests and terminal
results. Heartbeats must not be confused with numeric progress.

A timeout means that the caller stopped waiting or that a liveness condition
was violated; it does not, by itself, prove that a worker has stopped. Do not
report a task as completed, failed or cancelled until the worker has actually
reached that terminal state. Use cooperative cancellation checkpoints for
threads. Use process isolation only when hard termination is genuinely
required.

### Filesystem operations

- Parallel writes to different destination files are allowed and encouraged
  where appropriate. Use a bounded worker pool.
- Each destination must have one logical owner for the complete update. Do not
  split a multi-step update of the same destination across unrelated tasks.
- A task may process multiple files in parallel, provided each file's update
  remains internally coherent.
- Keep the original destination intact while preparing a replacement. Write to
  a temporary file in a suitable location and replace the destination only
  after the new content is complete.
- On failure or cancellation, do not expose a partially written destination.
  Preserve or restore the original file.
- Account for source and destination paths that are identical. Do not truncate
  or remove a source before its replacement is safely prepared.
- For JPEG metadata operations, construct the replacement header and stream
  the unchanged image tail in chunks rather than loading the whole image into
  memory.

### Existing data and settings

- Keep the legacy project JSON format, including its
  `###NTPARSER-STRUCTURE###` first-line marker.
- Preserve the `ztx:` document encoding: Base64, Zlib and UTF-8.
- Treat `parsed = 1` as a protection against accidental reprocessing and
  overwriting, not as an ordinary informational flag. An explicit user override
  is required to bypass it.
- Merging a new scan must be non-destructive by default: add new releases,
  preserve existing data, do not delete entries merely because they were not
  found in the latest scan, and do not overwrite protected releases.
- Keep the editable project tree distinct from the physical filesystem. Moving
  a node in the project must not implicitly move the underlying files.
- Port the UAO parameter automaton, including defaults, allowed values,
  display labels and action metadata. Do not flatten it into an unrelated
  dictionary of default values.
- Preserve configuration validation, default injection, backup creation before
  changed settings are written, recovery from a valid backup and safe log
  rotation. Project files and application settings are separate documents
  with separate persistence rules.

### Metadata, images and audio

- Implement the required EXIF, IPTC, XMP and ICC functionality in Rust. Use
  Exiv2 as a behavioural and format reference; do not use the old Python
  wrapper as a runtime component. Preserve required notices and licence
  obligations when adapting source material.
- Evaluate image decoders, encoders, colour management and resampling against
  representative real files. Preserve validated monochrome and alpha-channel
  checks. Do not port experimental automatic resampling heuristics without
  evidence that they improve output quality.
- Keep the standalone legacy audio analyser out of the initial core migration.
  The long-term target is an optional native ntparser audio-analysis subsystem
  that can analyse FLAC data in chunks and produce high-resolution spectral
  assessments without first converting the entire source to WAV.


## Branding and visual assets

The canonical vector brand assets are:

- `assets/icons/ntparser.svg` — primary ntparser logo; use it in the README
  product header and other general application identity contexts.
- `assets/icons/ntparser-cli.svg` — key-mark variant for the CLI; use it in
  the README CLI section and CLI-specific presentation contexts.

The original `assets/icons/ntparser.png` and `assets/icons/launcher.png`
files are retained as source/reference assets. Do not remove, replace, rename,
redraw or silently omit the vector logos, source images or their README
placements. Branding changes require an explicit maintainer request. Do not
substitute generic icons or unrelated artwork. If a requested change requires
editing a logo, preserve the existing mark and update the vector source rather
than replacing it with a newly invented design.

## Documentation policy and style

- Public repository documentation, including `README.md`,
  `CONTRIBUTING.md`, `AGENTS.md` and GitHub/GitLab pages, is written in
  English.
- This guide is the authoritative source for ntparser-specific project
  rules. Reserve `AGENTS.md` for general automated-agent instructions that
  apply independently of ntparser; do not put project-specific architecture,
  migration, implementation, contribution, versioning or release policies
  there.
- Conceptual, architecture, implementation and protocol documentation under
  `docs/` is written in Russian unless a page is explicitly intended for an
  international audience.
- Documentation describes the current implementation. Mark planned work as
  planned; do not present proposals or historical plans as implemented
  behaviour.
- Use ATX headings (`#`, `##`, `###`) with a consistent hierarchy. Do not
  skip heading levels.
- Use hyphen bullets (`-`) for unordered lists and fenced code blocks with a
  language identifier where applicable.
- Wrap prose and list items for readable diffs, normally around 80–100
  characters. Keep long URLs, commands and protocol payloads intact when
  wrapping would make them harder to use.
- Use inline code for paths, commands, symbols, configuration keys and literal
  values.
- Use Markdown tables as Markdown. Do not wrap a Markdown table in HTML
  `<pre>` tags.
- Keep links relative inside the repository. When adding, moving or removing a
  documentation page, update the relevant index in `docs/README.md` or
  `README.md`.
- Keep contribution procedures and release policy in this file. Do not copy
  agent procedures or release-policy text into conceptual documentation.

## Getting started

A recent stable Rust toolchain that satisfies the `rust-version` in
`Cargo.toml` is required.

```sh
git clone https://github.com/usc-projects/ntparser.git
cd ntparser
cargo build --workspace --locked
cargo test --workspace --locked
```

The current workspace contains the core and CLI targets. The native GUI target
will be added separately when its framework and architecture have been
validated.

## Development and verification workflow

1. Identify the requested behaviour and inspect the relevant legacy
   implementation, Rust code and documentation.
2. Check the active branch and working tree. Preserve unrelated changes.
3. Make one coherent change at a time. When work depends on an open pull
   request, continue on its feature branch or create an explicitly stacked
   branch from it. Do not create independent sibling branches with overlapping
   changes and leave their integration ambiguous.
4. Add or update tests and documentation for the affected behaviour.
5. Run the applicable checks from the repository root:

   ```sh
   cargo fmt --all --check
   cargo clippy --workspace --all-targets --locked -- -D warnings
   cargo test --workspace --locked
   cargo build --release --workspace --locked
   ```

6. Review the complete diff for scope, compatibility, data loss, accidental
   dependencies and incorrect claims about unfinished functionality.
7. Verify the CLI and every affected build target. Once the GUI target exists,
   verify it separately from the CLI.
8. Open or update a pull request against the intended base branch. For a
   stacked pull request, state the parent branch and merge order explicitly.
9. Check results for the exact final commit. Report checks that ran, checks
   that failed, and checks that were unavailable. Never describe pending,
   skipped or unexecuted checks as successful.

These commands are the local verification baseline. Existing CI workflows may
be incomplete during the migration; their presence alone is not evidence that
all release targets are correctly built or tested.

## Contributor attribution

Every human contributor and every AI model whose work is included in the
project must be credited in the `## Authors` section of `README.md`. Add or
update the attribution in the same change, before the contribution is merged.
This applies to code, tests, documentation, translations, design and other
accepted project work.

Use the format already used in `README.md`: a concise role or contribution,
followed by an em dash and the contributor's name:

- **<Role or contribution>** — <Public author name>.
- **<Role or contribution>** — <Model name> (<Provider>) (for AI agents).

For AI-assisted contributions, identify the actual model that produced the
included work, not merely the IDE, agent framework or tool used to invoke it.
Use the model name and version, plus its provider when known; do not replace
that information with a generic label such as "AI agent". Human contributors
should use the public name they choose to be credited by.

Describe contributions accurately and specifically. Preserve existing
attributions; add a new entry for a distinct role rather than replacing or
removing earlier contributors. Contributors who share a role may be listed
together on one line when that remains clear.

## Changelog policy

`CHANGELOG.md` is the user-facing release history, not a development diary.
It follows the [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format.

- Do not create an `Unreleased` section. Record user-visible changes directly
  under the version stored in `VERSION`.
- The first version heading must match `VERSION` exactly and use this form:
  `## [MAJOR.MINOR.REVISION.BUILD] - YYYY-MM-DD`.
- Add a new version section at the top when the application version changes.
  Preserve all previous version identifiers, dates and historical entries.
- Use only these categories, and include a category only when it has entries:
  - `Added` — new user-facing functionality.
  - `Changed` — changes to existing user-facing behaviour or interface.
  - `Fixed` — user-visible bug fixes.
  - `Removed` — removed user-facing functionality.
  - `Security` — user-relevant security fixes or changes.
- Keep entries concise and user-facing. Each bullet describes one logical
  change and its observable effect.
- Include changes to functionality, behaviour, interface, compatibility,
  installation or documented usage.
- Exclude internal refactoring, tests, test counts, dependency maintenance,
  CI/workflow changes and agent activity unless they affect users.
- Do not add a bullet merely to report a version bump.
- Do not invent changes. Preserve historical release notes when translating
  or restructuring them; do not rewrite old version identifiers to retrofit
  later versioning rules.
- Keep the current version section complete and suitable for release notes.

Documentation-only and workflow-only changes do not need a changelog entry.

## Versioning

ntparser uses the established four-component format:

`MAJOR.MINOR.REVISION.BUILD`

- **MAJOR** has no fixed upper limit. Advance it for a deliberate major-version
  decision or when `MINOR` would overflow past 99. Reset `MINOR` and
  `REVISION` to 0.
- **MINOR** ranges from 0 to 99. Advance it for significant user-visible
  functionality, or when `REVISION` would overflow past 99. Reset
  `REVISION` to 0.
- **REVISION** ranges from 0 to 99. Advance it for an ordinary application-code
  change. When it would exceed 99, carry into `MINOR` and reset it to 0.
- **BUILD** is an ever-increasing counter. Ordinary code changes and feature
  bumps advance it by one; it never resets on a `MINOR` or automatic `MAJOR`
  carry. A deliberate manual major bump follows `Version::bump_major` and keeps
  the current build component. The version helper in
  `crates/core/src/version.rs` is the executable definition of these rules.

Examples:

| Change from | Change type | New version |
|---|---|---|
| `0.2.2.44` | Ordinary application-code change | `0.2.3.45` |
| `0.2.3.45` | Another ordinary application-code change | `0.2.4.46` |
| `0.2.4.46` | Significant user-visible feature | `0.3.0.47` |
| `0.2.99.99` | Ordinary change; revision carries | `0.3.0.100` |
| `0.99.5.100` | Feature change; minor carries | `1.0.0.101` |

Changes limited to documentation, tests or CI/workflow configuration do not
advance the application version. A repeated build or workflow rerun for the
same source does not advance it either.

Whenever the application version changes, keep these references synchronized:

- `VERSION` — full four-component version.
- `[workspace.package].version` in `Cargo.toml` — first three components.
- `Cargo.lock` — the `freecamp-core`, `freecamp-cli` and `freecamp`
  workspace package entries must all use the same first three components.
- `README.md` version badge — full four-component version.
- First version section in `CHANGELOG.md` — full four-component version.
- Git tag, when publishing — `v<VERSION>`.

After changing `[workspace.package].version`, refresh the lockfile from the
repository root with:

```powershell
cargo check --workspace
```

Run this command without `--locked` so Cargo can update the workspace package
entries in `Cargo.lock`. Inspect all three local package entries and commit
the resulting lockfile change. Do not leave this update to CI: each job starts
from a fresh checkout, so a lockfile corrected only in one job is not available
to the other jobs. Then verify the result with the normal `--locked` checks.

Package filename examples in `README.md` use the literal `<version>`
placeholder; they do not need to be edited for every release.

Preserve historical tags and version headings. Never retroactively change
versions associated with an existing release.

## Build and release process

A release must be built from the exact commit and version intended for
publication. The repository's workflow files are automation, not a substitute
for local validation or review.

- Run formatting, Clippy, tests and release builds for the current workspace.
- Once additional targets exist, build and verify each target independently.
  A failure in one optional package must not hide the result of another
  package.
- Confirm that the full version in `VERSION`, Cargo's three-component
  version, the changelog heading and the release tag agree.
- Inspect the generated binaries and release archives on each supported
  platform before publication.
- Do not create a release tag for documentation-only changes.
- Do not report a release as complete while a required build, test or package
  validation is pending or has failed.
- Do not treat a renamed or partially adapted workflow as proof that the
  native GUI, CLI or platform packages are implemented.

The final supported platforms, architectures, executable names and archive
formats must be documented here and in `README.md` once those release targets
have been implemented and validated.

## License

By contributing, you agree that your contributions are licensed under
GPL-3.0-or-later.


## Local working-copy preservation

The general agent rule in [AGENTS.md](AGENTS.md) protects user-owned local
changes, including uncommitted, untracked and ignored files. Project work must
follow it: do not restore, regenerate, replace, clean or delete pre-existing
local content merely because Git does not contain it. Preserve unknown changes
and ask before any operation that could discard them.
