#!/usr/bin/env python3
"""
Local Academic Style Critic (DeBERTa-v3-large 435M, trained on 2018-2022 pre-LLM native-English Q1
clinical prose vs LLM-polished & non-native clinical prose).
Scores every body sentence in a .md or .docx manuscript and flags only high-risk sentences
(AI cadence or Chinglish/non-native phrasing) for surgical editing.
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

DEFAULT_MODEL_DIR = Path(__file__).resolve().parent.parent / "assets" / "style_critic_model"
FALLBACK_MODEL_DIR = Path("/mnt/hdd3/research/academic_style_slm/models/deberta_v3_style_critic_v4")


def extract_text_from_file(path: Path) -> str:
    if path.suffix.lower() == ".docx":
        import zipfile
        from lxml import etree
        with zipfile.ZipFile(path) as z:
            xml = z.read("word/document.xml")
        root = etree.fromstring(xml)
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        paras = []
        for p in root.xpath(".//w:body/w:p", namespaces=ns):
            t = "".join(p.xpath(".//w:t/text()", namespaces=ns)).strip()
            if t:
                paras.append(t)
        return "\n\n".join(paras)
    return path.read_text(encoding="utf-8", errors="replace")


def split_body_sentences(text: str) -> list[tuple[str, str]]:
    """Return list of (section, sentence) from Abstract..Conclusions/Key Messages."""
    # Trim before References / Declarations if present
    for stop_pat in [r"(?m)^##\s+Declarations\b", r"(?m)^##\s+References\b", r"(?m)^REFERENCES\s*$"]:
        m = re.search(stop_pat, text)
        if m:
            text = text[:m.start()]
    sec = "Body"
    out = []
    for para in text.splitlines():
        para = para.strip()
        if not para or para.startswith("|") or para.startswith("![") or para.startswith("Table ") or para.startswith("**Fig."):
            continue
        if para.startswith("#"):
            sec = re.sub(r"^#+\s*", "", para).strip()
            continue
        para = re.sub(r"^[-•*]\s+", "", para)
        prot = re.sub(r"\b(et al|Fig|Figs|Table|Tables|vs|Dr|No|e\.g|i\.e)\.", r"\1<DOT>", para)
        prot = re.sub(r"(\d)\.(\d)", r"\1<DEC>\2", prot)
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", prot):
            s = s.replace("<DOT>", ".").replace("<DEC>", ".")
            s = re.sub(r"\s*\[[0-9,\s\-–]+\]", "", s).strip()
            if 8 <= len(s.split()) <= 80:
                out.append((sec, s))
    return out


@torch.no_grad()
def score_sentences(model_dir: Path, sents: list[tuple[str, str]], batch_size: int = 64) -> list[dict]:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir)
    if device == "cpu":
        model = model.float()
    model.to(device).eval()

    cal_file = model_dir / "calibration.json"
    cal_cfg = json.loads(cal_file.read_text(encoding="utf-8")) if cal_file.exists() else {}
    temp = float(cal_cfg.get("temperature", 1.0))
    ctx_win = int(cal_cfg.get("context_window", 1))
    max_len = int(cal_cfg.get("max_len", 160))
    sep_tok = tokenizer.sep_token or "[SEP]"

    raw_texts = [s for _, s in sents]
    if ctx_win >= 3:
        texts = []
        for idx, s in enumerate(raw_texts):
            prev_s = raw_texts[idx - 1] if idx > 0 else ""
            next_s = raw_texts[idx + 1] if idx + 1 < len(raw_texts) else ""
            if prev_s and next_s:
                texts.append(f"{prev_s} {sep_tok} {s} {sep_tok} {next_s}")
            elif prev_s:
                texts.append(f"{prev_s} {sep_tok} {s}")
            elif next_s:
                texts.append(f"{s} {sep_tok} {next_s}")
            else:
                texts.append(s)
    else:
        texts = raw_texts

    results = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        enc = tokenizer(batch, padding=True, truncation=True, max_length=max_len, return_tensors="pt").to(device)
        logits = model(**enc).logits.float() / temp
        probs = torch.softmax(logits, dim=-1).cpu().numpy()
        for (sec, s), p in zip(sents[i:i + batch_size], probs):
            p_nat, p_ai, p_nn = float(p[0]), float(p[1]), float(p[2])
            risk = 1.0 - p_nat
            tag = "native_q1"
            if risk >= 0.70:
                tag = "HIGH_AI" if p_ai >= p_nn else "HIGH_NON_NATIVE"
            elif risk >= 0.50:
                tag = "MOD_AI" if p_ai >= p_nn else "MOD_NON_NATIVE"
            results.append({
                "section": sec,
                "text": s,
                "p_native": round(p_nat, 4),
                "p_ai": round(p_ai, 4),
                "p_non_native": round(p_nn, 4),
                "risk": round(risk, 4),
                "tag": tag,
            })
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_file", help="Path to .md or .docx manuscript")
    ap.add_argument("--model-dir", default=None)
    ap.add_argument("--threshold", type=float, default=0.70)
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--top-k", type=int, default=25)
    args = ap.parse_args()

    model_dir = Path(args.model_dir) if args.model_dir else (DEFAULT_MODEL_DIR if DEFAULT_MODEL_DIR.exists() else FALLBACK_MODEL_DIR)
    assert model_dir.exists(), f"Model directory not found: {model_dir}"

    text = extract_text_from_file(Path(args.input_file))
    sents = split_body_sentences(text)
    scored = score_sentences(model_dir, sents)

    n = len(scored)
    mean_nat = sum(x["p_native"] for x in scored) / max(n, 1)
    high = [x for x in scored if x["risk"] >= args.threshold]
    mod = [x for x in scored if 0.50 <= x["risk"] < args.threshold]

    print(f"=== Academic Style Critic Report ({Path(args.input_file).name}) ===")
    print(f"Sentences scored: {n} | Mean Native-Q1 Prob: {mean_nat:.3f} | High-risk (>={args.threshold:.2f}): {len(high)} | Moderate (0.50-{args.threshold:.2f}): {len(mod)}")
    print("\nTop Flagged Sentences:")
    for r in sorted(high, key=lambda x: -x["risk"])[:args.top_k]:
        print(f"  [{r['tag']} | risk={r['risk']:.2f} (AI={r['p_ai']:.2f}, NN={r['p_non_native']:.2f})] ({r['section']}) {r['text']}")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps({
            "file": str(args.input_file),
            "sentences_scored": n,
            "mean_native_prob": round(mean_nat, 4),
            "high_risk_count": len(high),
            "moderate_risk_count": len(mod),
            "results": scored,
        }, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
