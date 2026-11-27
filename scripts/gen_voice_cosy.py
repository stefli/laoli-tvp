#!/usr/bin/env python3
"""Generate TVP beat voiceovers with Justin CosyVoice2 clone (original pitch).

Usage (inside cosy-venv):
  /workspace/tmp/cosy-venv/bin/python scripts/gen_voice_cosy.py \\
    --lines voice_lines.txt --outdir /path/to/assets

voice_lines.txt: one beat per line (7 lines → voice_01.wav … voice_07.wav).
Or pass --text seven times / a JSON list via --json.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT_CLONE = Path("/workspace/justin-voice-clone")
COSY_REPO = Path("/workspace/tmp/cosyvoice")
MODEL_DIR = Path("/workspace/tmp/cosy-models/CosyVoice2-0.5B")
PROMPT_WAV = ROOT_CLONE / "ref_short.wav"
PROMPT_TEXT = (ROOT_CLONE / "ref_express_prompt.txt").read_text(encoding="utf-8").strip()

INSTRUCT = (
    "请用科技短视频口播风格说：语气有起伏和节奏，重点数字加重，"
    "句间干脆，整体偏有感染力，不要念稿腔。<|endofprompt|>"
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lines", type=Path, help="text file, one beat per line")
    ap.add_argument("--json", type=Path, help="JSON array of 7 strings")
    ap.add_argument("--outdir", type=Path, required=True)
    ap.add_argument("--speed", type=float, default=1.05)
    ap.add_argument("--model", type=Path, default=MODEL_DIR)
    args = ap.parse_args()

    if args.json:
        lines = json.loads(args.json.read_text(encoding="utf-8"))
    elif args.lines:
        lines = [ln.strip() for ln in args.lines.read_text(encoding="utf-8").splitlines() if ln.strip()]
    else:
        ap.error("need --lines or --json")

    if len(lines) != 7:
        print(f"warn: expected 7 beats, got {len(lines)}", file=sys.stderr)

    sys.path.insert(0, str(COSY_REPO))
    sys.path.insert(0, str(COSY_REPO / "third_party" / "Matcha-TTS"))
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")

    import torch
    import torchaudio
    from cosyvoice.cli.cosyvoice import AutoModel

    args.outdir.mkdir(parents=True, exist_ok=True)
    print("Loading", args.model, flush=True)
    t0 = time.time()
    model = AutoModel(model_dir=str(args.model))
    print(f"Loaded {time.time()-t0:.1f}s sr={model.sample_rate}", flush=True)
    print("PROMPT:", PROMPT_TEXT, flush=True)

    for i, text in enumerate(lines, start=1):
        out = args.outdir / f"voice_{i:02d}_raw.wav"
        chunks = []
        t0 = time.time()
        for j in model.inference_instruct2(
            text,
            INSTRUCT,
            str(PROMPT_WAV),
            stream=False,
            speed=args.speed,
            text_frontend=True,
        ):
            chunks.append(j["tts_speech"])
        speech = torch.cat(chunks, dim=-1) if len(chunks) > 1 else chunks[0]
        if speech.dim() == 1:
            speech = speech.unsqueeze(0)
        speech = speech.cpu().clamp(-1.0, 1.0)
        torchaudio.save(str(out), speech, model.sample_rate, encoding="PCM_S", bits_per_sample=16)
        dur = float(speech.shape[-1]) / float(model.sample_rate)
        print(f"voice_{i:02d} dur={dur:.2f}s synth={time.time()-t0:.1f}s → {out}", flush=True)
        print(f"  text: {text}", flush=True)

    print("DONE raw waves; run audio_mastering filterchain → voice_XX.wav", flush=True)


if __name__ == "__main__":
    main()
