"""Every supported file name builds; every other one fails with a clear message."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unicodedata
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "cli" / "pdfannex"
ENGINES = ("pdflatex", "xelatex", "lualatex")
NEEDS = all(shutil.which(tool) for tool in (*ENGINES, "texlua", "pdftotext"))

# Windows limits the whole path to 260 characters.
LONG = 100 if os.name == "nt" else 200

# (file name, spelling in the document if it differs from the name)
SUPPORTED = [
    ("a$b.pdf", None), ("a^b.pdf", None), ("a~b.pdf", None), ("a{b}.pdf", None),
    ("a'b.pdf", None), ("a`b.pdf", None), ("a<b>.pdf", None), ("|a.pdf", None),
    ("a|b.pdf", None), ("a*b.pdf", None), ("a!;.pdf", None), ("a[1](2).pdf", None),
    ("a,b=c.pdf", None), ("a+@:.pdf", None), (" a.pdf", None), ("a .pdf", None),
    ("a.b..c.pdf", None), ("a.PDF", None), (".a.pdf", None), ("n" * LONG + ".pdf", None),
    (unicodedata.normalize("NFC", "é.pdf"), None),
    (unicodedata.normalize("NFD", "é.pdf"), None),
    ("文書.pdf", None), ("ملف.pdf", None),
    ("äöüß.pdf", None), ("a#f.pdf", r"a\#f.pdf"),
    ("x.pdf", "./x.pdf"), ("s/x.pdf", "s//x.pdf"), ("d,e/a,b.pdf", None),
]

CHARACTER = "double quote or backslash"
NOT_FOUND = "not found"
# (file name, spelling, message without the CLI, works when locked)
REFUSED = [
    ('a"b.pdf', None, CHARACTER, True),
    ("a\\b.pdf", r"a\textbackslash b.pdf", CHARACTER, False),
    ("a{b}.pdf", r"a\{b\}.pdf", CHARACTER, False),
    ("annexfile", None, "needs an extension", True),
    ("a  b.pdf", None, NOT_FOUND, False),   # TeX collapses the spaces
    ("a\tb.pdf", None, NOT_FOUND, False),   # TeX reads a tab as a space
    ("a^^41.pdf", None, NOT_FOUND, False),  # TeX notation for "A"
]
if os.name == "nt":  # Windows has no such file names
    SUPPORTED, REFUSED = ([case for case in cases if not re.search(r'[<>:"|?*\\\x00-\x1f]', case[0])]
                          for cases in (SUPPORTED, REFUSED))
EMOJI = "a\U0001F600.pdf"


def run(cmd, cwd):
    env = dict(os.environ, HOME=str(cwd), TEXINPUTS=f"{ROOT / 'tex'}{os.pathsep}")
    return subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=120, env=env,
                          stdin=subprocess.DEVNULL)


def output(result):
    text = (result.stdout + result.stderr).decode("utf-8", "replace")
    return " ".join(text.replace("(pdfannex)", "").split())


def build(cwd, engine):
    """Return None if the annex is in the output, else what was printed."""
    (cwd / "host.pdf").unlink(missing_ok=True)
    result = run([engine, "-interaction=nonstopmode", "-halt-on-error", "host.tex"], cwd)
    if result.returncode:
        return output(result)
    found = b"MARKER" in run(["pdftotext", "host.pdf", "-"], cwd).stdout
    return None if found else "built without the annex"


@unittest.skipUnless(NEEDS, "TeX engines/texlua/pdftotext missing")
class FileNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.tmp.name)
        (cls.base / "marker.tex").write_text(
            r"\documentclass{article}\begin{document}MARKER\end{document}")
        run(["pdflatex", "-interaction=batchmode", "marker.tex"], cls.base)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def project(self, name, spelling):
        cwd = Path(tempfile.mkdtemp(dir=self.base))
        source = cwd / name
        source.parent.mkdir(exist_ok=True)
        shutil.copy(self.base / "marker.pdf", source)
        (cwd / "host.tex").write_text(
            r"\documentclass{article}\usepackage{pdfannex}\begin{document}"
            r"\includeannex{%s}{Doc}\end{document}" % (spelling or name), encoding="utf-8")
        return cwd, source

    def plain(self, case):
        name, spelling, engine = case
        return build(self.project(name, spelling)[0], engine)

    def locked(self, case):
        name, spelling, engine = case
        cwd, source = self.project(name, spelling)
        run(["texlua", str(CLI), "init"], cwd)
        build(cwd, engine)  # records the request
        prepare = run(["texlua", str(CLI), "prepare", "host.tex"], cwd)
        if prepare.returncode:
            return output(prepare)
        source.unlink()
        return build(cwd, engine)

    def check(self, expectations):
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            results = pool.map(lambda e: e[0](e[1]), expectations)
            for (mode, case, message), result in zip(expectations, results):
                with self.subTest(mode=mode.__name__, name=case[0], engine=case[2]):
                    if message is None:
                        self.assertIsNone(result)
                    else:
                        self.assertIsNotNone(result, "unexpectedly built")
                        self.assertIn(message, result)

    def test_supported_names(self):
        self.check([(mode, (name, spelling, engine), None)
                    for name, spelling in SUPPORTED for engine in ENGINES
                    for mode in (self.plain, self.locked)])

    def test_refused_names(self):
        cases = []
        for name, spelling, message, locks in REFUSED:
            for engine in ENGINES:
                case = (name, spelling, engine)
                cases.append((self.plain, case, message))
                if locks:
                    cases.append((self.locked, case, None))
        self.check(cases)

    def test_characters_beyond_the_bmp(self):
        cases = []
        for engine in ENGINES:
            case = (EMOJI, None, engine)
            message = "XeTeX cannot read" if engine == "xelatex" else None
            cases += [(self.plain, case, message), (self.locked, case, None)]
        self.check(cases)


if __name__ == "__main__":
    unittest.main()
