"""`pdfannex export`: locked PDFs in a visible folder, for example for Overleaf."""

import os
from pathlib import Path
import shutil
import unittest

from test_cli import LATEX_ENGINES, NEEDS, PLAIN_NEEDS, ROOT, cli, links_unknown_on_windows, sh
from test_placeholders import Project

DOC = r"""\documentclass{article}
\usepackage{pdfannex}
%s
\begin{document}
\includeannex{pdfannex://mock/1}{Invoice}
\includeannex{my file.pdf}{Letter}
\end{document}
"""
LIST = "pdfannex-resolved.tex"


@unittest.skipUnless(NEEDS, "texlua/pdflatex/pdftotext missing")
class Export(Project):
    def setUp(self):
        super().setUp()
        shutil.copy(ROOT / "testfiles/support/a1.pdf", self.project / "my file.pdf")
        # Different bytes, so that the two sources are two PDFs.
        (self.mock / "pdf").write_bytes((self.mock / "pdf").read_bytes() + b"\n")
        self.write()
        self.run_cli("init", "--no-latexmk")
        self.latex()
        self.run_cli("prepare", "host.tex")

    def write(self, preamble=""):
        (self.project / "host.tex").write_text(DOC % preamble)

    def run_cli(self, *args, check=True):
        return cli(self.project, *args, check=check, env=self.env)

    def latex(self, cwd=None, engine="pdflatex"):
        return sh([engine, "-interaction=nonstopmode", "-halt-on-error", "host.tex"],
                  cwd or self.project, check=False, env=self.env)

    def files(self, folder="annexes"):
        return sorted(p.name for p in (self.project / folder).iterdir())

    def upload(self):
        """A copy without the names that Overleaf leaves out."""
        target = self.d / "overleaf"
        shutil.copytree(self.project, target, ignore=shutil.ignore_patterns(".*", "my file.pdf", "*.aux"))
        return target

    def assertFails(self, run, message):
        self.assertEqual(run.returncode, 1, run.stdout)
        self.assertIn(message, run.stderr)
        self.assertNotIn("traceback", run.stderr)

    @unittest.skipUnless(PLAIN_NEEDS, "xelatex or lualatex missing")
    def test_uploaded_project_builds_without_changes_to_the_document(self):
        out = self.run_cli("export").stdout
        self.assertIn("2 PDFs", out)
        self.assertIn("pdfannex.sty", out)
        self.assertIn("pdfannex-words.def", out)
        self.assertNotIn(r"\input", out)
        target = self.upload()
        for engine in LATEX_ENGINES:
            with self.subTest(engine=engine):
                run = self.latex(target, engine)
                self.assertEqual(run.returncode, 0, run.stdout[-2000:])
                self.assertNotIn("placeholder", run.stdout)
                self.assertIn("annexes/", run.stdout.replace("\n", ""))

    def test_names_are_readable_and_safe(self):
        self.run_cli("export")
        names = self.files()
        self.assertEqual(len(names), 3)
        self.assertRegex(names[0], r"^file-my-file-[0-9a-f]{12}\.pdf$")
        self.assertRegex(names[1], r"^mock-1-[0-9a-f]{12}\.pdf$")
        self.assertEqual(names[2], LIST)

    def test_contacts_no_resolver(self):
        calls = (self.mock / "calls").read_text()
        (self.mock / "pdfannex-resolver-mock").unlink()
        self.run_cli("export")
        self.assertEqual((self.mock / "calls").read_text(), calls)

    def test_local_builds_keep_using_the_store(self):
        self.run_cli("export")
        for pdf in (self.project / "annexes").glob("*.pdf"):
            pdf.unlink()
        self.assertEqual(self.latex().returncode, 0)

    def test_second_export_removes_only_its_own_files(self):
        self.run_cli("export")
        own = self.project / "annexes" / "notes.pdf"
        own.write_bytes(b"mine")
        (self.project / "host.tex").write_text(DOC.replace(r"\includeannex{pdfannex://mock/1}{Invoice}", "") % "")
        self.latex()
        self.run_cli("prepare", "host.tex")
        self.run_cli("export")
        names = self.files()
        self.assertEqual(len(names), 3, names)
        self.assertIn("notes.pdf", names)
        self.assertFalse([n for n in names if n.startswith("mock")])

    def test_other_folder_needs_an_input_line(self):
        line = r"\input{for/overleaf/pdfannex-resolved.tex}"
        self.assertIn(line, self.run_cli("export", "for/overleaf").stdout)
        self.assertFalse((self.project / "annexes").exists())
        self.write(line)
        run = self.latex(self.upload())
        self.assertEqual(run.returncode, 0, run.stdout[-2000:])
        self.assertNotIn("placeholder", run.stdout)

    def test_unsuitable_folders_are_rejected(self):
        for folder in ("../out", "/tmp/out", "a/../../b", ".hidden", "a/.b", "with space", "a%b", "--force", "."):
            with self.subTest(folder=folder):
                self.assertFails(self.run_cli("export", folder, check=False), "folder")

    def test_foreign_list_is_not_overwritten(self):
        (self.project / "annexes").mkdir()
        (self.project / "annexes" / LIST).write_text("mine")
        self.assertFails(self.run_cli("export", check=False), "not written by pdfannex")
        self.assertEqual(self.files(), [LIST])

    def test_damaged_or_missing_pdf_changes_nothing(self):
        self.run_cli("export")
        before = self.files()
        objects = sorted((self.project / ".pdfannex/objects").rglob("*.pdf"))
        objects[0].write_bytes(objects[0].read_bytes() + b"tamper")
        self.assertFails(self.run_cli("export", "other", check=False), "pdfannex prepare")
        objects[0].unlink()
        self.assertFails(self.run_cli("export", check=False), "pdfannex prepare")
        self.assertEqual(self.files(), before)
        self.assertFalse((self.project / "other").exists())

    def test_unavailable_source_is_an_error(self):
        (self.mock / "ERROR-2").write_text("resource-not-found")
        (self.project / "host.tex").write_text((DOC % "").replace("mock/1", "mock/2"))
        self.latex()
        self.assertEqual(self.run_cli("prepare", "host.tex", check=False).returncode, 3)
        self.assertFails(self.run_cli("export", check=False), "pdfannex://mock/2")
        self.assertFalse((self.project / "annexes").exists())

    def test_needs_prepare(self):
        shutil.rmtree(self.project / ".pdfannex")
        self.assertFails(self.run_cli("export", check=False), "pdfannex prepare")

    def test_tampered_map_cannot_export_other_files(self):
        (self.d / "secret.pdf").write_bytes(b"%PDF-secret %%EOF")
        source = "a.pdf".encode().hex().upper()
        (self.project / ".pdfannex/resolved.tex").write_text(
            r"\PdfAnnexProvideResolvedArtifact{%s}{../secret.pdf}" % source + "\n")
        self.assertFails(self.run_cli("export", check=False), "pdfannex prepare")
        self.assertFalse((self.project / "annexes").exists())

    @links_unknown_on_windows
    def test_linked_folder_is_not_written(self):
        outside = self.d / "outside"
        outside.mkdir()
        try:
            os.symlink(outside, self.project / "annexes", target_is_directory=True)
        except (NotImplementedError, OSError):
            self.skipTest("symbolic links unavailable")
        self.assertFails(self.run_cli("export", check=False), "symbolic link")
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
