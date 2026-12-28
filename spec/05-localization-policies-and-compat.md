# Localization

The canonical API remains English.

Default visible strings:

```text
Annex
Annexes
```

Allow:

```latex
\pdfannexsetup{
  annex-name=Anlage,
  heading=Anlagen
}
```

The defaults come from `\annexname` and `\listannexname`. They follow
`\languagename` in German, French, Dutch, Italian, Spanish and Portuguese, and
are English otherwise (decision 0068). The words are listed in
`tex/pdfannex-words.def`; `\pdfannexwords` sets them in a document.

Do not require Babel or Polyglossia.

---

# No Global Side Effects

Loading:

```latex
\usepackage{pdfannex}
```

MUST NOT globally alter:

- fonts;
- margins;
- document paper size;
- language;
- paragraph layout;
- ordinary page style;
- headers;
- footers;
- page numbering before annex handling.

All annex-specific behavior must be scoped.

---

# Missing Local PDFs

A missing local PDF is a hard package error.

Example:

```text
Package pdfannex Error:
Annex PDF 'contract.pdf' was not found.
```

Never silently omit a required local annex.

---

# Shell-Escape Policy

`pdfannex.sty` MUST NOT require:

```text
-shell-escape
```

It MUST NOT directly invoke:

```text
curl
wget
Python
Node
Rust
Go
resolver executable
converter
network client
```

External preparation happens outside the TeX process.

---

# Document-Class Independence

Compatibility is architectural, not whitelist-based.

Representative regression classes:

```text
article
report
scrartcl
scrlttr2
memoir
```

Other classes are expected to work but are not tested. This is a test matrix, not a list of classes the package explicitly recognizes.

Avoid logic such as:

```text
if class == scrlttr2
```

unless a demonstrated incompatibility leaves no class-neutral solution.

---

# Non-Targets

```text
beamer
standalone
```

are not primary targets.

They should be documented as unsupported or of limited semantic relevance rather than distorting the package architecture.

---

# Engine Support

Target:

```text
pdfLaTeX
LuaLaTeX
XeLaTeX
```

subject to current `pdfpages` capabilities.

---
