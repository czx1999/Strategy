"""生成应用图标（macOS .icns / Windows .ico / 通用 PNG）。

用法：
    .venv/bin/python packaging/make_icon.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
SIZE = 1024
SCALE = 2  # 超采样后缩放，边缘更平滑


def _rounded_rect_mask(size: int, radius: int) -> Image.Image:
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return m


def render_icon() -> Image.Image:
    s = SIZE * SCALE
    canvas = Image.new("RGBA", (s, s), (0, 0, 0, 0))

    # 背景：深色圆角方块 + 轻微纵向渐变
    bg = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    grad = Image.new("RGBA", (s, s), (0, 0, 0, 255))
    gd = ImageDraw.Draw(grad)
    for y in range(s):
        t = y / max(1, s - 1)
        r = int(24 + (13 - 24) * t)
        g = int(33 + (18 - 33) * t)
        b = int(46 + (27 - 46) * t)
        gd.line([(0, y), (s, y)], fill=(r, g, b, 255))
    mask = _rounded_rect_mask(s, int(s * 0.22))
    bg.paste(grad, (0, 0), mask)

    # 左上角红色柔光
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gdr = ImageDraw.Draw(glow)
    gdr.ellipse((-int(s * 0.25), -int(s * 0.35), int(s * 0.75), int(s * 0.55)), fill=(229, 72, 77, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(int(s * 0.12)))
    glow.putalpha(Image.composite(glow.getchannel("A"), Image.new("L", (s, s), 0), mask))
    bg = Image.alpha_composite(bg, glow)

    # 三根 K 线（对应侧栏品牌图）
    d = ImageDraw.Draw(bg)
    unit = s / 40.0
    candles = [
        (4, 22, 6, 14, "#E5484D"),
        (14, 12, 6, 24, "#E5484D"),
        (24, 4, 6, 32, "#F06262"),
    ]
    for x, y, w, h, color in candles:
        x0, y0 = x * unit, y * unit
        d.rounded_rectangle((x0, y0, x0 + w * unit, y0 + h * unit), radius=unit * 1.5, fill=color)
        # 中间白色灯芯
        wx = x0 + w * unit * 0.375
        ww = w * unit * 0.25
        d.rectangle((wx, y0 + 4 * unit, wx + ww, y0 + (h - 4) * unit), fill=(255, 255, 255, 215))

    # 底部一条细红横线，呼应 A 股红涨
    d.rounded_rectangle(
        (int(s * 0.12), int(s * 0.845), int(s * 0.88), int(s * 0.875)),
        radius=int(s * 0.015),
        fill=(229, 72, 77, 80),
    )

    icon = bg.resize((SIZE, SIZE), Image.LANCZOS)
    return icon


def build_icns(png: Path) -> Path:
    iconset = HERE / "icon.iconset"
    if iconset.exists():
        shutil.rmtree(iconset)
    iconset.mkdir(parents=True)
    img = Image.open(png).convert("RGBA")
    specs = [
        (16, "icon_16x16.png"),
        (32, "icon_16x16@2x.png"),
        (32, "icon_32x32.png"),
        (64, "icon_32x32@2x.png"),
        (128, "icon_128x128.png"),
        (256, "icon_128x128@2x.png"),
        (256, "icon_256x256.png"),
        (512, "icon_256x256@2x.png"),
        (512, "icon_512x512.png"),
        (1024, "icon_512x512@2x.png"),
    ]
    for size, name in specs:
        img.resize((size, size), Image.LANCZOS).save(iconset / name)
    out = HERE / "icon.icns"
    if sys.platform == "darwin" and shutil.which("iconutil"):
        subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(out)], check=True)
    shutil.rmtree(iconset, ignore_errors=True)
    return out


def build_ico(png: Path) -> Path:
    img = Image.open(png).convert("RGBA")
    out = HERE / "icon.ico"
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    img.save(out, format="ICO", sizes=sizes)
    return out


def main() -> None:
    icon = render_icon()
    png = HERE / "icon.png"
    icon.save(png)
    print("wrote", png)
    if sys.platform == "darwin":
        print("wrote", build_icns(png))
    print("wrote", build_ico(png))


if __name__ == "__main__":
    main()
