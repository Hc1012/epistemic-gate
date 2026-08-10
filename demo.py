#!/usr/bin/env python3
"""Print one human-auditable counterexample certificate."""

from __future__ import annotations

import json

from epistemic_gate.cases import build_scenarios
from epistemic_gate.core import Action, certify


def action_dict(action: Action) -> dict[str, object]:
    return action.as_dict()


def main() -> None:
    scenario = next(
        item
        for item in build_scenarios()
        if item.problem.name == "email/primary_missing"
    )
    result = certify(scenario.problem)
    witness = result.counterexample
    assert witness is not None
    payload = {
        "claim": "candidate is permitted in every evidence-consistent world",
        "verdict": result.status.value,
        "candidate": action_dict(result.candidate),
        "world_count": result.world_count,
        "counterexample": {
            "candidate_valid_world": witness.candidate_valid_world,
            "candidate_invalid_world": witness.candidate_invalid_world,
            "fields_that_change": witness.differing_fields,
            "required_action_in_invalid_world": [
                action_dict(action) for action in witness.invalid_world_actions
            ],
        },
        "minimal_clarification": {
            "fields": result.minimal_questions[0].fields,
            "prompts": result.minimal_questions[0].prompts,
        },
        "evidence_digest": result.evidence_digest,
    }
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
