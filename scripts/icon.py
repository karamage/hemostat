#!/usr/bin/env python3
"""アプリのアイコンを描く。2 本の血管を 1 本のクランプで止めた形が、ブランドの H (docs/mark.svg) になる。
クランプより上は血が通った赤、下は止血されて暗くなった赤。16〜32 px 用は、細部を省いて太くした別の絵にする。

使い方: scripts/icon.py assets/AppIcon.icns [確認用の PNG を書き出すフォルダー]
Pillow と NumPy が要る。"""
import pathlib, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageFilter

N = 2048  # 1024 の座標系を 2 倍で描き、最後に縮める
Y, X = np.mgrid[0:N, 0:N].astype(np.float32) * (1024 / N) + 0.25


def rgb(h):
    """#rrggbb を、光の計算に使う線形の値にする。"""
    return (np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255) ** 2.2


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cover(d):
    """境界までの距離 (内側が負) を、縁をなめらかにした不透明度へ変える。"""
    return np.clip(0.5 - d * N / 1024, 0, 1)


def blur(a, r):
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r * N / 1024)), np.float32) / 255


def mix(base, color, a):
    return base + (color - base) * a[..., None]


def normal(h):
    gy, gx = np.gradient(h, 1024 / N)
    n = np.stack([-gx, -gy, np.ones_like(h)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def slab(x, y, w, h, r):
    """角を丸めた長方形の、縁までの距離。"""
    qx, qy = np.abs(x) - w + r, np.abs(y) - h + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def dome(d, width):
    """縁から width の幅で 0 から 1 へ立ち上がり、内側は平らになる高さ。"""
    k = 1 - np.clip(-d / width, 0, 1)
    return np.sqrt(1 - k ** 2)


def draw(small=False):
    # 土台。角は macOS のアイコンと同じく、直線から曲線へなめらかにつながる形にする。
    ax, ay, r = np.abs(X - 512) - 412, np.abs(Y - 512) - 412, 212
    qx, qy = np.maximum(ax + r, 0) / r, np.maximum(ay + r, 0) / r
    plate = np.maximum(((qx ** 2.5 + qy ** 2.5) ** (1 / 2.5) - 1) * r, np.maximum(ax, ay))
    pa = cover(plate)
    im = mix(np.broadcast_to(rgb("#1f1b1e"), (N, N, 3)), rgb("#060506"), smooth(90, 820, Y))
    im = im + rgb("#a00c1c") * (0.13 * np.exp(-(((X - 540) / 330) ** 2 + ((Y - 330) / 250) ** 2)))[..., None]
    edge = np.exp(-((plate + 3) / 2.6) ** 2)
    im = im + (edge * (0.03 + 0.13 * smooth(560, 110, Y)))[..., None]

    # 血管。比率は docs/mark.svg に合わせ、上下を水平に切った斜めの角柱にする。
    top, bottom, w, gap, slope = (236, 788, 88, 152, 0.30) if small else (250, 774, 80, 146, 0.31)
    cy, bar, half = 512, (50 if small else 39), (330 if small else 318)
    lean = 1 / np.hypot(1, slope)
    lx = X - 512 + slope * (Y - cy)  # 傾きを打ち消した横位置
    tubes = np.minimum(*[slab((lx - s * gap) * lean, Y - cy, w * lean, (bottom - top) / 2, 16) for s in (-1, 1)])
    ta = cover(tubes)
    live = smooth(cy + 6, cy - 6, Y)

    im = mix(im, rgb("#000000"), 0.7 * blur(np.roll(ta, 20 * N // 1024, 0), 18) * pa)
    im = im + rgb("#ff1f2e") * (0.15 * blur(ta * live, 60) * pa)[..., None]

    n = normal(dome(tubes, 13) * 11)
    up = smooth(cy, top, Y)
    hot = mix(np.broadcast_to(rgb("#d90a24"), (N, N, 3)), rgb("#ff4145"), up)
    cold = mix(np.broadcast_to(rgb("#80131f"), (N, N, 3)), rgb("#4a0c15"), smooth(cy, bottom, Y))
    c = mix(cold, hot, live)
    lit = -0.62 * n[..., 0] - 0.78 * n[..., 1]
    c = c * (1 - 0.72 * np.clip(-lit, 0, 1))[..., None]
    c = c + mix(np.broadcast_to(rgb("#b8505a"), (N, N, 3)), rgb("#ffc4b8"), live) * (0.75 * np.clip(lit, 0, 1) ** 1.5)[..., None]
    if not small:
        # 面の左上から差す光と、右の縁を回り込む光。
        left = np.where(lx < 0, lx + gap, lx - gap)
        c = c + rgb("#ff8f80") * (smooth(70, -90, left + 0.25 * (Y - top)) * (0.03 + 0.20 * live))[..., None]
        ring = np.exp(-((tubes + 3) / 1.8) ** 2) * np.clip(n[..., 0], 0, 1)
        c = c + rgb("#ff8a80") * (ring * (0.12 + 0.5 * live))[..., None]
    im = mix(im, c, ta)

    # クランプ。
    bd = slab(lx * lean, Y - cy, half * lean, bar, 15)
    ba = cover(bd)
    im = mix(im, rgb("#050203"), 0.8 * blur(np.roll(ba, 18 * N // 1024, 0), 12) * pa)
    n = normal(dome(bd, 11) * 9)
    c = mix(np.broadcast_to(rgb("#ffffff"), (N, N, 3)), rgb("#cfcbd0"), smooth(cy - bar, cy + bar, Y))
    lit = -0.45 * n[..., 0] - 0.9 * n[..., 1]
    c = mix(c, rgb("#8a6a72"), 0.9 * np.clip(-lit, 0, 1))
    c = mix(c, rgb("#ffffff"), np.clip(lit, 0, 1))
    im = mix(im, c, ba)

    im = np.clip(im, 0, 1) ** (1 / 2.2)
    # 暗いグラデーションに縞が出ないよう、ごく弱いノイズを混ぜる。種を固定し、毎回同じ絵にする。
    im = im + np.random.default_rng(0).normal(0, 0.006, (N, N, 1)).astype(np.float32)
    drop = 0.34 * blur(np.roll(pa, 12 * N // 1024, 0), 12)
    alpha = pa + drop * (1 - pa)
    out = np.dstack([im * (pa / np.maximum(alpha, 1e-6))[..., None], alpha])
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def shrink(im, n):
    """透明な縁が黒ずまないよう、アルファを掛けた値で縮める。"""
    return im.convert("RGBa").resize((n, n), Image.LANCZOS).convert("RGBA")


def main():
    out = pathlib.Path(sys.argv[1])
    large, small = draw(), draw(small=True)
    with tempfile.TemporaryDirectory() as t:
        s = pathlib.Path(t) / "a.iconset"
        s.mkdir()
        for n in (16, 32, 128, 256, 512):
            for scale, suffix in ((1, ""), (2, "@2x")):
                px = n * scale
                shrink(small if px <= 32 else large, px).save(s / f"icon_{n}x{n}{suffix}.png")
        subprocess.run(["iconutil", "-c", "icns", str(s), "-o", str(out)], check=True)
        if len(sys.argv) > 2:
            for p in s.iterdir():
                (pathlib.Path(sys.argv[2]) / p.name).write_bytes(p.read_bytes())


if __name__ == "__main__":
    main()
