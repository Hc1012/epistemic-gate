from __future__ import annotations

from itertools import product
import unittest

from epistemic_gate import Action, Field, Rule, SmtError, SmtWorker, Status, SymbolicProblem
from epistemic_gate.core import certify
from epistemic_gate.symbolic import all_of, eq, eq_field


class PublicSmtTests(unittest.TestCase):
    worker: SmtWorker

    @classmethod
    def setUpClass(cls) -> None:
        cls.worker = SmtWorker().start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.worker.close()

    def test_multifield_minimum_matches_reference(self) -> None:
        fields = tuple(
            Field(name, (False, True), f"What is {name}?")
            for name in ("recipient", "delivery", "trace_format")
        )
        rules = []
        for recipient, delivery in product((False, True), repeat=2):
            rules.append(
                Rule(
                    Action.of(
                        "deliver_email",
                        recipient="alice" if recipient else "bob",
                        delivery="send" if delivery else "draft",
                    ),
                    all_of(eq("recipient", recipient), eq("delivery", delivery)),
                )
            )
        problem = SymbolicProblem(
            "crosscheck/multifield",
            fields,
            {},
            (),
            tuple(rules),
            Action.of("deliver_email", recipient="bob", delivery="draft"),
        )
        smt = self.worker.certify(problem)
        reference = certify(problem.as_finite_problem())
        self.assertEqual(smt.status, Status.AMBIGUOUS)
        self.assertEqual(smt.status, reference.status)
        self.assertEqual(smt.minimal_questions[0].fields, ("recipient", "delivery"))
        self.assertEqual(
            smt.minimal_questions[0].fields,
            reference.minimal_questions[0].fields,
        )

    def test_constraint_derived_value_is_certified(self) -> None:
        left = Action.of("choose", side="left")
        right = Action.of("choose", side="right")
        problem = SymbolicProblem(
            "crosscheck/derived",
            (
                Field("choice", (False, True), "Which choice?"),
                Field("selector", (False, True), "Which selector?"),
            ),
            {"selector": False},
            (eq_field("choice", "selector"),),
            (Rule(left, eq("choice", False)), Rule(right, eq("choice", True))),
            left,
        )
        result = self.worker.certify(problem)
        self.assertEqual(result.status, Status.CERTIFIED)
        self.assertFalse(result.minimal_questions)

    def test_64_bit_problem_uses_countermodels(self) -> None:
        left = Action.of("choose", side="left")
        right = Action.of("choose", side="right")
        problem = SymbolicProblem(
            "stress/64-bits",
            tuple(
                Field(f"bit_{index}", (False, True), f"bit {index}?")
                for index in range(64)
            ),
            {},
            (),
            (Rule(left, eq("bit_0", False)), Rule(right, eq("bit_0", True))),
            left,
        )
        result = self.worker.certify(problem)
        self.assertEqual(result.status, Status.AMBIGUOUS)
        self.assertEqual(result.search_space_upper_bound, 2**64)
        self.assertEqual(result.minimal_questions[0].fields, ("bit_0",))
        self.assertLess(result.query_count, 20)

    def test_inconsistent_contract_fails_closed(self) -> None:
        action = Action.of("choose", value=0)
        problem = SymbolicProblem(
            "failure/no-world",
            (Field("x", (0, 1), "x?"),),
            {},
            (all_of(eq("x", 0), eq("x", 1)),),
            (Rule(action, eq("x", 0)),),
            action,
        )
        with self.assertRaisesRegex(SmtError, "admit no world"):
            self.worker.certify(problem)


if __name__ == "__main__":
    unittest.main()

