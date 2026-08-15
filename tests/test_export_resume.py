import sys
import tempfile
import unittest
import re
from pathlib import Path
from unittest.mock import patch


SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "scripts"))

from draft_resume import approve, create, edit
from export_resume import export, extract_docx_text, extract_pdf_text, parity_errors, required_link_errors, visible_link_errors


class ExportResumeTests(unittest.TestCase):
    def make_draft(self, directory, approved=False):
        profile = SKILL_DIR / "examples" / "fictional-master-profile.md"
        job = directory / "job.md"
        job.write_text("## Required Skills\n- TypeScript\n", encoding="utf-8")
        draft_dir = directory / "draft"
        create(profile, job, draft_dir)
        edit(draft_dir, "# Avery Fictional\n\navery@example.com | https://example.com/avery\n\n## Experience\n\n<!-- evidence: fact-role-example-001-achievement-01 -->\n- Reduced fictional dashboard load time by 25%.\n")
        if approved:
            approve(draft_dir, confirmed=True)
        return draft_dir

    def test_export_is_blocked_before_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(PermissionError):
                export(self.make_draft(Path(directory)))

    def test_approved_draft_exports_matching_docx_and_pdf(self):
        with tempfile.TemporaryDirectory() as directory:
            draft_dir = self.make_draft(Path(directory), approved=True)
            source = (draft_dir / "resume-draft.md").read_bytes()
            result = export(draft_dir)
            self.assertEqual(result["docx"].name, "resume.docx")
            self.assertEqual(result["pdf"].name, "resume.pdf")
            self.assertTrue(result["docx"].stat().st_size)
            self.assertTrue(result["pdf"].stat().st_size)
            self.assertTrue(result["pdf_pages"])
            self.assertEqual((draft_dir / "resume-draft.md").read_bytes(), source)
            self.assertIn("EXPORTED", (draft_dir / "application.md").read_text(encoding="utf-8"))

    def test_export_fails_when_parity_check_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            draft_dir = self.make_draft(Path(directory), approved=True)
            with patch("export_resume.extract_pdf_text", return_value=""):
                with self.assertRaises(ValueError):
                    export(draft_dir)
            self.assertFalse((draft_dir / "resume.docx").exists())
            self.assertFalse((draft_dir / "resume.pdf").exists())

    def test_parity_allows_markdown_links_and_punctuation_variants(self):
        markdown = "# Avery\n\n[GitHub](https://github.com/example)\n\n- Software Engineering Intern | Example | 2026-06–2026-07\n- Dean's List\n"
        exported = "Avery\nGitHub\nSoftware Engineering Intern | Example | 2026-06-2026-07\nDean’s List\n"
        self.assertEqual(parity_errors(markdown, exported), [])

    def test_export_keeps_visible_link_labels_and_destinations(self):
        with tempfile.TemporaryDirectory() as directory:
            draft_dir = self.make_draft(Path(directory))
            edit(draft_dir, "# Avery Fictional\n\navery@example.com | [LinkedIn](https://linkedin.com/in/avery) | [GitHub](https://github.com/avery) | [Portfolio](https://avery.example.com)\n\n## Experience\n\n<!-- evidence: fact-role-example-001-achievement-01 -->\n- Reduced fictional dashboard load time by 25%.\n")
            approve(draft_dir, confirmed=True)
            result = export(draft_dir)
            markdown = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            docx_text, pdf_text = extract_docx_text(result["docx"]), extract_pdf_text(result["pdf"])
            self.assertEqual(visible_link_errors(markdown, docx_text, pdf_text), [])
            self.assertEqual(required_link_errors(result["docx"], result["pdf"], markdown), [])
            self.assertIn("avery@example.com", docx_text)
            self.assertIn("LinkedIn | GitHub | Portfolio", docx_text)
            self.assertNotIn("https://linkedin.com/in/avery", docx_text)
            annotations = {
                target: rectangle
                for rectangle, target in re.findall(r"/Rect \[([^]]+)\].*?/URI \(([^)]+)\)", result["pdf"].read_bytes().decode("latin-1"))
            }
            self.assertNotEqual(annotations["mailto:avery@example.com"], annotations["https://linkedin.com/in/avery"])
            self.assertNotEqual(annotations["https://linkedin.com/in/avery"], annotations["https://github.com/avery"])


if __name__ == "__main__":
    unittest.main()
