"""Check title=first and title=all: the heading above the pages of the PDF."""

from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

import locked
from test_title import DOC, ENGINES, ROOT, Result

# The pages of the annex have a border of their own, so that their position on
# the sheet can be read from the rendered page.
SOURCE = r"""\documentclass{article}\usepackage[%s,margin=0pt]{geometry}\usepackage{color}
\pagestyle{empty}\setlength\parindent{0pt}\setlength\topskip{0pt}
\begin{document}
\color{red}\vbox to \paperheight{\hrule height 6pt\hbox to \paperwidth{%%
\vrule width 6pt height \dimexpr\paperheight-12pt\relax\hfil\vrule width 6pt}\hrule height 6pt}
\newpage\vbox to \paperheight{\hrule height 6pt\hbox to \paperwidth{%%
\vrule width 6pt height \dimexpr\paperheight-12pt\relax\hfil\vrule width 6pt}\hrule height 6pt}
\end{document}"""
LONG = "A title that needs more than one line because it describes the lease in every detail that matters "
DPI = 72
MM = DPI / 25.4


class Sheet:
    """Ink on a page in pixels: red is the included page, black is LaTeX."""

    def __init__(self, path):
        data = path.read_bytes().split(b"\n", 3)
        self.width, self.height = map(int, data[1].split())
        px = data[3]
        red_rows, red_cols, self.black = [], [], []
        for y in range(self.height):
            row = px[3 * y * self.width:3 * (y + 1) * self.width]
            red = [x for x in range(self.width) if row[3 * x] > 200 and row[3 * x + 1] < 110]
            if red:
                red_rows.append(y)
                red_cols += [red[0], red[-1]]
            if any(row[3 * x] < 150 and row[3 * x + 1] < 150 for x in range(self.width)):
                self.black.append(y)
        self.top, self.bottom = (red_rows[0], red_rows[-1]) if red_rows else (None, None)
        self.left, self.right = (min(red_cols), max(red_cols)) if red_cols else (None, None)
        self.above = [y for y in self.black if y < self.top] if red_rows else []
        self.inside = [y for y in self.black if self.top <= y <= self.bottom] if red_rows else []


@unittest.skipUnless(ENGINES and shutil.which("pdftohtml") and shutil.which("pdftoppm"), "tools missing")
class TitleOnPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.sources = Path(cls.tmp.name)
        for name, paper in (("lease", "a4paper"), ("small", "a5paper"), ("wide", "a4paper,landscape")):
            (cls.sources / f"{name}.tex").write_text(SOURCE % paper)
            subprocess.run(["pdflatex", "-interaction=batchmode", f"{name}.tex"], cwd=cls.sources,
                           check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def compile(self, doc, engine="pdflatex", sheets=True, resolved=None, runs=2, check=True):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            for pdf in self.sources.glob("*.pdf"):
                shutil.copy(pdf, d)
            shutil.copy(ROOT / "testfiles/support/a3.pdf", d)
            if resolved:
                (d / ".pdfannex").mkdir()
                (d / ".pdfannex/resolved.tex").write_text(resolved)
            (d / "host.tex").write_text(doc)
            env = locked.environment(tmp)
            for _ in range(runs):
                run = subprocess.run([engine, "-interaction=nonstopmode", "host.tex"], cwd=d,
                                     capture_output=True, text=True, errors="replace", env=env)
                if not check:
                    return run.stdout
                self.assertEqual(run.returncode, 0, run.stdout[-2000:])
            for message in ("Overfull", "destination with the same", "has been referenced but does not exist"):
                self.assertNotIn(message, run.stdout)
            r = Result(d, run.stdout)
            if sheets:
                subprocess.run(["pdftoppm", "-r", str(DPI), "host.pdf", "p"], cwd=d, check=True)
                r.sheets = [Sheet(p) for p in sorted(d.glob("p-*.ppm"))]
            return r

    def assertApart(self, sheet, heading=True):
        self.assertEqual(sheet.inside, [])
        self.assertEqual(bool(sheet.above), heading)
        self.assertGreaterEqual(sheet.top, 0)
        self.assertLess(sheet.bottom, sheet.height)
        if heading:
            self.assertGreater(sheet.top - max(sheet.above), 2 * MM)
            self.assertLess(sheet.top - max(sheet.above), 10 * MM)

    def test_heading_on_the_right_pages(self):
        for engine in ENGINES:
            with self.subTest(engine=engine):
                r = self.compile(DOC % ("{article}", "", r"""
\annexref{a}, \annexpageref{a}, \annexpageref[1]{a}, \annexpageref[last]{a}
\includeannex[label=a,title=first]{lease.pdf}{Lease \& \emph{terms}}
\includeannex[label=b,title=all]{lease.pdf}{Plan}
\includeannex{lease.pdf}{Last}"""), engine)
                self.assertEqual(len(r.pages), 7)
                self.assertRegex(r.pages[0], r"Annex 1 ?, 2 ?, 2 ?, 3")
                found = [re.findall(r"Annex \d: \w+", p) for p in r.pages]
                self.assertEqual(found, [[], ["Annex 1: Lease"], [], ["Annex 2: Plan"],
                                         ["Annex 2: Plan"], [], []])
                self.assertEqual([p for _, _, p in r.bookmarks], [2, 4, 6])
                self.assertEqual(set(r.links[0]), {2, 3})
                self.assertNotRegex(r.aux, r"\\contentsline ?\{(part|chapter|section)")
                for i, heading in ((1, True), (2, False), (3, True), (4, True)):
                    self.assertApart(r.sheets[i], heading)
                # All pages of an annex have the same size and place.
                box = [(s.top, s.bottom, s.left, s.right) for s in r.sheets]
                self.assertEqual(box[1], box[2])
                self.assertEqual(box[3], box[4])
                self.assertLessEqual(box[5][0], 1)
                self.assertGreaterEqual(box[5][1], r.sheets[5].height - 2)

    def test_longer_titles_make_the_page_smaller(self):
        for cls in ("{article}", "{report}"):
            with self.subTest(cls=cls):
                r = self.compile(DOC % (cls, r"\usepackage[a4paper,margin=20mm]{geometry}", "\n".join(
                    r"\includeannex[title=all,pages=1]{lease.pdf}{%s}" % (LONG * n or "Lease")
                    for n in range(3))))
                heights = [s.bottom - s.top for s in r.sheets]
                self.assertGreater(heights[0], heights[1])
                self.assertGreater(heights[1], heights[2])
                for sheet in r.sheets:
                    self.assertApart(sheet)
                    # Above the heading there is no header, so it starts near the edge.
                    self.assertLess(min(sheet.above), 17 * MM)

    def test_nothing_overlaps(self):
        fancy = (r"\usepackage{fancyhdr}\setlength{\headheight}{15pt}\pagestyle{fancy}\fancyhf{}"
                 r"\fancyhead[L]{RUNNING}\fancyfoot[C]{\thepage}")
        layers = r"\usepackage{scrlayer-scrpage}\pagestyle{scrheadings}\ihead{RUNNING}\cfoot*{\pagemark}"
        geometry = r"\usepackage[%s]{geometry}"
        cases = {
            "default": ("{article}", "", "", 2),
            "a5": ("[a5paper]{article}", "", "", 2),
            "landscape": ("[landscape]{article}", geometry % "margin=20mm", "", 2),
            "empty": ("{article}", "", "page-style=empty", 1),
            "headings": ("{article}", "", "page-style=headings", 2),
            "fancy": ("{article}", geometry % "a4paper,margin=25mm" + fancy, "page-style=fancy", 3),
            "twoside": ("[twoside]{article}", geometry % "inner=45mm,outer=15mm,top=25mm,bottom=25mm"
                        + fancy, "page-style=fancy", 3),
            "koma": ("{scrartcl}", layers, "page-style=scrheadings", 3),
            "koma plain": ("{scrreprt}", layers, "", 2),
            "koma empty": ("{scrartcl}", layers, "page-style=empty", 1),
            "memoir": ("{memoir}", "", "", 2),
        }
        for name, (cls, preamble, options, blocks) in cases.items():
            for title in ("Lease", LONG):
                with self.subTest(name=name, title=title[:5]):
                    r = self.compile(DOC % (cls, preamble, r"\includeannex[title=all,%s]{lease.pdf}{%s}"
                                            % (options, title)))
                    self.assertEqual(len(r.sheets), 2)
                    for sheet in r.sheets:
                        self.assertApart(sheet)
                        gaps = [b - a for a, b in zip(sheet.black, sheet.black[1:]) if b - a > 4 * MM]
                        # Header, heading and footer are separate.
                        self.assertGreaterEqual(len(gaps) + 1, blocks)

    def test_heading_looks_like_the_headings_of_the_class(self):
        for cls, level in (("{article}", "section"), ("{scrartcl}", "section"), ("{report}", "chapter"),
                           ("[twoside,openright]{book}", "chapter"), ("{scrreprt}", "chapter"),
                           ("[twoside]{scrbook}", "chapter"), ("{memoir}", "chapter")):
            with self.subTest(cls=cls):
                r = self.compile(DOC % (cls, "", r"""
\%s*{Sample}Text
\includeannex[title=first]{lease.pdf}{Lease}
\includeannex[title=all]{lease.pdf}{Plan}""" % level))
                self.assertEqual(len(r.pages), 5)
                sample = dict(r.fonts[0])["Sample"]
                for page, heading in ((1, "Annex 1: Lease"), (3, "Annex 2: Plan"), (4, "Annex 2: Plan")):
                    self.assertEqual(dict(r.fonts[page]).get(heading), sample)
                    self.assertApart(r.sheets[page])
                    # No space of the class above a chapter heading.
                    self.assertLess(min(r.sheets[page].above), 20 * MM)

    def test_level_follows_toc(self):
        for cls in ("{article}", "{report}", "{scrreprt}", "{memoir}"):
            for level in ("part", "section", "subsection", "paragraph"):
                with self.subTest(cls=cls, level=level):
                    r = self.compile(DOC % (cls, "", r"""
\%s*{Sample}Text
\includeannex[title=first,toc=%s]{lease.pdf}{Lease}""" % (level, level)))
                    sample = next(f for p in r.fonts for s, f in p if s.startswith("Sample"))
                    page = next(i for i, p in enumerate(r.pages) if "Annex 1: Lease" in p)
                    self.assertEqual(dict(r.fonts[page])["Annex 1: Lease"], sample)
                    self.assertEqual(len(r.pages), page + 2)
                    self.assertApart(r.sheets[page])

    def test_titlesec_and_redefinition(self):
        r = self.compile(DOC % ("{report}", r"""\usepackage{titlesec}
\titleformat{\chapter}{\normalfont\itshape\huge}{\thechapter}{1em}{}""",
                                r"\chapter*{Sample}\includeannex[title=first]{lease.pdf}{Lease}"))
        self.assertEqual(dict(r.fonts[1])["Annex 1: Lease"], dict(r.fonts[0])["Sample"])
        self.assertLess(min(r.sheets[1].above), 20 * MM)
        r = self.compile(DOC % ("{article}", r"\renewcommand{\pdfannextitle}[1]{\centering *#1*\par}",
                                r"\includeannex[title=all]{lease.pdf}{Lease}"))
        for page, sheet in zip(r.pages, r.sheets):
            self.assertIn("*Annex 1: Lease*", page)
            self.assertApart(sheet)

    def test_letter_classes(self):
        for cls in ("letter", "scrlttr2"):
            with self.subTest(cls=cls):
                r = self.compile(DOC % ("{%s}" % cls, "", r"""
\begin{letter}{You}\opening{Dear}See \annexref{a}.\closing{Yours}\end{letter}
\includeannex[label=a,title=first]{lease.pdf}{Lease}"""))
                self.assertEqual(len(r.pages), 3)
                self.assertIn("Annex 1: Lease", r.pages[1])
                self.assertApart(r.sheets[1])

    def test_text_after_the_annex_is_unchanged(self):
        body = r"""\pagestyle{headings}
\chapter{One}Text \nameref{after}.
\includeannex[%s]{a3.pdf}{Lease}\label{after}
\makeatletter\typeout{STATE: \if@nobreak nobreak\else ok\fi, \if@twoside two\else one\fi, \@currentHref}\makeatother
Paragraph.\clearpage Next page.\clearpage Last page."""
        for cls in ("[twoside]{report}", "[twoside]{scrreprt}", "[twoside]{memoir}"):
            for title in ("first", "all"):
                with self.subTest(cls=cls, title=title):
                    plain = self.compile(DOC % (cls, "", body % "title=none"), sheets=False, runs=3)
                    titled = self.compile(DOC % (cls, "", body % f"title={title}"), sheets=False, runs=3)
                    self.assertIn("STATE: ok, two, pdfannex.1", titled.log)
                    self.assertEqual(len(titled.pages), len(plain.pages))
                    self.assertEqual(titled.pages[-3:], plain.pages[-3:])

    def test_layouts_and_space(self):
        """Every layout keeps its own space; the heading only takes more from the top."""
        width, height = 210 * MM, 297 * MM
        for options, side, bottom in (
            ("layout=footer-safe", .05 * width, .05 * height + 5 * MM),
            ("layout=framed", .075 * width, .075 * height),
            ("margin=20mm", 20 * MM, 20 * MM),
            ("margin=10mm,footer-space=30mm", 10 * MM, 40 * MM),
            ("frame", 0, 0), ("nup=2x1", 0, 0), ("frame=false", 0, 0),
        ):
            with self.subTest(options=options):
                r = self.compile(DOC % ("[a4paper]{article}", "", r"""
\includeannex[title=all,pages=1,page-style=empty,%s]{lease.pdf}{Lease}""" % options))
                sheet = r.sheets[0]
                self.assertIn("Annex 1: Lease", r.pages[0])
                # frame draws a black border at the edge of the included page.
                if "frame" not in options or options == "frame=false":
                    self.assertApart(sheet) if "nup" not in options else None
                self.assertGreaterEqual(sheet.left, side - 2)
                self.assertGreaterEqual(sheet.height - 1 - sheet.bottom, bottom - 2)

    def test_other_page_sizes(self):
        for name in ("small", "wide"):
            with self.subTest(name=name):
                r = self.compile(DOC % ("{article}", "", r"\includeannex[title=all]{%s.pdf}{Lease}" % name))
                for sheet in r.sheets:
                    self.assertEqual(sheet.inside, [])
                    self.assertTrue(sheet.above)

    def test_setup_and_two_columns(self):
        r = self.compile(DOC % ("[twocolumn]{article}", r"\pdfannexsetup{title=first}", r"""
Text\includeannex{lease.pdf}{%s}\includeannex[title=none]{lease.pdf}{Plan}""" % LONG))
        self.assertEqual(len(r.pages), 5)
        self.assertApart(r.sheets[1])
        self.assertNotIn("Annex", r.pages[3])

    def test_placeholder_shows_its_title_once(self):
        source = "pdfannex://mock/1"
        r = self.compile(DOC % ("{article}", "", r"\includeannex[title=all]{%s}{Lease}" % source), sheets=False,
                         resolved=r"\PdfAnnexProvideMissingArtifact{%s}{resource-not-found}"
                         % source.encode().hex().upper())
        self.assertEqual(len(r.pages), 1)
        self.assertEqual(r.pages[0].count("Annex 1: Lease"), 1)

    def test_no_room(self):
        log = self.compile(DOC % ("{article}", "", r"""
\includeannex[title=first,footer-space=250mm]{lease.pdf}{Lease}"""), check=False)
        self.assertIn("No room for the title of annex 1", " ".join(log.split()))


if __name__ == "__main__":
    unittest.main()
