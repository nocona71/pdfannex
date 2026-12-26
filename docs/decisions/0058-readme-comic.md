# 0058: Explain pdfannex with a README comic

## Context

The README explains annex inputs and resolver locking in prose. A visual summary
can show the path from varied PDF sources to a reproducible document.

## Decision

Use the existing three-panel comic after the README's product summary, with the
tagline "pdfannex — All your annexes. Under control." beneath it. Keep the image
as a tracked local asset at `docs/images/annexo-pdf-sources.png`.

## Consequences

The README now depends on the local image asset. The comic is illustrative; the
specification remains the source of truth for package behavior.
