import copy
import importlib.util
import itertools
import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("career_check", ROOT / "career_check.py")
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)
FIXTURE = ROOT / "examples" / "fictional-case.json"


class ReferenceCheckerTests(unittest.TestCase):
    def setUp(self):
        self.packet = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def statuses(self, assumptions=None):
        return {r["id"]: r["status"] for r in CHECK.evaluate_routes(self.packet, assumptions)}

    def record(self):
        return self.packet["records"][-1]

    def test_valid_fixture(self):
        self.assertIs(CHECK.validate(self.packet), self.packet)

    def test_three_distinct_baseline_statuses(self):
        self.assertEqual(self.statuses(), {"ai": "CONDITIONAL", "support": "READY_FOR_REVIEW", "field": "BLOCKED"})

    def test_remote_alone_not_sufficient(self):
        self.assertEqual(self.statuses({"remote": "met"})["ai"], "CONDITIONAL")

    def test_or_alternative_can_satisfy_group(self):
        self.assertEqual(self.statuses({"remote": "met", "api": "unmet", "equivalent": "met"})["ai"], "READY_FOR_REVIEW")

    def test_and_requirement_blocks_despite_other_met(self):
        self.assertEqual(self.statuses({"remote": "unmet", "api": "met"})["ai"], "BLOCKED")

    def test_all_or_alternatives_unmet(self):
        self.assertEqual(self.statuses({"remote": "met", "api": "unmet", "equivalent": "unmet"})["ai"], "BLOCKED")

    def test_unknown_alternative_not_false(self):
        self.assertEqual(self.statuses({"remote": "met", "api": "unmet"})["ai"], "CONDITIONAL")

    def test_satisfied_or_group_does_not_need_other_question(self):
        ai = CHECK.evaluate_routes(self.packet, {"api": "met"})[0]
        self.assertEqual(ai["questions_worth_considering"], ["remote"])

    def test_blocked_route_suppresses_irrelevant_questions(self):
        ai = CHECK.evaluate_routes(self.packet, {"remote": "unmet"})[0]
        self.assertEqual(ai["questions_worth_considering"], [])

    def test_counterfactual_not_mutation(self):
        before = copy.deepcopy(self.packet)
        result = CHECK.report(self.packet, {"remote": "met", "equivalent": "met"})
        self.assertEqual(result["counterfactual"]["status_changes"], [{"id": "ai", "from": "CONDITIONAL", "to": "READY_FOR_REVIEW"}])
        self.assertEqual(self.packet, before)

    def test_unknown_assumption_id(self):
        with self.assertRaises(CHECK.PacketError):
            CHECK.report(self.packet, {"imaginary": "met"})

    def test_invalid_assumption_value(self):
        with self.assertRaises(CHECK.PacketError):
            CHECK.report(self.packet, {"remote": "probably"})

    def test_dangling_source(self):
        self.packet["capabilities"][0]["evidence"] = ["not-found"]
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_duplicate_condition_id(self):
        self.packet["conditions"].append(copy.deepcopy(self.packet["conditions"][0]))
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_empty_requirement_group(self):
        self.packet["routes"][0]["requires"] = [[]]
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_resolved_condition_requires_source(self):
        self.packet["conditions"][0]["status"] = "met"
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_assumption_only_not_resolved_evidence(self):
        self.packet["sources"].append({"id": "guess", "kind": "assumption", "description": "Guess", "as_of": "2026-01-02"})
        self.packet["conditions"][0].update(status="met", evidence=["guess"])
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_self_report_not_observed_skill(self):
        self.packet["capabilities"][0]["status"] = "observed"
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_no_automatic_send_action(self):
        self.packet["next_action"]["kind"] = "send"
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_scenarios_and_policies_not_forecasts(self):
        result = CHECK.report(self.packet)
        self.assertEqual(result["record_counts"], {"scenario": 1, "policy": 1, "forecast": 1})
        self.assertEqual(result["declared_forecast_outcomes"], {"confirmed": 0, "inconclusive": 0, "pending": 1, "refuted": 0})
        self.assertTrue(result["fictional"])
        self.packet["records"][1]["outcome"] = {"status": "confirmed"}
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_invalid_forecast_horizon(self):
        self.record()["deadline"] = self.record()["created_at"]
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_outcome_cannot_precede_record(self):
        self.record()["outcome"] = {"status": "confirmed", "observed_at": "2026-01-01", "evidence": ["support_listing"], "reason": "Too early"}
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_outcome_requires_later_observation_not_self_report(self):
        self.record()["outcome"] = {"status": "confirmed", "observed_at": "2026-01-09", "evidence": ["experience"], "reason": "Unsupported"}
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_outcome_cannot_use_future_source(self):
        self.packet["sources"].append({"id": "late", "kind": "external_observation", "description": "Fictional later source", "as_of": "2026-01-10"})
        self.record()["outcome"] = {"status": "refuted", "observed_at": "2026-01-09", "evidence": ["late"], "reason": "Date conflict"}
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_declared_resolved_fictional_forecast(self):
        self.packet["sources"].append({"id": "new_text", "kind": "external_observation", "description": "Invented page clarification", "as_of": "2026-01-07"})
        self.record()["outcome"] = {"status": "confirmed", "observed_at": "2026-01-07", "evidence": ["new_text"], "reason": "Fictional explicit text"}
        result = CHECK.report(self.packet)
        self.assertEqual(result["declared_forecast_outcomes"]["confirmed"], 1)
        self.assertTrue(result["fictional"])
        self.assertTrue(result["empirical_claim"].startswith("None"))

    def test_boolean_completion_oracle_all_27_combinations(self):
        # Independent oracle for remote AND (api OR equivalent), using
        # all possible Boolean completions of unknown supplied states.
        keys = ("remote", "api", "equivalent")
        for values in itertools.product(("met", "unmet", "unknown"), repeat=3):
            with self.subTest(values=values):
                choices = [(True,) if v == "met" else (False,) if v == "unmet" else (False, True)
                           for v in values]
                outcomes = {r and (a or e) for r, a, e in itertools.product(*choices)}
                expected = "READY_FOR_REVIEW" if outcomes == {True} else "BLOCKED" if outcomes == {False} else "CONDITIONAL"
                self.assertEqual(self.statuses(dict(zip(keys, values)))["ai"], expected)

    def test_invalid_shape_is_reported(self):
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate([])
        self.packet["conditions"][0]["status"] = []
        with self.assertRaises(CHECK.PacketError):
            CHECK.validate(self.packet)

    def test_cli_rejects_duplicate_overrides(self):
        command = [sys.executable, str(ROOT / "career_check.py"), str(FIXTURE), "--assume", "remote=met", "--assume", "remote=unmet"]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate assumption", result.stderr)

    def test_cli_returns_valid_json(self):
        result = subprocess.run([sys.executable, str(ROOT / "career_check.py"), str(FIXTURE)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["routes"][0]["status"], "CONDITIONAL")


if __name__ == "__main__":
    unittest.main()
