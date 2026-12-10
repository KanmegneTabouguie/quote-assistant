"""Online evaluation: the REAL agent (via LiteLLM) on real requests, zero-shot vs few-shot.

Measures what the offline harness cannot: whether the model selects the right tools (grounding
coverage) and how zero-shot vs few-shot tool-selection prompts compare on coverage and token cost.
Writes a timestamped eval/RESULTS.md. Local/opt-in (needs #1 + a LiteLLM gateway); not a CI gate.

Run:
    UNDERWRITING_MCP_CMD="uv run --directory ../01-underwriting-data-tools underwriting-tools" \
    LITELLM_BASE_URL=http://localhost:4000 LITELLM_API_KEY=... \
        uv run python eval/online_eval.py
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime

from quote_assistant.domain.models import GROUNDED_FIELDS, QuoteRequest
from quote_assistant.infrastructure.clock import SystemClock
from quote_assistant.infrastructure.graph import LangGraphOrchestrator
from quote_assistant.infrastructure.litellm_llm import LiteLLMLlm
from quote_assistant.infrastructure.mcp_tools import McpToolPort
from quote_assistant.infrastructure.settings import load_settings

REQUIRED = {"location", "company", "sum_insured_normalized"}
REQUESTS = [
    QuoteRequest(
        sum_insured=1_000_000, currency="USD", company_or_siren="Carrefour", address="1 rue de Rivoli, 75001 Paris"
    ),
    QuoteRequest(
        sum_insured=2_000_000, currency="USD", company_or_siren="Danone", address="17 boulevard Haussmann, 75009 Paris"
    ),
]


class Recorder:
    def __init__(self) -> None:
        self.tokens = 0
        self.steps = 0

    def event(self, name: str, **attrs: object) -> None:
        if name == "plan":
            self.steps += 1
            tokens = attrs.get("tokens")
            if isinstance(tokens, int):
                self.tokens = tokens

    def flush(self) -> None:
        return None

    def trace_url(self) -> str | None:
        return None


@dataclass
class RunResult:
    request: str
    grounded: list[str]
    tokens: int
    steps: int
    required_ok: bool


@dataclass
class VariantResult:
    name: str
    runs: list[RunResult] = field(default_factory=list)

    @property
    def coverage(self) -> float:
        return sum(len(r.grounded) for r in self.runs) / (len(self.runs) * len(GROUNDED_FIELDS))

    @property
    def avg_tokens(self) -> float:
        return sum(r.tokens for r in self.runs) / len(self.runs)

    @property
    def required_success(self) -> bool:
        return all(r.required_ok for r in self.runs)


def run_variant(name: str, few_shot: bool, tools: McpToolPort, cfg: object) -> VariantResult:
    result = VariantResult(name=name)
    for req in REQUESTS:
        llm = LiteLLMLlm(
            model_tier=cfg.litellm_model_tier,  # type: ignore[attr-defined]
            base_url=cfg.litellm_base_url,  # type: ignore[attr-defined]
            api_key=cfg.litellm_api_key,  # type: ignore[attr-defined]
            few_shot=few_shot,
        )
        rec = Recorder()
        orch = LangGraphOrchestrator(llm=llm, tools=tools, clock=SystemClock(), trace=rec, token_cap=16_000)
        ctx = orch.run(req)
        grounded = sorted(ctx.citations)
        result.runs.append(
            RunResult(
                request=req.company_or_siren or "?",
                grounded=grounded,
                tokens=rec.tokens,
                steps=rec.steps,
                required_ok=set(grounded) >= REQUIRED,
            )
        )
    return result


def render(variants: list[VariantResult], decision: str, stamp: str) -> str:
    lines = [
        "# Online eval results",
        "",
        f"Run: {stamp} · model tier: `tier-standard` (gateway) · {len(REQUESTS)} requests.",
        "Grounding coverage = grounded core fields / (requests x 5). Tokens = total per request (gateway usage).",
        "",
        "| Variant | Coverage | Required fields | Avg tokens |",
        "|---------|---------:|:---------------:|-----------:|",
    ]
    for v in variants:
        req_mark = "all" if v.required_success else "MISSED"
        lines.append(f"| {v.name} | {v.coverage:.0%} | {req_mark} | {v.avg_tokens:.0f} |")
    lines.append("")
    lines.append(f"**Decision:** {decision}")
    lines.append("")
    for v in variants:
        lines.append(f"### {v.name}")
        lines.append("| Request | Grounded | Tokens | Steps |")
        lines.append("|---------|---------|-------:|------:|")
        for r in v.runs:
            lines.append(f"| {r.request} | {', '.join(r.grounded) or 'none'} | {r.tokens} | {r.steps} |")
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

    # Decision rule: prefer a variant that grounds the required fields on every request, then the
    # cheaper one (fewer average tokens).
    eligible = [v for v in variants if v.required_success] or variants
    winner = min(eligible, key=lambda v: v.avg_tokens)
    decision = (
        f"keep **{winner.name}** (meets required fields at {winner.avg_tokens:.0f} avg tokens, "
        f"coverage {winner.coverage:.0%})."
    )

    stamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    report = render(variants, decision, stamp)
    with open("eval/RESULTS.md", "w", encoding="utf-8") as handle:
        handle.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
