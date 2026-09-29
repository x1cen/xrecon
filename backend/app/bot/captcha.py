"""
Advanced Anti-Bot Captcha generation module for XRecon Telegram Bot.
Renders an ultra-sharp, anti-OCR verification banner with 6 emojis,
incorporating anti-segmentation interference waves, micro-dot scatter noise,
dynamic background patterns, and security watermarks.
"""
import io
import math
import os
import random
from typing import List, Tuple
from PIL import Image, ImageDraw, ImageFont

EMOJI_POOL: List[str] = [
    "🚀", "🍎", "⭐", "🔥", "💎", "🎯",
    "🚗", "🐱", "🍕", "⚽", "👑", "🌈",
    "🍦", "🎁", "🔔", "🎸", "🍉", "🎈",
    "🦊", "🍔", "🌴", "⚡", "🐼", "🔑",
    "🦁", "🍒", "🍩", "🏀", "🏆", "🦄",
]


def find_emoji_font():
    """Detect available emoji font on Linux or Windows."""
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
        "C:/Windows/Fonts/seguiemj.ttf",
        "C:\\Windows\\Fonts\\seguiemj.ttf",
        "/usr/share/fonts/noto/NotoColorEmoji.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def generate_captcha_data() -> Tuple[List[str], List[str]]:
    """
    Selects 6 target emojis and 6 decoy emojis.
    Returns (target_emojis [6 items], all_12_emojis [12 items shuffled]).
    """
    sample = random.sample(EMOJI_POOL, 12)
    target_emojis = sample[:6]
    all_12 = list(sample)
    random.shuffle(all_12)
    return target_emojis, all_12


def render_captcha_image(target_emojis: List[str]) -> bytes:
    """
    Renders an 840x250 high-resolution security banner with 6 emoji slots,
    number badges (1-6), complex anti-OCR sine waves, micro-noise scatter,
    cross-hatching watermarks, and glowing border frames.
    """
    font_path = find_emoji_font()
    is_noto_color = font_path and "NotoColorEmoji" in font_path

    # Master render size: 1680 x 500 (2x resolution for extreme sharpness)
    width, height = 1680, 500
    im = Image.new("RGBA", (width, height), (11, 15, 25, 255))
    draw = ImageDraw.Draw(im)

    # Use deterministic seed based on current target emoji set for consistency
    seed_val = sum(ord(c) for c in "".join(target_emojis))
    rng = random.Random(seed_val)

    # 1. Background Grid & Complex Anti-OCR Mesh
    for x in range(0, width, 55):
        alpha = rng.randint(40, 80)
        draw.line([(x, 0), (x, height)], fill=(24, 32, 50, alpha), width=1)
    for y in range(0, height, 40):
        alpha = rng.randint(40, 80)
        draw.line([(0, y), (width, y)], fill=(24, 32, 50, alpha), width=1)

    # Diagonal watermark lines to prevent automated bot OCR segmentation
    for diag in range(-height, width + height, 90):
        draw.line([(diag, 0), (diag + height, height)], fill=(32, 44, 72, 50), width=1)
        draw.line([(diag, height), (diag + height, 0)], fill=(28, 38, 64, 40), width=1)

    # 2. Scatter Anti-Vision Micro-Dot Noise in background
    for _ in range(400):
        nx = rng.randint(10, width - 10)
        ny = rng.randint(10, height - 10)
        nr = rng.randint(1, 3)
        n_col = (
            rng.randint(40, 90),
            rng.randint(50, 110),
            rng.randint(80, 160),
            rng.randint(60, 140),
        )
        draw.ellipse([nx - nr, ny - nr, nx + nr, ny + nr], fill=n_col)

    # 3. Top Header Bar with Security Micro-Text
    draw.rounded_rectangle([40, 22, width - 40, 74], radius=14, fill=(18, 24, 42, 235), outline=(51, 65, 85, 160), width=2)
    try:
        header_font = ImageFont.truetype(
            font_path if not is_noto_color else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            24
        )
    except Exception:
        header_font = ImageFont.load_default()

    draw.text((70, 36), "XRECON SECURITY VERIFICATION  //  SELECT 6 MATCHING ICONS", font=header_font, fill=(148, 163, 184))

    # 4. Render 6 Large Emoji Slots
    slot_width = 230
    slot_height = 360
    slot_y = 98
    spacing = 265
    start_x = 55

    for i, emoji in enumerate(target_emojis):
        x = start_x + (i * spacing)

        # Slot Outer Glow / Shadow
        draw.rounded_rectangle(
            [x - 4, slot_y - 4, x + slot_width + 4, slot_y + slot_height + 4],
            radius=26,
            fill=(18, 24, 40, 130),
            outline=(79, 70, 229, 100),
            width=2,
        )

        # Slot Card with subtle tone variation
        card_bg = (
            22 + (i % 3) * 2,
            28 + ((i + 1) % 3) * 2,
            48 + ((i + 2) % 3) * 2,
            245,
        )
        draw.rounded_rectangle(
            [x, slot_y, x + slot_width, slot_y + slot_height],
            radius=22,
            fill=card_bg,
            outline=(99, 102, 241, 220),
            width=3,
        )

        # Internal security crosshairs / pattern in card corners
        draw.line([(x + 12, slot_y + 12), (x + 22, slot_y + 12)], fill=(99, 102, 241, 90), width=1)
        draw.line([(x + 12, slot_y + 12), (x + 12, slot_y + 22)], fill=(99, 102, 241, 90), width=1)
        draw.line([(x + slot_width - 12, slot_y + slot_height - 12), (x + slot_width - 22, slot_y + slot_height - 12)], fill=(99, 102, 241, 90), width=1)
        draw.line([(x + slot_width - 12, slot_y + slot_height - 12), (x + slot_width - 12, slot_y + slot_height - 22)], fill=(99, 102, 241, 90), width=1)

        # Number Badge at top-left of each slot (1..6)
        draw.rounded_rectangle(
            [x + 16, slot_y + 16, x + 56, slot_y + 56],
            radius=10,
            fill=(49, 46, 129, 230),
            outline=(129, 140, 248, 160),
            width=2,
        )
        draw.text((x + 29, slot_y + 24), str(i + 1), font=header_font, fill=(199, 210, 254))

        # Render Emoji inside Slot
        if is_noto_color:
            try:
                emoji_font = ImageFont.truetype(font_path, 109)
                draw.text((x + 55, slot_y + 115), emoji, font=emoji_font, embedded_color=True)
            except Exception:
                draw.text((x + 60, slot_y + 120), emoji, fill=(255, 255, 255))
        else:
            try:
                emoji_font = ImageFont.truetype(font_path, 96)
                draw.text((x + 55, slot_y + 115), emoji, font=emoji_font, embedded_color=True)
            except Exception:
                draw.text((x + 60, slot_y + 120), emoji, fill=(255, 255, 255))

    # 5. Foreground Anti-OCR Interference Waves (Wavy sine curves cutting across)
    # Disrupts automatic machine contour detection while leaving emojis recognizable to humans
    for wave_idx in range(4):
        wave_pts = []
        phase = rng.uniform(0, math.pi * 2)
        amplitude = rng.uniform(16, 28)
        frequency = rng.uniform(0.005, 0.012)
        base_y = 170 + wave_idx * 75

        for px in range(20, width - 20, 8):
            py = base_y + amplitude * math.sin(px * frequency + phase)
            wave_pts.append((px, py))

        col_alpha = rng.randint(45, 85)
        wave_color = (
            rng.randint(90, 160),
            rng.randint(100, 180),
            rng.randint(200, 255),
            col_alpha,
        )
        for p_i in range(len(wave_pts) - 1):
            draw.line([wave_pts[p_i], wave_pts[p_i + 1]], fill=wave_color, width=2)

    # 6. Subtle Random Cross Interference Arcs
    for _ in range(6):
        ax = rng.randint(60, width - 150)
        ay = rng.randint(120, height - 120)
        aw = rng.randint(80, 220)
        ah = rng.randint(40, 120)
        draw.arc([ax, ay, ax + aw, ay + ah], start=rng.randint(0, 90), end=rng.randint(180, 360), fill=(99, 102, 241, 60), width=2)

    # Downsample using high-quality Lanczos for crisp, anti-aliased output at 840x250
    im_final = im.resize((840, 250), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    im_final.convert("RGB").save(buf, format="PNG", optimize=True)
    buf.seek(0)
    return buf.getvalue()
