"""Smoke-test the classes named in spec/05 that no other test covers."""

from pathlib import Path
import shutil
import unittest

from test_list_heading import build

DOC = r"""\documentclass{%s}
\usepackage{pdfannex}
\begin{document}
Body, see \annexref{a}.
\listofannexes
\includeannex[label=a]{a3.pdf}{Three}
\end{document}
"""


@unittest.skipUnless(shutil.which("pdflatex") and shutil.which("pdftotext"), "tools missing")
class Classes(unittest.TestCase):
    def test_annex_list_and_reference(self):
        for name in ("report", "scrartcl", "memoir"):
            with self.subTest(name):
                text = build(DOC % name)
                self.assertIn("see Annex 1", text)
                self.assertIn("Annex 1: Three", text)


if __name__ == "__main__":
    unittest.main()
