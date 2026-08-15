import sys
import unittest
from datetime import date
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "scripts"))

from validate_profile import validate


class ProfileValidationTests(unittest.TestCase):
    def test_fictional_profile_is_valid(self):
        profile = (SKILL_DIR / "examples" / "fictional-master-profile.md").read_text(encoding="utf-8")
        errors, warnings = validate(profile, today=date(2026, 8, 14))
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_detects_conflicting_and_unconfirmed_facts(self):
        profile = """## Identity
- fact: fact-name-001
  - claim: name: Avery Example
  - source: fictional-test-data
  - status: confirmed
  - last-verified: 2026-08-14
- fact: fact-name-002
  - claim: name: Morgan Example
  - source: fictional-test-data
  - status: needs-confirmation
  - last-verified: 2024-01-01
- fact: fact-location-001
  - claim: location: Remote
  - status: confirmed
  - last-verified: 2026-08-14
"""
        errors, warnings = validate(profile, today=date(2026, 8, 14))
        self.assertTrue(any("conflicting name" in error for error in errors))
        self.assertTrue(any("missing source" in error for error in errors))
        self.assertTrue(any("needs user confirmation" in warning for warning in warnings))
        self.assertTrue(any("stale" in warning for warning in warnings))


if __name__ == "__main__":
    unittest.main()
