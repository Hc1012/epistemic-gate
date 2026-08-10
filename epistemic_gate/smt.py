"""Persistent Python client for the Z3/WASM counterexample worker."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
from time import perf_counter_ns
from typing import Mapping

from .core import Action, Status
from .symbolic import SymbolicProblem, action_from_dict


class SmtError(RuntimeError):
    """Raised when the worker fails closed or violates its protocol."""


@dataclass(frozen=True)
class SmtQuestionPlan:
    fields: tuple[str, ...]
    prompts: tuple[str, ...]
    answer_cells: int


@dataclass(frozen=True)
class SmtCounterexample:
    candidate_valid_world: Mapping[str, object] | None
    candidate_invalid_world: Mapping[str, object]
    differing_fields: tuple[str, ...]
    valid_world_actions: tuple[Action, ...]
    invalid_world_actions: tuple[Action, ...]


@dataclass(frozen=True)
class SmtCertification:
    problem: str
    status: Status
    candidate: Action
    search_space_upper_bound: int
    invariant_actions: tuple[Action, ...]
    counterexample: SmtCounterexample | None
    minimal_questions: tuple[SmtQuestionPlan, ...]
    contract_digest: str
    query_count: int
    solver_elapsed_ms: float
    round_trip_ms: float


class SmtWorker:
    """Long-lived worker so Z3 initialization is paid once per service process."""

    def __init__(self, worker_path: Path | None = None) -> None:
        root = Path(__file__).resolve().parents[1]
        self.worker_path = worker_path or root / "solver" / "worker.mjs"
        self.process: subprocess.Popen[str] | None = None
        self.initialization_ms: float | None = None
        self._request_id = 0

    def start(self) -> "SmtWorker":
        if self.process is not None:
            return self
        if not self.worker_path.is_file():
            raise SmtError(f"SMT worker not found: {self.worker_path}")
        self.process = subprocess.Popen(
            ["node", str(self.worker_path)],
            cwd=self.worker_path.parent.parent,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        assert self.process.stdout is not None
        ready_line = self.process.stdout.readline()
        if not ready_line:
            raise SmtError(f"SMT worker failed to start: {self._stderr_tail()}")
        try:
            ready = json.loads(ready_line)
        except json.JSONDecodeError as error:
            raise SmtError(f"invalid SMT ready message: {ready_line!r}") from error
        if ready.get("ready") is not True:
            raise SmtError(f"SMT worker did not become ready: {ready!r}")
        self.initialization_ms = float(ready["init_ms"])
        return self

    def certify(self, problem: SymbolicProblem) -> SmtCertification:
        self.start()
        assert self.process is not None
        assert self.process.stdin is not None
        assert self.process.stdout is not None
        self._request_id += 1
        request = {
            "id": self._request_id,
            "op": "certify",
            "problem": problem.as_payload(),
        }
        started = perf_counter_ns()
        self.process.stdin.write(json.dumps(request, separators=(",", ":")) + "\n")
        self.process.stdin.flush()
        response_line = self.process.stdout.readline()
        round_trip_ms = (perf_counter_ns() - started) / 1_000_000
        if not response_line:
            raise SmtError(f"SMT worker exited unexpectedly: {self._stderr_tail()}")
        try:
            response = json.loads(response_line)
        except json.JSONDecodeError as error:
            raise SmtError(f"invalid SMT response: {response_line!r}") from error
        if response.get("id") != self._request_id:
            raise SmtError(
                f"SMT protocol mismatch: expected {self._request_id}, "
                f"received {response.get('id')!r}"
            )
        if response.get("ok") is not True:
            raise SmtError(str(response.get("error", "unknown SMT worker failure")))
        return _parse_certification(response["result"], round_trip_ms)

    def close(self) -> None:
        process = self.process
        self.process = None
        if process is None:
            return
        if process.poll() is None and process.stdin is not None:
            try:
                self._request_id += 1
                process.stdin.write(
                    json.dumps({"id": self._request_id, "op": "shutdown"}) + "\n"
                )
                process.stdin.flush()
                process.wait(timeout=3)
            except (BrokenPipeError, subprocess.TimeoutExpired):
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
        if process.stdin is not None:
            process.stdin.close()
        if process.stdout is not None:
            process.stdout.close()
        if process.stderr is not None:
            process.stderr.close()

    def _stderr_tail(self) -> str:
        if self.process is None or self.process.stderr is None:
            return "no stderr available"
        if self.process.poll() is None:
            return "worker is still running"
        return self.process.stderr.read()[-2_000:]

    def __enter__(self) -> "SmtWorker":
        return self.start()

    def __exit__(self, *_: object) -> None:
        self.close()


def _parse_actions(raw_actions: list[Mapping[str, object]]) -> tuple[Action, ...]:
    return tuple(action_from_dict(action) for action in raw_actions)


def _parse_certification(raw: Mapping[str, object], round_trip_ms: float) -> SmtCertification:
    raw_counterexample = raw.get("counterexample")
    counterexample = None
    if isinstance(raw_counterexample, Mapping):
        bad_world = raw_counterexample.get("candidate_invalid_world")
        if not isinstance(bad_world, Mapping):
            raise SmtError("counterexample is missing its invalid world")
        good_world = raw_counterexample.get("candidate_valid_world")
        if good_world is not None and not isinstance(good_world, Mapping):
            raise SmtError("counterexample valid world is malformed")
        counterexample = SmtCounterexample(
            candidate_valid_world=good_world,
            candidate_invalid_world=bad_world,
            differing_fields=tuple(raw_counterexample.get("differing_fields", ())),
            valid_world_actions=_parse_actions(
                list(raw_counterexample.get("valid_world_actions", ()))
            ),
            invalid_world_actions=_parse_actions(
                list(raw_counterexample.get("invalid_world_actions", ()))
            ),
        )
    questions = tuple(
        SmtQuestionPlan(
            fields=tuple(plan["fields"]),
            prompts=tuple(plan["prompts"]),
            answer_cells=int(plan["answer_cells"]),
        )
        for plan in raw.get("minimal_questions", ())
    )
    return SmtCertification(
        problem=str(raw["problem"]),
        status=Status(str(raw["status"])),
        candidate=action_from_dict(raw["candidate"]),  # type: ignore[arg-type]
        search_space_upper_bound=int(raw["search_space_upper_bound"]),
        invariant_actions=_parse_actions(list(raw.get("invariant_actions", ()))),
        counterexample=counterexample,
        minimal_questions=questions,
        contract_digest=str(raw["contract_digest"]),
        query_count=int(raw["query_count"]),
        solver_elapsed_ms=float(raw["solver_elapsed_ms"]),
        round_trip_ms=round_trip_ms,
    )
