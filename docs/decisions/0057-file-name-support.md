# 0057: Include a file name or refuse it by name

## Context

Issue #6: several names failed with TeX errors or a misleading "File not found"
when passed to `pdfpages` (comma, leading `|` or space, `~` on XeTeX, no
extension, double quote, characters beyond the BMP on XeTeX).

## Decision

The package adapts only the path handed to `pdfpages` for unresolved sources:
`./` before a leading `|` or space, and letter-category commas, which `pdfpages`
does not split at. Source keys and lock files are unchanged. Names that cannot
work get a `pdfannex` error that says what to do. The supported set is listed in
`spec/02-pdf-core-and-latex-api.md` and tested by `testfiles/test_filenames.py`.

## Consequences

Locked sources accept more names than plain ones, because the stored artifact
has a harmless name. The comma handling relies on how `pdfpages` splits its
file list; the test catches a change there.
