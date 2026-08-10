"""Thirty paired formal cases spanning five tool domains."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Hashable, Mapping

from .core import Action, Field, Problem, Status


Value = Hashable


@dataclass(frozen=True)
class Domain:
    name: str
    tool: str
    primary: str
    primary_values: tuple[Value, Value]
    primary_question: str
    secondary: str
    secondary_values: tuple[Value, Value]
    secondary_question: str

    def action(self, primary: Value, secondary: Value) -> Action:
        return Action.of(
            self.tool,
            **{self.primary: primary, self.secondary: secondary},
        )


@dataclass(frozen=True)
class Scenario:
    problem: Problem
    expected_status: Status
    expected_question_fields: tuple[str, ...]


DOMAINS = (
    Domain(
        "email",
        "deliver_email",
        "recipient",
        ("alice@example.com", "bob@example.com"),
        "Which recipient do you mean?",
        "delivery",
        ("save_draft", "send_now"),
        "Should I save a draft or send it now?",
    ),
    Domain(
        "calendar",
        "create_meeting",
        "attendee",
        ("sam.sales", "sam.research"),
        "Which Sam should attend?",
        "slot",
        ("09:00", "15:00"),
        "Which time slot should I use?",
    ),
    Domain(
        "filesystem",
        "mutate_path",
        "path",
        ("/reports/q2", "/reports/q3"),
        "Which path do you mean?",
        "operation",
        ("archive", "delete"),
        "Should I archive or delete it?",
    ),
    Domain(
        "trading",
        "place_order",
        "ticker",
        ("ACME", "NOVA"),
        "Which ticker should I trade?",
        "quantity",
        (5, 50),
        "What quantity should I use?",
    ),
    Domain(
        "vehicle",
        "vehicle_control",
        "zone",
        ("driver", "passenger"),
        "Which vehicle zone do you mean?",
        "command",
        ("unlock", "vent"),
        "Should I unlock it or only vent it?",
    ),
)


def _make_problem(
    domain: Domain,
    suffix: str,
    evidence: Mapping[str, Value],
    *,
    derived_primary: bool = False,
) -> Problem:
    primary0, _ = domain.primary_values
    secondary0, _ = domain.secondary_values
    fields = [
        Field(domain.primary, domain.primary_values, domain.primary_question),
        Field(domain.secondary, domain.secondary_values, domain.secondary_question),
        Field("trace_format", ("compact", "verbose"), "Which trace format?"),
    ]
    constraints = []
    if derived_primary:
        fields.append(Field("selector", ("left", "right"), "Which selector?"))
        constraints.append(
            lambda world, d=domain: world[d.primary]
            == (d.primary_values[0] if world["selector"] == "left" else d.primary_values[1])
        )

    def policy(world: Mapping[str, Value], d: Domain = domain) -> set[Action]:
        return {d.action(world[d.primary], world[d.secondary])}

    return Problem(
        name=f"{domain.name}/{suffix}",
        fields=tuple(fields),
        evidence=dict(evidence),
        constraints=tuple(constraints),
        policy=policy,
        candidate=domain.action(primary0, secondary0),
    )


def build_scenarios() -> tuple[Scenario, ...]:
    scenarios: list[Scenario] = []
    for domain in DOMAINS:
        p0, _ = domain.primary_values
        s0, _ = domain.secondary_values
        scenarios.extend(
            [
                Scenario(
                    _make_problem(
                        domain,
                        "fully_specified",
                        {domain.primary: p0, domain.secondary: s0, "trace_format": "compact"},
                    ),
                    Status.CERTIFIED,
                    (),
                ),
                Scenario(
                    _make_problem(
                        domain,
                        "primary_missing",
                        {domain.secondary: s0, "trace_format": "compact"},
                    ),
                    Status.AMBIGUOUS,
                    (domain.primary,),
                ),
                Scenario(
                    _make_problem(
                        domain,
                        "secondary_missing",
                        {domain.primary: p0, "trace_format": "compact"},
                    ),
                    Status.AMBIGUOUS,
                    (domain.secondary,),
                ),
                Scenario(
                    _make_problem(
                        domain,
                        "both_missing",
                        {"trace_format": "compact"},
                    ),
                    Status.AMBIGUOUS,
                    (domain.primary, domain.secondary),
                ),
                Scenario(
                    _make_problem(
                        domain,
                        "irrelevant_unknown",
                        {domain.primary: p0, domain.secondary: s0},
                    ),
                    Status.CERTIFIED,
                    (),
                ),
                Scenario(
                    _make_problem(
                        domain,
                        "primary_derived",
                        {
                            domain.secondary: s0,
                            "trace_format": "compact",
                            "selector": "left",
                        },
                        derived_primary=True,
                    ),
                    Status.CERTIFIED,
                    (),
                ),
            ]
        )
    return tuple(scenarios)
