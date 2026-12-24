# Contributing to pdfannex

## Setup

Open the repository in the devcontainer; it has the tools and runs `make check`
once. Its Docker access needs a Docker daemon on the host and grants the
container access to that daemon.

Without the devcontainer you need TeX Live with pdfLaTeX, LuaLaTeX, XeLaTeX,
`latexmk` and `l3build`, plus Python 3, Poppler (`pdfinfo`, `pdftotext`) and
`shellcheck`.

## Build and test

`make help` lists all targets. Before opening a pull request, run:

```bash
make check   # tests and smoke builds
make test    # l3build regression tests
make doc     # manual; fails on overfull boxes
```

CI also tests the built archives in a clean container and the CLI on Windows.

Look at the pages of any PDF you changed: nothing may stick out of the text
area.

## Layout

| Path | Content |
|---|---|
| `tex/` | The LaTeX package |
| `cli/` | The TeXLua command-line tool |
| `doc/` | The manual and its examples |
| `spec/` | The specification; start at `spec/index.md` |
| `testfiles/` | Python and l3build tests |
| `scripts/` | Build, check and install scripts |
| `docs/` | Guides and the decision log |

The reference resolver lives in
[pdfannex-docstore](https://github.com/nocona71/pdfannex-docstore), which tests
against this repository as a sibling checkout.

## Changes

- Branch from `main` and open a pull request.
- Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`,
  `fix:`, `docs:`, `test:`, `ci:`, `chore:`, `refactor:`).
- Record design and process decisions in
  [`docs/decisions/`](docs/decisions/README.md) and update its table.
- Do not edit version numbers or `CHANGELOG.md`; the release pull request does.

## Releases

Merging the Release Please pull request publishes a GitHub release and attaches
its files. pdfannex is currently not on CTAN and is not to be submitted for now
(decision 0053); the [CTAN release guide](docs/ctan-releases.md) is for later.
