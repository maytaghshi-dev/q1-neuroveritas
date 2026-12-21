#!/usr/bin/env python3
"""
Q1-NeuroVeritas Academic Style & Action-Anchored Critic (DeBERTa-v3-large 435M FP16)
Trained on 71,157 balanced 3-sentence context window samples (Epoch 2.5 optimal inflection).
Outputs dual-head diagnostics:
1. Rule 15 dual-anchor calibrated defect risk score (0.00 - 1.00).
2. 6-class surgical rewrite action prescription:
   - ACTION_KEEP: Native Q1 prose; preserve verbatim.
   - ACTION_SPLIT_SENTENCE: Over-nested clause; split at conjunction into short declarative units.
   - ACTION_ACTIVE_VOICE: Bureaucratic agentless passive; convert to first-person plural active.
   - ACTION_STRIP_FLUFF: AI transitional fluff adverbs; excise fluff words and keep factual predicate.
   - ACTION_NUMERIC_CONSERVE: Statistical distortion / missing CI; enforce numeric conservation.
   - ACTION_PATHOPHYS_DOWN: Abstract hand-waving; anchor to explicit receptor/pathway mechanism.
"""
import re
import json
import argparse
import sys
from pathlib import Path

import os

try:
    import torch
    import torch.nn as nn
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
except ImportError as exc:
    print(f"BLOCKED: Required deep learning dependencies (torch / transformers) missing in current interpreter ({sys.executable}): {exc}", file=sys.stderr)
    sys.exit(2)

SURGICAL_ACTIONS = [
    "ACTION_KEEP",
    "ACTION_SPLIT_SENTENCE",
    "ACTION_ACTIVE_VOICE",
    "ACTION_STRIP_FLUFF",
    "ACTION_NUMERIC_CONSERVE",
    "ACTION_PATHOPHYS_DOWN"
]

ACTION_PRESCRIPTIONS = {
    "ACTION_KEEP": "Native Q1 academic prose. Retain sentence verbatim without paraphrasing.",
    "ACTION_SPLIT_SENTENCE": "Breathless compound sentence (>=35 words or >=2 nested clauses). Split into two crisp declarative sentences at the primary coordinating or subordinating conjunction. (CIRCUIT BREAKER: Max 3 attempts; if unresolved, fallback to original verbatim).",
    "ACTION_ACTIVE_VOICE": "Bureaucratic agentless passive voice lock. Convert to active voice with explicit subject ('We evaluated...', 'The authors observed...'). (CIRCUIT BREAKER: Max 3 attempts; if unresolved, fallback to original verbatim).",
    "ACTION_STRIP_FLUFF": "AI transitional fluff detected ('furthermore', 'pivotal', 'orchestrates', 'crucially'). Excise transitional fluff adverbs; preserve factual subject and predicate verbatim. (CIRCUIT BREAKER: Max 3 attempts; if unresolved, fallback to original verbatim).",
    "ACTION_NUMERIC_CONSERVE": "Statistical reporting inconsistency or missing interval. Verify point estimates and restore explicit 95% CI and exact P-values. [RED LINE: Strictly forbidden to invent or fabricate numbers not in primary data!]",
    "ACTION_PATHOPHYS_DOWN": "Vague conceptual hand-waving. Replace generic descriptions with concrete receptor, enzyme, or molecular targets ONLY IF established by author's data. [RED LINE: Strictly forbidden to invent unverified molecular mechanisms!]"
}

DEFAULT_ASSET_DIR = Path(__file__).resolve().parent.parent / "assets" / "style_critic_model"
FALLBACK_CKPT_PATH = Path("/mnt/hdd3/research/q1_neurov_jepa_suite/checkpoints/task4_action_anchored_critic_best.pt")
FALLBACK_BACKBONE_DIR = Path("/mnt/hdd3/research/academic_style_slm/models/deberta_v3_style_critic_v4")


def resolve_artifacts(custom_ckpt=None, custom_backbone=None):
    """Safely resolve model checkpoint and backbone with portable fallback."""
    env_ckpt = os.getenv("Q1_ACTION_CHECKPOINT")
    env_backbone = os.getenv("Q1_ACTION_BACKBONE")
    
    ckpt_candidates = [
        Path(custom_ckpt) if custom_ckpt else None,
        Path(env_ckpt) if env_ckpt else None,
        FALLBACK_CKPT_PATH,
        DEFAULT_ASSET_DIR / "action_head.pt"
    ]
    
    backbone_candidates = [
        Path(custom_backbone) if custom_backbone else None,
        Path(env_backbone) if env_backbone else None,
        FALLBACK_BACKBONE_DIR,
        DEFAULT_ASSET_DIR
    ]
    
    resolved_ckpt = next((p for p in ckpt_candidates if p and p.is_file()), None)
    resolved_backbone = next((p for p in backbone_candidates if p and p.is_dir() and (p / "config.json").is_file()), None)
    
    if not resolved_ckpt or not resolved_backbone:
        raise FileNotFoundError(
            f"BLOCKED: Action critic model artifacts missing! "
            f"Resolved Checkpoint: {resolved_ckpt}, Resolved Backbone: {resolved_backbone}. "
            f"Random weight initialization is strictly forbidden in production."
        )
        
    return resolved_ckpt, resolved_backbone


class DualHeadDebertaActionCritic(nn.Module):
    def __init__(self, backbone_dir: str):
        super().__init__()
        self.backbone = AutoModelForSequenceClassification.from_pretrained(
            backbone_dir,
            local_files_only=True,
            num_labels=3,
            torch_dtype=torch.float32
        )
        hidden_size = self.backbone.config.hidden_size # 1024
        self.action_head = nn.Sequential(
            nn.Linear(hidden_size, 256),
            nn.GELU(),
            nn.Dropout(0.1),
            nn.Linear(256, 6)
        )
        self.score_head = nn.Sequential(
            nn.Linear(hidden_size, 128),
            nn.GELU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )

    def forward(self, input_ids, attention_mask):
        outputs = self.backbone.deberta(input_ids=input_ids, attention_mask=attention_mask)
        pooled = outputs.last_hidden_state.mean(dim=1)
        action_logits = self.action_head(pooled)
        raw_risk = self.score_head(pooled).squeeze(-1)
        return action_logits, raw_risk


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
def score_sentences_action_anchored(
    checkpoint_path=None,
    backbone_dir=None,
    sents: list = None,
    batch_size: int = 32,
    max_len: int = 320
) -> list[dict]:
    if not sents:
        return []
    ckpt_path, bb_dir = resolve_artifacts(checkpoint_path, backbone_dir)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(str(bb_dir), local_files_only=True)
    
    model = DualHeadDebertaActionCritic(str(bb_dir))
    state = torch.load(ckpt_path, map_location="cpu", weights_only=True)
    model.load_state_dict(state, strict=True)
    if device == "cpu":
        model = model.float()
    model.to(device).eval()

    raw_texts = [s for _, s in sents]
    sep_tok = tokenizer.sep_token or "[SEP]"
    
    # 3-Sentence Symmetric Context Window construction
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

    results = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        enc = tokenizer(batch, padding=True, truncation=True, max_length=max_len, return_tensors="pt").to(device)
        
        with torch.amp.autocast('cuda', dtype=torch.float16 if device == "cuda" else torch.float32):
            action_logits, raw_risks = model(enc["input_ids"], enc["attention_mask"])
            
        action_probs = torch.softmax(action_logits.float(), dim=-1).cpu().numpy()
        risks = raw_risks.float().cpu().numpy()
        
        for (sec, s), p_act, r_raw in zip(sents[i:i + batch_size], action_probs, risks):
            act_idx = int(p_act.argmax())
            action_name = SURGICAL_ACTIONS[act_idx]
            act_conf = float(p_act[act_idx])
            
            # Rule 15 dual-anchor calibrated score (0-0.30 flat zeroed, 0.30-1.00 rescaled)
            r_val = float(r_raw)
            if r_val < 0.30:
                calibrated_score = 0.00
            else:
                calibrated_score = min(1.00, (r_val - 0.30) / 0.70)
                
            prescription = ACTION_PRESCRIPTIONS[action_name]
            
            results.append({
                "section": sec,
                "text": s,
                "calibrated_defect_score": round(calibrated_score, 4),
                "raw_risk": round(r_val, 4),
                "surgical_action": action_name,
                "action_confidence": round(act_conf, 4),
                "prescription": prescription,
                "action_probs": {SURGICAL_ACTIONS[k]: round(float(p_act[k]), 4) for k in range(6)}
            })
            
    return results


def main():
    ap = argparse.ArgumentParser(description="Q1-NeuroVeritas Academic Action Critic")
    ap.add_argument("input_file", help="Path to .md or .docx manuscript")
    ap.add_argument("--ckpt", default=None, help="Path to action critic checkpoint (.pt)")
    ap.add_argument("--backbone", default=None, help="Path to DeBERTa-v3 backbone dir")
    ap.add_argument("--threshold", type=float, default=0.30)
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--top-k", type=int, default=20)
    args = ap.parse_args()

    ckpt_path, backbone_dir = resolve_artifacts(args.ckpt, args.backbone)

    text = extract_text_from_file(Path(args.input_file))
    sents = split_body_sentences(text)
    scored = score_sentences_action_anchored(ckpt_path, backbone_dir, sents)

    n = len(scored)
    clean_count = sum(1 for x in scored if x["calibrated_defect_score"] == 0.0)
    flagged = [x for x in scored if x["calibrated_defect_score"] > 0.0]

    print(f"=== Q1-NeuroVeritas Action Critic Diagnostic Report ({Path(args.input_file).name}) ===")
    print(f"Model Checkpoint: {ckpt_path.name} | Backbone: {backbone_dir.name}")
    print(f"Sentences Audited: {n} | Native-Clean (Score=0.00): {clean_count} ({clean_count/max(n,1)*100:.1f}%) | Surgical Actions Required: {len(flagged)}")
    
    print("\n[Top Surgical Rewrite Directives]:")
    for r in sorted(flagged, key=lambda x: -x["calibrated_defect_score"])[:args.top_k]:
        print(f"\n* [{r['surgical_action']} | Defect Score: {r['calibrated_defect_score']:.2f} (Conf: {r['action_confidence']*100:.1f}%)] ({r['section']})")
        print(f"  Sentence: \"{r['text']}\"")
        print(f"  Directive: {r['prescription']}")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps({
            "file": str(args.input_file),
            "checkpoint": str(ckpt_path),
            "backbone": str(backbone_dir),
            "sentences_audited": n,
            "clean_sentences": clean_count,
            "defect_sentences": len(flagged),
            "clean_ratio": round(clean_count / max(n, 1), 4),
            "results": scored,
        }, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\n[Artifact Saved] Detailed JSON diagnostics written to: {args.json_out}")


if __name__ == "__main__":
    main()
