import sys
import tempfile
import unittest
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "scripts"))

from draft_resume import approve, create, edit
from export_resume import export
from submit_application import application_history, submit


class SubmitApplicationTests(unittest.TestCase):
    def make_draft(self, directory, exported=False):
        profile = SKILL_DIR / "examples" / "fictional-master-profile.md"
        job = directory / "original-jd.md"
        job.write_text("## Required Skills\n- TypeScript\n", encoding="utf-8")
        draft = directory / "user_data" / "drafts" / "acme--engineer"
        create(profile, job, draft)
        edit(draft, "# Avery Fictional\n\n## Experience\n\n<!-- evidence: fact-role-example-001-achievement-01 -->\n- Reduced fictional dashboard load time by 25%.\n")
        approve(draft, confirmed=True)
        if exported:
            export(draft)
        return draft

    def test_submission_is_blocked_before_export(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(PermissionError):
                submit(self.make_draft(Path(directory)), "Acme", "Engineer", confirmed=True, root=directory)

    def test_submission_creates_an_immutable_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            draft = self.make_draft(root, exported=True)
            result = submit(draft, "Acme", "Engineer", confirmed=True, root=root, submitted_at="2026-08-14T12:00:00+00:00")
            archive = result["archive"]
            self.assertEqual(result["application_id"], "2026-08-14--acme--engineer--v1")
            self.assertIn("SUBMITTED", (draft / "application.md").read_text(encoding="utf-8"))
            self.assertIn("ARCHIVED", (archive / "application.md").read_text(encoding="utf-8"))
            for name in ("job-description.md", "resume-draft.md", "resume.docx", "resume.pdf", "evidence-map.md", "ats-review.md", "application.md"):
                self.assertTrue((archive / name).is_file())
                self.assertFalse((archive / name).stat().st_mode & 0o222)

    def test_later_profile_changes_do_not_modify_archived_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            draft = self.make_draft(root, exported=True)
            archive = submit(draft, "Acme", "Engineer", confirmed=True, root=root)["archive"]
            archived_resume = (archive / "resume-draft.md").read_bytes()
            profile = root / "user_data" / "master-profile.md"
            profile.write_text("changed profile", encoding="utf-8")
            self.assertEqual((archive / "resume-draft.md").read_bytes(), archived_resume)

    def test_submitted_snapshot_cannot_be_rewritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = submit(self.make_draft(root, exported=True), "Acme", "Engineer", confirmed=True, root=root)["archive"]
            with self.assertRaises(PermissionError):
                (archive / "resume-draft.md").write_text("changed", encoding="utf-8")

    def test_history_finds_submitted_applications(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = submit(self.make_draft(root, exported=True), "Acme", "Engineer", confirmed=True, root=root, submitted_at="2026-08-14T12:00:00+00:00")
            self.assertEqual(len(application_history(root, company="Acme")), 1)
            self.assertEqual(len(application_history(root, role="Engineer", date="2026-08-14")), 1)
            self.assertEqual(application_history(root, application_id=result["application_id"])[0]["status"], "SUBMITTED")


if __name__ == "__main__":
    unittest.main()
