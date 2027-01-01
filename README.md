# pdfannex

[![CI](https://github.com/nocona71/pdfannex/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/nocona71/pdfannex/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fnocona71%2Fpdfannex%2Fmain%2F.release-please-manifest.json&query=%24%5B'.'%5D&label=version&prefix=v&color=blue)](https://github.com/nocona71/pdfannex/releases/latest)
[![License: LPPL 1.3c](https://img.shields.io/badge/license-LPPL%201.3c-green)](LICENSE)
[![Engines](https://img.shields.io/badge/engines-pdfLaTeX%20%7C%20LuaLaTeX%20%7C%20XeLaTeX-informational)](#install)
[![No shell-escape](https://img.shields.io/badge/shell--escape-not%20required-success)](spec/05-localization-policies-and-compat.md#shell-escape-policy)
[![Offline rebuilds](https://img.shields.io/badge/annex%20inputs-locked%20%26%20offline-success)](#locked-reproducible-inputs-optional)

LaTeX package for including PDFs as annexes or appendices (via `pdfpages`) with
bookmarks, hyperlinks, an automatic list of annexes, entries in the table of
contents and cross references. Works with pdfLaTeX, LuaLaTeX and XeLaTeX. The
package also includes a TeXLua CLI and Resolver Protocol 1 for locking
reproducible annex inputs.

Lock your annexes once, and later builds use exactly the same annex PDFs, without
access to their original sources. This covers the annex inputs, not a
bit-identical output document.

![Three-panel comic. PDFs are scattered across local files, the web, a document store and other sources. An octopus collects copies of them in a treasure chest labelled pdfannex; resolvers connect the web, the document store and the other sources. The finished document lists the same annexes every time, next to the locked chest.](docs/images/annexo-pdf-sources.png)

> **pdfannex — All your annexes. Under control.**

Comic: © 2026 Toni Incog, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Install

pdfannex is currently not on CTAN, so `tlmgr install pdfannex` does not work. It
is distributed only through GitHub releases. Install the latest release into your
user TeX tree (`TEXMFHOME`, no `sudo`). Unpacking by hand needs TeX Live, curl
and `unzip`; the install script additionally needs bash and `zipinfo`. Either
way, the same commands upgrade an existing installation.

Unpack the release archive into your user TeX tree yourself:

```bash
curl -fsSLO https://github.com/nocona71/pdfannex/releases/latest/download/pdfannex.tds.zip
# Verify the download. Releases before v0.9.0 publish no SHA256SUMS; a release
# that has one must verify, and a mismatch must stop you.
if curl -fsSLO https://github.com/nocona71/pdfannex/releases/latest/download/SHA256SUMS 2>/dev/null
then sha256sum -c SHA256SUMS --ignore-missing || { echo "CHECKSUM MISMATCH - do not install"; false; }
else echo "this release publishes no SHA256SUMS; skipping verification"
fi
texmf="$(kpsewhich -var-value=TEXMFHOME)"
unzip pdfannex.tds.zip -d "$texmf"    # to upgrade, remove the old files first
mktexlsr "$texmf"
kpsewhich pdfannex.sty                # prints the installed path
```

Run the CLI with `texlua "$(kpsewhich -format=texmfscripts pdfannex)"`.

To remove a manual installation:

```bash
texmf="$(kpsewhich -var-value=TEXMFHOME)"
rm -r "$texmf/tex/latex/pdfannex" "$texmf/doc/latex/pdfannex" "$texmf/scripts/pdfannex"
rm "$texmf/doc/man/man1/pdfannex.1"
mktexlsr "$texmf"
```

### Install script

If you would rather not unpack it by hand, there is a script:

```bash
curl -fsSL https://github.com/nocona71/pdfannex/releases/latest/download/install-latest.sh | bash
```

The script first checks that everything pdfannex needs is installed. It then
shows its code (press `q` to leave) and asks before changing anything. That prompt cannot protect you from a tampered script; to check it
before any of it runs, download it with `curl -fsSLO`, read it, then run
`bash install-latest.sh`.

In a clone of this repository, `make install-release` does the same. A first
installation prints "no recorded installation", which is expected.

The script also adds the `pdfannex` command to `~/.local/bin`; put that
directory on your `PATH` if it is not there already. To uninstall (also delete
`~/.local/bin/pdfannex`), or to install a CI build, see the
[manual install guide](docs/manual-native-texlive-sanity-check.md).

The install script does not overwrite or remove manually unpacked files, so
remove them before switching to it.

## Quick start

Save this as `document.tex` next to a `cv.pdf`:

```latex
\documentclass{article}
\usepackage{pdfannex}
\begin{document}
See \annexref{cv} on page \annexpageref{cv}, or read
\annexlink{cv}{my curriculum vitae}.

\listofannexes
\includeannex[label=cv,layout=footer-safe]{cv.pdf}{Curriculum vitae}
\end{document}
```

Run `pdflatex document.tex` twice, or `latexmk -pdf document.tex` once.
LuaLaTeX and XeLaTeX work too.

To list annexes in `\tableofcontents` as well, add the option `toc=section`, or
`toc=chapter` in classes with chapters.

Options for all annexes can also be given to the package, for example
`\usepackage[toc=section]{pdfannex}`. The words "Annex" and "Annexes" follow the
language of the document in German, French, Dutch, Italian, Spanish and Portuguese.
[Adding a language](CONTRIBUTING.md#add-a-language) takes one line.

To call them "Appendix A", "Appendix B" and so on, add this to the preamble:

```latex
\pdfannexsetup{annex-name=Appendix, heading=Appendices}
\renewcommand{\theannex}{\Alph{annex}}
```

`title=first` puts the heading "Annex 1: Curriculum vitae" above the first page of the
annex, `title=all` above every page, in the style of the other headings of the
document. The pages are scaled down to make room. `title=page` puts the heading on a
page of its own before the PDF, which keeps its full size.

Annex pages are scaled to fit your sheet, keeping aspect ratio and orientation:
smaller pages (A5 in an A4 document) are enlarged and larger ones are shrunk.
The manual, [`doc/pdfannex-doc.tex`](doc/pdfannex-doc.tex), describes all
options and commands.

## Locked, reproducible inputs (optional)

The CLI stores a copy of each annex PDF, identified by SHA-256, so later builds
use the same bytes.

```bash
pdfannex init                  # once per project
latexmk -pdf document.tex      # locks new sources and builds from the copies
```

`init` creates `pdfannex.lock`, and a `.latexmkrc` that lets `latexmk` run the
CLI. If the project already has a `latexmk` configuration, `init` leaves it
alone and prints the lines to add. Without `latexmk`, run the steps yourself:

```bash
pdflatex document.tex          # records which sources the document uses
pdfannex prepare document.tex  # locks them into .pdfannex/
pdflatex document.tex          # builds from the locked copies
```

Keep `pdfannex.lock`, `.latexmkrc` and `.pdfannex/` with your project. Afterwards,
`pdfannex status document.tex` reports changed sources,
`pdfannex update document.tex` accepts them and
`pdfannex verify document.tex` checks the stored copies. If a source is no longer
available, `update` keeps its locked PDF and updates the others.

The [latexmk integration guide](docs/latexmk-integration.md) has the details.

Overleaf does not accept the hidden folder `.pdfannex/`. `pdfannex export` copies
the locked PDFs to the folder `annexes/` and lists the package files to upload with
the project. The document does not change.

Sources other than plain files need a resolver, a TeXLua script named
`pdfannex-resolver-SCHEME` on `PATH` or in the TeX scripts tree.
[`pdfannex-docstore`](https://github.com/nocona71/pdfannex-docstore) is a
reference resolver and a starting point for your own.

If a remote PDF cannot be fetched, the document still builds. A placeholder page
shows the annex title and the reason, and the LaTeX log has a warning. The next
`latexmk` or `pdfannex prepare` run tries again. A PDF that is already locked
needs no server. For a final version, make missing PDFs an error:

```latex
\pdfannexsetup{strict}
```

## Security

Treat a project you received from someone else like its `.tex` files: LaTeX
reads the generated `.pdfannex/resolved.tex`, and resolvers you installed run
with your rights. The CLI does not run programs from the project directory
through relative `PATH` entries, does not write through symbolic links and
validates the lockfile. Never put passwords or tokens into a source locator,
because locators are stored in `pdfannex.lock`. Details and known limits are in
the [security specification](spec/11-security-and-pdf-limitations.md).

## Troubleshooting

| Symptom | What to do |
|---|---|
| References show `??` or the list of annexes is empty | Run LaTeX again. If the log still says `Reference '...' undefined`, check the label. |
| `File '...' not found` | Check the path, which is relative to the directory you run LaTeX in. The folders of `\graphicspath` are searched too. |
| `pdfannex: command not found` | Add `~/.local/bin` to your `PATH`, or run `texlua "$(kpsewhich -format=texmfscripts pdfannex)"`. |
| A page says `This page is a placeholder` | The remote PDF is not available; the page gives the reason. Run `pdfannex prepare document.tex` for the full message, then LaTeX again. |
| `Source '...' is not resolved` | The same, but `strict` is set, or the source is a `pdfannex://file/` path. |
| `no document.pdfannex-requests; run LaTeX first` | Run `pdfannex init`, then LaTeX, then `prepare`. |
| Installer reports `target already exists` | Files from a manual copy are in the way; remove them and install again. |

## More information

- [Releases](https://github.com/nocona71/pdfannex/releases)
- [Specification](spec/index.md)

## How this package is made

pdfannex is written with AI assistance. Every release is reviewed by the
maintainer before it is tagged, the package is tested against pdfLaTeX,
LuaLaTeX and XeLaTeX, and the documentation is checked against the implemented
behaviour.

Release artifacts are published with a `SHA256SUMS` file so you can verify what
you downloaded.

## Maintainer

pdfannex is written and maintained by Toni Incog. Questions, bug reports and
patches belong in the [issue tracker](https://github.com/nocona71/pdfannex/issues),
where they get a reply within a few days.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md)
for setup, tests and releases.
