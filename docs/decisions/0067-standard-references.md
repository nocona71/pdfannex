# 0067 Standard references to annex labels

## Context

`\ref` and `\pageref` printed `??` for the `label` of an annex (issue #106).
Writing a `\newlabel`, as `\label` does, clashes with a `\label` of the same name
in the document: LaTeX warns, and `\ref` can change from the section to the annex.

## Decision

pdfannex keeps its own `.aux` entries. At the beginning of the document it
defines `\r@<label>` from them if the document has no such label. `\ref`,
`\pageref`, `\nameref` and `\autoref` then work with annexes. A name used twice
keeps its meaning in the document, and the log mentions it.

`cleveref` keeps its own records and is not supported.

## Consequences

Documents that use a name twice compile as before. The title is written to the
`.aux` file under a new command, so files from older versions can still be read.
`testfiles/test_ref.py` covers the commands, name clashes and an old `.aux` file.
