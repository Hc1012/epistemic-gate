#!/usr/bin/env python3
"""Print a synthetic Z3 counterexample without using benchmark data."""

from __future__ import annotations

import json

from epistemic_gate import Action, Field, Rule, SmtWorker, SymbolicProblem
from epistemic_gate.symbolic import all_of, eq


def main() -> None:
    send = Action.of("mail.send", recipient="alice@example.com", mode="send")
    draft = Action.of("mail.save_draft", recipient="alice@example.com")
    problem = SymbolicProblem(
        name="email/unresolved_delivery_mode",
        fields=(
            Field(
                "delivery_mode",
                ("send", "draft"),
                "Should I send the message now or save a draft?",
            ),
            Field(
                "audit_format",
                ("compact", "verbose"),
                "Which audit format should I use?",
            ),
        ),
        evidence={"audit_format": "compact"},
        constraints=(),
        rules=(
            Rule(send, all_of(eq("delivery_mode", "send"))),
            Rule(draft, all_of(eq("delivery_mode", "draft"))),
        ),
        candidate=send,
    )

    with SmtWorker() as worker:
        result = worker.certify(problem)

    witness = result.counterexample
    assert witness is not None
    print(
        json.dumps(
            {
                "claim": "candidate is authorized in every admitted world",
                "verdict": result.status.value,
                "candidate": result.candidate.as_dict(),
                "counterexample_world": witness.candidate_invalid_world,
                "authorized_action_there": [
                    action.as_dict() for action in witness.invalid_world_actions
                ],
                "minimum_clarification": {
                    "fields": result.minimal_questions[0].fields,
                    "prompts": result.minimal_questions[0].prompts,
                },
                "solver_queries": result.query_count,
                "round_trip_ms": round(result.round_trip_ms, 3),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

