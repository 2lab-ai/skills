# 2lab.ai skills

The skills we use every day with Claude Code, as one plugin.

## Install

In Claude Code:

```
/plugin marketplace add 2lab-ai/skills
/plugin install 2lab@2lab-skills
```

From a shell, without the retired skills (3 MB on disk instead of 183 MB):

```bash
claude plugin marketplace add 2lab-ai/skills --sparse .claude-plugin plugins
claude plugin install 2lab@2lab-skills
```

For other agents: `npx skills add 2lab-ai/skills`.

## Skills

| Skill | What it does | Try |
|---|---|---|
| [`pixel-motion`](plugins/2lab/skills/pixel-motion/SKILL.md) | One pixel-art picture becomes many looping motions | `/pixel-motion hero.png` |
| [`extract-taste`](plugins/2lab/skills/extract-taste/SKILL.md) | A site, picture, video or app becomes a live canvas of its fonts, colours and key elements, to build from | `/extract-taste https://…` |
| [`handoff`](plugins/2lab/skills/handoff/SKILL.md) | The conversation becomes a document the next agent can start from, weak spots first | `/handoff` |
| [`handoff-x`](plugins/2lab/skills/handoff-x/SKILL.md) | The same, then a fresh agent opens in a new [herdr](https://github.com/ogulcancelik/herdr) pane and continues | `/handoff-x` |
| [`redeploy`](plugins/2lab/skills/redeploy/SKILL.md) | Finds how a repository builds and installs, syncs, builds, compares with what is installed, deploys | `/redeploy` |
| [`grill-me`](plugins/2lab/skills/grill-me/SKILL.md) | An interview that tests a plan one question at a time | `/grill-me` |
| [`caveman`](plugins/2lab/skills/caveman/SKILL.md) | Very short answers until you say stop | `/caveman` |

The full name is `/2lab:handoff`; the short one works when no other skill has it.

![Twelve motions of a small crab](plugins/2lab/skills/pixel-motion/examples/clawd/preview.gif)
![Twelve motions of a ranger in a red hat](plugins/2lab/skills/pixel-motion/examples/ranger/preview.gif)

`pixel-motion` made both from one picture each. Its text is in Korean. The crab is Anthropic's Claude Code mascot and belongs to
Anthropic; the MIT license covers the code.

## Also here

- [`obsoleted/`](obsoleted/README.md): 38 retired skills (landing pages, speech, video, scraping). Not in the plugin, not maintained.
- [`fold8-local-coding`](fold8-local-coding/setup.md): a guide to an offline coding agent on a Galaxy Z Fold 8, in Korean.

## Change a skill

Register your clone instead of GitHub, and Claude Code reads the files in place. An edit works after `/reload-plugins` or in the next
session:

```bash
git clone https://github.com/2lab-ai/skills && claude plugin marketplace add ./skills
```

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE) for this repository's own work. Skills adapted from others, fonts and sounds keep their own licenses:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
