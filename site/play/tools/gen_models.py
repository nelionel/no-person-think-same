"""Default model lists for the play page: site/play/data/models.json.

    python3 -B site/play/tools/gen_models.py --repo ~/UniversalSemanticTunneling

OpenRouter ids and prices come from configs/models_v0.json (the models the paper used), joined with the
public OpenRouter model list saved by the probe in tests/probes/raw/or_models.json (supported effort
levels, current prices). The page refreshes the OpenRouter list at runtime from the public endpoint.
Direct-provider ids and prices are those on the providers' own model pages, read 2026-11-30 (see README).
Typical token counts are medians (and 90th percentiles) of recorded calls in runs/, by stage and effort.
"""
import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

PLAY = Path(__file__).resolve().parent.parent

DIRECT = {
    "anthropic": [  # https://platform.claude.com/docs/en/models/overview.md (read 2026-11-30)
        {"id": "claude-fable-5-2", "openrouter_id": "anthropic/claude-fable-5.2", "name": "Claude Fable 5.2", "usd_per_m_in": 8.0, "usd_per_m_out": 40.0},
        {"id": "claude-opus-5-5", "openrouter_id": "anthropic/claude-opus-5.5", "name": "Claude Opus 5.5", "usd_per_m_in": 4.0, "usd_per_m_out": 20.0},
        {"id": "claude-sonnet-5-5", "openrouter_id": "anthropic/claude-sonnet-5.5", "name": "Claude Sonnet 5.5", "usd_per_m_in": 2.0, "usd_per_m_out": 10.0},
        {"id": "claude-haiku-5-5", "openrouter_id": "anthropic/claude-haiku-5.5", "name": "Claude Haiku 5.5", "usd_per_m_in": 0.1, "usd_per_m_out": 0.5},
    ],
    "openai": [  # https://developers.openai.com/api/docs/models (read 2026-11-30)
        {"id": "gpt-6.2-astra", "openrouter_id": "openai/gpt-6.2-astra", "name": "GPT-6.2 Astra", "usd_per_m_in": 8.0, "usd_per_m_out": 40.0},
        {"id": "gpt-6.2-sol", "openrouter_id": "openai/gpt-6.2-sol", "name": "GPT-6.2 Sol", "usd_per_m_in": 2.0, "usd_per_m_out": 10.0},
        {"id": "gpt-6.1-terra", "openrouter_id": "openai/gpt-6.1-terra", "name": "GPT-6.1 Terra", "usd_per_m_in": 1.0, "usd_per_m_out": 5.0},
        {"id": "gpt-6-luna", "openrouter_id": "openai/gpt-6-luna", "name": "GPT-6 Luna", "usd_per_m_in": 0.1, "usd_per_m_out": 0.5},
    ],
    "google": [  # https://aistudio.google.com/docs/pricing.md (read 2026-11-30; Carbon and Argon rise to $4/$20 on 2026-12-01)
        {"id": "gemini-4-carbon", "openrouter_id": "google/gemini-4-carbon", "name": "Gemini 4 Carbon", "usd_per_m_in": 4.0, "usd_per_m_out": 20.0},
        {"id": "gemini-4-argon", "openrouter_id": "google/gemini-4-argon", "name": "Gemini 4 Argon", "usd_per_m_in": 4.0, "usd_per_m_out": 20.0},
        {"id": "gemini-4-hydrogen", "openrouter_id": "google/gemini-4-hydrogen", "name": "Gemini 4 Hydrogen", "usd_per_m_in": 1.5, "usd_per_m_out": 7.5},
    ],
}
DIRECT_EFFORTS = {
    "anthropic": ["low", "medium", "high", "xhigh", "max"],
    "openai": ["low", "medium", "high", "xhigh", "max"],
    "google": ["low", "medium", "high"],
}
GOOGLE_EFFORTS = {"gemini-4-hydrogen": ["low", "medium", "high", "xhigh"]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    cfg = json.loads((repo / "configs" / "models_v0.json").read_text(encoding="utf-8"))
    snap_path = PLAY / "tests" / "probes" / "raw" / "or_models.json"
    snap = {m["id"]: m for m in json.loads(snap_path.read_text(encoding="utf-8"))["data"]} if snap_path.exists() else {}
    order = ["max", "xhigh", "high", "medium", "low", "minimal", "none"]
    openrouter = []
    for m in cfg["models"]:
        s = snap.get(m["id"], {})
        r = s.get("reasoning") or {}
        efforts = r.get("supported_efforts") or m.get("efforts_listed") or []
        price_in = float(s["pricing"]["prompt"]) * 1e6 if s.get("pricing") else m["usd_per_m_in"]
        price_out = float(s["pricing"]["completion"]) * 1e6 if s.get("pricing") else m["usd_per_m_out"]
        openrouter.append({
            "id": m["id"], "name": m["name"], "lab": m["lab"], "in_paper": True,
            "usd_per_m_in": round(price_in, 6), "usd_per_m_out": round(price_out, 6),
            "efforts": [e for e in order if e in efforts and e not in ("none", "minimal")],
            "default_effort": r.get("default_effort"), "reasoning_mandatory": r.get("mandatory", m.get("reasoning_mandatory")),
            "max_completion_tokens": (s.get("top_provider") or {}).get("max_completion_tokens") or m.get("max_completion_tokens"),
            "json_mode": "response_format" in (s.get("supported_parameters") or ["response_format"]),
        })
    direct = {}
    for provider, models in DIRECT.items():
        direct[provider] = [{**x, "efforts": GOOGLE_EFFORTS.get(x["id"], DIRECT_EFFORTS[provider]), "in_paper": True}
                            for x in models]
    # Typical tokens from the recorded runs.
    toks = defaultdict(list)
    for name in ("encodings", "decodings", "evaluations"):
        for f in sorted((repo / "runs").glob(f"*/{name}.jsonl")):
            if any(x in f.parent.name for x in ("combined", "lowgrid", "highgrid")):
                continue
            for line in f.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                if r.get("error") or not r.get("usage"):
                    continue
                if name == "evaluations":
                    key = ("judge", "high")
                else:
                    player = r.get("encoder") if name == "encodings" else r.get("decoder")
                    key = ("encoder" if name == "encodings" else "decoder", player.get("effort"))
                toks[key].append((r["usage"].get("prompt_tokens") or 0, r["usage"].get("completion_tokens") or 0))
    typical = {}
    for (stage, effort), v in sorted(toks.items()):
        c = sorted(x[1] for x in v)
        typical.setdefault(stage, {})[effort] = {"n": len(v), "completion_median": int(statistics.median(c)),
                                                  "completion_p90": c[int(len(c) * 0.9)],
                                                  "prompt_median": int(statistics.median(x[0] for x in v))}
    out = {
        "generated_by": "site/play/tools/gen_models.py",
        "openrouter_snapshot": {"source": "https://openrouter.ai/api/v1/models", "file": "tests/probes/raw/or_models.json",
                                "models_listed": len(snap)},
        "openrouter": openrouter, "direct": direct,
        "judge": {"openrouter": "anthropic/claude-opus-5.5", "anthropic": "claude-opus-5-5", "effort": "high",
                  "max_tokens": 6000, "source": "configs/models_v0.json 'evaluator' and the runs' evaluator_max_tokens"},
        "max_tokens_by_effort": {"low": 8000, "medium": 8000, "high": 64000, "xhigh": 64000, "max": 64000,
                                 "source": "configs/*.json max_tokens and max_tokens_by_effort of the benchmark runs"},
        "typical_tokens": typical,
    }
    path = PLAY / "data" / "models.json"
    path.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {path}: {len(openrouter)} OpenRouter models, direct {[(k, len(v)) for k, v in direct.items()]}")
    print(json.dumps(typical, indent=0)[:800])


if __name__ == "__main__":
    main()
