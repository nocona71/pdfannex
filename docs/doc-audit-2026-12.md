# Documentation versus behaviour audit

24 December 2026. Audited against the package as it stood at commit `fe59781`
on branch `marketing/maintainer-identity`. The closures recorded below were
made after the audit, on that same branch.

Scope: every public macro and option in `tex/pdfannex.sty`, every CLI
subcommand and flag in `cli/pdfannex`, checked against `doc/pdfannex-doc.tex`
and `doc/pdfannex.1`.

This audit exists to answer the second of the two questions CTAN put to the
maintainer: whether the documentation matches the promised functionality.

## Method

- Documented interface extracted from `doc/pdfannex-doc.tex` and `doc/pdfannex.1`.
- Implemented interface extracted from `tex/pdfannex.sty` (`\NewDocumentCommand`
  definitions and the `\keys_define:nn { pdfannex }` block) and from `cli/pdfannex`
  (the `USAGE` string and the command dispatch at the end of the file).
- `make test` (l3build) at the time of the audit: 3 of 3 test suites passed —
  `annex-basic`, `annex-contexts`, `annex-refs`. The fix for findings 2 and 3
  adds a fourth, `annex-bad-values`, so the suite is now 4 of 4.
- `make doc`: the manual builds, 9 pages.
- Every row marked `matches` below was then demonstrated by a document that
  compiles and produces the documented result; the outline was read with
  `mutool show <pdf> outline` and the list of annexes with `mutool draw -F txt`.
  `make check` was not run in full: it requires `shellcheck`, which is absent
  from this machine. It adds shell linting only and exercises no package
  behaviour.

## Macros

| documented | implemented | verdict |
|---|---|---|
| `\includeannex[opts]{source}{title}` | yes | matches |
| `\listofannexes` | yes | matches — heading from `heading`, entries from the `.aux`, two runs needed as documented |
| `\annexref{label}` | yes | matches — produced "Annex 1" |
| `\annexpageref{label}` | yes | matches — produced the annex's first page number |
| `\annexlink{label}{text}` | yes | matches — linked text, verified in the outline destinations |
| `\pdfannexsetup{keys}` | yes | matches |
| `\pdfannexheading{text}` | yes | matches — documented as a hook to redefine, not to call; behaves as described in classes with and without `\section` |
| `\NewAnnexSource{\cmd}{scheme}` | yes | matches — defines the wrapper; resolution itself needs the CLI and a resolver |
| **not documented** | `\PdfAnnexProvideResolvedArtifact{...}{...}` | **implemented but undocumented** |

## Options

All thirteen keys in `\keys_define:nn { pdfannex }` are documented, and each was
exercised in a compiling document.

| documented | implemented | verdict |
|---|---|---|
| `label` | yes | matches |
| `pages` (default `-`) | yes | matches |
| `nup` (e.g. `2x1`) | yes | matches — annex page number refers to the first sheet, as documented |
| `layout` = `fullpage` \| `footer-safe` \| `framed` | yes, all three | matches for the three documented values — but see finding 2 |
| `margin`, `footer-space` | yes | matches — override the preset scale of `layout`, as documented |
| `frame` (boolean) | yes | matches — implied by `layout=framed`, as documented |
| `page-style` (default `plain`) | yes | matches |
| `pagination` = `inherit` \| `continue` | yes | matches for both documented values — but see finding 3 |
| `bookmark` (boolean) | yes | matches — `bookmark=false` omits exactly that annex from the PDF outline and nothing else |
| `list` (boolean) | yes | matches — `list=false` omits exactly that annex from `\listofannexes` and nothing else |
| `annex-name` (default `Annex`) | yes | matches |
| `heading` (default `Annexes`) | yes | matches |

## CLI

| documented | implemented | verdict |
|---|---|---|
| `init` | yes | matches |
| `prepare` | yes | matches |
| `update` | yes | matches |
| `status` | yes | matches |
| `verify` | yes | matches |
| **not documented** | `--version` | **implemented but undocumented** — absent from both the manual and `doc/pdfannex.1`; and absent from the CLI's own `USAGE` text too, though `--help` prints it |
| **not documented** | `--help`, `-h` | **implemented but undocumented** — as above |

## Findings

Four, none of which is a documented promise the package fails to keep. No row
came out as "documented but absent".

**All four were closed on 24 December 2026**, on this branch. They are kept
below as written, each with its resolution, because the audit is the record
CTAN's second condition asks for.

- **1** — documented in the manual's command reference. Renaming was rejected:
  the CLI writes this macro into `.pdfannex/resolved.tex`, so it is a real
  interface between the two halves, and renaming would break files generated
  by older CLI versions.
- **2 and 3** — now an error naming the offending value, raised at the
  `\includeannex` that uses it. Checked at point of use rather than in the key
  setter, so `\pdfannexsetup` may still carry a value this release does not
  know in a document that never uses it. Covered by the `annex-bad-values`
  test on pdfTeX, LuaTeX and XeTeX.
- **4** — added to the CLI's `USAGE` text, to a new OPTIONS section in
  `doc/pdfannex.1`, and to the manual's CLI section.

Known gaps in the fix for 2 and 3, left deliberately: an empty or
macro-valued `layout`/`pagination` now errors where it previously fell through
to the default, and a bad value set once via `\pdfannexsetup` is reported once
per annex rather than once per document.

**All four were closed on 24 December 2026.** They are kept below as written,
each with its resolution, because the audit is the record CTAN's second
condition asks for.

- **1** — documented in the manual's command reference. Renaming was rejected:
  the CLI writes this macro into `.pdfannex/resolved.tex`, so it is a real
  interface between the two halves, and renaming would break files generated
  by older CLI versions.
- **2 and 3** — now an error naming the offending value, raised at the
  `\includeannex` that uses it. Checked at point of use rather than in the key
  setter, so `\pdfannexsetup` may still carry a value this release does not
  know in a document that never uses it. Covered by the `annex-bad-values`
  test on pdfTeX, LuaTeX and XeTeX.
- **4** — added to the CLI's `USAGE` text and to a new OPTIONS section in
  `doc/pdfannex.1`.

1. **`\PdfAnnexProvideResolvedArtifact` is public but undocumented.**
   It is defined with `\NewDocumentCommand` and a capitalised name, which by
   LaTeX3 convention marks it as part of the public interface, yet the manual
   never mentions it. Either document it as part of the resolver interface or
   rename it to the private `\__pdfannex_...` form. Leaving a public,
   undocumented macro in a package submitted to CTAN invites exactly the
   question that was already asked.

2. **An unknown `layout` value is silently accepted.**
   `\__pdfannex_layout_preset:` dispatches with `\str_case:VnF` and an empty
   false branch, so `layout=footersafe` — a plausible typo for `footer-safe` —
   applies no preset and renders as `fullpage`, with no error, no warning, and
   output that looks deliberate. An unknown *key* errors properly
   (`The key 'pdfannex/nosuchkey' is unknown`), which makes the inconsistency
   worse: the user is trained to expect a diagnostic. Either error on an
   unrecognised value or document the fallback.

3. **An unknown `pagination` value is silently treated as `inherit`.**
   Same shape as finding 2: `\str_if_eq:VnT ... { continue }` means anything
   that is not exactly `continue` behaves as `inherit`. Lower impact than
   finding 2, because the two documented values differ less visibly in output.

4. **`--version`, `--help` and `-h` appear in neither the manual nor the man
   page, nor in the CLI's own `USAGE` text** — which `--help` itself prints, so
   the help output does not list the flag that produced it. Small, and the
   easiest of the four to close.

## Verdict on CTAN condition 2

The documentation describes no behaviour the package lacks. The gaps ran the
other way: one public macro and three CLI flags implemented without being
documented, and two options accepting values they silently ignored.

All four are now closed, so condition 2 is met as far as this audit can
establish it. Re-run the audit before any future CTAN submission, against
whatever the package does then: this one covers the LaTeX package and the
CLI's documented interface, and it was not a security review.
