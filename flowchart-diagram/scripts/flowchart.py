#!/usr/bin/env python3
"""
flowchart-diagram — 미니멀 플로우차트 렌더러.
흰 배경 + 흑백(#2B2B2B) & 오렌지(#F0511E) + Y/N 다이아몬드 + 직각 화살표 + 상하 오렌지 룰.

스펙(JSON dict)을 받아 SVG 생성 → chromium headless로 PNG 렌더.

Spec schema:
{
  "title": "Ship it today?",
  "width": 860, "height": 1180,
  "rules": true,                      # 상/하단 오렌지 가로줄
  "boxes": [
     {"id":"q1","x":280,"y":110,"w":260,"h":58,"text":"Are the tests green?","style":"question"},
     {"id":"a1","x":40,"y":470,"w":210,"h":56,"text":"Fix them first","style":"action"}
  ],
  "diamonds": [ {"x":190,"y":210,"label":"N"}, {"x":560,"y":210,"label":"Y"} ],
  "edges": [ {"points":[[410,168],[410,196]],"color":"black","arrow":false},
             {"points":[[190,224],[190,300],[160,300]],"color":"black","arrow":true} ]
}
styles: question(dark border/text), action(orange border/text), plain
diamond label "Y"=orange fill, "N"=dark fill (white letter)
edge color: "black"(#2B2B2B) or "orange"(#F0511E)
"""
import argparse, json, os, subprocess, sys, tempfile

DARK = "#2B2B2B"
ORANGE = "#F0511E"
WHITE = "#FFFFFF"
FONT = "Helvetica, Arial, 'Liberation Sans', sans-serif"


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def box_svg(b):
    style = b.get("style", "question")
    stroke = ORANGE if style == "action" else DARK
    tcolor = ORANGE if style == "action" else DARK
    x, y, w, h = b["x"], b["y"], b["w"], b["h"]
    fs = b.get("font_size", 22)
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" ry="2" '
        f'fill="{WHITE}" stroke="{stroke}" stroke-width="2"/>'
        f'<text x="{x + w/2:.1f}" y="{y + h/2:.1f}" fill="{tcolor}" '
        f'font-family="{FONT}" font-size="{fs}" text-anchor="middle" '
        f'dominant-baseline="central">{esc(b["text"])}</text>'
    )


def diamond_svg(d):
    cx, cy = d["x"], d["y"]
    r = d.get("r", 16)
    label = d.get("label", "Y").upper()
    fill = ORANGE if label == "Y" else DARK
    pts = f"{cx},{cy-r} {cx+r},{cy} {cx},{cy+r} {cx-r},{cy}"
    return (
        f'<polygon points="{pts}" fill="{fill}"/>'
        f'<text x="{cx}" y="{cy}" fill="{WHITE}" font-family="{FONT}" '
        f'font-size="14" font-weight="bold" text-anchor="middle" '
        f'dominant-baseline="central">{label}</text>'
    )


def edge_svg(e):
    color = ORANGE if e.get("color") == "orange" else DARK
    pts = " ".join(f"{p[0]},{p[1]}" for p in e["points"])
    marker = ""
    if e.get("arrow", True):
        marker = f' marker-end="url(#arrow-{ "o" if color==ORANGE else "d" })"'
    return (
        f'<polyline points="{pts}" fill="none" stroke="{color}" '
        f'stroke-width="2" stroke-linejoin="miter"{marker}/>'
    )


def build_svg(spec):
    W = spec.get("width", 820)
    H = spec.get("height", 1180)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{WHITE}"/>',
        '<defs>',
        f'<marker id="arrow-d" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" '
        f'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{DARK}"/></marker>',
        f'<marker id="arrow-o" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" '
        f'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{ORANGE}"/></marker>',
        '</defs>',
    ]
    if spec.get("rules", True):
        parts.append(f'<rect x="40" y="34" width="{W-80}" height="5" fill="{ORANGE}"/>')
        parts.append(f'<rect x="40" y="{H-44}" width="{W-80}" height="5" fill="{ORANGE}"/>')
    if spec.get("title"):
        parts.append(
            f'<text x="{W/2:.1f}" y="72" fill="{DARK}" font-family="{FONT}" '
            f'font-size="30" text-anchor="middle">{esc(spec["title"])}</text>'
        )
    for e in spec.get("edges", []):
        parts.append(edge_svg(e))
    for b in spec.get("boxes", []):
        parts.append(box_svg(b))
    for d in spec.get("diamonds", []):
        parts.append(diamond_svg(d))
    parts.append('</svg>')
    return "\n".join(parts)


def render_png(spec, out_png):
    # NOTE: snap chromium cannot write to /tmp — use a HOME-based work dir,
    # then copy the result to the requested output path.
    import shutil
    from shutil import which
    W = spec.get("width", 820)
    H = spec.get("height", 1180)
    svg = build_svg(spec)
    html = (
        f'<!DOCTYPE html><html><head><meta charset="utf-8">'
        f'<style>html,body{{margin:0;padding:0;background:{WHITE}}}</style></head>'
        f'<body>{svg}</body></html>'
    )
    work = os.path.expanduser("~/2lab.ai/.tmp-render")
    os.makedirs(work, exist_ok=True)
    base = f"fc_{os.getpid()}"
    html_path = os.path.join(work, base + ".html")
    png_path = os.path.join(work, base + ".png")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    chromium = next((c for c in ("chromium-browser", "chromium", "google-chrome",
                                 "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") if which(c)), None)
    if not chromium:
        raise RuntimeError("no chromium found")

    err = ""
    for headless in ("--headless=new", "--headless"):
        if os.path.exists(png_path):
            os.unlink(png_path)
        cmd = [
            chromium, headless, "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
            "--force-device-scale-factor=2", "--default-background-color=FFFFFFFF",
            f"--screenshot={png_path}", f"--window-size={W},{H}", f"file://{html_path}",
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        err = r.stderr[-400:]
        if os.path.exists(png_path) and os.path.getsize(png_path) > 1000:
            shutil.copy(png_path, out_png)
            try:
                os.unlink(html_path); os.unlink(png_path)
            except OSError:
                pass
            return out_png
    raise RuntimeError(f"chromium render failed: {err}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", help="JSON spec file")
    ap.add_argument("--example", action="store_true", help="render the built-in example")
    ap.add_argument("--output", "-o", default="/tmp/flowchart.png")
    args = ap.parse_args()

    if args.example or not args.spec:
        spec = example_spec()
    else:
        with open(args.spec, encoding="utf-8") as f:
            spec = json.load(f)
    out = render_png(spec, args.output)
    print(f"OK -> {out}")


def example_spec():
    return {
        "title": "Ship it today?",
        "width": 860, "height": 1180, "rules": True,
        "boxes": [
            {"id": "q1", "x": 300, "y": 110, "w": 260, "h": 58, "text": "Are the tests green?", "style": "question", "font_size": 20},
            {"id": "fix", "x": 40, "y": 240, "w": 180, "h": 56, "text": "Fix them first", "style": "action", "font_size": 20},
            {"id": "q2", "x": 300, "y": 390, "w": 260, "h": 58, "text": "Can you undo it?", "style": "question", "font_size": 20},
            {"id": "plan", "x": 40, "y": 520, "w": 180, "h": 56, "text": "Write the undo", "style": "action", "font_size": 20},
            {"id": "q3", "x": 300, "y": 670, "w": 260, "h": 58, "text": "Is it Friday night?", "style": "question", "font_size": 20},
            {"id": "wait", "x": 640, "y": 800, "w": 180, "h": 56, "text": "Go home", "style": "action", "font_size": 20},
            {"id": "ship", "x": 330, "y": 950, "w": 200, "h": 56, "text": "Ship it", "style": "action"},
        ],
        "diamonds": [
            {"x": 130, "y": 190, "label": "N"},
            {"x": 430, "y": 280, "label": "Y"},
            {"x": 130, "y": 470, "label": "N"},
            {"x": 430, "y": 560, "label": "Y"},
            {"x": 730, "y": 750, "label": "Y"},
            {"x": 430, "y": 840, "label": "N"},
        ],
        "edges": [
            {"points": [[300, 139], [130, 139], [130, 174]], "color": "black"},
            {"points": [[130, 206], [130, 240]], "color": "black"},
            {"points": [[430, 168], [430, 264]], "color": "orange"},
            {"points": [[430, 296], [430, 390]], "color": "orange"},
            {"points": [[300, 419], [130, 419], [130, 454]], "color": "black"},
            {"points": [[130, 486], [130, 520]], "color": "black"},
            {"points": [[430, 448], [430, 544]], "color": "orange"},
            {"points": [[430, 576], [430, 670]], "color": "orange"},
            {"points": [[560, 699], [730, 699], [730, 734]], "color": "orange"},
            {"points": [[730, 766], [730, 800]], "color": "orange"},
            {"points": [[430, 728], [430, 824]], "color": "black"},
            {"points": [[430, 856], [430, 950]], "color": "black"},
        ],
    }


if __name__ == "__main__":
    main()
