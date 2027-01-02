# PDF-Only Core

The canonical artifact consumed by `pdfannex.sty` is a PDF.

The core does not directly consume:

```text
PNG
JPEG
TIFF
SVG
DOCX
ODT
HTML
remote URL
Paperless ID
Zotero ID
cloud object
database row
```

Anything else must first produce a PDF.

Examples:

```text
Paperless document
       ↓
resolver / external tooling
       ↓
PDF
       ↓
pdfannex.sty
```

```text
image
  ↓
converter
  ↓
PDF
  ↓
pdfannex.sty
```

The package MUST NOT become a general conversion framework.

---

# LaTeX Dependencies

Use mature existing infrastructure.

Required or expected core dependencies:

```text
pdfpages
hyperref
bookmark
modern LaTeX kernel
expl3 / l3keys where useful
```

`pdfpages` is the sole low-level PDF inclusion engine.

Do not require:

```text
KOMA-Script
scrlayer-scrpage
fancyhdr
memoir
```

These are compatibility targets, not dependencies.

---

# Public LaTeX API

## Local PDF inclusion

Canonical command:

```latex
\includeannex[<options>]{<pdf-file>}{<title>}
```

Example:

```latex
\includeannex[
  label=contract,
  pages=1-3,
  layout=footer-safe
]{contract.pdf}{
  Contract
}
```

The PDF path is a normal LaTeX argument. TeX-special characters MUST be
escaped using ordinary LaTeX syntax. After TeX expansion, `pdfannex.sty` MUST
preserve the local path literally; it MUST NOT URL-decode percent sequences or
interpret leading hyphens, question marks, or equals signs as options.

Core tests MUST cover paths with spaces, Unicode, nested directories, `%`, `&`,
`#`, `_`, `?`, `=`, leading hyphens, and literal percent sequences across
pdfLaTeX, XeLaTeX, and LuaLaTeX. This minimum set does not guarantee arbitrary
active characters or non-default catcodes.

### File names

Every name in the following table MUST behave as stated, for plain and locked
sources on all three engines. A refused name MUST produce a `pdfannex` error,
never a TeX or shell error.

| Name | Plain source | Locked source |
|---|---|---|
| TeX specials escaped as usual, Unicode, commas, `\|`, `~`, leading space | included | included |
| raw braces `{}` | included | included |
| double quote | refused | included |
| no extension, `<name>.pdf` exists | included | included |
| no extension in the file name itself | refused | included |
| beyond the Basic Multilingual Plane (e.g. emoji) | refused on XeTeX only | included |
| backslash, braces written `\{` `\}` | refused | refused |
| consecutive spaces, tabs, `^^` notation | not found | not found |

A plain file is looked for as `\includepdf` does: also with `.pdf` added and in
the folders of `\graphicspath`. The source key is the path that was found
(decision 0068).

TeX rewrites the names in the last row while reading the document, so the
package never sees them as written.

---

## References and custom link text

The package MUST provide:

```latex
\annexref{<label>}
\annexpageref{<label>}
\annexlink{<label>}{<text>}
```

`\annexref` prints the annex name and number. `\annexpageref` prints the linked
first-page number. `\annexlink` links arbitrary `<text>` to the annex target
without adding the annex number or page number. The optional argument of
`\annexpageref` and `\annexlink`, a number or `last`, selects another page of the
annex (decision 0066). `\ref`, `\pageref`, `\nameref` and `\autoref` accept annex
labels unless the document uses the same label itself (decision 0067).

---

## External source inclusion

When external source support is enabled, the same semantic annex pipeline is used:

```latex
\includeannex[
  source={pdfannex://paperless/4711},
  label=tax-assessment
]{Tax assessment}
```

The exact command parsing may internally distinguish local and source-based forms, but they MUST converge on one annex inclusion implementation.

External source support MUST NOT introduce source-specific public commands into the core package.

---

# Required Annex Options

Keep the option surface deliberately small.

Required:

```text
label
pages
source
layout
page-style
frame
bookmark
list
toc
title
nup
margin
footer-space
```

`nup` places several source pages on one sheet (decision 0012).

`toc` adds an entry to the table of contents (decision 0065).

Do not expose low-level `pdfpages` configuration wholesale .

A controlled escape hatch may be considered later.

`title=page` puts a page with the heading of the annex before the PDF. This page
MUST be the target of references, contents entries and the bookmark, and MUST NOT
count as a page of the annex. The default `none` adds no page.

`title=first` prints the heading above the first page of the annex and `title=all`
above every page. The pages of the annex are scaled uniformly and have one size.
Header, heading, included page and footer MUST NOT overlap. Without room for the page,
this is an error (decision 0075).

---

# Global Configuration

Provide:

```latex
\pdfannexsetup{
  annex-name=Annex,
  heading=Annexes,
  layout=footer-safe,
  page-style=plain,
  pagination=inherit
}
```

The same keys are accepted as package options. Options of the document class
MUST be ignored (decision 0068).

Required global properties:

```text
annex-name
heading
layout
page-style
pagination
```

---

# Annex Identity

Annex number and semantic identity are different concepts.

Example:

```latex
\includeannex[
  label=contract
]{contract.pdf}{
  Contract
}
```

The annex might currently be:

```text
Annex 3
```

and later become:

```text
Annex 4
```

without changing its semantic identity.

The stable document identity is:

```text
contract
```

not:

```text
3
```

---

# Annex Counter

Use a normal LaTeX counter:

```text
annex
```

Default:

```text
Annex 1
Annex 2
Annex 3
```

Users may redefine:

```latex
\renewcommand\theannex{\Roman{annex}}
```

Do not hard-code Arabic numbering.

---
