# 2lab.ai Skills

Claude Code skills collection for autonomous task execution.

## Skills

### 🌐 scraping
General-purpose web scraping skill using [Scrapling](https://github.com/D4Vinci/Scrapling).
- Coupang product search & price comparison
- Pharmacy price scraping (Orthomol, etc.)
- Any website with anti-bot measures

### 📱 sns-scraping
Twitter/X and Threads timeline scraping with thread reconstruction.
- Twitter: 3-phase (profile scroll → Google search → individual fetch)
- Threads: 2-phase (profile scroll → individual fetch via og:description)
- Thread reconstruction with 1/N labeling
- Works without login

### 🎬 video-gen
Remotion-based video generation skill.
- Multi-scene composition (Hero, Chat, Code, Flow, Grid, List, Stat)
- TTS integration
- Configurable via JSON

### 🧭 landing-page — **the entrypoint for landing pages**
Start every landing/product/launch/founder page request here. It pins the target contract
(site, repo + path, route, framework, preserved behavior, delivery URL), picks the delivery
lane, and routes to a theme workflow.
- Lanes: **existing app** (built in the app's own stack, gated by the app's own build/lint/test)
  vs **standalone** (one self-contained HTML file, gated by the editorial validator)
- Theme routing: named theme → its workflow; **no theme named → `editorial-machine`, the default**;
  unregistered theme → stop and ask, never a silent substitution
- A live target this repo cannot reach is reported, not downgraded to a standalone file

### 📰 editorial-machine — the default theme
The theme workflow `landing-page` routes to when no theme is named: an editorial composition
grammar (warm-paper canvas, serif-led thesis, one authored proof object per product), synthesized
from char.com, anarlog.so, fastrepl.com, agentpub.dev, and johnjeong.com.
- Fact ledger → thesis + unique proof object → page brief → implementation → per-lane gates → browser QA
- Deterministic `scripts/validate.py` gate, **standalone lane only**
  (title/description/main/h1/skip link/install snippet/reduced-motion/overflow)
- Shares grammar, never a cloned DOM/template, across pages

### ◼ mono-instrument — a registered theme
Monochrome, monospace-as-structure pages for developer tools, with one operable proof object.
Motion answers input or a state change; a self-starting demo is optional and bounded
(`composition-system.md` §4). Every rule cites a row of a **reaction ledger** — measured public
reactions (Hacker News tallies, award scores, survey and study numbers) plus standards, guidelines
and platform facts. A contract test fails when a rule cites no row, a row the ledger lacks, or only
rows marked `unverified`; when a reaction row's signal cell holds no number and no `unverified`
marker; or when a row's link cell is not a well-formed https URL. It checks that citations resolve,
not that a cited row supports its rule.
- Named by `mono`, `monochrome`, `모노`, or `mono-instrument`; install it together with `landing-page`

### 🕹 pixel-motion — one pixel-art picture, many motions
Hand it one pixel-art picture (PNG, or a noisy JPEG or screenshot) and the character walks, jumps, dances,
plays guitar. The skill reads the picture back into its real pixel grid, the agent names the parts and writes
each motion as a few lines of Python, and `build` writes a GIF per motion, review sheets, and one offline HTML page.

![Twelve motions of a small crab](pixel-motion/examples/clawd/preview.gif)
![Twelve motions of a ranger in a red hat](pixel-motion/examples/ranger/preview.gif)

- Finds the cell size on its own, non-square terminal cells included, and converts screenshot colour profiles to sRGB
- `build` checks what a script can check: the original pose is intact, every stored GIF drawing matches, nothing
  leaves the stage, no motion is just the picture sliding around, and the loop closes
- Two worked rigs: a flat one-colour character (`examples/clawd`) and an outlined one (`examples/ranger`)
- Needs only [`uv`](https://docs.astral.sh/uv/). Install: `cp -R pixel-motion ~/.claude/skills/`
- The skill text is in Korean. The crab is Anthropic's Claude Code mascot and belongs to Anthropic; the MIT license covers the code

### 📱 fold8-local-coding — offline coding agent on a Galaxy Z Fold 8 (guide, Korean)
A setup guide, not an installable skill: [`fold8-local-coding/setup.md`](fold8-local-coding/setup.md).
Reproduces the "pi coding agent + local Qwen4-35B-A3B on a phone in airplane mode" setup with public parts only
(Termux + tmux + pi + llama.cpp `llama-server` + Unsloth GGUF). The original author's NPU engine is not public;
each step is marked [확인] (in the cited docs) or [미검증] (never run on a Fold 8), with source links; includes a "원문과의 차이" table.

## Installation

Most skills can be installed independently:

```bash
claude install-skill https://github.com/2lab-ai/skills/scraping
claude install-skill https://github.com/2lab-ai/skills/sns-scraping
claude install-skill https://github.com/2lab-ai/skills/video-gen
```

**Landing pages are the exception:** `landing-page` resolves its theme assets by relative path,
so the router and its themes must live in the **same skills directory**. Copy both directories
together — `cp -R landing-page editorial-machine mono-instrument ~/.claude/skills/` — or clone this repository
and point your skills directory at it. `landing-page` installed alone cannot build anything.

## Prerequisites

### scraping & sns-scraping
```bash
python3 -m venv ~/.scrapling-venv
~/.scrapling-venv/bin/pip install "scrapling[all]"
~/.scrapling-venv/bin/python3 -c "from scrapling.fetchers import StealthyFetcher; StealthyFetcher.setup()"

# Chromium deps (servers without root)
export LD_LIBRARY_PATH="$HOME/.local/lib/chromium-deps/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH"
```

### video-gen
```bash
cd video-gen && npm install
```

## License

[MIT](LICENSE) for this repository's own work. Fonts, sounds, headers and the skills adapted from other projects keep their own
licenses: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
