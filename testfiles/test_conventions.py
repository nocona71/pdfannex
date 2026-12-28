r"""Check that pdfannex works like other LaTeX packages: warnings about references, \label,
package options, words that follow the language, and the file search of \includepdf."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "cli" / "pdfannex"
ENGINES = [e for e in ("pdflatex", "lualatex", "xelatex") if shutil.which(e)]
DOC = r"""\documentclass%s
%s
\begin{document}
%s
\end{document}
"""
PACKAGE = r"\usepackage{pdfannex}"
ANNEX = r"\includeannex[label=a]{a3.pdf}{Lease}"


def has_file(name):
    return shutil.which("kpsewhich") and subprocess.run(
        ["kpsewhich", name], capture_output=True).returncode == 0


@unittest.skipUnless(ENGINES and shutil.which("pdftotext"), "tools missing")
class Conventions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        (self.dir / "scans").mkdir()
        shutil.copy(ROOT / "testfiles/support/a3.pdf", self.dir)
        shutil.copy(ROOT / "testfiles/support/a3.pdf", self.dir / "scans/deep.pdf")
        self.env = dict(os.environ, HOME=self.tmp.name,
                        TEXINPUTS=f"{ROOT / 'tex'}{os.pathsep}")

    def compile(self, body, preamble=PACKAGE, cls="{article}", engine="pdflatex", runs=3,
                fails=False):
        """Return the text of each sheet without spaces, and the log of each run."""
        (self.dir / "host.tex").write_text(DOC % (cls, preamble, body), encoding="utf-8")
        for old in ("host.aux", "host.toc", "host.out"):
            (self.dir / old).unlink(missing_ok=True)
        logs = []
        for _ in range(runs):
            run = subprocess.run([engine, "-interaction=nonstopmode", "host.tex"], cwd=self.dir,
                                 capture_output=True, text=True, errors="replace", env=self.env)
            logs.append(" ".join((self.dir / "host.log").read_text(errors="replace").split()))
            errors = [line for line in run.stdout.splitlines() if line.startswith("!")]
            self.assertEqual(run.returncode != 0, fails, errors)
        text = subprocess.run(["pdftotext", "-enc", "UTF-8", "host.pdf", "-"], cwd=self.dir,
                              capture_output=True).stdout.decode("utf-8", "replace")
        return ["".join(sheet.split()) for sheet in text.split("\f")], logs

    def unicode_engine(self):
        engine = next((e for e in ENGINES if e != "pdflatex"), None)
        if not engine:
            self.skipTest("LuaLaTeX and XeLaTeX missing")
        return engine

    # Warnings

    def test_undefined_references_give_the_usual_warnings(self):
        body = r"\annexref{t1} \annexpageref{t2} \annexpageref[2]{t3} \annexlink{t4}{text}"
        for engine in ENGINES:
            with self.subTest(engine=engine):
                _, logs = self.compile(body, engine=engine, runs=2)
                for label in ("t1", "t2", "t3", "t4"):
                    self.assertIn(f"LaTeX Warning: Reference `{label}' on page 1 undefined",
                                  logs[-1])
                self.assertIn("There were undefined references", logs[-1])
                self.assertNotIn("has been referenced but does not exist", logs[-1])

    def test_missing_page_of_an_annex(self):
        sheets, logs = self.compile(r"X\annexpageref[9]{a}" + ANNEX)
        self.assertIn("X??", sheets[0])
        self.assertIn("Reference `a' (page 9 of the annex) on page 1 undefined", logs[-1])

    def test_undefined_reference_in_a_heading(self):
        _, logs = self.compile(r"\tableofcontents\section{See \annexref{typo}}")
        self.assertIn("Reference `typo' on page 1 undefined", logs[-1])

    def test_defined_references_are_silent(self):
        for engine in ENGINES:
            with self.subTest(engine=engine):
                _, logs = self.compile(
                    r"\listofannexes\annexref{a}\annexpageref[1]{a}" + ANNEX, engine=engine)
                self.assertNotIn("undefined", logs[-1].partition("host.aux")[2])
                self.assertNotIn("may have changed", logs[-1])

    def test_rerun_is_announced(self):
        refs = r"\listofannexes X"
        _, logs = self.compile(refs + ANNEX, runs=2)
        self.assertIn("Label(s) may have changed", logs[0])
        self.assertNotIn("may have changed", logs[1])
        # The annex moves by one page: the run that notices it asks for another one.
        for body, expected in ((refs + r"\newpage Y" + ANNEX, True),
                               (refs + r"\newpage Y" + ANNEX, False),
                               (refs + r"\newpage Y" + ANNEX.replace("Lease", "Rent"), True)):
            (self.dir / "host.tex").write_text(DOC % ("{article}", PACKAGE, body))
            subprocess.run(["pdflatex", "-interaction=nonstopmode", "host.tex"], cwd=self.dir,
                           capture_output=True, env=self.env)
            log = " ".join((self.dir / "host.log").read_text(errors="replace").split())
            self.assertEqual("may have changed" in log, expected, body)

    @unittest.skipUnless(has_file("german.ldf"), "babel-german missing")
    def test_rerun_is_not_announced_forever(self):
        body = (r"""\shorthandon{"}\listofannexes\include{part}"""
                r"""\includeannex[label=b,toc]{a3.pdf}{"Uber \emph{A \& B} 50\% \ss}""")
        (self.dir / "part.tex").write_text(ANNEX)
        _, logs = self.compile(body, r"\usepackage[ngerman]{babel}" + PACKAGE)
        self.assertNotIn("may have changed", logs[-1])

    # \label

    def test_label_after_an_annex(self):
        body = (r"\section{One}\section{Two}N\ref{x}\nameref{x}\autoref{x}." + ANNEX
                + r"\includeannex{a3.pdf}{Second}\label{x}Z")
        for engine in ENGINES:
            with self.subTest(engine=engine):
                sheets, logs = self.compile(body, engine=engine)
                self.assertIn("N2SecondAnnex2.", sheets[0])
                self.assertNotIn("undefined", logs[-1].partition("host.aux")[2])
                self.assertNotIn("same identifier", logs[-1])
                self.assertEqual(len(sheets) - 1, 8)  # no additional page

    def test_page_of_a_label_after_an_annex(self):
        # At the end of the document no page follows that could write the label.
        plain = r"\includeannex{a3.pdf}{Lease}\label{x}"
        cases = {"last": (plain, "N1P2."), "last, line break": (plain + "\n", "N1P2."),
                 "before an annex": (plain + ANNEX, "N1P2."),
                 "two labels": (plain + r"\label{y}\label{z}", "N1P2."),
                 "before text": (plain + "Z", "N1P2."),
                 "included file": (r"\include{part}", "N1P2."),
                 "after text": (plain.replace(r"\label", r"Z\label"), "N1P5.")}
        (self.dir / "part.tex").write_text(plain)
        for engine in ENGINES:
            chosen = cases if engine == "pdflatex" else {"last": cases["last"]}
            for name, (body, expected) in chosen.items():
                with self.subTest(engine=engine, name=name):
                    sheets, logs = self.compile(r"N\ref{x}P\pageref{x}." + body, engine=engine)
                    self.assertIn(expected, sheets[0])
                    self.assertNotIn("undefined", logs[-1].partition("host.aux")[2])
                    self.assertNotIn("may have changed", logs[-1])

    def test_nofiles(self):
        _, logs = self.compile("X" + ANNEX + r"\label{x}", PACKAGE + r"\nofiles", runs=1)
        self.assertNotIn("newlabel", logs[0])

    def test_label_of_a_section_after_an_annex(self):
        sheets, _ = self.compile(r"N\ref{s}." + ANNEX + r"\section{One}\label{s}")
        self.assertIn("N1.", sheets[0])

    @unittest.skipUnless(has_file("cleveref.sty"), "cleveref missing")
    def test_label_with_cleveref(self):
        sheets, _ = self.compile(
            r"\section{One}\section{Two}N\cref{x}." + ANNEX + r"\label{x}Z",
            PACKAGE + r"\usepackage{cleveref}\crefname{annex}{annex}{annexes}")
        self.assertIn("Nannex1.", sheets[0])

    # Package options

    def test_package_options(self):
        cases = {
            "options": r"\usepackage[toc=section, annex-name={Exhibit A,}]{pdfannex}",
            "setup wins": r"\usepackage[toc=none, annex-name=X]{pdfannex}"
                          r"\pdfannexsetup{toc=section, annex-name={Exhibit A,}}",
            "loaded again": PACKAGE + r"\usepackage[toc=section, annex-name={Exhibit A,}]{pdfannex}",
        }
        for name, preamble in cases.items():
            with self.subTest(name=name):
                sheets, _ = self.compile(r"\tableofcontents" + ANNEX, preamble)
                self.assertIn("ExhibitA,1:Lease", sheets[0])

    def test_options_of_loaded_packages(self):
        """The orders described in the manual."""
        for name, preamble in (
                ("before", r"\usepackage[colorlinks]{hyperref}" + PACKAGE),
                ("setup", PACKAGE + r"\hypersetup{colorlinks}\bookmarksetup{numbered}")):
            with self.subTest(name=name):
                _, logs = self.compile(ANNEX, preamble, runs=1)
                self.assertIn("Link coloring ON", logs[0])
        _, logs = self.compile(ANNEX, PACKAGE + r"\usepackage[colorlinks]{hyperref}", runs=1,
                               fails=True)
        self.assertIn("Option clash for package hyperref", logs[0])

    def test_unknown_package_option(self):
        _, logs = self.compile("X", r"\usepackage[colour]{pdfannex}", runs=1, fails=True)
        self.assertIn("Unknown option 'colour' for package pdfannex", logs[0])

    def test_class_options_are_not_package_options(self):
        # KOMA-Script has a class option toc with other values.
        for cls in ("[toc=bibliography,frame]{scrartcl}", "[toc=section]{article}"):
            with self.subTest(cls=cls):
                sheets, logs = self.compile("X" + ANNEX, cls=cls)
                self.assertNotIn("Unknown toc level", logs[-1])
                self.assertFalse((self.dir / "host.toc").exists())

    # Words

    def words(self, preamble, body=""):
        sheets, _ = self.compile(r"\listofannexes R\annexref{a}." + body + ANNEX, preamble)
        return sheets[0]

    def test_default_words(self):
        text = self.words(PACKAGE)
        self.assertTrue(text.startswith("Annexes"), text)
        self.assertIn("RAnnex1.", text)

    @unittest.skipUnless(has_file("german.ldf"), "babel-german missing")
    def test_words_follow_babel(self):
        babel = r"\usepackage[ngerman]{babel}"
        for name, preamble in (("babel first", babel + PACKAGE), ("babel last", PACKAGE + babel)):
            with self.subTest(name=name):
                text = self.words(preamble)
                self.assertTrue(text.startswith("Anlagen"), text)
                self.assertIn("Anlage1:Lease", text)
                self.assertIn("RAnlage1.", text)

    @unittest.skipUnless(has_file("german.ldf"), "babel-german missing")
    def test_change_of_language(self):
        babel = r"\usepackage[ngerman,english]{babel}"
        text = self.words(babel + PACKAGE, r"\selectlanguage{ngerman}G\annexref{a}.")
        self.assertIn("RAnnex1.GAnlage1.", text)

    @unittest.skipUnless(has_file("german.ldf"), "babel-german missing")
    def test_own_words(self):
        babel = r"\usepackage[ngerman]{babel}"
        own = r"\addto\captionsngerman{\def\annexname{Anhang}}"
        for name, preamble in (
                ("captions", babel + PACKAGE + own),
                ("captions before the package", babel + own + PACKAGE),
                ("option", babel + PACKAGE + r"\pdfannexsetup{annex-name=Anhang}")):
            with self.subTest(name=name):
                self.assertIn("RAnhang1.", self.words(preamble))
        self.assertIn("RExhibit1.", self.words(PACKAGE + r"\renewcommand\annexname{Exhibit}"))

    def test_word_list(self):
        """Check the form of pdfannex-words.def and the words of every language. They are
        read from the log, because the default fonts do not have every script."""
        lines = (ROOT / "tex/pdfannex-words.def").read_text(encoding="utf-8").splitlines()
        entries = [line for line in lines[1:] if line and line[0] != "%" and line != r"\endinput"]
        languages, body, expected = [], "", []
        for line in entries:
            match = re.fullmatch(r"\\pdfannexwords\{([a-z, ]+)\}\{([^{}]+)\}\{([^{}]+)\}", line)
            self.assertTrue(match, f"Wrong form, expected three parts in braces: {line}")
            for language in match[1].split(","):
                languages.append(language.strip())
                body += r"\def\languagename{%s}\typeout{(\annexname/\listannexname)}" % languages[-1]
                expected.append("(%s/%s)" % (match[2], match[3]))
        self.assertEqual(len(languages), len(set(languages)), "a language is listed twice")
        self.assertEqual(entries, sorted(entries), "the lines are not in alphabetical order")
        _, logs = self.compile("X" + body, engine=self.unicode_engine(), runs=1)
        for words in expected:
            self.assertIn(words, logs[0])

    def test_words_for_another_language(self):
        sheets, _ = self.compile(
            r"\listofannexes R\annexref{a}." + ANNEX,
            PACKAGE + r"\pdfannexwords{polish, other}{Załącznik do}{Załączniki}"
            r"\AtBeginDocument{\def\languagename{polish}}", engine=self.unicode_engine())
        text = sheets[0]
        self.assertTrue(text.startswith("Załączniki"), text)
        self.assertIn("RZałącznikdo1.", text)

    @unittest.skipUnless(has_file("gloss-german.ldf") and "lualatex" in ENGINES,
                         "polyglossia or LuaLaTeX missing")
    def test_words_follow_polyglossia(self):
        sheets, _ = self.compile(
            r"\listofannexes R\annexref{a}." + ANNEX,
            r"\usepackage{polyglossia}\setdefaultlanguage{german}" + PACKAGE, engine="lualatex")
        self.assertIn("RAnlage1.", sheets[0])

    # File search

    def test_same_search_as_includepdf(self):
        path = r"\graphicspath{{nowhere/}{scans/}}"
        for engine in ENGINES:
            for name, setup in (("a3", ""), ("./a3", ""), ("scans/deep", ""),
                                ("deep.pdf", path), ("deep", path), ("a3.pdf", path)):
                with self.subTest(engine=engine, name=name):
                    sheets, _ = self.compile(r"X\includeannex{%s}{Doc}" % name, PACKAGE + setup,
                                             engine=engine, runs=1)
                    self.assertEqual(len(sheets) - 1, 4)

    def test_missing_file(self):
        for name in ("typo", "typo.pdf", "scans"):
            with self.subTest(name=name):
                _, logs = self.compile(r"X\includeannex{%s}{Doc}" % name,
                                       PACKAGE + r"\graphicspath{{scans/}}", runs=1, fails=True)
                self.assertIn(f"File '{name}' not found", logs[0])

    @unittest.skipUnless(shutil.which("texlua"), "texlua missing")
    def test_locked_files_are_found_the_same_way(self):
        body = r"X\includeannex{deep}{One}\includeannex{a3}{Two}"
        preamble = PACKAGE + r"\graphicspath{{scans/}}"

        def cli(*args):
            run = subprocess.run(["texlua", str(CLI), *args], cwd=self.dir, env=self.env,
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

        cli("init")
        self.compile(body, preamble, runs=1)
        cli("prepare", "host.tex")
        (self.dir / "scans/deep.pdf").unlink()
        (self.dir / "a3.pdf").unlink()
        sheets, _ = self.compile(body, preamble, runs=1)
        self.assertEqual(len(sheets) - 1, 7)


if __name__ == "__main__":
    unittest.main()
