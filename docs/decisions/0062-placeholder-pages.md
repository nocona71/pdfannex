# 0062 Placeholder pages for unavailable PDFs

## Context

A remote PDF that could not be fetched failed the whole build (decision 0028):
when the server was down, the computer offline, a token expired, or a co-author
had no access. Issue #92.

## Decision

LaTeX puts a placeholder page in place of the annex. It has the annex number and
title, the reason and the source; the log gets a warning for each page and one
with their number. References, bookmarks and the list keep working.

- This is the default. `\pdfannexsetup{strict}` makes a missing PDF an error. It
  is a key and not a package option, because adapters load pdfannex themselves.
- `prepare` writes the resolver's error code to the resolution map and
  `pdfannex.sty` prints a fixed text for it. The resolver's message goes only to
  the terminal, since it can contain a server address and the document may be
  passed on.
- `prepare` locks the PDFs it can get and exits with status 3 if others are
  missing. Scripts that treat every non-zero status as a failure still work.
- `latexmk` tries again once per run.

Still errors: an invalid source, an invalid PDF, a checksum mismatch, a
malformed resolver response, a missing local file, and a failed `update`, which
changes nothing.

## Consequences

`latexmk` can report success for a document with placeholders. Use `strict` for
final versions and in CI. A placeholder has one page, so later page numbers can
change when the PDF arrives.
