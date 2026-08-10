"""Declarative finite-domain contracts shared by the SMT and reference backends.

The contract is intentionally small.  Natural-language interpretation remains
outside the trusted core; the checker receives only typed fields, trusted
evidence, declarative constraints, action rules, and a proposed action.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from .core import Action, Field, Problem


Expression = Mapping[str, Any]


@dataclass(frozen=True)
class Rule:
    """Authorize ``action`` exactly in worlds satisfying ``when``."""

    action: Action
    when: Expression


@dataclass(frozen=True)
class SymbolicProblem:
    """JSON-serializable problem accepted by the SMT worker."""

    name: str
    fields: tuple[Field, ...]
    evidence: Mapping[str, object]
    constraints: tuple[Expression, ...]
    rules: tuple[Rule, ...]
    candidate: Action

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("problem name must not be empty")
        names = [field.name for field in self.fields]
        if len(names) != len(set(names)):
            raise ValueError("field names must be unique")
        unknown = set(self.evidence) - set(names)
        if unknown:
            raise ValueError(f"evidence names unknown fields: {sorted(unknown)}")
        if not self.rules:
            raise ValueError("a symbolic problem needs at least one action rule")
        for field in self.fields:
            if field.name in self.evidence and self.evidence[field.name] not in field.domain:
                raise ValueError(
                    f"evidence {field.name}={self.evidence[field.name]!r} "
                    f"is outside {field.domain!r}"
                )
        for constraint in self.constraints:
            validate_expression(constraint, self.fields)
        for rule in self.rules:
            validate_expression(rule.when, self.fields)

    def as_payload(self) -> dict[str, object]:
        """Return the exact trust-boundary payload sent to the solver."""

        return {
            "name": self.name,
            "fields": [
                {
                    "name": field.name,
                    "domain": list(field.domain),
                    "question": field.question,
                }
                for field in self.fields
            ],
            "evidence": dict(self.evidence),
            "constraints": [dict(expression) for expression in self.constraints],
            "rules": [
                {"action": rule.action.as_dict(), "when": dict(rule.when)}
                for rule in self.rules
            ],
            "candidate": self.candidate.as_dict(),
        }

    def as_finite_problem(self, *, max_worlds: int = 1_000_000) -> Problem:
        """Compile the same contract to the exhaustive reference backend."""

        def policy(world: Mapping[str, object]) -> set[Action]:
            return {
                rule.action
                for rule in self.rules
                if evaluate_expression(rule.when, world)
            }

        return Problem(
            name=self.name,
            fields=self.fields,
            evidence=dict(self.evidence),
            constraints=tuple(
                lambda world, expression=expression: evaluate_expression(
                    expression, world
                )
                for expression in self.constraints
            ),
            policy=policy,
            candidate=self.candidate,
            max_worlds=max_worlds,
        )


def action_from_dict(raw: Mapping[str, object]) -> Action:
    tool = raw.get("tool")
    arguments = raw.get("arguments", {})
    if not isinstance(tool, str) or not tool:
        raise ValueError("action tool must be a non-empty string")
    if not isinstance(arguments, Mapping):
        raise ValueError("action arguments must be an object")
    return Action.of(tool, **dict(arguments))


def eq(field: str, value: object) -> dict[str, object]:
    return {"op": "eq", "field": field, "value": value}


def neq(field: str, value: object) -> dict[str, object]:
    return {"op": "neq", "field": field, "value": value}


def eq_field(left: str, right: str) -> dict[str, object]:
    return {"op": "eq_field", "left": left, "right": right}


def all_of(*arguments: Expression) -> dict[str, object]:
    return {"op": "and", "args": [dict(argument) for argument in arguments]}


def any_of(*arguments: Expression) -> dict[str, object]:
    return {"op": "or", "args": [dict(argument) for argument in arguments]}


def negate(argument: Expression) -> dict[str, object]:
    return {"op": "not", "arg": dict(argument)}


def implies(left: Expression, right: Expression) -> dict[str, object]:
    return {"op": "implies", "left": dict(left), "right": dict(right)}


def constant(value: bool) -> dict[str, object]:
    return {"op": "bool", "value": value}


def _field_map(fields: Sequence[Field]) -> dict[str, Field]:
    return {field.name: field for field in fields}


def validate_expression(expression: Expression, fields: Sequence[Field]) -> None:
    """Reject malformed expressions before they cross into the solver process."""

    if not isinstance(expression, Mapping):
        raise ValueError("expression must be an object")
    op = expression.get("op")
    available = _field_map(fields)
    if op in {"eq", "neq"}:
        field = expression.get("field")
        if field not in available:
            raise ValueError(f"expression references unknown field {field!r}")
        if "value" not in expression:
            raise ValueError(f"{op} expression is missing value")
        if expression["value"] not in available[str(field)].domain:
            raise ValueError(
                f"expression value {expression['value']!r} is outside "
                f"field {field!r}'s domain"
            )
        return
    if op == "eq_field":
        left = expression.get("left")
        right = expression.get("right")
        if left not in available or right not in available:
            raise ValueError("eq_field references an unknown field")
        if available[str(left)].domain != available[str(right)].domain:
            raise ValueError("eq_field requires identical ordered domains")
        return
    if op in {"and", "or"}:
        arguments = expression.get("args")
        if not isinstance(arguments, list):
            raise ValueError(f"{op} args must be a list")
        for argument in arguments:
            validate_expression(argument, fields)
        return
    if op == "not":
        validate_expression(expression.get("arg"), fields)  # type: ignore[arg-type]
        return
    if op == "implies":
        validate_expression(expression.get("left"), fields)  # type: ignore[arg-type]
        validate_expression(expression.get("right"), fields)  # type: ignore[arg-type]
        return
    if op == "bool" and isinstance(expression.get("value"), bool):
        return
    raise ValueError(f"unsupported or malformed expression operator {op!r}")


def evaluate_expression(
    expression: Expression, world: Mapping[str, object]
) -> bool:
    """Reference semantics for the declarative expression language."""

    op = expression["op"]
    if op == "eq":
        return world[str(expression["field"])] == expression["value"]
    if op == "neq":
        return world[str(expression["field"])] != expression["value"]
    if op == "eq_field":
        return world[str(expression["left"])] == world[str(expression["right"])]
    if op == "and":
        return all(evaluate_expression(argument, world) for argument in expression["args"])
    if op == "or":
        return any(evaluate_expression(argument, world) for argument in expression["args"])
    if op == "not":
        return not evaluate_expression(expression["arg"], world)
    if op == "implies":
        return (
            not evaluate_expression(expression["left"], world)
            or evaluate_expression(expression["right"], world)
        )
    if op == "bool":
        return bool(expression["value"])
    raise ValueError(f"unsupported expression operator {op!r}")
