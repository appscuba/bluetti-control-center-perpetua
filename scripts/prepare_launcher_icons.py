#!/usr/bin/env python3
"""Prepare Bluetti Control launcher assets from the supplied HD icon.

The adaptive foreground is centered so its visible alpha bounds remain inside
60% of the square canvas, leaving margin within Android's central safe zone.
Requires Pillow; the build itself consumes the generated static PNG/XML assets.
"""
from __future__ import annotations

import argparse
import statistics
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "assets/icon-source/BluettiControl-icon-HD.jpg"
DEFAULT_OUTPUT = ROOT / "assets/launcher-icon"
SAFE_VISIBLE_FRACTION = 0.58
# The supplied square image includes faint rounded-frame accents outside the
# battery symbol. Restrict the foreground to the central artwork before sizing.
ART_CLIP_BOXES = ((0.24, 0.30, 0.76, 0.70), (0.30, 0.69, 0.50, 0.78))


def background_color(image: Image.Image) -> tuple[int, int, int]:
    """Sample the dark, unobstructed top band for a matching launcher backdrop."""
    image = image.convert("RGB")
    width, height = image.size
    pixels = image.load()
    samples: list[tuple[int, int, int]] = []
    for y in range(max(0, int(height * 0.06)), max(1, int(height * 0.20)), 2):
        for x in range(int(width * 0.12), max(int(width * 0.12) + 1, int(width * 0.88)), 2):
            color = pixels[x, y]
            if max(color) < 120:
                samples.append(color)
    if not samples:
        return (8, 17, 31)
    return tuple(int(statistics.median(channel)) for channel in zip(*samples))


def make_foreground(source: Image.Image, bg: tuple[int, int, int]) -> Image.Image:
    """Keep the colorful mark; remove dark field and white rounded-corner matte."""
    rgb = source.convert("RGB")
    bg_r, bg_g, bg_b = bg
    alpha_values: list[int] = []
    rgb_values = list(rgb.getdata())
    for red, green, blue in rgb_values:
        darkest = min(red, green, blue)
        brightest = max(red, green, blue)
        # The uploaded artwork has a white outer matte and a very dark navy field.
        if darkest >= 240 and brightest - darkest <= 24:
            alpha_values.append(0)
            continue
        distance_sq = (red - bg_r) ** 2 + (green - bg_g) ** 2 + (blue - bg_b) ** 2
        if distance_sq <= 22 ** 2:
            alpha_values.append(0)
        elif distance_sq >= 82 ** 2:
            alpha_values.append(255)
        else:
            alpha_values.append(int((distance_sq - 22 ** 2) * 255 / (82 ** 2 - 22 ** 2)))

    alpha = Image.new("L", rgb.size)
    alpha.putdata(alpha_values)
    width, height = rgb.size
    clip = Image.new("L", rgb.size, 0)
    for box in ART_CLIP_BOXES:
        region = Image.new("L", rgb.size, 0)
        draw = ImageDraw.Draw(region)
        draw.rectangle(
            (
                int(width * box[0]),
                int(height * box[1]),
                int(width * box[2]),
                int(height * box[3]),
            ),
            fill=255,
        )
        clip = ImageChops.lighter(clip, region)
    alpha = ImageChops.multiply(alpha, clip)
    bounds_mask = alpha.point(lambda value: 255 if value > 32 else 0)
    bounds = bounds_mask.getbbox()
    if bounds is None:
        raise SystemExit("La imagen HD no contiene una marca visible tras retirar el fondo")

    # Fill transparent RGB with the backdrop to avoid resampling fringes.
    pixels = list(rgb.getdata())
    final_alpha = list(alpha.getdata())
    rgb.putdata([bg if a == 0 else color for color, a in zip(pixels, final_alpha)])
    return Image.merge("RGBA", (*rgb.split(), alpha))


def fitted_art(art: Image.Image, canvas_size: int, bg: tuple[int, int, int]) -> Image.Image:
    """Place the mark so its visible content stays inside the safe-zone margin."""
    bounds = art.getchannel("A").point(lambda value: 255 if value > 32 else 0).getbbox()
    if bounds is None:
        raise SystemExit("No se pudo calcular la zona visible del icono")
    crop = art.crop(bounds)
    crop_scale = canvas_size * SAFE_VISIBLE_FRACTION / max(crop.size)
    drawn_width = max(1, round(crop.width * crop_scale))
    drawn_height = max(1, round(crop.height * crop_scale))
    resized = crop.resize((drawn_width, drawn_height), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (canvas_size, canvas_size), (*bg, 0))
    # Center the visible mark itself, not the original image's matte/frame.
    canvas.alpha_composite(resized, ((canvas_size - drawn_width) // 2, (canvas_size - drawn_height) // 2))
    return canvas


def render_full_icon(art: Image.Image, size: int, bg: tuple[int, int, int]) -> Image.Image:
    background = Image.new("RGBA", (size, size), (*bg, 255))
    background.alpha_composite(fitted_art(art, size, bg))
    return background.convert("RGB")


def write_background_xml(path: Path, bg: tuple[int, int, int]) -> None:
    color = "#" + "".join(f"{component:02x}" for component in bg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<shape android:shape="rectangle" xmlns:android="http://schemas.android.com/apk/res/android">\n'
        f'    <solid android:color="{color}" />\n'
        '</shape>\n',
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    with Image.open(args.source) as opened:
        source = ImageOps.exif_transpose(opened).convert("RGB")
    if source.width != source.height:
        side = min(source.size)
        left = (source.width - side) // 2
        top = (source.height - side) // 2
        source = source.crop((left, top, left + side, top + side))

    bg = background_color(source)
    art = make_foreground(source, bg)
    output = args.output

    write_background_xml(output / "res/drawable/ic_launcher_background.xml", bg)
    icon_sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    foreground_sizes = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}

    for density, size in icon_sizes.items():
        folder = output / f"res/mipmap-{density}"
        folder.mkdir(parents=True, exist_ok=True)
        full = render_full_icon(art, size, bg)
        full.save(folder / "ic_launcher.png", format="PNG", optimize=True)
        full.save(folder / "ic_launcher_round.png", format="PNG", optimize=True)

    for density, size in foreground_sizes.items():
        folder = output / f"res/mipmap-{density}"
        folder.mkdir(parents=True, exist_ok=True)
        foreground = fitted_art(art, size, bg)
        foreground.save(folder / "ic_launcher_foreground.png", format="PNG", optimize=True)
        monochrome = Image.new("RGBA", foreground.size, (255, 255, 255, 0))
        monochrome.putalpha(foreground.getchannel("A"))
        monochrome.save(folder / "ic_launcher_monochrome.png", format="PNG", optimize=True)

    web_folder = output / "assets/web"
    web_folder.mkdir(parents=True, exist_ok=True)
    render_full_icon(art, 192, bg).save(web_folder / "icon-192.png", format="PNG", optimize=True)
    render_full_icon(art, 512, bg).save(web_folder / "icon-512.png", format="PNG", optimize=True)
    render_full_icon(art, 432, bg).save(output / "assets/app_icon.png", format="PNG", optimize=True)

    visible = art.getchannel("A").point(lambda value: 255 if value > 32 else 0).getbbox()
    fraction = max(visible[2] - visible[0], visible[3] - visible[1]) / max(art.size)
    print(
        f"Recursos generados en {output}; fondo #{bg[0]:02x}{bg[1]:02x}{bg[2]:02x}; "
        f"marca fuente {fraction:.1%}; recursos adaptativos centrados en un máximo de {SAFE_VISIBLE_FRACTION:.0%} del lienzo."
    )


if __name__ == "__main__":
    main()
