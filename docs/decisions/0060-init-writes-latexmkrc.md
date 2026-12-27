# 0060 `pdfannex init` sets up `latexmk`

- Context: the `latexmk` integration (0028) needed five lines of Perl in each project, or `-r` with a `kpsewhich` call on every build. After installing pdfannex, `pdfannex init` and `latexmk -pdf document.tex` should be enough.
- Decision: `pdfannex init` also creates a project `.latexmkrc` that loads `pdfannex_latexmkrc`. If the project has a `.latexmkrc` or `latexmkrc`, `init` leaves it alone and prints the lines. `--no-latexmk` creates only the lock; the integration uses it when it creates a missing lock. The generated file skips the integration where pdfannex is not installed, instead of failing, so co-authors and build services can build a locked project. Where there is no `pdfannex` command, the integration runs the installed script with `texlua`.
- Rejected: having the install script add the lines to `~/.latexmkrc`. That changes the user's own settings, affects documents that do not use pdfannex (each gets a `pdfannex.lock`), and does not reach co-authors.
- Consequences: `init` writes a second file. Running it again in an existing project adds `.latexmkrc` and keeps the lock.
