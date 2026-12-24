# 0045 Attach release assets automatically

## Context

The README installs pdfannex from `releases/latest/download`. Since decision
0043, release assets were only attached by a manual workflow run, so a new
latest release could lack them.

## Decision

Release Please calls `ctan-release.yml` when it creates a release. CTAN
submission stays manual. This partly supersedes decision 0043.

## Consequences

Each release gets its archives once the checks and build pass. The download
links fail until then, and stay failing if that job fails.
