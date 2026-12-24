# 0053 Defer the CTAN submission

## Context

The release tooling builds CTAN archives, but the project is still young.

## Decision

Do not submit pdfannex to CTAN for now. It matures on GitHub first and is
distributed through GitHub releases.

## Consequences

CTAN archives are still built and tested with each release. A later decision
must supersede this one before the first submission (see decision 0042).
