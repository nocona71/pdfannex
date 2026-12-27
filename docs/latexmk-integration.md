# Optional `latexmk` integration

The core TDS and CTAN distributions include `pdfannex_latexmkrc`. Enabling it
in a project makes the first `latexmk` build bootstrap source requests, resolve
new sources, and rerun LaTeX without a separate `pdfannex prepare` command.

## Requirements

- Install the core `pdfannex` package and CLI.
- For external sources, install the relevant resolver and its support files.
- Ensure resolver scripts and any resolver dependencies are on
  `PATH`; export resolver configuration such as service URLs and tokens in the
  environment inherited by `latexmk`.
- Run `latexmk` from the document's project directory.

## Enable it for one project

Run this once in the project directory, then use the normal build command:

```bash
pdfannex init
latexmk -pdf document.tex
```

`pdfannex init` creates this `.latexmkrc`:

```perl
# Lets latexmk run pdfannex. Does nothing where pdfannex is not installed.
my $pdfannex_rc = `kpsewhich -format=texmfscripts pdfannex_latexmkrc`;
$pdfannex_rc =~ s/\r?\n\z//;
require $pdfannex_rc if $pdfannex_rc && -f $pdfannex_rc;
```

If the project already has a `.latexmkrc` or `latexmkrc`, `init` does not change
it and prints the lines to add. To enable the integration in a project that
already has a `pdfannex.lock`, run `pdfannex init` again; the lock is kept.
`pdfannex init --no-latexmk` creates only the lock.

Keep `.latexmkrc` with the project. Where pdfannex is not installed, a project
whose sources are locked still builds from `.pdfannex/`, provided LaTeX finds
`pdfannex.sty`. Your personal `latexmk` settings stay in effect.

The integration creates `pdfannex.lock` on first use, records requests during
the TeX pass, and runs `pdfannex prepare` after that pass. If preparation
changes `.pdfannex/resolved.tex`, `latexmk` reruns TeX. A preparation failure
fails the build. For this discovery pass, unresolved external annexes produce
a warning and are omitted temporarily; the successful final run includes the
resolved annexes. Without this project-local integration, unresolved external
sources remain errors.

The integration also supports a latexmk output directory, such as
`$out_dir = 'build';`. It stages the generated request file from that directory
into the project directory before calling the CLI, where the lock and
resolution map are stored.

Already-locked builds use the project-local artifacts and do not contact
resolvers. Upstream changes are never accepted automatically; use
`pdfannex update document.tex` when you intend to advance a source. The
integration does not modify global `latexmk` configuration.
