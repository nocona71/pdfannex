r"""Check that \ref, \pageref, \nameref and \autoref work with annex labels."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "testfiles"))
import locked  # noqa: E402
ENGINES = [e for e in ("pdflatex", "lualatex", "xelatex") if shutil.which(e)]
DOC = r"""\documentclass{article}
\usepackage{pdfannex}
%s
\begin{document}
%s
\end{document}
"""
SOURCE = "pdfannex://mock/1"


@unittest.skipUnless(ENGINES and shutil.which("pdftohtml"), "tools missing")
class StandardReferences(unittest.TestCase):
    def compile(self, body, preamble="", engine="pdflatex", files=None):
        """Return the first sheet without spaces, the sheets it links to, the bookmarks and
        the log."""
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            shutil.copy(ROOT / "testfiles/support/a3.pdf", d)
            for name, content in (files or {}).items():
                (d / name).parent.mkdir(exist_ok=True)
                (d / name).write_text(content)
            (d / "host.tex").write_text(DOC % (preamble, body))
            env = locked.environment(tmp)
            for _ in range(3):
                run = subprocess.run([engine, "-interaction=nonstopmode", "host.tex"], cwd=d,
                                     capture_output=True, text=True, errors="replace", env=env)
                self.assertEqual(run.returncode, 0, run.stdout[-2000:])
            xml = subprocess.run(["pdftohtml", "-xml", "-i", "-stdout", "host.pdf"], cwd=d,
                                 capture_output=True, check=True).stdout
            root = ET.fromstring(xml)
            page = root.find("page")
            targets = [a.get("href").rpartition("#")[2] for a in page.iter("a")]
            return ("".join("".join(page.itertext()).split()),
                    {int(sheet) for sheet in targets if sheet},
                    [item.text for item in root.iter("item")],
                    " ".join((d / "host.log").read_text(errors="replace").split()))

    def test_commands_and_places(self):
        body = r"""
R\ref{a}, P\pageref{a}, S\ref*{a}, N\nameref{a}, A\autoref{a}, \MakeUppercase{up\ref{a}}.
Text\footnote{Foot\ref{a}/\pageref{a}}
\begin{table}[h]\caption{Caption\ref{a}/\pageref{a}}\end{table}
\section{Heading \ref{a}/\pageref{a}}
\includeannex{a3.pdf}{First}
\includeannex[label=a]{a3.pdf}{Lease \& \emph{more}}"""
        for engine in ENGINES:
            with self.subTest(engine=engine):
                text, sheets, marks, log = self.compile(body, engine=engine)
                self.assertIn("R2,P5,S2,NLease&more,AAnnex2,UP2.", text)
                for place in ("Foot2/5", "Caption2/5", "Heading2/5"):
                    self.assertIn(place, text)
                self.assertIn(5, sheets)
                self.assertNotIn(2, sheets)
                self.assertEqual(marks[0], "Heading 2/5")
                self.assertNotIn("undefined", log.lower().partition("host.aux")[2])

    def test_names(self):
        text, _, _, _ = self.compile(
            r"\ref{a}, \autoref{a}\includeannex[label=a]{a3.pdf}{Lease}",
            r"\pdfannexsetup{annex-name=Appendix}\renewcommand\theannex{\Alph{annex}}")
        self.assertTrue(text.startswith("A,AppendixA"), text)

    def test_label_of_the_document_wins(self):
        refs = r"\ref{a}/\pageref{a}/\annexref{a}/\annexpageref{a}\clearpage"
        annex = r"\includeannex[label=a]{a3.pdf}{Lease}"
        section = r"\section{One}\section{Two}\label{a}\clearpage"
        for name, body, expected in (("section first", section + annex, "2/2/Annex1/3"),
                                     ("annex first", annex + section, "2/5/Annex1/2")):
            with self.subTest(name=name):
                text, _, _, log = self.compile(refs + body)
                self.assertTrue(text.startswith(expected), text)
                self.assertNotIn("multiply", log)
                self.assertNotIn("may have changed", log)
                self.assertIn("The label 'a' is also used outside pdfannex", log)

    def test_log_is_silent_otherwise(self):
        _, _, _, log = self.compile(
            r"\ref{a}\includeannex[label=a]{a3.pdf}{One}\includeannex[label=a]{a3.pdf}{Two}")
        self.assertNotIn("also used outside", log)

    def test_placeholder(self):
        text, sheets, _, _ = self.compile(
            r"\ref{a}/\pageref{a}\includeannex[label=a]{%s}{Lease}" % SOURCE,
            files={".pdfannex/resolved.tex":
                   r"\PdfAnnexProvideMissingArtifact{%s}{not-found}" % SOURCE})
        self.assertTrue(text.startswith("1/2"), text)
        self.assertEqual(sheets, {2})

    def test_aux_file_of_an_older_version(self):
        text, _, _, _ = self.compile(
            r"\ref{a}/\pageref{a}\includeannex[label=a]{a3.pdf}{Lease}",
            files={"host.aux": "\\relax\n\\pdfannex@newlabel{a}{1}{2}\n"
                               "\\pdfannex@sheet{a}{1}{1.1}{2}\n\\pdfannex@loa{1}{Lease}{2}\n"})
        self.assertTrue(text.startswith("1/2"), text)


if __name__ == "__main__":
    unittest.main()
