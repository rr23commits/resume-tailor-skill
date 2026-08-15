import re
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "scripts"))

from draft_resume import analyze, approve, create, edit, export_allowed, render_draft, render_review, verify


PROFILE = """## Professional Experience
### role: role-001
- fact: fact-react
  - claim: Built React interfaces.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
  - tags: [react, frontend]
"""
JD = """## Required Skills
- React
- Python
## Preferred Skills
- TypeScript
"""
ADVERSARIAL_JD = """## Required Skills
- 2+ years of professional Python experience
- Python
- FastAPI
- Docker
- Kubernetes
- Experience deploying production services
## Main Responsibilities
- Deploy services using Docker and Kubernetes
- Work with production infrastructure
"""
PROJECT_PROFILE = """## Personal, Independent, and Open-source Projects
### project: project-api-lab
- fact: fact-python-fastapi
  - claim: Built a personal API lab using Python and FastAPI.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
  - tags: [python, fastapi, personal-project]
"""
INTERN_PROFILE = """## Professional Experience
### role: role-intern
- fact: fact-intern-employment
  - claim: employer: Fictional Co.; title: Software Engineering Intern; dates: 2025-06–2025-08
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-web-application
  - claim: Contributed to a web application using Java and PostgreSQL.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
"""
FULL_STRUCTURE_PROFILE = """## Identity
- fact: fact-identity-name
  - claim: name: Avery Example
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-identity-email
  - claim: email: avery@example.com
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-identity-github
  - claim: github: https://github.com/example
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

## Professional Experience
### role: role-001
- fact: fact-role-001-employment
  - claim: employer: Example Systems; title: Software Engineer; dates: 2023-01–2026-08
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-role-001-api
  - claim: Built backend services and REST APIs in Python.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

## Leadership and Community Activities
### role: role-club-president
- fact: fact-club-president
  - claim: President, Engineering Club; dates: 2025-01–present.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-club-workshops
  - claim: Ran technical workshops for student builders.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

## Personal, Independent, and Open-source Projects
### project: project-001
- fact: fact-project-001-type
  - claim: project-type: personal
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-project-001-app
  - claim: Built a React and FastAPI project with PostgreSQL.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

## Skills
### skill: skill-001
- fact: fact-skill-typescript
  - claim: skill: TypeScript
  - usage-context: project-001
  - proficiency: proficient
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
### skill: skill-002
- fact: fact-skill-react
  - claim: skill: React
  - usage-context: project-001
  - proficiency: proficient
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

## Education
### education: education-001
- fact: fact-education-001
  - claim: credential: B.S. in Computer Science, Example University, 2019-2023
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

## Certifications
### certification: certification-001
- fact: fact-certification-001
  - claim: certification: Fictional Cloud Associate, Example Issuer, 2025
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-achievement-001
  - claim: Dean's List, Semester 1; SGPA: 9.72.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
"""
OUTCOME_JD = """## Required Skills
- Experience leading engineering teams
- Proven ability to improve application performance by 30%+
"""
EARLY_CAREER_JD = """## Required Skills
- Bachelor's degree in Computer Science, Software Engineering, or a related field.
- Experience with Python.
## Preferred Skills
- Experience with React.
"""
PROJECT_RANKING_PROFILE = """## Identity
- fact: fact-identity-name
  - claim: name: Avery Example
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

## Professional Experience
### role: role-001
- fact: fact-role-001-employment
  - claim: employer: Example Systems; title: Software Engineer; dates: 2023-01–2026-08
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

## Personal, Independent, and Open-source Projects
### project: project-gmail-intelligence
- fact: fact-project-gmail-intelligence-type
  - claim: project-type: personal
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-project-gmail-intelligence-name
  - claim: project-name: Gmail Intelligence
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-project-gmail-intelligence-repository
  - claim: repository: https://github.com/example/gmail-intelligence
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-project-gmail-intelligence-architecture
  - claim: Built a local-first Gmail workspace with a React UI, FastAPI backend, PostgreSQL database, and Docker service.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-project-gmail-intelligence-oauth
  - claim: Implemented Gmail OAuth flows and per-account synchronization.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-project-gmail-intelligence-testing
  - claim: Added backend test coverage for classification and sync workflows.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

### project: project-photobooth
- fact: fact-project-photobooth-type
  - claim: project-type: personal
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-project-photobooth-overview
  - claim: Built a browser-based photo booth with Google OAuth and cloud-backed storage.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-project-photobooth-gallery
  - claim: Built image capture, composition, export, upload, and gallery workflows using Canvas API and PostgreSQL.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

### project: project-musify
- fact: fact-project-musify-type
  - claim: project-type: personal
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-project-musify-overview
  - claim: Built Musify, an interactive music-preference analytics dashboard using Python and Plotly.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-project-musify-analysis
  - claim: Performed exploratory data analysis and statistical comparisons on music-preference datasets.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

## Skills
### skill: skill-001
- fact: fact-skill-languages
  - claim: languages: Python, SQL, JavaScript, TypeScript
  - usage-context: project-gmail-intelligence
  - proficiency: proficient
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-skill-backend
  - claim: backend-platform: REST APIs, PostgreSQL, Google OAuth
  - usage-context: project-gmail-intelligence
  - proficiency: proficient
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-skill-react
  - claim: skill: React
  - usage-context: project-gmail-intelligence
  - proficiency: proficient
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-skill-fastapi
  - claim: skill: FastAPI
  - usage-context: project-gmail-intelligence
  - proficiency: proficient
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14

## Education
### education: education-001
- fact: fact-education-001
  - claim: B.Tech in Computer Science and Engineering, Example University; dates: 2024–2028; CGPA: 9.67/10.
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
"""
SOFTWARE_ENGINEER_JD = """## Required Skills
- Bachelor's degree in Computer Science, Software Engineering, or a related field.
- Understanding of REST APIs and backend development.
- Familiarity with SQL and relational databases.
- Understanding of software testing and debugging.
## Preferred Skills
- Experience with FastAPI, React, or other modern web frameworks.
- Experience with PostgreSQL.
- Experience building full-stack applications.
"""


class DraftResumeTests(unittest.TestCase):
    def test_matches_and_reports_gaps(self):
        results = {item["requirement"]: item for item in analyze(PROFILE, JD)}
        self.assertEqual(results["React"]["state"], "strong")
        self.assertEqual(results["React"]["evidence"], ["fact-react"])
        self.assertEqual(results["Python"]["state"], "gap")

    def test_rejects_unsupported_claim(self):
        draft = "- Built Python services.\n"
        evidence_map = "# Evidence Map\n\n- Built Python services. -> fact-react\n"
        errors = verify(PROFILE, draft, evidence_map)
        self.assertTrue(any("not supported" in error for error in errors))

    def test_rejects_bullet_without_evidence(self):
        errors = verify(PROFILE, "- Built React interfaces.\n")
        self.assertTrue(any("no evidence map entry" in error for error in errors))

    def test_keeps_one_active_draft(self):
        profile = SKILL_DIR / "examples" / "fictional-master-profile.md"
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            job = directory / "job.md"
            job.write_text("## Required Skills\n- TypeScript\n", encoding="utf-8")
            create(profile, job, directory / "draft")
            self.assertTrue((directory / "draft" / "resume-draft.md").is_file())
            with self.assertRaises(FileExistsError):
                create(profile, job, directory / "draft")

    def test_edits_reuse_the_same_draft(self):
        profile = SKILL_DIR / "examples" / "fictional-master-profile.md"
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            job = directory / "job.md"
            job.write_text("## Required Skills\n- TypeScript\n", encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            first = edit(draft_dir, "# Fictional\n")
            second = edit(draft_dir, "# Fictional Revised\n")
            self.assertEqual(first, second)
            self.assertEqual(second.read_text(encoding="utf-8"), "# Fictional Revised\n")
            self.assertEqual(list(draft_dir.glob("resume-draft*.md")), [draft_dir / "resume-draft.md"])

    def test_duplicate_draft_variants_are_rejected(self):
        profile = SKILL_DIR / "examples" / "fictional-master-profile.md"
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            job = directory / "job.md"
            job.write_text("## Required Skills\n- TypeScript\n", encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            (draft_dir / "resume-draft-v2.md").write_text("# Variant\n", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                edit(draft_dir, "# Fictional\n")

    def test_export_is_blocked_until_approval(self):
        profile = SKILL_DIR / "examples" / "fictional-master-profile.md"
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            job = directory / "job.md"
            job.write_text("## Required Skills\n- TypeScript\n", encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            self.assertFalse(export_allowed(draft_dir))

    def test_explicit_approval_preserves_markdown_source(self):
        profile = SKILL_DIR / "examples" / "fictional-master-profile.md"
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            job = directory / "job.md"
            job.write_text("## Required Skills\n- TypeScript\n", encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            with self.assertRaises(PermissionError):
                approve(draft_dir)
            source = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            approve(draft_dir, confirmed=True)
            self.assertTrue(export_allowed(draft_dir))
            self.assertEqual((draft_dir / "resume-draft.md").read_text(encoding="utf-8"), source)
            self.assertIn("USER APPROVED", (draft_dir / "application.md").read_text(encoding="utf-8"))
            with self.assertRaises(PermissionError):
                edit(draft_dir, "# Changed\n")

    def test_project_keywords_do_not_satisfy_professional_or_deployment_scope(self):
        results = {item["requirement"]: item for item in analyze(PROJECT_PROFILE, ADVERSARIAL_JD)}
        self.assertEqual(results["Python"]["state"], "strong")
        self.assertEqual(results["FastAPI"]["state"], "strong")
        for requirement in (
            "2+ years of professional Python experience",
            "Docker",
            "Kubernetes",
            "Experience deploying production services",
            "Deploy services using Docker and Kubernetes",
            "Work with production infrastructure",
        ):
            self.assertEqual(results[requirement]["state"], "gap")
        report = render_review(list(results.values()))
        self.assertIn("## Weak / Gap Areas", report)
        self.assertIn("2+ years of professional Python experience", report)
        self.assertIn("Docker", report)
        self.assertIn("Kubernetes", report)

    def test_internship_and_application_words_do_not_satisfy_leadership_or_performance(self):
        results = {item["requirement"]: item for item in analyze(INTERN_PROFILE, OUTCOME_JD)}
        leadership = "Experience leading engineering teams"
        performance = "Proven ability to improve application performance by 30%+"
        self.assertEqual(results[leadership]["state"], "gap")
        self.assertEqual(results[performance]["state"], "gap")
        report = render_review(list(results.values()))
        gaps = report.split("## Weak / Gap Areas", 1)[1]
        self.assertIn(leadership, gaps)
        self.assertIn(performance, gaps)

    def test_generated_resume_keeps_canonical_sections_when_profile_has_verified_content(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            profile = directory / "profile.md"
            profile.write_text(FULL_STRUCTURE_PROFILE, encoding="utf-8")
            job = directory / "job.md"
            job.write_text("## Required Skills\n- Python\n", encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            draft = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            evidence_map = (draft_dir / "evidence-map.md").read_text(encoding="utf-8")
            for heading in (
                "## Professional Summary",
                "## Technical Skills",
                "## Experience",
                "## Projects",
                "## Leadership & Activities",
                "## Certifications",
                "## Education",
            ):
                self.assertIn(heading, draft)
            self.assertIn("## Awards & Achievements", draft)
            self.assertIn("### Software Engineer | Example Systems | 2023-01–2026-08", draft)
            self.assertIn("### Built a React and FastAPI project with PostgreSQL", draft)
            self.assertIn("### President, Engineering Club", draft)
            self.assertIn("- Languages: TypeScript", draft)
            self.assertIn("- Frontend: React", draft)
            self.assertIn("- Frontend: React -> fact-skill-react", evidence_map)
            self.assertIn("- Fictional Cloud Associate, Example Issuer, 2025. -> fact-certification-001", evidence_map)

    def test_verified_skills_are_not_dropped_when_jd_only_matches_experience(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            profile = directory / "profile.md"
            profile.write_text(FULL_STRUCTURE_PROFILE, encoding="utf-8")
            job = directory / "job.md"
            job.write_text("## Main Responsibilities\n- Build backend services\n", encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            draft = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            self.assertIn("## Technical Skills", draft)
            self.assertIn("TypeScript", draft)
            self.assertIn("React", draft)

    def test_summary_is_synthesized_and_can_include_verified_cgpa_for_early_career_roles(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            profile = directory / "profile.md"
            profile.write_text(FULL_STRUCTURE_PROFILE.replace(
                "credential: B.S. in Computer Science, Example University, 2019-2023",
                "B.Tech in Computer Science and Engineering, Example University; dates: 2024–2028; CGPA: 9.67/10."
            ), encoding="utf-8")
            job = directory / "job.md"
            job.write_text(EARLY_CAREER_JD, encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            draft = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            self.assertIn("## Professional Summary", draft)
            self.assertIn("9.67/10 CGPA", draft)
            summary_block = draft.split("## Professional Summary", 1)[1].split("## Technical Skills", 1)[0]
            summary_lines = [line.strip() for line in summary_block.splitlines() if line.strip()]
            self.assertEqual(len(summary_lines), 1)
            self.assertNotIn("- Built backend services and REST APIs in Python.", summary_block)
            self.assertNotIn("Gmail Intelligence", summary_block)

    def test_skills_are_consolidated_into_resume_categories(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            profile = directory / "profile.md"
            profile.write_text(FULL_STRUCTURE_PROFILE, encoding="utf-8")
            job = directory / "job.md"
            job.write_text("## Required Skills\n- React\n- TypeScript\n", encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            draft = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            self.assertIn("- Languages:", draft)
            self.assertIn("- Frontend:", draft)

    def test_projects_are_ranked_by_jd_relevance_and_top_project_gets_more_emphasis(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            profile = directory / "profile.md"
            profile.write_text(PROJECT_RANKING_PROFILE, encoding="utf-8")
            job = directory / "job.md"
            job.write_text(SOFTWARE_ENGINEER_JD, encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            draft = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            projects_block = draft.split("## Projects", 1)[1].split("## Leadership", 1)[0]
            self.assertLess(projects_block.index("### Gmail Intelligence"), projects_block.index("### Photobooth"))
            first_group = projects_block.split("### Gmail Intelligence", 1)[1].split("### Photobooth", 1)[0]
            second_group = projects_block.split("### Photobooth", 1)[1].split("### Musify", 1)[0]
            self.assertGreaterEqual(first_group.count("\n- "), 2)
            self.assertGreater(first_group.count("\n- "), second_group.count("\n- "))
            self.assertNotIn("### Shuniya", projects_block)

    def test_summary_is_one_polished_paragraph(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            profile = directory / "profile.md"
            profile.write_text(PROJECT_RANKING_PROFILE, encoding="utf-8")
            job = directory / "job.md"
            job.write_text(SOFTWARE_ENGINEER_JD, encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            draft = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            summary_block = draft.split("## Professional Summary", 1)[1].split("## Technical Skills", 1)[0].strip()
            self.assertNotIn("\n- ", summary_block)
            self.assertNotIn("<!-- evidence:", summary_block)

    def test_selected_projects_keep_minimum_depth_when_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            profile = directory / "profile.md"
            profile.write_text(PROJECT_RANKING_PROFILE, encoding="utf-8")
            job = directory / "job.md"
            job.write_text(SOFTWARE_ENGINEER_JD, encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            draft = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            projects_block = draft.split("## Projects", 1)[1].split("## Education", 1)[0]
            gmail_block = projects_block.split("### Gmail Intelligence", 1)[1].split("### Photobooth", 1)[0]
            photobooth_block = projects_block.split("### Photobooth", 1)[1].split("### Musify", 1)[0]
            musify_block = projects_block.split("### Musify", 1)[1]
            self.assertGreaterEqual(gmail_block.count("\n- "), 2)
            self.assertGreaterEqual(photobooth_block.count("\n- "), 2)
            self.assertGreaterEqual(musify_block.count("\n- "), 2)

    def test_relevant_skills_are_preserved_beyond_exact_keyword_matches(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            profile = directory / "profile.md"
            profile.write_text(PROJECT_RANKING_PROFILE, encoding="utf-8")
            job = directory / "job.md"
            job.write_text("## Required Skills\n- React\n- TypeScript\n", encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            draft = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            self.assertIn("Python", draft)
            self.assertIn("REST APIs", draft)
            self.assertIn("PostgreSQL", draft)

    def test_project_bullets_keep_action_verbs_and_rewrite_includes(self):
        results = analyze(PROJECT_RANKING_PROFILE, SOFTWARE_ENGINEER_JD)
        draft = render_draft(PROJECT_RANKING_PROFILE, results)
        self.assertIn("### Gmail Intelligence | https://github.com/example/gmail-intelligence", draft)
        self.assertIn("- Built a browser-based photo booth with Google OAuth and cloud-backed storage.", draft)
        self.assertIn("- Built an interactive music-preference analytics dashboard using Python and Plotly.", draft)
        self.assertRegex(draft, r"\n- (Built|Implemented|Added) ")
        self.assertNotIn("\n- Browser-based photo booth", draft)
        self.assertNotIn("\n- An interactive music-preference analytics dashboard", draft)
        self.assertNotIn("\n- Includes ", draft)

    def test_selected_projects_always_keep_heading_immediately_before_bullets(self):
        results = analyze(PROJECT_RANKING_PROFILE, SOFTWARE_ENGINEER_JD)
        draft = render_draft(PROJECT_RANKING_PROFILE, results)
        self.assertRegex(draft, r"### Gmail Intelligence \| https://github\.com/example/gmail-intelligence\n\n<!-- evidence: [^\n]+ -->\n- ")
        self.assertRegex(draft, r"### Photobooth\n\n<!-- evidence: [^\n]+ -->\n- ")
        self.assertRegex(draft, r"### Musify\n\n<!-- evidence: [^\n]+ -->\n- ")

    def test_summary_is_three_sentences_and_uses_technologies_to_describe_building(self):
        results = analyze(PROJECT_RANKING_PROFILE, SOFTWARE_ENGINEER_JD)
        draft = render_draft(PROJECT_RANKING_PROFILE, results)
        summary_block = draft.split("## Professional Summary", 1)[1].split("## Technical Skills", 1)[0].strip()
        summary_line = [line for line in summary_block.splitlines() if line and not line.startswith("<!--")][0]
        self.assertEqual(len([part for part in re.split(r"(?<=[.!?])\s+", summary_line) if part]), 3)
        self.assertIn("9.67/10 CGPA", summary_line)
        self.assertIn("Builds software using", summary_line)
        self.assertIn("Gmail Intelligence", summary_line)
        self.assertIn("Photobooth", summary_line)
        self.assertNotIn("experience building REST APIs, PostgreSQL, React, and FastAPI", summary_line)

    def test_clean_resume_excludes_evidence_comments(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            profile = directory / "profile.md"
            profile.write_text(PROJECT_RANKING_PROFILE, encoding="utf-8")
            job = directory / "job.md"
            job.write_text(SOFTWARE_ENGINEER_JD, encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            draft = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            evidence_map = (draft_dir / "evidence-map.md").read_text(encoding="utf-8")
            self.assertNotIn("<!-- evidence:", draft)
            self.assertIn("# Evidence Map", evidence_map)

    def test_education_is_rendered_concisely(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            profile = directory / "profile.md"
            profile.write_text(PROJECT_RANKING_PROFILE.replace(
                "Example University",
                "Example University (Example Group), Example City, Example Country"
            ), encoding="utf-8")
            job = directory / "job.md"
            job.write_text(SOFTWARE_ENGINEER_JD, encoding="utf-8")
            draft_dir = directory / "draft"
            create(profile, job, draft_dir)
            draft = (draft_dir / "resume-draft.md").read_text(encoding="utf-8")
            self.assertIn("B.Tech in Computer Science and Engineering | Example University | 2024–2028 | CGPA: 9.67/10.", draft)
            self.assertNotIn("Example City", draft)
            self.assertNotIn("Example Group", draft)


if __name__ == "__main__":
    unittest.main()
