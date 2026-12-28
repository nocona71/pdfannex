# Contributing to pdfannex

## Add a language

pdfannex prints the words "Annex" and "Annexes" in the language of the document.
Each language is one line in [`tex/pdfannex-words.def`](tex/pdfannex-words.def),
for example:

```latex
\pdfannexwords{italian}{Allegato}{Allegati}
```

The three parts are the name of the language in `babel`, the word for one annex
and the word for several. You need no TeX installation:

1. Open the file on GitHub and click the pencil ("Edit this file").
2. Copy a line, change the three parts, and keep the lines in alphabetical order.
3. Click "Commit changes" and follow the steps to open a pull request. The tests
   check the line.

You can also [open an issue](https://github.com/nocona71/pdfannex/issues/new/choose)
with the three parts. Corrections of existing words are welcome too.

## Setup

Open the repository in the devcontainer (see below). Without the devcontainer you need TeX Live, Python 3, Poppler and `shellcheck`.
Each `make` target first checks for what it needs and names anything missing;
the full list per target is in [`scripts/require-tools`](scripts/require-tools).

### Devcontainer

The devcontainer gives everyone the same Ubuntu 24.04 environment, with TeX Live
and the build, test and lint tools, so nothing has to be installed on the host.
It runs `make check` once after it is created.

- Shell history, the `gh` login, SSH keys, VS Code user data and Copilot chats
  and sessions are kept in named Docker volumes, so they survive a rebuild.
- It uses the host's Docker daemon (decision 0021). This needs a running daemon
  and gives the container effectively host-level privileges.
- After changing `.devcontainer/Dockerfile`, rebuild the container.

## Build and test

`make help` lists all targets. Before opening a pull request, run:

```bash
make check   # tests and smoke builds
make test    # l3build regression tests
make doc     # manual; fails on overfull boxes
```

The test files run in parallel. `./scripts/check filenames` runs only the file
name tests, `./scripts/check other` everything else.

CI also tests the built archives in a clean container. The Compatibility workflow
runs the CLI and document tests on Linux, macOS and Windows with the current
TeX Live, for each pull request, after each merge and once a week. It skips pull
requests that change only `.md` files, `doc/`, `docs/` or `spec/`.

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

- Branch from `main` and open a pull request. Pull requests are squash-merged.
- Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`,
  `fix:`, `docs:`, `test:`, `ci:`, `chore:`, `refactor:`) for the pull request
  title; it becomes the commit on `main` and the release note.
- Record design and process decisions in
  [`docs/decisions/`](docs/decisions/README.md) and update its table.
- Do not edit version numbers or `CHANGELOG.md`; the release pull request does.

## Releases

Merging the Release Please pull request creates a draft release, attaches its
files and then publishes it, about five minutes later. If that job fails, the
release stays a draft and the previous one stays the latest; re-run the job.

Nothing is submitted to CTAN (decision 0053); the
[CTAN release guide](docs/ctan-releases.md) describes the tooling.
