# Retired skills

These are kept for reading and for picking pieces out of. They are not in the plugin, nobody maintains or tests them, and their
packages may have known vulnerabilities.

To bring one back, move its folder to `plugins/2lab/skills/` and add it to the table in the main README.

"Separate" means the skill needs something that is not in this repository.

| Skill | What it does | Needs |
|---|---|---|
| [`landing-page`](landing-page/SKILL.md) | Entry point for landing, product and launch pages; picks a theme below | the two theme folders beside it |
| [`editorial-machine`](editorial-machine/SKILL.md) | The default page theme: warm paper, serif, one proof object | `landing-page` |
| [`mono-instrument`](mono-instrument/SKILL.md) | A monochrome theme for developer tools, every rule backed by a source | `landing-page` |
| [`frontend-design`](frontend-design/SKILL.md) | Direction for a distinctive interface | — |
| [`beautiful-pdf`](beautiful-pdf/SKILL.md) | Markdown to a designed PDF report | WeasyPrint |
| [`flowchart-diagram`](flowchart-diagram/SKILL.md) | A decision as a minimal flowchart picture | Chromium |
| [`hand-draw`](hand-draw/SKILL.md) | Hand-drawn style pictures and Korean lettering from code | Pillow |
| [`hand-picture-draw`](hand-picture-draw/SKILL.md) | A photo becomes a pencil, ink, charcoal or watercolor drawing | uv |
| [`nano-banana-pro`](nano-banana-pro/SKILL.md) | Make and edit images with Gemini | `GEMINI_API_KEY` |
| [`image-gen2`](image-gen2/SKILL.md) | One prompt template, a list of subjects, many images with checks and retries | `image-gen` (separate) |
| [`photo-restyle`](photo-restyle/SKILL.md) | New photos of a person or style from a few reference photos | `image-gen` (separate) |
| [`fish-tts`](fish-tts/SKILL.md) | Text to speech in a cloned voice, and speech to text, over HTTP | a Fish TTS server (separate), your recording |
| [`fish-audio`](fish-audio/SKILL.md) | The same voices by running Fish Speech S2 Pro directly | NVIDIA GPU, your recording |
| [`voxcpm`](voxcpm/SKILL.md) | A voice designed from a description, or cloned, with VoxCPM2 | NVIDIA GPU |
| [`cohere-stt`](cohere-stt/SKILL.md) | Speech to text with Cohere Transcribe | GPU |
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
| [`scraping`](scraping/SKILL.md) | Web pages to data, with anti-bot handling | Scrapling |
| [`sns-scraping`](sns-scraping/SKILL.md) | X and Threads timelines, threads put back together | Scrapling |
| [`link-summary`](link-summary/SKILL.md) | An X, Threads or web link read in full, translated, analysed and archived in Korean | `sns-scraping` |
| [`structurize`](structurize/SKILL.md) | Any text broken into its structure without losing detail | — |
| [`dialogue-archive`](dialogue-archive/SKILL.md) | A conversation saved word for word, edited, and as a page | — |
| [`social-captions`](social-captions/SKILL.md) | Captions for five platforms at once | — |
| [`release-tweets`](release-tweets/SKILL.md) | Release announcements for X and Threads | — |
| [`markdown-converter`](markdown-converter/SKILL.md) | Office files, HTML, EPUB, audio to Markdown | uv |
| [`notebooklm`](notebooklm/SKILL.md) | NotebookLM from the command line: sources, questions, podcasts | a Google account |
| [`create-cli`](create-cli/SKILL.md) | The arguments, output and errors of a command-line tool | — |
| [`github-deep-review`](github-deep-review/SKILL.md) | A review that traces the cause before judging the fix | gh |
| [`plan-port-to-rust`](plan-port-to-rust/SKILL.md) | A plan for porting a project to Rust | — |
| [`port-to-rust`](port-to-rust/SKILL.md) | Carries out that plan phase by phase | `plan-port-to-rust` |

The speech skills use recordings you add yourself, in `fish-tts/voices/<name>/`. None ship here. Use a voice you own or have permission
to clone.
