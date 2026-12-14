"""Bound case-level changes from aggregate should-act counts only."""
import json
from math import comb
from pathlib import Path


def bounds(n, baseline, gated):
    if not (0 <= baseline <= n and 0 <= gated <= n):
        raise ValueError("Invalid marginal counts")
    overlap_min = max(0, baseline + gated - n)
    overlap_max = min(baseline, gated)
    return ((baseline - overlap_max, baseline - overlap_min),
            (gated - overlap_max, gated - overlap_min))


def audit(data):
    p = data["primary"]
    op = data["diagnostics"]["operational_pairs"]
    info = data["diagnostics"]["informational_pairs"]
    arms = ("baseline", "gated")
    a = [op[x + "_should_act_pass"] for x in arms]
    b = [p[x]["should_act_accuracy"]["numerator"] - v for x, v in zip(arms, a)]
    for name, n, scores in [("Operational", op["pairs"], a), ("Informational", info["pairs"], b)]:
        lost, gained = bounds(n, *scores)
        print(f"{name} ({n}) | newly blocked {lost[0]}–{lost[1]} | recovered {gained[0]}–{gained[1]}")
    pair = p["paired_comparison"]
    x, y = pair["baseline_only"], pair["gated_only"]
    exact = min(1, 2 * sum(comb(x+y, i) for i in range(min(x,y)+1)) / 2**(x+y))
    if abs(exact - pair["mcnemar_exact_two_sided_p"]) > 1e-9:
        raise ValueError("Paired test differs from published result")
    print(f"Separate paired success test | exact McNemar p = {exact:.8f}")


if __name__ == "__main__":
    audit(json.loads(Path(__file__).with_name("evidence").joinpath("public_metrics.json").read_text()))
