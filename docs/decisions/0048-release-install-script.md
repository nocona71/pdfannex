# 0048 Ship the install script with each release

## Context

Installing took several commands. Piping a script from `main` into `bash` runs
unreviewed, possibly unreleased code.

## Decision

Attach `scripts/install-latest.sh` to each release and document download, read,
run. The script also adds a `pdfannex` launcher to `~/.local/bin`.

## Consequences

The script is tied to a release. Its downloads rely on HTTPS and GitHub; they
are not independently verified.
