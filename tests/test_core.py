from __future__ import annotations

import unittest

from epistemic_gate.cases import build_scenarios
from epistemic_gate.core import (
    Action,
    EvidenceConflict,
    Field,
    Problem,
    Status,
    WorldLimitExceeded,
    certify,
)


class FormalCaseTests(unittest.TestCase):
    def test_all_thirty_cases(self) -> None:
        scenarios = build_scenarios()
        self.assertEqual(len(scenarios), 30)
        for scenario in scenarios:
            with self.subTest(scenario.problem.name):
                result = certify(scenario.problem)
                self.assertEqual(result.status, scenario.expected_status)
                if scenario.expected_status is Status.AMBIGUOUS:
                    self.assertIsNotNone(result.counterexample)
                    self.assertTrue(result.minimal_questions)
                    self.assertEqual(
                        result.minimal_questions[0].fields,
                        scenario.expected_question_fields,
                    )
                    self.assertIsNotNone(
                        result.counterexample.candidate_valid_world  # type: ignore[union-attr]
                    )
                else:
                    self.assertFalse(result.minimal_questions)

    def test_unknown_but_irrelevant_fields_do_not_block(self) -> None:
        cases = [
            scenario
            for scenario in build_scenarios()
            if scenario.problem.name.endswith("irrelevant_unknown")
        ]
        self.assertEqual(len(cases), 5)
        for scenario in cases:
            result = certify(scenario.problem)
            self.assertEqual(result.status, Status.CERTIFIED)
            self.assertEqual(result.world_count, 2)
            self.assertIn(scenario.problem.candidate, result.invariant_actions)

    def test_derived_values_do_not_trigger_questions(self) -> None:
        cases = [
            scenario
            for scenario in build_scenarios()
            if scenario.problem.name.endswith("primary_derived")
        ]
        for scenario in cases:
            result = certify(scenario.problem)
            self.assertEqual(result.status, Status.CERTIFIED)
            self.assertEqual(result.world_count, 1)

    def test_digest_is_deterministic(self) -> None:
        problem = build_scenarios()[1].problem
        self.assertEqual(certify(problem).evidence_digest, certify(problem).evidence_digest)

    def test_128_generated_relevance_models(self) -> None:
        """The gate asks every action-relevant bit and no irrelevant bit."""

        for mask in range(1, 129):
            field_count = 8
            relevant = tuple(
                index for index in range(field_count) if mask & (1 << index)
            )
            fields = tuple(
                Field(f"b{index}", (False, True), f"b{index}?")
                for index in range(field_count)
            )

            def decision(world, selected=relevant):
                signature = "".join("1" if world[f"b{i}"] else "0" for i in selected)
                return {Action.of("choose", signature=signature)}

            candidate = Action.of("choose", signature="0" * len(relevant))
            problem = Problem(
                f"generated/{mask}",
                fields,
                {},
                (),
                decision,
                candidate,
            )
            with self.subTest(mask=mask):
                result = certify(problem)
                self.assertEqual(result.status, Status.AMBIGUOUS)
                self.assertEqual(result.minimal_questions[0].fields, tuple(f"b{i}" for i in relevant))

    def test_tightening_evidence_has_expected_metamorphic_effect(self) -> None:
        base = build_scenarios()[1].problem
        ambiguous = certify(base)
        self.assertEqual(ambiguous.status, Status.AMBIGUOUS)

        candidate_arguments = dict(base.candidate.arguments)
        valid_problem = Problem(
            name="metamorphic/valid",
            fields=base.fields,
            evidence={**base.evidence, "recipient": candidate_arguments["recipient"]},
            constraints=base.constraints,
            policy=base.policy,
            candidate=base.candidate,
        )
        invalid_problem = Problem(
            name="metamorphic/invalid",
            fields=base.fields,
            evidence={**base.evidence, "recipient": "bob@example.com"},
            constraints=base.constraints,
            policy=base.policy,
            candidate=base.candidate,
        )
        self.assertEqual(certify(valid_problem).status, Status.CERTIFIED)
        self.assertEqual(certify(invalid_problem).status, Status.REJECTED)


class FailureModeTests(unittest.TestCase):
    def test_inconsistent_evidence_is_rejected(self) -> None:
        action = Action.of("choose", value=0)
        problem = Problem(
            "bad-evidence",
            (Field("x", (0, 1), "x?"),),
            {"x": 2},
            (),
            lambda world: {action},
            action,
        )
        with self.assertRaises(EvidenceConflict):
            certify(problem)

    def test_inconsistent_constraints_are_rejected(self) -> None:
        action = Action.of("choose", value=0)
        problem = Problem(
            "no-world",
            (Field("x", (0, 1), "x?"),),
            {},
            (lambda world: world["x"] == 2,),
            lambda world: {action},
            action,
        )
        with self.assertRaises(EvidenceConflict):
            certify(problem)

    def test_world_budget_fails_closed(self) -> None:
        fields = tuple(Field(f"b{i}", (False, True), f"b{i}?") for i in range(6))
        action = Action.of("noop")
        problem = Problem(
            "too-large",
            fields,
            {},
            (),
            lambda world: {action},
            action,
            max_worlds=32,
        )
        with self.assertRaises(WorldLimitExceeded):
            certify(problem)

    def test_candidate_impossible_in_every_world_is_rejected(self) -> None:
        allowed = Action.of("allowed")
        denied = Action.of("denied")
        problem = Problem(
            "always-denied",
            (Field("x", (0, 1), "x?"),),
            {},
            (),
            lambda world: {allowed},
            denied,
        )
        result = certify(problem)
        self.assertEqual(result.status, Status.REJECTED)
        self.assertIsNone(result.counterexample.candidate_valid_world)  # type: ignore[union-attr]


if __name__ == "__main__":
    unittest.main()
