# 2lab.ai Skills

Skills for coding agents (Claude Code and others that read `SKILL.md`): landing pages, pixel-art motion, speech, video, scraping.

## Install

```bash
npx skills add 2lab-ai/skills --list                    # see them
npx skills add 2lab-ai/skills --skill pixel-motion      # one
npx skills add 2lab-ai/skills --skill landing-page --skill editorial-machine --skill mono-instrument   # pages
```

`landing-page` finds its themes by relative path, so install those three together.

Many of the skills call each other and write their commands as `~/2lab.ai/skills/<name>/…`. For those, clone the repository to that
place, or tell your agent where it is:

```bash
git clone https://github.com/2lab-ai/skills ~/2lab.ai/skills
```

## Skills

Most of the skill texts are in Korean; agents follow them in any language. "Separate" means the skill needs something that is not
in this repository.

### Pages and design

| Skill | What it does | Needs |
|---|---|---|
| [`landing-page`](landing-page/SKILL.md) | Entry point for landing, product and launch pages; picks a theme below | the two theme folders beside it |
| [`editorial-machine`](editorial-machine/SKILL.md) | The default page theme: warm paper, serif, one proof object | `landing-page` |
| [`mono-instrument`](mono-instrument/SKILL.md) | A monochrome theme for developer tools, every rule backed by a source | `landing-page` |
| [`frontend-design`](frontend-design/SKILL.md) | Direction for a distinctive interface | — |
| [`beautiful-pdf`](beautiful-pdf/SKILL.md) | Markdown to a designed PDF report | WeasyPrint |
| [`flowchart-diagram`](flowchart-diagram/SKILL.md) | A decision as a minimal flowchart picture | Chromium |

### Pictures

| Skill | What it does | Needs |
|---|---|---|
| [`pixel-motion`](pixel-motion/SKILL.md) | One pixel-art picture becomes many looping motions | uv |
| [`hand-draw`](hand-draw/SKILL.md) | Hand-drawn style pictures and Korean lettering from code | Pillow |
| [`hand-picture-draw`](hand-picture-draw/SKILL.md) | A photo becomes a pencil, ink, charcoal or watercolor drawing | uv |
| [`nano-banana-pro`](nano-banana-pro/SKILL.md) | Make and edit images with Gemini | `GEMINI_API_KEY` |
| [`image-gen2`](image-gen2/SKILL.md) | One prompt template, a list of subjects, many images with checks and retries | `image-gen` (separate) |
| [`photo-restyle`](photo-restyle/SKILL.md) | New photos of a person or style from a few reference photos | `image-gen` (separate) |

### Speech

| Skill | What it does | Needs |
|---|---|---|
| [`fish-tts`](fish-tts/SKILL.md) | Text to speech in a cloned voice, and speech to text, over HTTP | a Fish TTS server (separate), your recording |
| [`fish-audio`](fish-audio/SKILL.md) | The same voices by running Fish Speech S2 Pro directly | NVIDIA GPU, your recording |
| [`voxcpm`](voxcpm/SKILL.md) | A voice designed from a description, or cloned, with VoxCPM2 | NVIDIA GPU |
| [`cohere-stt`](cohere-stt/SKILL.md) | Speech to text with Cohere Transcribe | GPU |

### Video

| Skill | What it does | Needs |
|---|---|---|
| [`video-gen`](video-gen/SKILL.md) | A video from one JSON file: scenes, narration, subtitles | Node, ffmpeg |
| [`video-pipeline`](video-pipeline/SKILL.md) | Design, voice, scene check and render in one run of video-gen | `video-gen`, `fish-tts` |
| [`loop-video-gen`](loop-video-gen/SKILL.md) | A few pictures become a seamless sideways loop | Node |
| [`text-cards`](text-cards/SKILL.md) | A text becomes a square video of cards with a voiceover | `fish-tts` or Edge TTS |
| [`blog-shortform`](blog-shortform/SKILL.md) | A Korean blog post becomes a 60-second vertical video | `fish-tts`, `image-gen` (separate) |
| [`docent-audiobook`](docent-audiobook/SKILL.md) | A book becomes a narrated video | `fish-audio`, `video-gen`, `image-gen` (separate) |
| [`docent-audiobook-cat`](docent-audiobook-cat/SKILL.md) | The same, with a cat that interrupts | `docent-audiobook` |
| [`yt-dub`](yt-dub/SKILL.md) | A YouTube video dubbed into Korean | GPU, `fish-tts`, Codex or Claude |
| [`video-clip`](video-clip/SKILL.md) | Cuts time ranges out of a YouTube video | yt-dlp, ffmpeg, jq |
| [`youtube`](youtube/SKILL.md) | The transcript of a YouTube video | Python |

### Reading, writing, collecting

| Skill | What it does | Needs |
|---|---|---|
| [`scraping`](scraping/SKILL.md) | Web pages to data, with anti-bot handling | Scrapling |
| [`sns-scraping`](sns-scraping/SKILL.md) | X and Threads timelines, threads put back together | Scrapling |
| [`link-summary`](link-summary/SKILL.md) | An X, Threads or web link read in full, translated, analysed and archived in Korean | `sns-scraping` |
| [`structurize`](structurize/SKILL.md) | Any text broken into its structure without losing detail | — |
| [`dialogue-archive`](dialogue-archive/SKILL.md) | A conversation saved word for word, edited, and as a page | — |
| [`social-captions`](social-captions/SKILL.md) | Captions for five platforms at once | — |
| [`release-tweets`](release-tweets/SKILL.md) | Release announcements for X and Threads | — |
| [`markdown-converter`](markdown-converter/SKILL.md) | Office files, HTML, EPUB, audio to Markdown | uv |
| [`notebooklm`](notebooklm/SKILL.md) | NotebookLM from the command line: sources, questions, podcasts | a Google account |

### Code

| Skill | What it does | Needs |
|---|---|---|
| [`create-cli`](create-cli/SKILL.md) | The arguments, output and errors of a command-line tool | — |
| [`github-deep-review`](github-deep-review/SKILL.md) | A review that traces the cause before judging the fix | gh |
| [`plan-port-to-rust`](plan-port-to-rust/SKILL.md) | A plan for porting a project to Rust | — |
| [`port-to-rust`](port-to-rust/SKILL.md) | Carries out that plan phase by phase | `plan-port-to-rust` |

A guide, not a skill: [`fold8-local-coding`](fold8-local-coding/setup.md), an offline coding agent on a Galaxy Z Fold 8 (Korean).

**Voices.** No recordings ship here. The speech skills use a folder you make, `fish-tts/voices/<name>/` with `reference.mp3` and
`reference.txt`; the default names are `female` and `male` ([how](fish-tts/SKILL.md#available-voices)). Use a voice you own or have
permission to clone.

## More about some of them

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
- Needs only [`uv`](https://docs.astral.sh/uv/).
- The skill text is in Korean. The crab is Anthropic's Claude Code mascot and belongs to Anthropic; the MIT license covers the code

## Setting up Scrapling and video-gen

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
