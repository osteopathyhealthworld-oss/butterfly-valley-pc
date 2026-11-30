#!/usr/bin/env python3
"""Local diagnostic scores from two English AI-text classifiers.
Scores are not percentages of AI-written words or proof of authorship.
No input text is printed or uploaded by this script.
"""
import argparse
import json
import re
import sys
from pathlib import Path

MODELS = {
    "tmr": "Oxidane/tmr-ai-text-detector",
    "fakespot": "fakespot-ai/roberta-base-ai-text-detection-v1",
}
REVISIONS = {
    "Oxidane/tmr-ai-text-detector": "0ceddea903015ef99cbaa040a4d8a216aed9c683",
    "fakespot-ai/roberta-base-ai-text-detection-v1": "f9cdb14d1f8b105f597d80fa7b56f20c6ea0e9db",
}
SAMPLES = {
    "public_domain": (
        "It is a truth universally acknowledged, that a single man in possession "
        "of a good fortune, must be in want of a wife. However little known the "
        "feelings or views of such a man may be on his first entering a "
        "neighbourhood, this truth is so well fixed in the minds of the "
        "surrounding families, that he is considered the rightful property of "
        "some one or other of their daughters."
    ),
    "synthetic": (
        "Effective communication plays a crucial role in fostering collaboration "
        "and driving meaningful outcomes. By embracing a holistic approach, "
        "individuals can navigate complex challenges, cultivate mutual understanding, "
        "and unlock opportunities for sustainable growth. Ultimately, the integration "
        "of clear objectives, thoughtful planning, and continuous feedback creates "
        "a foundation for long-term success."
    ),
}

def diagnostics(text):
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
    words = re.findall(r"\b[\w]+(?:['’-][\w]+)*\b", text)
    lengths = [len(re.findall(r"\b[\w]+(?:['’-][\w]+)*\b", s)) for s in sentences]
    return {"words": len(words), "approximate_sentence_count": len(sentences),
            "sentence_word_counts": lengths}

def classify(model_id, texts):
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    revision = REVISIONS[model_id]
    tokenizer = AutoTokenizer.from_pretrained(model_id, revision=revision, trust_remote_code=False)
    model = AutoModelForSequenceClassification.from_pretrained(
        model_id, revision=revision, trust_remote_code=False, use_safetensors=True).eval()
    if {int(k): str(v).lower() for k, v in model.config.id2label.items()} != {0: "human", 1: "ai"}:
        raise ValueError("Unexpected class labels; refuse to interpret scores.")
    limit = min(int(tokenizer.model_max_length), 512)
    # Reserve room for special tokens, split long documents into nonoverlapping windows.
    window = limit - tokenizer.num_special_tokens_to_add(pair=False)
    out = {}
    for name, text in texts.items():
        ids = tokenizer(text, add_special_tokens=False, truncation=False,
                        verbose=False)["input_ids"]
        chunks = []
        for offset in range(0, len(ids), window):
            tokens = tokenizer.build_inputs_with_special_tokens(ids[offset:offset+window])
            input_ids = torch.tensor([tokens], dtype=torch.long)
            batch = {"input_ids": input_ids, "attention_mask": torch.ones_like(input_ids)}
            with torch.inference_mode():
                logits = model(**batch).logits[0]
                scores = torch.softmax(logits, dim=-1).tolist()
            labels = {str(model.config.id2label[i]): round(float(v), 6)
                      for i, v in enumerate(scores)}
            chunks.append({"token_count": len(ids[offset:offset+window]),
                           "scores": labels})
        out[name] = {"model": model_id, "revision": revision, "token_count": len(ids), "windows": chunks}
    return out

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", help="UTF-8 text file; omit to read stdin")
    parser.add_argument("--smoke", action="store_true", help="Run two non-confidential examples")
    parser.add_argument("--model", choices=["all", *MODELS], default="all")
    parser.add_argument("--stats-only", action="store_true", help="Compute descriptive text statistics without ML models")
    args = parser.parse_args()
    if args.smoke:
        texts = SAMPLES
    else:
        text = Path(args.file).read_text(encoding="utf-8-sig") if args.file else sys.stdin.read()
        if not text.strip():
            parser.error("Provide non-empty text.")
        texts = {"input": text}
    report = {"warning": "Uncalibrated classifier scores; not proof of authorship. "
                         "Short, edited, academic and non-native English texts may be misclassified.",
              "text_statistics": {k: diagnostics(t) for k, t in texts.items()}, "models": {}, "errors": {}}
    if args.stats_only:
        report["warning"] = "Descriptive statistics only; no AI classification was run."
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    selected = MODELS if args.model == "all" else {args.model: MODELS[args.model]}
    for key, model_id in selected.items():
        try:
            report["models"][key] = classify(model_id, texts)
        except Exception as exc:
            report["errors"][key] = str(exc)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if report["errors"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
