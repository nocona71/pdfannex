# 0065 Annexes in the table of contents

## Context

Annexes appeared in `\listofannexes` and in the bookmarks, but not in
`\tableofcontents`. `\addcontentsline` beside `\includeannex` links to the
preceding section (issue #100).

## Decision

The option `toc` names the level of the entry. It is off by default. Without a
value it means `chapter` if the class has chapters, otherwise `section`.

The entry is written with `\addtocontents` and `\contentsline`, not with
`\addcontentsline`. With hyperref, `\addcontentsline` links to the last anchor and
adds a second bookmark. Avoiding that would need internal macros of hyperref.

With `toc`, the bookmark has the level of the entry. Otherwise it stays at
section level.

An unknown level is an error. So is a level the class does not have, because
`\tableofcontents` would fail in the next run with an undefined command. Classes
without `\tableofcontents`, such as `scrlttr2`, get no entry.

## Consequences

Packages that change `\addcontentsline` do not see these entries. Documents
without `toc` do not change. `testfiles/test_toc.py` covers the entry, its link,
its page number and the bookmarks.
