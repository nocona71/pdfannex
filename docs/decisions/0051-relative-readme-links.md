# 0051 Relative links in the README

## Context

The README ships in the CTAN and TDS archives, which lack `docs/` and `spec/`,
so it linked to repository files with absolute URLs. Those are noisy and always
point to `main`, even when browsing another branch.

## Decision

Use relative links in the repository. `scripts/run-l3build` rewrites them to
absolute URLs in the copy that goes into the archives.

## Consequences

Build release archives with `make package`, not with `l3build ctan` directly.
