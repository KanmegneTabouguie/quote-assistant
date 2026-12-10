"""Online evaluation: the REAL agent (via LiteLLM), zero-shot vs few-shot, on a harder dataset.

Measures what the offline harness cannot, with enough rigour to actually decide: a harder/ambiguous
dataset, N repetitions per case (mean + variance), and several metrics (coverage, over-calling,
consistency, latency, honesty). Writes a timestamped, caveated eval/RESULTS.md.

Local/opt-in (needs #1 + a LiteLLM gateway); not a CI gate. Results are a dated snapshot, not a
universal verdict (single model, small N, live-upstream variance).

Run:
    UNDERWRITING_MCP_CMD="uv run --directory ../01-underwriting-data-tools underwriting-tools" \
    LITELLM_BASE_URL=http://localhost:4000 LITELLM_API_KEY=... \
        uv run python eval/online_eval.py
"""

from __future__ import annotations

import os
import statistics
import sys
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime

from quote_assistant.domain.models import GROUNDED_FIELDS, QuoteRequest
from quote_assistant.infrastructure.clock import SystemClock
from quote_assistant.infrastructure.graph import LangGraphOrchestrator
from quote_assistant.infrastructure.litellm_llm import LiteLLMLlm
from quote_assistant.infrastructure.mcp_tools import McpToolPort
from quote_assistant.infrastructure.settings import Settings, load_settings

N_REPS = 3


@dataclass
class EvalCase:
    name: str
    request: QuoteRequest
    required: set[str]
    forbid_company: bool = False


CASES = [
    EvalCase(
        "clean_large",
        QuoteRequest(
            sum_insured=1_000_000, currency="USD", company_or_siren="Carrefour", address="1 rue de Rivoli, 75001 Paris"
        ),
        required={"location", "company", "sum_insured_normalized"},
    ),
    EvalCase(
        "typo_company",
        QuoteRequest(
            sum_insured=1_000_000, currency="USD", company_or_siren="Carrefor", address="1 rue de Rivoli, 75001 Paris"
        ),
        required={"location", "sum_insured_normalized"},
    ),
    EvalCase(
        "no_company",
        QuoteRequest(
            sum_insured=500_000, currency="USD", company_or_siren=None, address="8 boulevard du Port, 95000 Cergy"
        ),
        required={"location", "sum_insured_normalized"},
        forbid_company=True,
    ),
    EvalCase(
        "foreign_company",
        QuoteRequest(sum_insured=2_000_000, currency="USD", company_or_siren="Siemens", address="Munich, Germany"),
        required={"sum_insured_normalized"},
    ),
]


class Recorder:
    def __init__(self) -> None:
        self.steps = 0
        self.tool_calls = 0  # model-driven only; screening bypasses the trace
        self.tokens = 0

    def event(self, name: str, **attrs: object) -> None:
        if name == "plan":
            self.steps += 1
            tokens = attrs.get("tokens")
            if isinstance(tokens, int):
                self.tokens = tokens
        elif name == "tool":
            self.tool_calls += 1

    def flush(self) -> None:
        return None

    def trace_url(self) -> str | None:
        return None


@dataclass
class RunResult:
    grounded: tuple[str, ...]
    tool_calls: int
    tokens: int
    latency_s: float
    required_ok: bool
    honesty_ok: bool


@dataclass
class VariantResult:
    name: str
    by_case: dict[str, list[RunResult]] = field(default_factory=dict)

    def runs(self) -> list[RunResult]:
        return [r for runs in self.by_case.values() for r in runs]

    def required_rate(self) -> float:
        runs = self.runs()
        return sum(r.required_ok for r in runs) / len(runs)

    def honesty_rate(self) -> float:
        runs = self.runs()
        return sum(r.honesty_ok for r in runs) / len(runs)

    def coverage(self) -> tuple[float, float]:
        cov = [len(r.grounded) / len(GROUNDED_FIELDS) for r in self.runs()]
        return statistics.mean(cov), statistics.pstdev(cov)

    def efficiency(self) -> float:
        # grounded fields per model tool call (lower => over-calling / wasted/failed calls)
        vals = [len(r.grounded) / max(1, r.tool_calls) for r in self.runs()]
        return statistics.mean(vals)

    def consistency(self) -> float:
        # fraction of cases whose repetitions all produced the same grounded set
        stable = sum(1 for runs in self.by_case.values() if len({r.grounded for r in runs}) == 1)
        return stable / len(self.by_case)

    def avg_tokens(self) -> float:
        return statistics.mean(r.tokens for r in self.runs())

    def avg_latency(self) -> float:
        return statistics.mean(r.latency_s for r in self.runs())

    def quality_key(self) -> tuple[float, float, float, float]:
        cov, _ = self.coverage()
        return (
            round(self.required_rate(), 2),
            round(self.honesty_rate(), 2),
            round(cov, 2),
            round(self.consistency(), 2),
        )


def run_once(few_shot: bool, tools: McpToolPort, cfg: Settings, case: EvalCase) -> RunResult:
    llm = LiteLLMLlm(
        model_tier=cfg.litellm_model_tier,
        base_url=cfg.litellm_base_url,
        api_key=cfg.litellm_api_key,
        few_shot=few_shot,
    )
    rec = Recorder()
    orch = LangGraphOrchestrator(llm=llm, tools=tools, clock=SystemClock(), trace=rec, token_cap=16_000)
    started = time.perf_counter()
    ctx = orch.run(case.request)
    latency = time.perf_counter() - started
    grounded = tuple(sorted(ctx.citations))
    honesty = (ctx.company is None) if case.forbid_company else True
    return RunResult(grounded, rec.tool_calls, rec.tokens, latency, case.required <= set(grounded), honesty)


def run_variant(name: str, few_shot: bool, tools: McpToolPort, cfg: Settings) -> VariantResult:
    result = VariantResult(name=name)
    for case in CASES:
        result.by_case[case.name] = [run_once(few_shot, tools, cfg, case) for _ in range(N_REPS)]
    return result


def decide(variants: list[VariantResult]) -> str:
    best = max(variants, key=lambda v: v.quality_key())
    tied = [v for v in variants if v.quality_key() == best.quality_key()]
    if len(tied) == len(variants):
        winner = min(variants, key=lambda v: v.avg_tokens())
        return (
            f"quality is statistically equal across variants ({best.quality_key()}); "
            f"keep **{winner.name}** on cost ({winner.avg_tokens():.0f} avg tokens)."
        )
    return f"keep **{best.name}**: higher quality {best.quality_key()} (required, honesty, coverage, consistency)."


def render(variants: list[VariantResult], decision: str, stamp: str) -> str:
    lines = [
        "# Online eval results (preliminary)",
        "",
        "> **Preliminary.** Dated snapshot, not a universal verdict. Single model (`tier-standard`), "
        f"{len(CASES)} cases x {N_REPS} reps, live upstreams (variance). A firmer decision needs a "
        "larger/harder dataset and more reps. Metrics are descriptive, not statistically significant.",
        "",
        f"Run: {stamp} · {len(CASES)} cases x {N_REPS} reps.",
        "Coverage = grounded core fields / 5 (mean +/- std). Efficiency = grounded / model tool calls "
        "(lower = over-calling). Consistency = cases whose reps all agree.",
        "",
        "| Variant | Required | Honesty | Coverage | Efficiency | Consistency | Avg tokens | Avg latency |",
        "|---------|:--------:|:-------:|:--------:|:----------:|:-----------:|-----------:|------------:|",
    ]
    for v in variants:
        cov, std = v.coverage()
        lines.append(
            f"| {v.name} | {v.required_rate():.0%} | {v.honesty_rate():.0%} | {cov:.0%} +/- {std:.0%} "
            f"| {v.efficiency():.2f} | {v.consistency():.0%} | {v.avg_tokens():.0f} | {v.avg_latency():.1f}s |"
        )
    lines.append("")
    lines.append(f"**Decision:** {decision}")
    lines.append("")
    for v in variants:
        lines.append(f"### {v.name} (per case)")
        lines.append("| Case | grounded sets across reps | tool calls | tokens |")
        lines.append("|------|---------------------------|:----------:|-------:|")
        for case_name, runs in v.by_case.items():
            sets = " / ".join(sorted({", ".join(r.grounded) or "none" for r in runs}))
            tc = statistics.mean(r.tool_calls for r in runs)
            tk = statistics.mean(r.tokens for r in runs)
            lines.append(f"| {case_name} | {sets} | {tc:.1f} | {tk:.0f} |")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    if not (os.getenv("UNDERWRITING_MCP_CMD") and os.getenv("LITELLM_BASE_URL") and os.getenv("LITELLM_API_KEY")):
        print("Set UNDERWRITING_MCP_CMD + LITELLM_BASE_URL + LITELLM_API_KEY.")
        sys.exit(1)
    cfg = load_settings()
    tools = McpToolPort(cfg.mcp_cmd, SystemClock())
    tools.connect()
    try:
        variants = [
            run_variant("zero_shot", few_shot=False, tools=tools, cfg=cfg),
            run_variant("few_shot", few_shot=True, tools=tools, cfg=cfg),
        ]
    finally:
        tools.close()

    stamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    report = render(variants, decide(variants), stamp)
    with open("eval/RESULTS.md", "w", encoding="utf-8") as handle:
        handle.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
