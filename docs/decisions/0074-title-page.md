# 0074 Title page of an annex

## Context

The number and title of an annex are in the lists and bookmarks, but not on the
annex itself. In a printed document nothing shows where "Annex 1" begins (issue
#111). A heading above an included page needs room, so the page would have to
shrink.

## Decision

`title=page` puts an ordinary page with the heading before the PDF. This is the
first step of issue #111; a heading on the pages of the PDF can follow.

- The title page is the target of `\annexref`, `\annexpageref` without a page
  number, the lists and the bookmark. It is not a page of the annex, so
  `\annexpageref[1]` stays the first page of the PDF.
- The heading is set with the starred sectioning command of the class, so it follows
  `titlesec` and KOMA-Script. Its level is that of `toc`, otherwise chapter or
  section. Classes without these commands get a bold line.
- `\chapter*` and `\part*` start a page themselves, in two-sided documents on the
  right. This is switched off while the heading is set: the annex starts on the next
  page, as without a title.
- `\pdfannextitle` prints the heading and can be redefined.
- `title` without a value is an error, until it is decided whether it should mean
  `page` or a heading on the first page of the PDF.

## Consequences

One more page per annex. Documents without the option do not change.
