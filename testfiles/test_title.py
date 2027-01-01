"""Check title=page: a page with the heading of the annex before its PDF."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "testfiles"))
import locked  # noqa: E402
from test_toc import outline  # noqa: E402
ENGINES = [e for e in ("pdflatex", "lualatex", "xelatex") if shutil.which(e)]
DOC = r"""\documentclass%s
\usepackage{pdfannex}
%s
\begin{document}
%s
\end{document}
"""


class Result:
    def __init__(self, folder, log):
        self.log = log
        self.aux = (folder / "host.aux").read_text(errors="replace")
        xml = subprocess.run(["pdftohtml", "-xml", "-i", "-stdout", "host.pdf"], cwd=folder,
                             capture_output=True, check=True).stdout
        root = ET.fromstring(xml)
        fonts = {f.get("id"): (f.get("size"), f.get("family").rpartition("+")[2])
                 for f in root.iter("fontspec")}
        self.pages, self.fonts, self.links = [], [], []
        for page in root.iter("page"):
            texts = [("".join(t.itertext()).strip(), t) for t in page.iter("text")]
            self.pages.append(" ".join(s for s, _ in texts if s))
            self.fonts.append([(s, fonts[t.get("font")]) for s, t in texts if s])
            self.links.append([int(a.get("href").rpartition("#")[2])
                               for a in page.iter("a") if a.get("href").rpartition("#")[2]])
        top = root.find("outline")
        self.bookmarks = outline(top) if top is not None else []


@unittest.skipUnless(ENGINES and shutil.which("pdftohtml"), "tools missing")
class TitlePage(unittest.TestCase):
    def compile(self, doc, engine="pdflatex", resolved=None, check=True):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            shutil.copy(ROOT / "testfiles/support/a3.pdf", d)
            if resolved:
                (d / ".pdfannex").mkdir()
                (d / ".pdfannex/resolved.tex").write_text(resolved)
            (d / "host.tex").write_text(doc)
            env = locked.environment(tmp)
            for _ in range(3):
                run = subprocess.run([engine, "-interaction=nonstopmode", "host.tex"], cwd=d,
                                     capture_output=True, text=True, errors="replace", env=env)
                if not check:
                    return run.stdout
                self.assertEqual(run.returncode, 0, run.stdout[-2000:])
            self.assertNotIn("Overfull", run.stdout)
            self.assertNotIn("destination with the same", run.stdout)
            self.assertNotIn("has been referenced but does not exist", run.stdout)
            return Result(d, run.stdout)

    def test_everything_leads_to_the_title_page(self):
        doc = DOC % ("{article}", "", r"""
\annexref{a}, \annexpageref{a}, \annexpageref[1]{a}, \annexpageref[last]{a}, \pageref{after}
\tableofcontents
\listofannexes
\includeannex[label=a,title=page,toc]{a3.pdf}{Lease \& \emph{terms}}
\label{after}
\includeannex[label=b]{a3.pdf}{Plain}""")
        for engine in ENGINES:
            with self.subTest(engine=engine):
                r = self.compile(doc, engine)
                self.assertEqual(len(r.pages), 8)
                self.assertRegex(r.pages[0], r"Annex 1 ?, 2 ?, 3 ?, 5 ?, 2")
                self.assertIn("Annex 1: Lease & terms", r.pages[1])
                self.assertNotIn("Annex 1", " ".join(r.pages[2:]))
                self.assertNotIn("Annex 2", " ".join(r.pages[5:]))
                self.assertEqual([p for _, _, p in r.bookmarks], [2, 6])
                self.assertEqual(set(r.links[0]), {2, 3, 5, 6})
                self.assertEqual(r.aux.count(r"\contentsline{section}")
                                 + r.aux.count(r"\contentsline {section}"), 1)

    def test_heading_looks_like_the_headings_of_the_class(self):
        cases = {
            "{article}": "section", "{scrartcl}": "section", "{report}": "chapter",
            "[twoside]{book}": "chapter", "{scrreprt}": "chapter",
            "[twoside]{scrbook}": "chapter", "{memoir}": "chapter",
        }
        for cls, level in cases.items():
            with self.subTest(cls=cls):
                r = self.compile(DOC % (cls, "", r"""
\%s*{Sample}Text
\includeannex[title=page]{a3.pdf}{Lease}
\includeannex[title=page]{a3.pdf}{Plan}""" % level))
                # The annex starts on the next page, also in two-sided documents.
                self.assertEqual(len(r.pages), 9)
                sample = dict(r.fonts[0])["Sample"]
                for page, heading in ((1, "Annex 1: Lease"), (5, "Annex 2: Plan")):
                    self.assertEqual(dict(r.fonts[page]).get(heading), sample)

    def test_level_follows_toc(self):
        for cls in ("{article}", "{report}", "{scrreprt}", "{memoir}"):
            for level in ("part", "section", "subsection", "paragraph"):
                with self.subTest(cls=cls, level=level):
                    r = self.compile(DOC % (cls, "", r"""
\%s*{Sample}Text
\clearpage
\includeannex[title=page,toc=%s]{a3.pdf}{Lease}""" % (level, level)))
                    sample = next(f for p in r.fonts for s, f in p if s.startswith("Sample"))
                    page = next(i for i, p in enumerate(r.pages) if "Annex 1: Lease" in p)
                    self.assertEqual(dict(r.fonts[page])["Annex 1: Lease"], sample)
                    self.assertEqual(len(r.pages), page + 4)
                    self.assertEqual([p for _, _, p in r.bookmarks], [page + 1])

    def test_titlesec_and_redefinition(self):
        r = self.compile(DOC % ("{article}", r"""\usepackage{titlesec}
\titleformat{\section}{\normalfont\itshape\huge}{\thesection}{1em}{}""",
                                r"\section*{Sample}\includeannex[title=page]{a3.pdf}{Lease}"))
        self.assertEqual(dict(r.fonts[1])["Annex 1: Lease"], dict(r.fonts[0])["Sample"])
        r = self.compile(DOC % ("{article}", r"\renewcommand{\pdfannextitle}[1]{\centering *#1*\par}",
                                r"\includeannex[title=page]{a3.pdf}{Lease}"))
        self.assertIn("*Annex 1: Lease*", r.pages[0])
        self.assertEqual(len(r.pages), 4)

    def test_letter_classes(self):
        for cls in ("letter", "scrlttr2"):
            with self.subTest(cls=cls):
                r = self.compile(DOC % ("{%s}" % cls, "", r"""
\begin{letter}{You}\opening{Dear}See \annexref{a}.\closing{Yours}\end{letter}
\includeannex[label=a,title=page]{a3.pdf}{Lease}"""))
                self.assertEqual(len(r.pages), 5)
                self.assertIn("Annex 1: Lease", r.pages[1])

    def test_text_after_the_annex_is_unchanged(self):
        """Title, indentation and the heads must not leak out of the title page."""
        body = r"""\pagestyle{headings}
\chapter{One}Text \nameref{after}.
\includeannex[%s]{a3.pdf}{Lease}\label{after}
\makeatletter\typeout{STATE: \if@nobreak nobreak\else ok\fi, \if@twoside two\else one\fi, \@currentHref}\makeatother
Paragraph.\clearpage Next page.\clearpage Last page."""
        for cls in ("[twoside]{report}", "[twoside]{scrreprt}", "[twoside]{memoir}"):
            with self.subTest(cls=cls):
                plain = self.compile(DOC % (cls, "", body % "title=none"))
                titled = self.compile(DOC % (cls, "", body % "title=page"))
                self.assertIn("STATE: ok, two, pdfannex.1", titled.log)
                self.assertRegex(titled.pages[0], r"Text Lease ?\.")
                self.assertEqual(len(titled.pages), len(plain.pages) + 1)
                # One more page swaps left and right heads, so compare two pages together.
                words = [sorted(re.findall(r"[A-Za-z]+", " ".join(r.pages[-2:]).lower())) for r in (plain, titled)]
                self.assertEqual(words[1], words[0])

    def test_other_options(self):
        for options, pages in {
            "nup=2x1": 3, "pages=2": 2, "frame": 4, "layout=footer-safe": 4,
            "bookmark=false,list=false": 4, "pagination=continue": 4,
        }.items():
            with self.subTest(options=options):
                r = self.compile(DOC % ("{article}", "", r"""
Text \annexpageref{a}.\includeannex[title=page,label=a,%s]{a3.pdf}{Lease}""" % options))
                self.assertEqual(len(r.pages), 1 + pages)
                self.assertRegex(r.pages[0], r"Text 2 ?\.")

    def test_setup_and_two_columns(self):
        for cls in ("[twocolumn]{article}", "[twocolumn]{report}"):
            with self.subTest(cls=cls):
                r = self.compile(DOC % (cls, r"\pdfannexsetup{title=page}", r"""
Text\includeannex{a3.pdf}{Lease}\includeannex[title=none]{a3.pdf}{Plan}"""))
                self.assertEqual(len(r.pages), 8)
                self.assertIn("Annex 1: Lease", r.pages[1])

    def test_page_style(self):
        r = self.compile(DOC % ("{report}", r"\pdfannexsetup{title=page,page-style=empty}",
                                r"Text\includeannex{a3.pdf}{Lease}"))
        self.assertEqual(r.pages[1], "Annex 1: Lease")

    def test_placeholder_has_a_title_page(self):
        source = "pdfannex://mock/1"
        r = self.compile(DOC % ("{article}", "", r"""
\annexpageref{a}, \annexpageref[1]{a}\includeannex[label=a,title=page]{%s}{Lease}""" % source),
            resolved=r"\PdfAnnexProvideMissingArtifact{%s}{resource-not-found}" % source.encode().hex().upper())
        self.assertEqual(len(r.pages), 3)
        self.assertRegex(r.pages[0], r"2 ?, 3")
        self.assertIn("Annex 1: Lease", r.pages[1])
        self.assertIn("placeholder", r.pages[2])

    def test_wrong_values(self):
        for option, message in (("title=first", "Unknown title 'first'"),
                                ("title", "requires a value")):
            with self.subTest(option=option):
                log = self.compile(DOC % ("{article}", "", r"\includeannex[%s]{a3.pdf}{Lease}" % option),
                                   check=False)
                self.assertIn(message, " ".join(log.split()))


if __name__ == "__main__":
    unittest.main()
