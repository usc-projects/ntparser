# Instructions for Coding Agents

This file contains instructions specifically for automated coding agents.
Project-wide principles, contribution rules, verification commands, versioning,
and changelog policy are defined in `CONTRIBUTING.md`. Follow that document;
do not duplicate or redefine its rules here.

## Before starting work

1. Read `CONTRIBUTING.md` before making changes.
2. Read `README.md` to understand the product and its documented behaviour.
3. Read only the documentation pages relevant to the assigned task.
4. Inspect the repository state: current branch, working-tree changes, recent
   commits, configured remotes, and the pull request target when applicable.
   Do not guess branch or remote names.
5. Preserve all pre-existing work. Do not discard, overwrite, reset, or reformat
   unrelated changes.

## Protect user-owned files and changes

Treat every pre-existing change in the working copy as user-owned unless there
is clear, independently verifiable evidence that the affected file is corrupt.
A change does not become disposable merely because it is uncommitted, untracked,
ignored by Git, absent from the repository history, unfamiliar, or impossible
to attribute to a commit. Git records project history; it is not permission to
overwrite the user's current working state.

Before editing, replacing, moving, or deleting files, inspect the working tree
and the relevant file contents. Include untracked files in the inspection; do
not assume git status reveals ignored files. Never run destructive cleanup or
synchronisation commands when they could discard pre-existing local changes.
Do not overwrite a file from the repository copy just to make the working tree
match Git. In particular, do not use git clean, git reset --hard, git restore,
git checkout --, blanket formatters, or generated-file rebuilds on paths that
may contain user changes.

When a task conflicts with a pre-existing local change, preserve the local
content and work around it. If that is not possible, stop and ask the user
rather than deciding which version to keep. Unknown provenance is not evidence
of corruption. Even when corruption is demonstrated, preserve a byte-for-byte
backup and do not replace or delete the file without explicit authorization.

## While working

- Keep changes within the requested scope. Do not introduce unrelated
  refactoring, dependencies, features, or documentation changes.
- Follow the shared project principles and policies in `CONTRIBUTING.md`.
- Add or update tests for changed behaviour. Keep regression tests for defects
  that have been fixed.
- Update `CHANGELOG.md` and version metadata only as required by the task and
  exactly as specified in `CONTRIBUTING.md`. Do not invent a separate
  versioning or changelog convention.
- Keep `README.md` user-facing. Do not put agent instructions, private
  environment details, internal workflow notes, or development policy there.
- Do not add an agent or model's name to authorship credits, contributor lists,
  package metadata, or program information unless the maintainer explicitly
  requests it. Do not alter existing authorship credits without that request.

## Git and release boundaries

- Work on the task branch or existing pull-request branch specified for the
  task. Do not redirect changes to `master`.
- Verify the actual remote and branch before pushing; never infer them from
  their names or from the machine being used.
- Do not force-push, merge a pull request, create a release tag, or publish a
  release unless the maintainer explicitly requests that action.

## Verification and handoff

- Run the applicable local checks listed in `CONTRIBUTING.md`.
- Inspect GitHub Actions for the exact final commit being reported.
- A skipped, cancelled, pending, or missing check is not a successful check.
  Report each platform's result accurately.
- In the final report, state what changed, the final commit SHA, the checks
  actually run and their results, and anything that remains unverified.
