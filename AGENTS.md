# Instructions for Coding Agents

This repository is ntparser. The Python implementation is a temporary behavioural
reference during the Rust migration, not a permanent second implementation.
Once a Python module has been fully ported to Rust and validated, remove the
obsolete Python module and its unused dependencies from the active repository.
Do not keep duplicate legacy code or partial leftovers merely for reference:
the final legacy source is preserved in the stable release archive. Do not
delete a module just because a Rust skeleton exists; require complete
behavioural coverage and verify that no remaining component depends on it.
Do not assume that the current Rust manifest, dependencies, CI workflows, or
copied Freecamp material form a working ntparser implementation.

## Before starting

1. Read CONTRIBUTING.md.
2. Read README.md and the relevant architecture documents under docs/.
3. Inspect the current branch, working tree, recent commits, and target branch.
4. Inspect the corresponding Python implementation before porting behaviour.
   Preserve observable behaviour unless a change is explicitly intended.
5. When a module is fully ported and verified, remove that Python module, its
   obsolete callers and dependencies from the active tree in the same focused
   migration change. Keep only not-yet-migrated Python modules. Do not create
   an in-repository legacy archive unless there is a concrete maintenance or
   legal reason; the last stable release preserves the legacy source.
6. Treat ntanalyzer.py as out of the initial migration scope, but keep its
   planned future integration as ntparser's own audio-quality subsystem in
   mind. Retain it only until its native replacement is complete and verified.

## Architecture constraints

- The GUI and CLI are separate build targets. Do not try to turn a windowed
  executable into a console application with AttachConsole, AllocConsole, or
  equivalent runtime subsystem tricks.
- Keep the GUI responsive. Long-running work must execute outside the UI thread
  and report structured events to the interface.
- Keep task liveness separate from numeric progress. A timeout or missed
  heartbeat is a diagnostic condition, not proof that a worker has stopped.
  Never publish a terminal task state while that worker can still mutate files.
- Cancellation is cooperative unless an operation is isolated in a process
  that can safely be terminated. Do not pretend that arbitrary threads can be
  forcibly and safely killed.
- File ownership is per destination file, not a global filesystem lock.
  Independent files and independent mechanisms may run concurrently. One
  logical operation must own the complete update of a destination file and
  finalize it atomically; do not split successive writes to the same file
  among unrelated tasks.
- Large files must be processed with bounded memory. For JPEG metadata
  replacement, write the new header and stream the unchanged tail from the
  original file in chunks.
- Keep module data ports (IN, OUT, AUX) separate from task-control and
  telemetry channels.
- Preserve existing project JSON compatibility, including the
  NTPARSER-STRUCTURE marker, ztx payload encoding, and the lock semantics of
  parsed.
- Study and preserve the defaults.py parameter automaton and the
  configuration validation, integrity, backup, and rotation behavior before
  replacing them.
- The metadata subsystem is a Rust implementation of the required Exiv2
  functionality, not a runtime dependency on Python, pyexiv2, or Exiv2.
- Do not select a GUI framework merely because another project uses it.
  Implement and compare focused prototypes before making that decision.

## Working rules

- Keep each change focused and preserve unrelated work.
- Do not invent crate boundaries, dependencies, module APIs, or schema changes
  before the relevant design and prototype work.
- Add regression tests for preserved Python behavior and tests for new Rust
  contracts.
- Keep planned behavior clearly labelled as planned until implemented.
- Update the changelog for user-visible application changes, not for
  documentation-only or internal changes.
- Do not spend time repairing placeholder CI or release workflows before the
  Rust application has a real build and test structure.
- Do not add agent/model credits or alter human authorship metadata unless the
  maintainer explicitly requests it.

## Git and delivery

- Work on a task branch. Do not commit directly to master.
- Preserve existing work; do not reset or force-push.
- Do not merge a pull request or publish a release unless explicitly requested.
- Report the exact commit and the checks actually run. Never describe an
  unrun, skipped, pending, or unavailable check as successful.
