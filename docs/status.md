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

- first CTAN submission;
- the MCP bridge spike named in `spec/13` and `spec/15`;
- `spec/` still describes a `.loa` file, but the list of annexes is built from
  `.aux` (decision 0007);
- several files with different `nup` values do not share sheets.
