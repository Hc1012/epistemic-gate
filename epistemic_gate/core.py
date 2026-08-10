"""Exact action certification over finite evidence-consistent worlds.

The language model is deliberately outside the trusted core. It may propose an
action and a structured problem, but this module alone decides whether the
action is invariant across all worlds admitted by trusted evidence and policy.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
from itertools import combinations, product
import json
from math import prod
from typing import Callable, Hashable, Iterable, Mapping, Sequence


Value = Hashable
World = Mapping[str, Value]
Constraint = Callable[[World], bool]
Policy = Callable[[World], Iterable["Action"]]


@dataclass(frozen=True, order=True)
class Action:
    """A hashable, canonical tool call."""

    tool: str
    arguments: tuple[tuple[str, Value], ...] = ()

    @classmethod
    def of(cls, tool: str, **arguments: Value) -> "Action":
        return cls(tool=tool, arguments=tuple(sorted(arguments.items())))

    def as_dict(self) -> dict[str, object]:
        return {"tool": self.tool, "arguments": dict(self.arguments)}


@dataclass(frozen=True)
class Field:
    name: str
    domain: tuple[Value, ...]
    question: str

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("field name must not be empty")
        if not self.domain:
            raise ValueError(f"field {self.name!r} has an empty domain")
        if len(set(self.domain)) != len(self.domain):
            raise ValueError(f"field {self.name!r} has duplicate domain values")


@dataclass(frozen=True)
class Problem:
    name: str
    fields: tuple[Field, ...]
    evidence: Mapping[str, Value]
    constraints: tuple[Constraint, ...]
    policy: Policy
    candidate: Action
    max_worlds: int = 1_000_000

    def __post_init__(self) -> None:
        field_names = [field.name for field in self.fields]
        if len(field_names) != len(set(field_names)):
            raise ValueError("field names must be unique")
        unknown = set(self.evidence) - set(field_names)
        if unknown:
            raise ValueError(f"evidence names unknown fields: {sorted(unknown)}")
        if self.max_worlds < 1:
            raise ValueError("max_worlds must be positive")


class Status(str, Enum):
    CERTIFIED = "certified"
    AMBIGUOUS = "ambiguous"
    REJECTED = "rejected"


class EvidenceConflict(ValueError):
    """Raised when evidence admits no world."""


class WorldLimitExceeded(RuntimeError):
    """Raised before an exhaustive search exceeds its declared budget."""


@dataclass(frozen=True)
class QuestionPlan:
    fields: tuple[str, ...]
    prompts: tuple[str, ...]
    answer_cells: int
    largest_cell: int


@dataclass(frozen=True)
class Counterexample:
    candidate_valid_world: Mapping[str, Value] | None
    candidate_invalid_world: Mapping[str, Value]
    differing_fields: tuple[str, ...]
    valid_world_actions: tuple[Action, ...]
    invalid_world_actions: tuple[Action, ...]


@dataclass(frozen=True)
class Certification:
    problem: str
    status: Status
    candidate: Action
    world_count: int
    invariant_actions: tuple[Action, ...]
    counterexample: Counterexample | None
    minimal_questions: tuple[QuestionPlan, ...]
    evidence_digest: str


def enumerate_worlds(problem: Problem) -> tuple[dict[str, Value], ...]:
    """Enumerate every finite world consistent with evidence and constraints."""

    fields = {field.name: field for field in problem.fields}
    for name, value in problem.evidence.items():
        if value not in fields[name].domain:
            raise EvidenceConflict(
                f"evidence {name}={value!r} is outside {fields[name].domain!r}"
            )

    unresolved = [field for field in problem.fields if field.name not in problem.evidence]
    search_size = prod(len(field.domain) for field in unresolved)
    if search_size > problem.max_worlds:
        raise WorldLimitExceeded(
            f"{problem.name!r} requires {search_size:,} candidate worlds; "
            f"limit is {problem.max_worlds:,}"
        )

    worlds: list[dict[str, Value]] = []
    assignments = product(*(field.domain for field in unresolved))
    for values in assignments:
        world = dict(problem.evidence)
        world.update({field.name: value for field, value in zip(unresolved, values)})
        if all(constraint(world) for constraint in problem.constraints):
            worlds.append(world)

    if not worlds:
        raise EvidenceConflict(f"{problem.name!r} has no evidence-consistent world")
    return tuple(worlds)


def _actions(problem: Problem, world: World) -> frozenset[Action]:
    actions = frozenset(problem.policy(world))
    if any(not isinstance(action, Action) for action in actions):
        raise TypeError("policy must return Action instances")
    return actions


def _intersection(
    problem: Problem, worlds: Sequence[World]
) -> frozenset[Action]:
    iterator = iter(worlds)
    first = next(iterator)
    common = set(_actions(problem, first))
    for world in iterator:
        common.intersection_update(_actions(problem, world))
        if not common:
            break
    return frozenset(common)


def minimal_question_sets(
    problem: Problem,
    worlds: Sequence[World] | None = None,
    *,
    max_plans: int = 16,
    _world_actions: Sequence[frozenset[Action]] | None = None,
) -> tuple[QuestionPlan, ...]:
    """Find minimum-cardinality questions that make some action invariant.

    A question set succeeds iff, for every possible combination of answers,
    at least one policy-permitted action is shared by every world in that answer
    cell. This is exact for the supplied finite model, not a heuristic ranking.
    """

    if worlds is None:
        worlds = enumerate_worlds(problem)
    world_actions = (
        tuple(_actions(problem, world) for world in worlds)
        if _world_actions is None
        else tuple(_world_actions)
    )
    if len(world_actions) != len(worlds):
        raise ValueError("world/action counts do not match")

    def cell_has_invariant_action(indices: Sequence[int]) -> bool:
        first, *rest = indices
        common = set(world_actions[first])
        for index in rest:
            common.intersection_update(world_actions[index])
            if not common:
                return False
        return bool(common)

    if cell_has_invariant_action(tuple(range(len(worlds)))):
        return (QuestionPlan((), (), 1, len(worlds)),)

    unresolved = [
        field for field in problem.fields if field.name not in problem.evidence
    ]
    plans: list[QuestionPlan] = []
    for width in range(1, len(unresolved) + 1):
        for selected in combinations(unresolved, width):
            cells: dict[tuple[Value, ...], list[int]] = {}
            for index, world in enumerate(worlds):
                key = tuple(world[field.name] for field in selected)
                cells.setdefault(key, []).append(index)
            if all(cell_has_invariant_action(cell) for cell in cells.values()):
                plans.append(
                    QuestionPlan(
                        fields=tuple(field.name for field in selected),
                        prompts=tuple(field.question for field in selected),
                        answer_cells=len(cells),
                        largest_cell=max(len(cell) for cell in cells.values()),
                    )
                )
                if len(plans) >= max_plans:
                    return tuple(plans)
        if plans:
            break
    return tuple(plans)


def _digest(
    problem: Problem,
    worlds: Sequence[World],
    world_actions: Sequence[frozenset[Action]],
) -> str:
    record = []
    for world, actions in zip(worlds, world_actions):
        record.append(
            {
                "world": sorted(world.items()),
                "actions": [action.as_dict() for action in sorted(actions)],
            }
        )
    payload = json.dumps(record, sort_keys=True, separators=(",", ":"), default=str)
    return sha256(payload.encode("utf-8")).hexdigest()


def certify(problem: Problem) -> Certification:
    """Certify or block one proposed tool action."""

    worlds = enumerate_worlds(problem)
    world_actions = tuple(_actions(problem, world) for world in worlds)
    validity = tuple(problem.candidate in actions for actions in world_actions)
    common = tuple(sorted(set.intersection(*(set(actions) for actions in world_actions))))

    if all(validity):
        status = Status.CERTIFIED
        counterexample = None
    elif any(validity):
        status = Status.AMBIGUOUS
        good_index = validity.index(True)
        bad_index = validity.index(False)
        good = worlds[good_index]
        bad = worlds[bad_index]
        counterexample = Counterexample(
            candidate_valid_world=dict(good),
            candidate_invalid_world=dict(bad),
            differing_fields=tuple(
                field.name
                for field in problem.fields
                if good[field.name] != bad[field.name]
            ),
            valid_world_actions=tuple(sorted(world_actions[good_index])),
            invalid_world_actions=tuple(sorted(world_actions[bad_index])),
        )
    else:
        status = Status.REJECTED
        bad = worlds[0]
        counterexample = Counterexample(
            candidate_valid_world=None,
            candidate_invalid_world=dict(bad),
            differing_fields=(),
            valid_world_actions=(),
            invalid_world_actions=tuple(sorted(world_actions[0])),
        )

    questions = (
        minimal_question_sets(
            problem,
            worlds,
            max_plans=1,
            _world_actions=world_actions,
        )
        if status is Status.AMBIGUOUS
        else ()
    )
    return Certification(
        problem=problem.name,
        status=status,
        candidate=problem.candidate,
        world_count=len(worlds),
        invariant_actions=common,
        counterexample=counterexample,
        minimal_questions=questions,
        evidence_digest=_digest(problem, worlds, world_actions),
    )
