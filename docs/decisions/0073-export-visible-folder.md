# 0073 `export` copies locked PDFs to a visible folder

## Context

Overleaf skips uploaded names that start with a dot, so `.pdfannex/` is missing
there and a project with fetched PDFs does not build (issue #91). Copying the PDFs
by hand also means editing the paths in `resolved.tex` and adding an `\input` line.

## Decision

`pdfannex export [folder]` copies the PDFs of the current resolution map to
`annexes/` and writes `annexes/pdfannex-resolved.tex`. The package reads this file if
`.pdfannex/resolved.tex` does not exist, so the document does not change and local
builds keep using the store.

- The map decides what is exported. The lock can contain sources that the document
  no longer uses, and the other documents of the directory.
- The command does not copy `pdfannex.sty` into the project, because that copy
  would take precedence over the installed package, also after an upgrade. It
  prints the paths instead.
- File names consist of the source and the start of the hash. They contain no
  query part of the source.
- Any other folder needs an `\input` line, which the command prints.

## Alternatives

- **A complete ZIP file of the project.** The CLI would have to guess which files
  belong to the project, and could pack private ones.
- **A visible artifact store for all projects.** This would change every existing
  project for the sake of one service.

## Consequences

The exported PDFs are copies. After `update`, the export has to be repeated.
