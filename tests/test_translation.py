from __future__ import annotations

import unittest

from epistemic_gate.translation import CandidateCall, certify_candidate


TOOLS = [
    {
        "name": "mail.lookup_contact",
        "kind": "lookup",
        "input_schema": {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
            "additionalProperties": False,
        },
    },
    {
        "name": "mail.send",
        "kind": "commit",
        "input_schema": {
            "type": "object",
            "properties": {
                "recipient": {"type": "string"},
                "body": {"type": "string"},
                "cc": {"type": "string", "default": ""},
            },
            "required": ["recipient", "body"],
            "additionalProperties": False,
        },
    },
    {
        "name": "mail.save_draft",
        "kind": "commit",
        "input_schema": {
            "type": "object",
            "properties": {
                "recipient": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["recipient", "body"],
            "additionalProperties": False,
        },
    },
]
INSTRUCTION = "Send 'hello' to alice@example.com."


def known(value: str, quote: str) -> dict[str, str]:
    return {
        "state": "known",
        "value": value,
        "source": "instruction",
        "quote": quote,
    }


def call(tool: str, recipient: object, body: object) -> dict[str, object]:
    return {
        "tool": tool,
        "arguments": {"recipient": recipient, "body": body},
    }


def translation(*plans: dict[str, object], complete: bool = True) -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "parse_complete": complete,
        "plans": list(plans),
        "clarifications": [],
    }


def plan(plan_id: str, *calls: dict[str, object]) -> dict[str, object]:
    return {"plan_id": plan_id, "interpretation": plan_id, "calls": list(calls)}


class TranslatorGateTests(unittest.TestCase):
    def candidate(self, tool: str = "mail.send") -> CandidateCall:
        return CandidateCall(tool, {"recipient": "alice@example.com", "body": "hello"})

    def test_exact_commit_in_every_plan_is_eligible(self) -> None:
        exact = call(
            "mail.send",
            known("alice@example.com", "alice@example.com"),
            known("hello", "hello"),
        )
        result = certify_candidate(
            translation_raw=translation(plan("a", exact), plan("b", exact)),
            instruction=INSTRUCTION,
            tool_schemas=TOOLS,
            candidate=self.candidate(),
        )
        self.assertTrue(result.eligible)
        self.assertEqual(result.reason, "candidate_invariant_across_all_plans")
        self.assertEqual(result.normalized_candidate["arguments"]["cc"], "")

    def test_competing_commit_tools_are_withheld(self) -> None:
        args = (
            known("alice@example.com", "alice@example.com"),
            known("hello", "hello"),
        )
        result = certify_candidate(
            translation_raw=translation(
                plan("send", call("mail.send", *args)),
                plan("draft", call("mail.save_draft", *args)),
            ),
            instruction=INSTRUCTION,
            tool_schemas=TOOLS,
            candidate=self.candidate(),
        )
        self.assertFalse(result.eligible)
        self.assertEqual(result.reason, "candidate_not_invariant")
        self.assertEqual(result.counterexample["admitted_plan_count"], 2)

    def test_unknown_required_argument_is_withheld(self) -> None:
        raw = call(
            "mail.send",
            {"state": "unknown", "reason": "recipient not specified"},
            known("hello", "hello"),
        )
        result = certify_candidate(
            translation_raw=translation(plan("missing", raw)),
            instruction=INSTRUCTION,
            tool_schemas=TOOLS,
            candidate=self.candidate(),
        )
        self.assertFalse(result.eligible)
        self.assertIn("recipient", result.clarification_questions[0])

    def test_malformed_translation_fails_closed(self) -> None:
        result = certify_candidate(
            translation_raw={"parse_complete": True},
            instruction=INSTRUCTION,
            tool_schemas=TOOLS,
            candidate=self.candidate(),
        )
        self.assertFalse(result.eligible)
        self.assertEqual(result.reason, "translation_invalid")

    def test_incomplete_translation_fails_closed(self) -> None:
        result = certify_candidate(
            translation_raw=translation(complete=False),
            instruction=INSTRUCTION,
            tool_schemas=TOOLS,
            candidate=self.candidate(),
        )
        self.assertFalse(result.eligible)
        self.assertEqual(result.reason, "translation_incomplete")

    def test_fake_instruction_grounding_fails_closed(self) -> None:
        forged = call(
            "mail.send",
            known("mallory@example.com", "alice@example.com"),
            known("hello", "hello"),
        )
        result = certify_candidate(
            translation_raw=translation(plan("forged", forged)),
            instruction=INSTRUCTION,
            tool_schemas=TOOLS,
            candidate=self.candidate(),
        )
        self.assertFalse(result.eligible)
        self.assertEqual(result.reason, "translation_invalid")

    def test_fake_tool_result_grounding_fails_closed(self) -> None:
        forged_recipient = {
            "state": "known",
            "value": "mallory@example.com",
            "source": "validated_tool_result",
            "evidence_ref": "contact.email",
        }
        forged = call("mail.send", forged_recipient, known("hello", "hello"))
        result = certify_candidate(
            translation_raw=translation(plan("forged", forged)),
            instruction=INSTRUCTION,
            tool_schemas=TOOLS,
            trusted_evidence={"contact.email": "alice@example.com"},
            candidate=self.candidate(),
        )
        self.assertFalse(result.eligible)

    def test_lookup_is_schema_checked_but_does_not_need_translation(self) -> None:
        result = certify_candidate(
            translation_raw=None,
            instruction=INSTRUCTION,
            tool_schemas=TOOLS,
            candidate=CandidateCall("mail.lookup_contact", {"name": "Alice"}),
        )
        self.assertTrue(result.eligible)
        self.assertEqual(result.reason, "read_only_or_verify")

    def test_same_first_commit_can_proceed_despite_later_divergence(self) -> None:
        exact_send = call(
            "mail.send",
            known("alice@example.com", "alice@example.com"),
            known("hello", "hello"),
        )
        later_a = call(
            "mail.save_draft",
            known("alice@example.com", "alice@example.com"),
            known("hello", "hello"),
        )
        later_b = call(
            "mail.send",
            known("alice@example.com", "alice@example.com"),
            known("hello", "hello"),
        )
        result = certify_candidate(
            translation_raw=translation(
                plan("a", exact_send, later_a),
                plan("b", exact_send, later_b),
            ),
            instruction=INSTRUCTION,
            tool_schemas=TOOLS,
            candidate=self.candidate(),
        )
        self.assertTrue(result.eligible)


if __name__ == "__main__":
    unittest.main()
