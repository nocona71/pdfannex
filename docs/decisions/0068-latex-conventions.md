# 0068 Follow LaTeX conventions

## Context

Five things worked differently from what LaTeX users know. A mistyped label
printed `??` without a warning. `\label` after `\includeannex` referred to the
previous section. `\usepackage[<options>]{pdfannex}` was an error. "Annex" and
"Annexes" stayed English in every language. `\includeannex` did not find files
that `\includepdf` finds.

## Decision

- An unknown label gives LaTeX's own warning, "Reference ... undefined". If the
  `.aux` entries of the annexes change, LaTeX says that labels may have changed.
- `\includeannex` uses `\refstepcounter`. A `\label` after it gets the number and
  the title of the annex and links to its first page.
- The keys of `\pdfannexsetup` are also package options. Class options are
  ignored, because KOMA-Script has a class option `toc` with other values.
- The words are `\annexname` and `\listannexname`. They look at `\languagename`
  when they are used, so they do not depend on the loading order of `babel` or
  `polyglossia`. `annex-name` and `heading` still override them. The words are in
  `tex/pdfannex-words.def`, one line per language, so that a language can be
  added without knowing the code. `\pdfannexwords` does the same in a document.
- A plain file is also looked for with `.pdf` added and in the folders of
  `\graphicspath`. The path that was found becomes the source key, so the CLI
  can open it. This changes decision 0057 for names without an extension.

## Consequences

German, French, Dutch, Italian, Spanish and Portuguese documents get other words
than before unless they set `annex-name` and `heading`. Other languages keep the
English words. LaTeX writes a label when its page is output, so a `\label` after
the last annex would be lost. Directly after an annex, pdfannex therefore writes it
at once, with the first page of the annex. This uses the kernel's `label` hook;
LaTeX versions without it keep the usual behavior.
Package options need LaTeX 2022-06-01 or later. `testfiles/test_conventions.py`
covers all five points.
