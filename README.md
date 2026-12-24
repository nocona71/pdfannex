# pdfannex

LaTeX package for including PDFs as annexes (via `pdfpages`) with bookmarks,
hyperlinks, an automatic list of annexes and cross references. Works with
pdfLaTeX, LuaLaTeX and XeLaTeX. The package also includes a TeXLua CLI and
Resolver Protocol 1 for locking reproducible annex inputs.

## Install

pdfannex is not on CTAN yet, so `tlmgr install pdfannex` does not work. Install
the latest release into your user TeX tree (`TEXMFHOME`, no `sudo`) instead.
This needs TeX Live, bash, curl, `unzip` and `zipinfo`. The same commands
upgrade an existing installation.

```bash
curl -fsSL https://github.com/nocona71/pdfannex/releases/latest/download/install-latest.sh | bash
```

The script shows its code (press `q` to leave) and asks before changing
anything. That prompt cannot protect you from a tampered script; to check it
before any of it runs, download it with `curl -fsSLO`, read it, then run
`bash install-latest.sh`.

In a clone of this repository, `make install-release` does the same. A first
installation prints "no recorded installation", which is expected.

The script also adds the `pdfannex` command to `~/.local/bin`; put that
directory on your `PATH` if it is not there already. To uninstall (also delete
`~/.local/bin/pdfannex`), or to install a CI build, see the
[manual install guide](https://github.com/nocona71/pdfannex/blob/main/docs/manual-native-texlive-sanity-check.md).

### Manual installation

If you prefer not to run a script, unpack the release archive into your user TeX
tree yourself:

```bash
curl -fsSLO https://github.com/nocona71/pdfannex/releases/latest/download/pdfannex.tds.zip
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

Annex pages are scaled to fit your sheet, keeping aspect ratio and orientation:
smaller pages (A5 in an A4 document) are enlarged and larger ones are shrunk.
The manual, [`doc/pdfannex-doc.tex`](https://github.com/nocona71/pdfannex/blob/main/doc/pdfannex-doc.tex), describes all
options and commands.

## Locked, reproducible inputs (optional)

The CLI stores a copy of each annex PDF, identified by SHA-256, so later builds
use the same bytes.

```bash
pdfannex init                  # once per project; creates pdfannex.lock
pdflatex document.tex          # records which sources the document uses
pdfannex prepare document.tex  # locks them into .pdfannex/
pdflatex document.tex          # builds from the locked copies
```

Keep `pdfannex.lock` and `.pdfannex/` with your project. Afterwards,
`pdfannex status document.tex` reports changed sources,
`pdfannex update document.tex` accepts them and
`pdfannex verify document.tex` checks the stored copies.

To have `latexmk` run these steps for you, see the
[latexmk integration guide](https://github.com/nocona71/pdfannex/blob/main/docs/latexmk-integration.md).

Sources other than plain files need a resolver, a TeXLua script named
`pdfannex-resolver-SCHEME` on `PATH` or in the TeX scripts tree.
[`pdfannex-docstore`](https://github.com/nocona71/pdfannex-docstore) is a
reference resolver and a starting point for your own.

## Troubleshooting

| Symptom | What to do |
|---|---|
| References show `??` or the list of annexes is empty | Run LaTeX again. |
| `File '...' not found` | Check the path, which is relative to the directory you run LaTeX in. |
| `pdfannex: command not found` | Add `~/.local/bin` to your `PATH`, or run `texlua "$(kpsewhich -format=texmfscripts pdfannex)"`. |
| `Source '...' is not resolved` | Run `pdfannex prepare document.tex`, then LaTeX again. |
| `prepare` misses some `pdfannex://` sources | Build once without `-halt-on-error` first, so that all sources are recorded. |
| `no document.pdfannex-requests; run LaTeX first` | Run `pdfannex init`, then LaTeX, then `prepare`. |
| Installer reports `target already exists` | Files from a manual copy are in the way; remove them and install again. |

## More information

- [Releases](https://github.com/nocona71/pdfannex/releases)
- [Specification](https://github.com/nocona71/pdfannex/blob/main/spec/index.md) (v0.1 baseline contract)

## Development

Development: `make test-fast` runs the focused core packaging and TDS-installer tests; `make check` runs the core smoke and integration tests; `make e2e` installs the core CTAN archive into a clean TEXMFHOME and tests a locked build; `make test` runs l3build; `make doc` builds the manual; and `make package` creates the core CTAN archive. CI also runs a clean-container TeX Live package-manager test that installs the core TDS package and tests local-PDF inclusion. The resolver example has its own tests and package workflow in the [separate repository](https://github.com/nocona71/pdfannex-docstore), which tests against this repository as a sibling checkout.

Publishing a GitHub Release does not submit it to CTAN. Prepare or submit a
release manually from **Actions → Build and submit CTAN release**; see the
[CTAN release guide](https://github.com/nocona71/pdfannex/blob/main/docs/ctan-releases.md).

The devcontainer includes Docker-outside-of-Docker for running Docker-based
checks locally; it requires a Docker daemon on the host and grants the
devcontainer access to that daemon.
