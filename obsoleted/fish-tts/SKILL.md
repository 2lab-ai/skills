---
name: fish-tts
description: 'Use when text should become speech, or speech should become Korean text, through the soma-voice HTTP service (Fish Audio Drama 3 or S2 Pro, Cohere STT). Triggers: "TTS", "음성 생성", "말해줘", "fish-tts", "soma-voice", "STT", "받아쓰기".'
---

# fish-tts — Voice Cloning TTS + STT over HTTP

Fish Audio **Drama 3** (default) or **S2 Pro** voice-cloning TTS + Cohere STT, behind one HTTP server on a machine with a GPU.
The server is not part of this repository; this file describes the API the skills here call. Without it, use the direct Python path below.
Text in → cloned voice MP3 out. Audio in → Korean transcript out.

> **Model choice (since 2026-11-14):** every TTS request takes an optional `"model"`: `"drama-3"` (default) or `"s2-pro"` (aliases `drama3`, `s2pro`, `s2`). Omit it to get Drama 3. `GET /api/models` lists them.

**Triggers:** "TTS", "음성 생성", "말해줘", "fish-tts", "STT", "받아쓰기"

---

## 🚀 Service Endpoint (PRIMARY PATH)

**Base URL:** `$FISH_TTS_URL`, or `http://localhost:9999` when it is not set. Set it when the service runs on another machine.
> ✅ **Use HTTP API for everything.** Direct Python (`gpu-inference.py`) is fallback only.

### Health Check (always start here)
```bash
curl -s "${FISH_TTS_URL:-http://localhost:9999}/health"
# {"status":"ok"}
```

---

## Models

```bash
curl -s "${FISH_TTS_URL:-http://localhost:9999}/api/models"
# {"default_model":"drama-3","models":[{"id":"drama-3",...,"default":true},{"id":"s2-pro",...}]}
```

| `model` | Engine | When to use |
|---|---|---|
| `drama-3` (default) | Drama 3 (35B MoE, Q4) on audio.cpp, stays loaded | Everything by default: ~3x faster generation, no per-job load, performs inline tags |
| `s2-pro` | Fish Speech S2 Pro, loaded per job | Reproducing older S2 Pro takes, or a tool tuned to S2 Pro behaviour |

```bash
# pin a model per request
curl -sS -X POST "${FISH_TTS_URL:-http://localhost:9999}/api/tts/chunk" -H 'Content-Type: application/json' \
  -d '{"voice":"female","text":"S2 Pro로 읽어줘.","model":"s2-pro"}' -o out.mp3
```

- Responses carry the model: `x-soma-voice-model` header, `"model"` in the async 202 body and in job views.
- Job results report `response.chunks[].synth_s` (generation seconds) and `audio_s`.
- Unknown model → 400. Sampling: omit `temperature`/`top_p`/`top_k` for Drama 3 (engine defaults); never send `top_k: 30` to Drama 3 (stalls in silence).
- An `s2-pro` job first unloads Drama 3 from the GPU (16 GB cannot hold both); the next Drama 3 request reloads it (+25-35 s once).

---

## Available Voices

```bash
curl -s "${FISH_TTS_URL:-http://localhost:9999}/api/voices"
```

No recordings ship with this repository. Use a voice you own or have permission to clone.

Each voice is a folder with two files. The skills in this repository use two ids by default, `female` and `male`:

```bash
mkdir -p ~/2lab.ai/skills/obsoleted/fish-tts/voices/female
cp my_recording.mp3 ~/2lab.ai/skills/obsoleted/fish-tts/voices/female/reference.mp3   # 15-45 s, clean speech
echo "녹음에서 말한 문장 그대로" > ~/2lab.ai/skills/obsoleted/fish-tts/voices/female/reference.txt
```

`voices/` is in `.gitignore`, so recordings stay on your machine.

Resolve alias: `GET /api/voices/{id-or-alias}` → returns canonical id.

Voice files: `~/2lab.ai/skills/obsoleted/fish-tts/voices/<id>/reference.{mp3,txt}`

---

## 🔥 Quick Recipes

### 1. Single chunk (sync, simplest)
```bash
curl -sS -m 240 -o out.mp3 \
  -X POST "${FISH_TTS_URL:-http://localhost:9999}/api/tts/chunk" \
  -H "Content-Type: application/json" \
  -d '{"voice":"female","text":"안녕하세요. 오늘 일정을 정리해 드릴게요."}'
# → MP3 192kbps 44.1kHz mono, ID3v2.4
```
Alias route: `POST /api/tts-chunk` (same body, same response).

### 2. Multi-speaker dialogue (sync)
```bash
curl -sS -m 300 -o dialogue.mp3 \
  -X POST "${FISH_TTS_URL:-http://localhost:9999}/api/tts" \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "sync",
    "turns": [
      {"voice": "female",  "text": "안녕하세요. 멀티 보이스 테스트예요."},
      {"voice": "male",  "text": "Yes, this is the multi speaker test."}
    ]
  }'
```
⚠️ **Field name is `turns`, NOT `speakers`** (422 if you use `speakers`).

### 3. Async job (long text, fire-and-forget)
```bash
# Submit → returns 202 with job_id + URLs
curl -sS -X POST "${FISH_TTS_URL:-http://localhost:9999}/api/tts" \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "async",
    "turns": [{"voice":"female","text":"긴 텍스트 처리용 비동기 작업."}]
  }'
# {"job_id":"...uuid...","result_url":"/api/jobs/.../result","status_url":"/api/jobs/..."}

# Poll status (3s interval recommended)
curl -s "${FISH_TTS_URL:-http://localhost:9999}/api/jobs/$JOB_ID"
# {"status":"pending"} → "running" → "succeeded" / "failed"

# Fetch MP3 when succeeded
curl -sS -o async.mp3 "${FISH_TTS_URL:-http://localhost:9999}/api/jobs/$JOB_ID/result"
# 202 = still processing, 200 = ready, 404 = unknown job
```

### 4. STT (Korean transcription via Cohere proxy)
```bash
curl -sS -m 180 \
  -X POST "${FISH_TTS_URL:-http://localhost:9999}/api/stt" \
  -F "file=@input.mp3" \
  -F "language=ko"
# {"text":"비동기 작업도 정상 동작해.","task":"transcribe","language":"ko","duration":1.34}
```

### 5. Register new voice
```bash
curl -sS -X POST "${FISH_TTS_URL:-http://localhost:9999}/api/new-voice" \
  -F "voice_id=newvoice" \
  -F "reference_audio=@sample.mp3" \
  -F "reference_text=참조 텍스트 정확하게"
# (also accepts /api/voices same payload)
```

---

## API Reference

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Liveness |
| GET | `/api/models` | TTS models, default, configured |
| GET | `/api/voices` | List all voices + aliases |
| GET | `/api/voices/{id}` | Voice metadata (alias-aware) |
| POST | `/api/voices` | Register new voice (multipart) |
| POST | `/api/new-voice` | Alias for above |
| POST | `/api/tts/chunk` | Single sync chunk → MP3 |
| POST | `/api/tts-chunk` | Alias |
| POST | `/api/tts` | Multi-turn, `mode: sync\|async` |
| GET | `/api/jobs/{id}` | Job status JSON |
| GET | `/api/jobs/{id}/result` | Job MP3 (202 if running, 200 if ready) |
| POST | `/api/stt` | Cohere STT proxy (multipart: file, language) |

### Job status lifecycle
```
pending → running → succeeded
                 ↘ failed (check .error field)
```

### Error codes
| Code | Meaning | Example |
|------|---------|---------|
| 400 | Validation error | `{"error":"text is empty"}` / `{"error":"missing voice_id"}` |
| 404 | Resource not found | `{"error":"job not found"}` |
| 422 | JSON deserialization | `missing field 'turns'` |
| 500 | Server error | `{"error":"voice 'X' not found in ..."}` |

---

## ⏱ Performance (RTX 4090 Laptop 16GB)

**Measured 2026-11-14, same 7 Korean sentences, female, seed 42, one job per sentence:**

| | S2 Pro | Drama 3 |
|---|---|---|
| Per-job model load | 36-44 s every job | none (resident); +25-35 s on the first request after 30 min idle or after an S2 Pro job |
| Generation | 7-30 s per sentence, **2.5 s per 1 s of audio** | 4-9 s per sentence, **0.83 s per 1 s of audio** |
| Whole job (1-3 sentences) | 48-66 s | 4-11 s |
| Whisper CER (7 sentences) | 0 | 0 (performs `[sighs]` as a real sigh) |
| Onset | sound starts at 0 ms (first consonant can clip) | 20-100 ms lead |
| Memory | RSS peak ~28 GB during a job | VRAM 13.3 GB + RSS 12 GB while loaded |

**S2 Pro history (verified 2026-05-12):**

| Operation | Cold start | Warm |
|-----------|-----------|------|
| `/api/tts/chunk` short (~10 char) | ~48s (model load) | ~5-10s |
| `/api/tts/chunk` medium (~30 char) | – | ~25s |
| `/api/tts` sync 2 speakers (~60 char) | ~94s | ~50s |
| `/api/tts` async submit | <1s (202) | <1s |
| Async actual processing | – | ~50-60s/turn |
| `/api/stt` (Cohere upstream) | ~40s | ~5-10s |
| Model first-load | ~45s | once per service lifetime |

**Resource peak (during heavy TTS):**
- Memory peak: **27.8GB RSS**
- VRAM: ~4.7GB / 16GB at idle, ~15GB during inference
- Service idle RAM: ~4-11MB (model unloaded between requests)

⚠️ **Don't run concurrent heavy TTS** — OOM risk. Service auto-restarts but loses queue.

---

## ⚠️ Long Text Handling (CRITICAL)

**Max ~500 chars per single chunk.** Beyond that → quality degrades + OOM risk.

### Strategy: chunker v2 + async submission + merge_smooth

`chunk_text.py`, `merge_smooth.py` and `batch-tts.sh` are not in this repository. Any sentence splitter and an `ffmpeg` concat do the same job.

```bash
# 1. Split text with chunker v2 (sentence-aware, tone-marker aware)
python3 chunk_text.py \
  --file long_input.txt --max-chars 400 --min-chars 80 \
  > chunks.txt

# 2. Submit each chunk as async job, poll, collect MP3s
# (see batch-tts.sh — already updated to use HTTP API)

# 3. Merge with merge_smooth.py (random 0.4-0.8s silence + 30ms crossfade)
python3 merge_smooth.py \
  chunk_001.mp3 chunk_002.mp3 chunk_003.mp3 \
  -o final.mp3 --silence-min 0.4 --silence-max 0.8 --fade-ms 30
```

### Split criteria

| Text length | Method |
|-------------|--------|
| ≤200 chars | `/api/tts/chunk` directly |
| 200-500 chars | chunker v2 → 2-3 chunks → multi-turn sync |
| 500+ chars | chunker v2 → async jobs in parallel → merge_smooth |
| Docent book / audiobook | `batch-tts.sh` (full pipeline) |

### chunker v2 features
- Sentence boundary detection (마침표+공백, `."`, 한국어 종결어미)
- Quote-aware (`"불가능은 없다."` never split mid-quote)
- Tone markers (`[warm tone]`) used as natural split points
- Auto-merge short chunks (<80 chars)
- 125 tests passing, avg 99.8/100

### merge_smooth.py requirements

❌ **NEVER use `ffmpeg -c copy concat`** — produces clicks/pops at chunk boundaries.
✅ **ALWAYS use merge_smooth.py** — re-encodes with crossfade + random silence.

---

## Inline Tags (Emotion Control)

Place tag **before** the text it affects. Tags embedded in `text` field of any TTS call.

**Drama 3** acts tags out (2026-11-14: `[sighs]` became an audible sigh; S2 Pro skipped it). Drama 3 also takes scoped tags such as `<whisper>…</whisper>` and point tags like `[laughs]`, `[sighs]`, `[coughs]`. The table below is the S2 Pro vocabulary; most of it also works on Drama 3.

```json
{"voice":"female","text":"안녕. [whispering] 이건 비밀이야. [pause] [excited] 그런데 있잖아!"}
```

| Tag | Effect |
|-----|--------|
| `[pause]` / `[long pause]` | Silence |
| `[sigh]` / `[gasp]` / `[exhale]` | Breathing |
| `[laughing]` / `[chuckling]` / `[giggle]` | Laughter |
| `[whispering]` / `[soft voice]` / `[low voice]` | Quiet |
| `[loud voice]` / `[shouting]` | Loud |
| `[excited]` / `[angry]` / `[sad]` | Emotion |
| `[emphasis]` | Stress next word |
| `[warm tone]` / `[gentle tone]` | Free-form style |

Free-form: `[speaking slowly, almost hesitant]`, `[playful and teasing]`, etc.

> ✅ **HTTP service handles brackets correctly.** The old shell-wrapper bracket bug is gone — no more "Voice not found" errors from `[pause]`.

---

## 🛠 Fallback: Direct Python (when service is down)

Only use this if `curl "${FISH_TTS_URL:-http://localhost:9999}/health"` fails.

```bash
cd ~/fish-speech && .venv/bin/python \
  ~/2lab.ai/skills/obsoleted/fish-audio/scripts/gpu-inference.py \
  --text '<|speaker:0|>YOUR TEXT' \
  --prompt-text "$(cat ~/2lab.ai/skills/obsoleted/fish-tts/voices/female/reference.txt)" \
  --prompt-audio ~/2lab.ai/skills/obsoleted/fish-tts/voices/female/reference.mp3 \
  --output /tmp/out.wav \
  --checkpoint-path checkpoints/s2-pro \
  --device cuda --temperature 0.7 --top-p 0.9 --seed 42 \
  --max-new-tokens 2048
```

Constraints (Python path):
- MUST `cd ~/fish-speech` (model uses relative checkpoint paths)
- Text prefix `<|speaker:0|>` required
- Output is WAV (44.1kHz mono) — convert: `ffmpeg -i out.wav -b:a 192k out.mp3`
- First run loads model (~45s)

---

## Check a take for the S2 Pro glitch

S2 Pro sometimes ends a take with a gap and then a burst of sound. This finds such files:

```bash
uv run --with numpy python ~/2lab.ai/skills/obsoleted/fish-tts/detect_glitch.py out.wav   # or a folder of .wav files
```

---

## 🧪 E2E Test Results (2026-05-12 verified)

| Test | Result | Notes |
|------|--------|-------|
| GET /health | ✅ 200 `{"status":"ok"}` | |
| GET /api/voices | ✅ every folder in `voices/` listed | |
| GET /api/voices/{alias} | ✅ resolves to the canonical id | aliases are set on the server |
| POST /api/tts/chunk (cold) | ✅ 200, 23KB, 0.94s audio | 48s elapsed (model load) |
| POST /api/tts sync 2-turn | ✅ 200, 140KB, 5.83s audio | 94s elapsed |
| POST /api/tts async submit | ✅ 202 + job_id + URLs | |
| Async polling lifecycle | ✅ pending → running → succeeded | ~90s total |
| GET /api/jobs/{id}/result | ✅ 200 MP3 / 202 if running | |
| POST /api/stt (round-trip) | ✅ Perfect transcription | Cohere upstream |
| POST /api/tts-chunk empty | ✅ 400 `{"error":"text is empty"}` | |
| POST /api/new-voice no field | ✅ 400 `{"error":"missing voice_id"}` | |
| Unknown voice | ✅ 500 with searched paths | |
| Bad job_id | ✅ 404 `{"error":"job not found"}` | |

---

## Dependencies

- **Fish Speech S2 Pro**: `~/fish-speech/` (model + Python venv)
- **GPU wrapper**: `~/2lab.ai/skills/obsoleted/fish-audio/scripts/gpu-inference.py`
- **PyTorch**: 2.8.0+cu129
- **ffmpeg/ffprobe**: on `PATH`
- **Cohere STT**: External API (Korean ASR)

