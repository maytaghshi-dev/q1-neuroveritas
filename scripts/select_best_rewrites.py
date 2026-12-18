#!/usr/bin/env python3
"""
Q1-NeuroVeritas Best-of-N Argmax Rollback Selector (Anti-Regression Guard).

Given a JSON file of multi-round rewrite candidates for flagged sentences:
  [
    {
      "id": "Intro-1",
      "original": "Original sentence text...",
      "candidates": ["Round 1 rewrite...", "Round 2 rewrite...", "Round 3 rewrite..."]
    }, ...
  ]

For every sentence, this script:
  1. Scores Round 0 (original) + all candidate rounds with the calibrated 435M DeBERTa-v3-large critic.
  2. Rejects any candidate that triggers Gate-1 AI clichés or prose em-dashes, or increases p_ai
     above max(orig_ai + 0.05, 0.35).
  3. Automatically selects the single highest-p_native valid version across all rounds
     (argmax rollback: if every rewrite regresses, automatically rolls back to Round 0 original
     and discards all 3 rounds).
"""
import re
import json
import argparse
import sys
from pathlib import Path

try:
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
except ModuleNotFoundError:
    candidate_pythons = [
        Path("/mnt/hdd3/research/academic_style_slm/.venv/bin/python"),
        Path.home() / ".venv/bin/python",
    ]
    for py in candidate_pythons:
        if py.exists():
            import subprocess
            res = subprocess.run([str(py)] + sys.argv)
            sys.exit(res.returncode)
    raise

# Import numeric and polarity conservation guard
try:
    from check_numeric_conservation import verify_conservation
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from check_numeric_conservation import verify_conservation

BANNED_CLICHES = re.compile(
    r"\b(?:delve|underscore|underscores|underscored|pivotal|realm|testament|tapestry|"
    r"landscape|notably|consequently|furthermore|moreover|established|precluding|"
    r"governed\s+by|a\s+key\s+strength|multifaceted|nuanced|comprehensive\s+overview)\b",
    re.I,
)


def strip_cit(text: str) -> str:
    return re.sub(r"\{\{[^}]+\}\}", "", text).strip()


def passes_gate1(text: str) -> tuple[bool, str]:
    # Reject em-dash (—) or spaced parenthetical en-dash ( – ), NOT numeric range en-dash (0.13–0.42).
    if "—" in text or re.search(r"\s–\s", text):
        return False, "em_dash"
    m = BANNED_CLICHES.search(text)
    if m:
        return False, f"cliche:{m.group(0).lower()}"
    return True, "ok"


def main():
    ap = argparse.ArgumentParser(description="Best-of-N Argmax Rollback selector using Q1-NeuroVeritas critic.")
    ap.add_argument("input_json", help="JSON list of {id, original, candidates:[...]}")
    ap.add_argument("--model-dir", default=str(Path(__file__).resolve().parent.parent / "assets" / "style_critic_model"))
    ap.add_argument("--min-gain", type=float, default=0.02, help="Minimum p_native gain over original to accept")
    ap.add_argument("--out-json", default=None, help="Optional path to save selected winners JSON")
    args = ap.parse_args()

    items = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    model_dir = Path(args.model_dir)
    cal_file = model_dir / "calibration.json"
    cal = json.loads(cal_file.read_text(encoding="utf-8")) if cal_file.exists() else {}
    temp = float(cal.get("temperature", 1.0))
    ctx_win = int(cal.get("context_window", 1))
    max_len = int(cal.get("max_len", 320))

    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir)
    if device == "cuda":
        model = model.half()
    else:
        model = model.float()
    model.to(device).eval()
    sep_tok = tok.sep_token or "[SEP]"

    decisions = []
    for item in items:
        sid = item.get("id", "?")
        orig = item["original"]
        prev_s = strip_cit(item.get("prev", ""))
        next_s = strip_cit(item.get("next", ""))
        cands = item.get("candidates", [])
        pool = [orig] + list(cands)
        clean_pool = [strip_cit(x) for x in pool]

        # Match score_manuscript.py 3-sentence context window & max_len when prev/next are provided
        if ctx_win >= 3 and (prev_s or next_s):
            model_inputs = []
            for s in clean_pool:
                if prev_s and next_s:
                    model_inputs.append(f"{prev_s} {sep_tok} {s} {sep_tok} {next_s}")
                elif prev_s:
                    model_inputs.append(f"{prev_s} {sep_tok} {s}")
                else:
                    model_inputs.append(f"{s} {sep_tok} {next_s}")
        else:
            model_inputs = clean_pool

        with torch.no_grad():
            enc = tok(model_inputs, padding=True, truncation=True, max_length=max_len, return_tensors="pt").to(device)
            probs = torch.softmax(model(**enc).logits.float() / temp, dim=-1).cpu().numpy()

        p0_nat, p0_ai, p0_nn = map(float, probs[0])
        best_idx = 0
        best_nat = p0_nat
        round_log = [{"round": 0, "native": round(p0_nat, 4), "ai": round(p0_ai, 4), "nn": round(p0_nn, 4), "gate1": "baseline"}]

        for r_idx in range(1, len(pool)):
            pn, pa, pnn = map(float, probs[r_idx])
            g1_ok, g1_msg = passes_gate1(clean_pool[r_idx])
            ai_ok = pa <= max(p0_ai + 0.05, 0.35)
            cons_res = verify_conservation(orig, pool[r_idx])
            cons_ok = cons_res["conserved"]

            gate_status = "ok"
            if not g1_ok:
                gate_status = g1_msg
            elif not cons_ok:
                gate_status = f"numeric_violation: {cons_res['details']}"
            elif not ai_ok:
                gate_status = "ai_regression"

            round_log.append({
                "round": r_idx,
                "native": round(pn, 4),
                "ai": round(pa, 4),
                "nn": round(pnn, 4),
                "conserved": cons_ok,
                "gate1": gate_status,
            })
            if g1_ok and ai_ok and cons_ok and pn > best_nat:
                best_nat = pn
                best_idx = r_idx

        # Enforce minimum gain threshold; otherwise roll back to Round 0 original
        if best_idx != 0 and (best_nat - p0_nat) < args.min_gain:
            best_idx = 0
            best_nat = p0_nat

        action = "ROLLBACK_TO_ORIGINAL" if best_idx == 0 else f"KEEP_ROUND_{best_idx}"
        decisions.append({
            "id": sid,
            "action": action,
            "selected_round": best_idx,
            "orig_native": round(p0_nat, 4),
            "selected_native": round(best_nat, 4),
            "delta_native": round(best_nat - p0_nat, 4),
            "selected_text": pool[best_idx],
            "original_text": orig,
            "rounds": round_log,
        })
        print(f"[{action:20s}] {sid:10s} | native: {p0_nat:.3f} -> {best_nat:.3f} ({best_nat - p0_nat:+.3f})")

    if args.out_json:
        Path(args.out_json).write_text(json.dumps(decisions, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
