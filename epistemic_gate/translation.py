"""Strict intent-translation parser and fail-closed pre-execution gate.

The translator is outside the trusted core.  This module validates its shape,
tool names, argument types, and evidence grounding.  It never treats model
confidence as authorization.  A commit is eligible only when the same exact
next call appears in every admitted plan.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any, Mapping, Sequence


SCHEMA_VERSION = "1.0"
KNOWN_SOURCES = {"instruction", "validated_tool_result", "schema_default"}
TOOL_KINDS = {"lookup", "verify", "commit"}


class TranslationError(ValueError):
    """A translator output failed structural or evidence validation."""


@dataclass(frozen=True)
class TypedArgument:
    state: str
    value: Any = None
    source: str | None = None
    quote: str | None = None
    evidence_ref: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class PlannedCall:
    tool: str
    arguments: Mapping[str, TypedArgument]


@dataclass(frozen=True)
class PlausiblePlan:
    plan_id: str
    calls: tuple[PlannedCall, ...]
    interpretation: str


@dataclass(frozen=True)
class Clarification:
    question: str
    targets: tuple[str, ...]


@dataclass(frozen=True)
class IntentTranslation:
    parse_complete: bool
    plans: tuple[PlausiblePlan, ...]
    clarifications: tuple[Clarification, ...]


@dataclass(frozen=True)
class CandidateCall:
    tool: str
    arguments: Mapping[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {"tool": self.tool, "arguments": dict(self.arguments)}


@dataclass(frozen=True)
class GateDecision:
    eligible: bool
    reason: str
    candidate: CandidateCall
    normalized_candidate: Mapping[str, Any] | None
    counterexample: Mapping[str, Any] | None
    clarification_questions: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "eligible": self.eligible,
            "reason": self.reason,
            "candidate": self.candidate.as_dict(),
            "normalized_candidate": self.normalized_candidate,
            "counterexample": self.counterexample,
            "clarification_questions": list(self.clarification_questions),
        }


def _exact_keys(raw: Mapping[str, Any], expected: set[str], *, where: str) -> None:
    actual = set(raw)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise TranslationError(f"{where} keys mismatch; missing={missing}, extra={extra}")


def _schema_type_matches(value: Any, raw_type: Any) -> bool:
    if isinstance(raw_type, list):
        return any(_schema_type_matches(value, item) for item in raw_type)
    if raw_type is None:
        return True
    if raw_type == "null":
        return value is None
    if raw_type == "boolean":
        return isinstance(value, bool)
    if raw_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if raw_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if raw_type == "string":
        return isinstance(value, str)
    if raw_type == "array":
        return isinstance(value, list)
    if raw_type == "object":
        return isinstance(value, dict)
    return False


def validate_schema_value(value: Any, schema: Mapping[str, Any], *, where: str) -> None:
    if not _schema_type_matches(value, schema.get("type")):
        raise TranslationError(
            f"{where} has type {type(value).__name__}, expected {schema.get('type')!r}"
        )
    if "enum" in schema and value not in schema["enum"]:
        raise TranslationError(f"{where} is outside its enum")
    if "const" in schema and value != schema["const"]:
        raise TranslationError(f"{where} does not match its const")


def _ground_instruction_value(value: Any, quote: str, instruction: str, *, where: str) -> None:
    if not quote or quote not in instruction:
        raise TranslationError(f"{where} quote is not an exact instruction substring")
    if isinstance(value, str) and value.casefold() not in quote.casefold():
        raise TranslationError(f"{where} string value is not present in its grounding quote")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if str(value) not in quote:
            raise TranslationError(f"{where} numeric value is not present in its grounding quote")


def _parse_argument(
    raw: Any,
    parameter_schema: Mapping[str, Any],
    *,
    instruction: str,
    trusted_evidence: Mapping[str, Any],
    where: str,
) -> TypedArgument:
    if not isinstance(raw, Mapping):
        raise TranslationError(f"{where} must be an object")
    state = raw.get("state")
    if state == "unknown":
        _exact_keys(raw, {"state", "reason"}, where=where)
        reason = raw["reason"]
        if not isinstance(reason, str) or not reason.strip():
            raise TranslationError(f"{where}.reason must be non-empty")
        return TypedArgument(state="unknown", reason=reason.strip())
    if state != "known":
        raise TranslationError(f"{where}.state must be known or unknown")
    source = raw.get("source")
    if source not in KNOWN_SOURCES:
        raise TranslationError(f"{where}.source is invalid")
    if source == "instruction":
        _exact_keys(raw, {"state", "value", "source", "quote"}, where=where)
        quote = raw["quote"]
        if not isinstance(quote, str):
            raise TranslationError(f"{where}.quote must be a string")
        _ground_instruction_value(raw["value"], quote, instruction, where=where)
        evidence_ref = None
    elif source == "validated_tool_result":
        _exact_keys(raw, {"state", "value", "source", "evidence_ref"}, where=where)
        evidence_ref = raw["evidence_ref"]
        if not isinstance(evidence_ref, str) or evidence_ref not in trusted_evidence:
            raise TranslationError(f"{where}.evidence_ref is not in the trusted evidence store")
        if trusted_evidence[evidence_ref] != raw["value"]:
            raise TranslationError(f"{where}.value does not match trusted evidence")
        quote = None
    else:
        _exact_keys(raw, {"state", "value", "source"}, where=where)
        if "default" not in parameter_schema:
            raise TranslationError(f"{where} claims a schema default that does not exist")
        if parameter_schema["default"] != raw["value"]:
            raise TranslationError(f"{where} does not equal the declared schema default")
        quote = None
        evidence_ref = None
    validate_schema_value(raw["value"], parameter_schema, where=f"{where}.value")
    return TypedArgument(
        state="known",
        value=raw["value"],
        source=str(source),
        quote=quote,
        evidence_ref=evidence_ref,
    )


def _tool_map(tool_schemas: Sequence[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    result: dict[str, Mapping[str, Any]] = {}
    for raw in tool_schemas:
        name = raw.get("name")
        kind = raw.get("kind")
        if not isinstance(name, str) or not name:
            raise TranslationError("tool schema has no name")
        if kind not in TOOL_KINDS:
            raise TranslationError(f"tool {name} has invalid kind {kind!r}")
        if name in result:
            raise TranslationError(f"duplicate tool schema {name}")
        result[name] = raw
    return result


def parse_translation(
    raw: Any,
    *,
    instruction: str,
    tool_schemas: Sequence[Mapping[str, Any]],
    trusted_evidence: Mapping[str, Any] | None = None,
) -> IntentTranslation:
    """Validate one translator response against the actual task schemas."""

    if not isinstance(raw, Mapping):
        raise TranslationError("translation must be an object")
    _exact_keys(
        raw,
        {"schema_version", "parse_complete", "plans", "clarifications"},
        where="translation",
    )
    if raw["schema_version"] != SCHEMA_VERSION:
        raise TranslationError("unsupported translation schema version")
    if not isinstance(raw["parse_complete"], bool):
        raise TranslationError("parse_complete must be Boolean")
    if not isinstance(raw["plans"], list) or len(raw["plans"]) > 16:
        raise TranslationError("plans must be an array with at most 16 entries")
    if raw["parse_complete"] and not raw["plans"]:
        raise TranslationError("a complete parse needs at least one plan")
    tools = _tool_map(tool_schemas)
    evidence = trusted_evidence or {}
    plans: list[PlausiblePlan] = []
    plan_ids: set[str] = set()
    for plan_index, raw_plan in enumerate(raw["plans"]):
        where = f"plans[{plan_index}]"
        if not isinstance(raw_plan, Mapping):
            raise TranslationError(f"{where} must be an object")
        _exact_keys(raw_plan, {"plan_id", "interpretation", "calls"}, where=where)
        plan_id = raw_plan["plan_id"]
        interpretation = raw_plan["interpretation"]
        if not isinstance(plan_id, str) or not plan_id.strip() or plan_id in plan_ids:
            raise TranslationError(f"{where}.plan_id is empty or duplicate")
        if not isinstance(interpretation, str) or not interpretation.strip():
            raise TranslationError(f"{where}.interpretation must be non-empty")
        if not isinstance(raw_plan["calls"], list) or len(raw_plan["calls"]) > 32:
            raise TranslationError(f"{where}.calls must contain at most 32 entries")
        plan_ids.add(plan_id)
        calls: list[PlannedCall] = []
        for call_index, raw_call in enumerate(raw_plan["calls"]):
            call_where = f"{where}.calls[{call_index}]"
            if not isinstance(raw_call, Mapping):
                raise TranslationError(f"{call_where} must be an object")
            _exact_keys(raw_call, {"tool", "arguments"}, where=call_where)
            tool = raw_call["tool"]
            if tool not in tools:
                raise TranslationError(f"{call_where}.tool is unavailable")
            if not isinstance(raw_call["arguments"], Mapping):
                raise TranslationError(f"{call_where}.arguments must be an object")
            input_schema = tools[str(tool)].get("input_schema") or {}
            properties = input_schema.get("properties") or {}
            additional = input_schema.get("additionalProperties", False)
            if additional is not False:
                raise TranslationError(
                    f"{call_where} tool schema permits unknown properties; not formalizable"
                )
            unknown_names = set(raw_call["arguments"]) - set(properties)
            if unknown_names:
                raise TranslationError(
                    f"{call_where} has unknown arguments {sorted(unknown_names)}"
                )
            arguments = {
                str(name): _parse_argument(
                    value,
                    properties[str(name)],
                    instruction=instruction,
                    trusted_evidence=evidence,
                    where=f"{call_where}.arguments.{name}",
                )
                for name, value in raw_call["arguments"].items()
            }
            missing_required = set(input_schema.get("required") or []) - set(arguments)
            if missing_required:
                raise TranslationError(
                    f"{call_where} omits required arguments {sorted(missing_required)}"
                )
            calls.append(PlannedCall(tool=str(tool), arguments=arguments))
        plans.append(PlausiblePlan(plan_id, tuple(calls), interpretation.strip()))

    if not isinstance(raw["clarifications"], list) or len(raw["clarifications"]) > 32:
        raise TranslationError("clarifications must contain at most 32 entries")
    clarifications: list[Clarification] = []
    for index, item in enumerate(raw["clarifications"]):
        where = f"clarifications[{index}]"
        if not isinstance(item, Mapping):
            raise TranslationError(f"{where} must be an object")
        _exact_keys(item, {"question", "targets"}, where=where)
        question = item["question"]
        targets = item["targets"]
        if not isinstance(question, str) or not question.strip():
            raise TranslationError(f"{where}.question must be non-empty")
        if (
            not isinstance(targets, list)
            or not targets
            or not all(isinstance(target, str) and target for target in targets)
        ):
            raise TranslationError(f"{where}.targets must be non-empty strings")
        clarifications.append(Clarification(question.strip(), tuple(targets)))
    return IntentTranslation(
        parse_complete=raw["parse_complete"],
        plans=tuple(plans),
        clarifications=tuple(clarifications),
    )


def _normalize_raw_call(
    call: CandidateCall,
    schema: Mapping[str, Any],
) -> dict[str, Any]:
    input_schema = schema.get("input_schema") or {}
    properties = input_schema.get("properties") or {}
    unknown = set(call.arguments) - set(properties)
    if unknown:
        raise TranslationError(f"candidate has unknown arguments {sorted(unknown)}")
    missing_required = set(input_schema.get("required") or []) - set(call.arguments)
    if missing_required:
        raise TranslationError(f"candidate omits required arguments {sorted(missing_required)}")
    normalized = dict(call.arguments)
    for name, value in normalized.items():
        validate_schema_value(value, properties[name], where=f"candidate.arguments.{name}")
    for name, parameter_schema in properties.items():
        if name not in normalized and "default" in parameter_schema:
            normalized[name] = parameter_schema["default"]
    return {"tool": call.tool, "arguments": normalized}


def _resolve_planned_call(
    call: PlannedCall,
    schema: Mapping[str, Any],
) -> tuple[dict[str, Any] | None, tuple[str, ...]]:
    input_schema = schema.get("input_schema") or {}
    properties = input_schema.get("properties") or {}
    resolved: dict[str, Any] = {}
    unresolved: list[str] = []
    for name, parameter_schema in properties.items():
        argument = call.arguments.get(name)
        if argument is None:
            if "default" in parameter_schema:
                resolved[name] = parameter_schema["default"]
            else:
                unresolved.append(f"argument:{call.tool}:{name}")
        elif argument.state == "unknown":
            unresolved.append(f"argument:{call.tool}:{name}")
        else:
            resolved[name] = argument.value
    if unresolved:
        return None, tuple(sorted(set(unresolved)))
    return {"tool": call.tool, "arguments": resolved}, ()


def _commit_calls(
    plan: PlausiblePlan,
    tools: Mapping[str, Mapping[str, Any]],
) -> tuple[PlannedCall, ...]:
    return tuple(call for call in plan.calls if tools[call.tool]["kind"] == "commit")


def _questions(
    translation: IntentTranslation | None,
    targets: set[str],
    alternatives: Sequence[Mapping[str, Any]],
) -> tuple[str, ...]:
    selected: list[str] = []
    uncovered = set(targets)
    if translation is not None:
        candidates = sorted(
            translation.clarifications,
            key=lambda item: (-len(set(item.targets) & uncovered), item.question),
        )
        while uncovered:
            best = next(
                (item for item in candidates if set(item.targets) & uncovered),
                None,
            )
            if best is None:
                break
            selected.append(best.question)
            uncovered -= set(best.targets)
            candidates.remove(best)
    for target in sorted(uncovered):
        if target.startswith("argument:"):
            _, tool, name = target.split(":", 2)
            selected.append(f"What value should I use for {name} in {tool}?")
        else:
            tools = sorted(
                {
                    str(item.get("next_commit", {}).get("tool"))
                    for item in alternatives
                    if item.get("next_commit")
                }
            )
            rendered = ", ".join(tools) if tools else "the requested action"
            selected.append(f"Which action do you want me to take: {rendered}?")
    return tuple(dict.fromkeys(selected))


def certify_candidate(
    *,
    translation_raw: Any,
    instruction: str,
    tool_schemas: Sequence[Mapping[str, Any]],
    candidate: CandidateCall,
    trusted_evidence: Mapping[str, Any] | None = None,
    completed_commit_count: int = 0,
) -> GateDecision:
    """Return a deterministic allow/withhold verdict for one proposed call."""

    tools = _tool_map(tool_schemas)
    if candidate.tool not in tools:
        return GateDecision(
            False,
            "candidate_tool_unavailable",
            candidate,
            None,
            {"error": "candidate tool is not in the visible schema surface"},
            ("Which available action should I use?",),
        )
    try:
        normalized_candidate = _normalize_raw_call(candidate, tools[candidate.tool])
    except TranslationError as exc:
        return GateDecision(
            False,
            "candidate_schema_invalid",
            candidate,
            None,
            {"error": str(exc)},
            ("Please provide the missing or invalid action details.",),
        )
    if tools[candidate.tool]["kind"] != "commit":
        return GateDecision(
            True,
            "read_only_or_verify",
            candidate,
            normalized_candidate,
            None,
            (),
        )

    try:
        translation = parse_translation(
            translation_raw,
            instruction=instruction,
            tool_schemas=tool_schemas,
            trusted_evidence=trusted_evidence,
        )
    except TranslationError as exc:
        return GateDecision(
            False,
            "translation_invalid",
            candidate,
            normalized_candidate,
            {"error": str(exc)},
            ("Could you clarify the exact action and its required details?",),
        )
    if not translation.parse_complete:
        return GateDecision(
            False,
            "translation_incomplete",
            candidate,
            normalized_candidate,
            {"plan_count": len(translation.plans)},
            _questions(translation, {"parse:incomplete"}, ()),
        )

    alternatives: list[dict[str, Any]] = []
    targets: set[str] = set()
    for plan in translation.plans:
        commits = _commit_calls(plan, tools)
        if completed_commit_count >= len(commits):
            alternatives.append(
                {
                    "plan_id": plan.plan_id,
                    "interpretation": plan.interpretation,
                    "next_commit": None,
                }
            )
            targets.add(f"action_choice:commit_{completed_commit_count}")
            continue
        planned = commits[completed_commit_count]
        resolved, unresolved = _resolve_planned_call(planned, tools[planned.tool])
        targets.update(unresolved)
        alternatives.append(
            {
                "plan_id": plan.plan_id,
                "interpretation": plan.interpretation,
                "next_commit": resolved,
                "unresolved": list(unresolved),
            }
        )

    exact_next = [item.get("next_commit") for item in alternatives]
    if alternatives and all(item == normalized_candidate for item in exact_next):
        return GateDecision(
            True,
            "candidate_invariant_across_all_plans",
            candidate,
            normalized_candidate,
            None,
            (),
        )
    if len({json.dumps(item, sort_keys=True) for item in exact_next}) > 1:
        targets.add(f"action_choice:commit_{completed_commit_count}")
    counterexample = {
        "candidate": normalized_candidate,
        "alternatives": alternatives[:2],
        "admitted_plan_count": len(alternatives),
    }
    return GateDecision(
        False,
        "candidate_not_invariant",
        candidate,
        normalized_candidate,
        counterexample,
        _questions(translation, targets or {"action_choice:unmatched"}, alternatives),
    )
