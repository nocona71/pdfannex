# 0075 Title above the pages of an annex

## Context

`title=page` (decision 0074) needs one more page per annex. Issue #111 also asks for the
heading on the pages of the PDF. These usually fill the sheet, so they have to shrink.

## Decision

`title=first` prints the heading above the first page of the annex, `title=all` above
every page.

- The heading is set in a box first. The annex pages are scaled to the height between
  this box and the footer, so a short title costs less than a long one.
- All pages of an annex have the same size. `pdfpages` uses one scale per inclusion;
  full size from the second page on would need two inclusions and a way to split any page
  selection.
- The space for header and footer is measured by setting those of the page style in a
  box. This needs no support for single packages. A header that is empty but has a
  fixed height, as with `scrlayer`, counts as a header; the style `empty` never does.
- The heading starts 12 mm below the edge of the sheet, or below the header.
- `layout`, `margin` and `footer-space` keep their space at the sides and the bottom.
- The heading is set as in decision 0074, without the space that the class puts above a
  chapter. It is placed with the hook `shipout/foreground`, not with internal macros of
  `pdfpages`.
- A placeholder page already shows number and title and gets no second heading.
- `title` without a value stays an error.

## Consequences

The size depends on the page style and the margins of the document. The scale refers to
the sheet, as with `margin`, so a landscape page in a portrait document also shrinks if
there would be room without it.
