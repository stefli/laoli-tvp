# Broadcast Audio Mastering & Procedural Synth Score

## Voiceover Generation Pipeline

**Default (Justin 2026-11-16 onward):** edge-tts `zh-CN-YunyangNeural` at **+14% rate** and **-1 Hz pitch**. CosyVoice2 cloning is paused until Justin explicitly restores it. Imagine may still render picture; swap the narration track to Yunyang. Do not use Imagine native VO.

| Asset | Path |
| --- | --- |
| Reference wav | `/workspace/justin-voice-clone/ref_short.wav` |
| Prompt text | `/workspace/justin-voice-clone/ref_express_prompt.txt` |
| Expressive example | `/workspace/justin-voice-clone/trial_express_raw.wav` |
| Model | `/workspace/tmp/cosy-models/CosyVoice2-0.5B` |
| Repo + venv | `/workspace/tmp/cosyvoice` · `/workspace/tmp/cosy-venv` |

**Script quality gates first:** follow [narration_editorial.md](narration_editorial.md). Bad copy cannot be fixed by mastering.

Prefer skill helper `scripts/gen_voice_cosy.py` (loads model once, writes `voice_01…07.wav`). Core call:

```python
# run inside /workspace/tmp/cosy-venv
from cosyvoice.cli.cosyvoice import AutoModel
model = AutoModel(model_dir="/workspace/tmp/cosy-models/CosyVoice2-0.5B")
INSTRUCT = (
    "请用科技短视频口播风格说：语气有起伏和节奏，重点数字加重，"
    "句间干脆，整体偏有感染力，不要念稿腔。<|endofprompt|>"
)
# per beat:
for j in model.inference_instruct2(
    beat_text, INSTRUCT, "/workspace/justin-voice-clone/ref_short.wav",
    stream=False, speed=1.05, text_frontend=True,
):
    ...
# save PCM16 wav → then apply mastering filterchain below
```

`speed≈1.05` default; dense proper-noun lines may use `1.0`. **Never** pitch-shift the finished VO for privacy on publish tracks.

## Studio Mastering Filter Chain (FFmpeg)

Apply this exact filterchain to transform raw TTS into a high-authority studio broadcast voice:

```bash
ffmpeg -y -i raw.mp3 \
  -af "highpass=f=80,equalizer=f=220:t=q:w=1.2:g=1.8,equalizer=f=3300:t=q:w=1.2:g=2.2,equalizer=f=8500:t=q:w=1.0:g=1.5,acompressor=threshold=-18dB:ratio=3:attack=10:release=100,loudnorm=I=-16:TP=-1.5:LRA=7" \
  -ar 48000 -ac 2 mastered.wav
```

- `highpass=f=80`: Removes sub-audible rumble.
- `equalizer=f=220`: Adds warm chest resonance.
- `equalizer=f=3300`: Boosts consonantal articulation and speech intelligibility.
- `equalizer=f=8500`: Introduces studio "air" sheen.
- `acompressor`: Smooths peak dynamic range for a dense, radio-ready delivery.
- `loudnorm=I=-16`: Standardizes to international EBU R128 loudness.

## News-broadcast underscoring (Justin 2026-11-27 · default)

Use `scripts/generate_music.py` (`write_news_bed` / CLI `--output --duration`, optional `--timings`) for a **light news-broadcast bed**: soft piano on an 80 BPM C–Am–F–G–C grid plus a restrained string pad. The bed should feel relaxed and news-like, not monotonous or noisy.

Hard bans for the default bed:
- no 659.255 Hz (E5) “airy sheen” or other continuous high-mid buzz
- no pulsed metallic / kick-hat beds as the default
- no irregular warm-pluck beds (rejected in the 2026-11-26 hooktest)

Keep `#music` at **≈0.40**. Optional light duck under VO is fine; do not low-pass the voice to hide a bad bed.

---

## BGM Mix Level (Justin preference)

Phone speakers bury quiet beds. Default HyperFrames music bus:

| Track | `data-volume` | Notes |
| --- | --- | --- |
| `#music` BGM | **0.38 – 0.42** (default **0.40**) | Audible under VO on phone; Justin reverted from 0.68 (too loud) |
| `#voiceN` narration | **1.0** | Always sit above BGM |

Do not duck BGM to near-silence. Keep default **0.40**; do not use 0.20–0.22 (too quiet) or 0.65–0.70 (Justin: too loud). Whoosh/hit accents may briefly peak higher inside `music.wav` itself.

## End-card reminder SFX (Justin 2026-11-27)

The follow card is an **independent full-screen beat** (hard cut, not an overlay on the last demo). Locked copy: 「关注老李的AI江湖」+「掌握最新科技资讯」. A short, obvious reminder ding must land at the card in-point. Do not rely on the visual card alone.

- Generate `assets/cta_chime.wav` with `write_cta_chime(path)` in `scripts/generate_music.py` (≈0.45s glassy two-note chime). Do not substitute a long whoosh or a dull sweep.
- Play it on its own bus in `index.html`: `<audio id="cta-sfx" src="assets/cta_chime.wav" data-start="{cta_in}" data-duration="0.45" data-volume="0.80-0.90">`, starting at the same instant the end card becomes visible.
- Default short VO on this card: 「关注老李的AI江湖，掌握最新科技资讯。」 Hold the card until the line ends, plus about 0.4s tail. Keep the finished mix at **TP ≤ -1.0 dBTP** and narration at 1.0 over BGM ≈0.40. The chime should sit above the bed and must not mask the CTA line.
- Spot-check on phone speakers: you should hear a clear "ding" that prompts a tap, not just see the words.

