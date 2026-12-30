#!/usr/bin/env python3
"""アプリのアイコンを描く。指摘のある 1 行を選んだコード、というこの製品の画面をそのまま図にしたもの。"""
import pathlib, subprocess, sys, tempfile
from PIL import Image, ImageDraw

out = pathlib.Path(sys.argv[1])
S = 4
im = Image.new("RGBA", (1024 * S, 1024 * S))
d = ImageDraw.Draw(im)
def bar(x, y, w, h, c, r=None):
    r = h / 2 if r is None else r
    d.rectangle([(x + r) * S, y * S, (x + w - r) * S, (y + h) * S], fill=c)
    d.rectangle([x * S, (y + r) * S, (x + w) * S, (y + h - r) * S], fill=c)
    for cx, cy in [(x + r, y + r), (x + w - r, y + r), (x + r, y + h - r), (x + w - r, y + h - r)]:
        d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=c)
bar(100, 100, 824, 824, "#15191c", 186)
bar(100, 432, 824, 160, "#4a3315", 0)
for x, y, w, c in [(300, 262, 250, "#e5806a"), (580, 262, 180, "#5b666c"), (300, 356, 380, "#5b666c"),
                   (300, 488, 150, "#f0ead8"), (478, 488, 300, "#e9a43c"), (300, 640, 300, "#5b666c"), (300, 734, 190, "#57b98a"), (520, 734, 110, "#5b666c")]:
    bar(x, y, w, 48, c)
d.ellipse([186 * S, 482 * S, 246 * S, 542 * S], fill="#e9a43c")
im = im.resize((1024, 1024), Image.LANCZOS)
with tempfile.TemporaryDirectory() as t:
    s = pathlib.Path(t) / "a.iconset"
    s.mkdir()
    for n in (16, 32, 128, 256, 512):
        im.resize((n, n), Image.LANCZOS).save(s / f"icon_{n}x{n}.png")
        im.resize((n * 2, n * 2), Image.LANCZOS).save(s / f"icon_{n}x{n}@2x.png")
    subprocess.run(["iconutil", "-c", "icns", str(s), "-o", str(out)], check=True)
