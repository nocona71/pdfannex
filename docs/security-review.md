# Security review of the CLI and resolver boundary

Review for issue #10, 2026-12-24.

## Scope

Document inputs, source locators, the lockfile, the artifact store, resolver
discovery, invocation and responses, temporary files and error reporting. The
main threat considered is running the CLI, directly or through latexmk, in a
project received from someone else.

Excluded: adapters and their credentials, the install and release scripts
(except as noted), TeX and `pdfpages` themselves, and Windows behavior.

## Findings

Each confirmed finding was reproduced on Linux and has a regression test in
`testfiles/test_cli.py` (`CliHardening`).

| # | Severity | Boundary | Evidence | Disposition |
|---|---|---|---|---|
| 1 | High | Filesystem paths | A planted `pdfannex.lock.tmp` link made `init` overwrite a file outside the project; a linked `.pdfannex/` redirected writes. | Fixed: writes through links are refused |
| 2 | Medium | Lockfile | An unchecked `sha256` reached `resolved.tex` as TeX code and could point outside the store. | Fixed: entries are validated |
| 3 | Medium | Artifact store | `prepare` and `update` reported success with a tampered stored object. | Fixed: objects are rehashed |
| 4 | Low | Resolver responses | Malformed responses caused tracebacks; a non-string `resolved` was locked. | Fixed: types are checked |
| 5 | Low | Resolver discovery | An empty `PATH` entry ran a resolver from the project. | Fixed: relative entries are skipped |
| 6 | Low | CLI startup | A CLI started through a link without an installed library loaded `./pdfannex-lib.lua`. | Fixed: loaded by full path only |

The latexmk integration runs `init` automatically, so finding 1 probably
applied to a plain build; this follows from the code and was not run. The
integration now also refuses a linked request file before copying it.

## Accepted limitations

Listed under "Trust Boundary" in
[spec/11](../spec/11-security-and-pdf-limitations.md). In addition,
`scripts/install-latest.sh` does not verify checksums of its downloads.

On Windows, LuaTeX does not recognise symbolic links, so links in a project are
not refused there. Creating links on Windows needs administrator rights or
developer mode, and Git for Windows checks them out as plain files by default.

The Windows search order for `texlua` and `powershell.exe` comes from reading
the code and is not verified.

## No finding

POSIX argument quoting, the restricted scheme name, the `file` scheme's refusal
of absolute paths, `..` and links, and keeping the old lock when a resolution
fails.
