---
name: hand-picture-draw
description: 'Use when a photo should become a hand-drawn picture: pencil, charcoal, ink or watercolor. Works on this machine, without an image model. Triggers: "스케치로 바꿔줘", "연필 그림", "photo to sketch", "수채화 느낌".'
---

# hand-picture-draw — a photo becomes a drawing

```bash
uv run --with opencv-python-headless --with numpy --with pillow \
  scripts/photo_to_sketch.py photo.jpg sketch.png --style pencil
```

| Option | Default | Meaning |
|---|---|---|
| `--style` | `pencil` | `pencil`, `charcoal`, `ink` or `watercolor` |
| `--all-styles` | off | makes all four; the output is then a folder |
| `--max-dim` | 1200 | longest side in pixels |
| `--seed` | 42 | same seed, same strokes |

Open the result and look at it. If a face or the main object is hard to read, try `ink`: it has the strongest outlines.
