# 0053 Distribute through GitHub releases

## Context

The release tooling builds CTAN archives with each release. pdfannex is not on
CTAN.

## Decision

Distribute pdfannex through GitHub releases only. Do not submit it to CTAN.

## Consequences

CTAN archives are still built and tested with each release. A later decision
must supersede this one before the first submission (see decision 0042).
