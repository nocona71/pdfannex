# 0069 Use the kernel's page counter

## Context

`pagination=continue` counted the pages already output with its own counter in
the `shipout/before` hook (decision 0009). This hook also runs for pages that are
then discarded with `\DiscardShipoutBox`, so the annex got a page number that was
too high. The review in issue #113 found this.

## Decision

Use `\ReadonlyShipoutCounter` of the LaTeX kernel. It counts only pages that are
in the output.

## Consequences

Page numbers change only in documents with discarded pages.
`testfiles/test_pagination.py` covers them.
