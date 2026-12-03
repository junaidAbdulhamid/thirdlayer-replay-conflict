import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from replay_check import InputError, audit

ROOT = Path(__file__).resolve().parent


def fixture(id="f1", **kwargs):
    return dict(id=id, workflow="Returns", scope="North", case="Open box",
                policy_revision="v3", expected_action="review", status="approved",
                reviewer="Reviewer A", source="Example") | kwargs


class AuditTests(unittest.TestCase):
    def test_demo(self):
        fixtures = json.loads((ROOT / "demo.json").read_text())
        result = audit(fixtures)
        self.assertEqual(result, json.loads((ROOT / "demo-result.json").read_text()))
        self.assertEqual((result["approved"], result["pending_excluded"],
                          result["groups_checked"], result["conflict_count"]), (6, 1, 4, 1))

    def test_equal_actions_not_conflicts(self):
        self.assertEqual(audit([fixture(), fixture("f2")])["status"], "CLEAR")

    def test_case_normalization_and_provenance(self):
        rows = [fixture(case="CAFÉ  Box"), fixture("f2", case="Cafe\u0301 box",
                workflow=" returns ", scope=" NORTH ", expected_action="deny", source="Original source")]
        result = audit(rows)
        self.assertEqual(result["conflict_count"], 1)
        self.assertEqual(result["conflicts"][0]["actions"]["deny"][0]["source"], "Original source")

    def test_scope_case_and_revision_isolation(self):
        for alternate in (dict(scope="South"), dict(case="Closed box"),
                          dict(policy_revision="v2"), dict(policy_revision="V3"),
                          dict(workflow="Orders")):
            with self.subTest(alternate=alternate):
                self.assertEqual(audit([fixture(), fixture("f2", expected_action="deny",
                                                       **alternate)])["groups_checked"], 2)

    def test_no_approved_needs_review(self):
        for rows in ([], [fixture(status="pending")]):
            self.assertEqual(audit(rows)["status"], "REVIEW")

    def test_pending_does_not_block(self):
        self.assertEqual(audit([fixture(), fixture("f2", status="pending",
                                                expected_action="deny")])["status"], "CLEAR")

    def test_permutation_is_equivalent(self):
        rows = json.loads((ROOT / "demo.json").read_text())
        self.assertEqual(audit(rows), audit(rows[::-1]))

    def test_invalid_schema(self):
        for payload in ({}, [None], [{}], [fixture(scope="")], [fixture(reviewer=7)],
                        [fixture(workflow="Re\x1bturns")], [fixture(status="unapproved")],
                        [fixture(expected_action="")], [fixture(expected_action="Review")],
                        [fixture(source="\u202e")]):
            with self.subTest(payload=payload), self.assertRaises(InputError):
                audit(payload)

    def test_duplicates_rejected_even_for_pending(self):
        with self.assertRaisesRegex(InputError, "duplicate fixture"):
            audit([fixture(), fixture(status="pending")])


class CliTests(unittest.TestCase):
    def run_cli(self, content):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "input.json"
            f.write_bytes(content)
            return subprocess.run([sys.executable, str(ROOT / "replay_check.py"), str(f)],
                                  capture_output=True, text=True)

    def test_clear_exit_zero(self):
        result = self.run_cli(json.dumps([fixture()]).encode())
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["status"], "CLEAR")

    def test_block_exit_one(self):
        result = self.run_cli((ROOT / "demo.json").read_bytes())
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, (ROOT / "demo-result.json").read_text())
        self.assertEqual(result.stderr, "")

    def test_review_exit_one(self):
        result = self.run_cli(b"[]")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["status"], "REVIEW")

    def test_invalid_inputs_exit_two(self):
        for content in (b'[{"id":"x","id":"y"}]', b"", b"[NaN]", b"\xff"):
            with self.subTest(content=content):
                result = self.run_cli(content)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("Invalid replay manifest", result.stderr)


if __name__ == "__main__":
    unittest.main()
