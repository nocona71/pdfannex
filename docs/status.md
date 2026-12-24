# Status

## Implemented

- LaTeX package: inclusion, references, list of annexes, bookmarks, layouts,
  pagination and per-file n-up, tested on pdfLaTeX, LuaLaTeX and XeLaTeX.
- CLI: `init`, `prepare`, `update`, `status`, `verify` with a project-local
  SHA-256 store and Resolver Protocol 1.
- Releases: GitHub releases with CTAN and TDS archives and an install script.

Adapters live in their own repositories:
[pdfannex-docstore](https://github.com/nocona71/pdfannex-docstore) (reference)
and [pdfannex-paperless](https://github.com/nocona71/pdfannex-paperless).

## Open

Work is tracked in [GitHub issues](https://github.com/nocona71/pdfannex/issues).
Not covered by an issue:

- CTAN submission, deferred until the project has matured on GitHub (decision
  0053);
- several files with different `nup` values do not share sheets.
