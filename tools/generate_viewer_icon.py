"""Generate RSA Viewer Windows .ico (document + lock), multi-size."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

SIZES = (16, 32, 48, 256)
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "rsa_viewer.ico"

# Navy plate, white note, amber lock — readable at 16px.
BG = (27, 58, 92, 255)
DOC = (245, 248, 252, 255)
DOC_LINE = (170, 188, 208, 255)
FOLD = (210, 222, 235, 255)
LOCK_BODY = (232, 168, 56, 255)
LOCK_SHACKLE = (245, 210, 120, 255)
LOCK_KEYHOLE = (90, 55, 10, 255)


def _draw_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size

    pad = max(1, s // 16)
    radius = max(2, s // 6)
    d.rounded_rectangle(
        [pad, pad, s - 1 - pad, s - 1 - pad],
        radius=radius,
        fill=BG,
    )

    left = s * 0.18
    top = s * 0.14
    right = s * 0.72
    bottom = s * 0.82
    fold = max(2, int(s * 0.14))
    d.polygon(
        [
            (left, top),
            (right - fold, top),
            (right, top + fold),
            (right, bottom),
            (left, bottom),
        ],
        fill=DOC,
    )
    d.polygon(
        [
            (right - fold, top),
            (right, top + fold),
            (right - fold, top + fold),
        ],
        fill=FOLD,
    )

    if s >= 24:
        line_left = left + s * 0.08
        line_right = right - s * 0.12
        y0 = top + s * 0.28
        gap = s * 0.11
        thickness = max(1, s // 32)
        for i in range(3):
            y = y0 + i * gap
            if y + thickness >= bottom - s * 0.18:
                break
            d.rectangle(
                [line_left, y, line_right - (i * s * 0.06), y + thickness],
                fill=DOC_LINE,
            )
    elif s >= 16:
        y = top + s * 0.42
        d.rectangle(
            [left + s * 0.1, y, right - s * 0.2, y + max(1, s // 16)],
            fill=DOC_LINE,
        )

    lx = s * 0.48
    ly = s * 0.48
    lw = s * 0.38
    lh = s * 0.36
    body_top = ly + lh * 0.32
    body_left = lx + lw * 0.12
    body_right = lx + lw * 0.88
    body_bottom = ly + lh * 0.95
    shackle_w = max(1, int(s * 0.07))
    cx = (body_left + body_right) / 2
    shackle_inner_r = (body_right - body_left) * 0.28
    shackle_outer_r = shackle_inner_r + shackle_w
    arc_box = [
        cx - shackle_outer_r,
        ly + lh * 0.02,
        cx + shackle_outer_r,
        body_top + shackle_outer_r * 0.35,
    ]
    d.arc(arc_box, start=200, end=340, fill=LOCK_SHACKLE, width=shackle_w)
    br = max(1, int(s * 0.06))
    d.rounded_rectangle(
        [body_left, body_top, body_right, body_bottom],
        radius=br,
        fill=LOCK_BODY,
    )
    kh_cx = cx
    kh_cy = body_top + (body_bottom - body_top) * 0.38
    kr = max(1, int(s * 0.045))
    d.ellipse([kh_cx - kr, kh_cy - kr, kh_cx + kr, kh_cy + kr], fill=LOCK_KEYHOLE)
    stem_w = max(1, int(s * 0.04))
    d.rectangle(
        [
            kh_cx - stem_w / 2,
            kh_cy,
            kh_cx + stem_w / 2,
            body_bottom - (body_bottom - body_top) * 0.18,
        ],
        fill=LOCK_KEYHOLE,
    )

    return img


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    # Draw each size separately so 16px stays chunky/readable.
    # Pillow ICO writer keeps multiple frames when the largest image is first.
    frames = [_draw_icon(sz) for sz in sorted(SIZES, reverse=True)]
    frames[0].save(OUT, format="ICO", append_images=frames[1:])
    print(f"Wrote {OUT}")
    with Image.open(OUT) as ico:
        sizes = sorted(ico.ico.sizes()) if hasattr(ico, "ico") else []
        print("ICO sizes:", sizes)
        missing = set((s, s) for s in SIZES) - set(sizes)
        if missing:
            raise SystemExit(f"ICO missing sizes: {sorted(missing)}")


if __name__ == "__main__":
    main()
