#!/usr/bin/env python3
"""Astral Age Sprint — procedural 80s New Age space-magic video generator.

Everything in the video is produced by this program alone: nebula skies,
stars, a hooded traveller, glowing sigils, a chrome portal and floating
crystals are all drawn with numpy + PIL, and the synth-pad soundtrack is
synthesised with numpy. No external assets, no generative models, no
borrowed footage, music or characters.

Output: video.mp4 — 60 s, 1080x1920 vertical, H.264 + AAC.
Rendering is deterministic: fixed RNG seed, single-threaded x264, fixed
ffmpeg metadata, so two runs produce a byte-identical file.

Usage: python3 generate_video.py
"""

import math
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 540, 960            # render resolution; ffmpeg upscales to 1080x1920
FPS = 24
SECONDS = 60
FRAMES = FPS * SECONDS
SHOT_SECONDS = 12
SHOT_FRAMES = FPS * SHOT_SECONDS
SEED = 20261207

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO_PATH = os.path.join(HERE, "video.mp4")
AUDIO_PATH = os.path.join(HERE, "audio.wav")

rng = np.random.default_rng(SEED)

# ---------------------------------------------------------------- helpers

def lerp(a, b, t):
    return a + (b - a) * t


def clamp255(arr):
    return np.clip(arr, 0, 255).astype(np.uint8)


def vertical_gradient(top, bottom, height=H, width=W):
    """Smooth vertical gradient, shape (H, W, 3) float."""
    t = np.linspace(0, 1, height)[:, None, None]
    top = np.array(top, dtype=float)[None, None, :]
    bottom = np.array(bottom, dtype=float)[None, None, :]
    grad = top + (bottom - top) * t
    return np.repeat(grad, width, axis=1)


def add_blob(img, cx, cy, sigma, color, strength):
    """Add a soft radial glow blob to a float RGB image."""
    yy, xx = np.mgrid[0:H, 0:W]
    d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (2.0 * sigma * sigma)
    glow = np.exp(-d2) * strength
    for c in range(3):
        img[:, :, c] += glow * color[c]
    return img


def make_fog(seed):
    """Soft horizontal fog band, small res, upscaled with blur."""
    r = np.random.default_rng(seed)
    small = r.random((48, 27)).astype(float)
    fog = np.array(Image.fromarray((small * 255).astype(np.uint8)).resize(
        (W, H), Image.BICUBIC), dtype=float) / 255.0
    fog = np.array(Image.fromarray(fog.astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(6)), dtype=float) / 255.0
    return fog


# ---------------------------------------------------------------- skies

# (top, horizon, blobs[(cx, cy, sigma, rgb, strength)], fog tint)
SHOT_SKIES = [
    # Shot 1 — nebula dusk: violet sky, magenta clouds, orange horizon.
    ((22, 8, 54), (255, 122, 24),
     [(120, 220, 180, (168, 60, 200), 0.85), (430, 300, 220, (255, 46, 136), 0.7),
      (300, 120, 260, (90, 40, 180), 0.8), (480, 620, 200, (255, 122, 24), 0.9),
      (60, 560, 160, (255, 80, 120), 0.55), (270, 700, 240, (255, 150, 60), 0.5)],
     (200, 120, 255)),
    # Shot 2 — darker ritual ground, deep violet + gold horizon.
    ((10, 4, 32), (120, 40, 90),
     [(270, 180, 240, (70, 30, 140), 0.9), (80, 420, 200, (255, 46, 136), 0.5),
      (470, 480, 180, (255, 180, 60), 0.55), (270, 760, 260, (255, 120, 40), 0.45)],
     (150, 90, 220)),
    # Shot 3 — portal night: indigo + hot magenta core glow.
    ((18, 6, 46), (255, 46, 136),
     [(270, 300, 260, (120, 50, 220), 0.9), (90, 700, 220, (255, 46, 136), 0.7),
      (470, 720, 220, (34, 211, 238), 0.6), (270, 120, 200, (60, 30, 160), 0.8)],
     (255, 80, 180)),
    # Shot 4 — crystal heights: blue-violet airbrush, pink/cyan light.
    ((24, 10, 60), (60, 40, 120),
     [(140, 260, 220, (255, 122, 217), 0.75), (420, 200, 220, (34, 211, 238), 0.7),
      (270, 500, 280, (140, 80, 240), 0.8), (100, 700, 200, (255, 122, 217), 0.5),
      (460, 760, 200, (34, 211, 238), 0.5)],
     (180, 160, 255)),
    # Shot 5 — return home: blue-violet dawn, pink horizon, like shot 1.
    ((16, 10, 58), (255, 110, 90),
     [(400, 200, 220, (168, 60, 200), 0.8), (120, 320, 200, (255, 46, 136), 0.65),
      (270, 120, 260, (60, 60, 200), 0.85), (270, 680, 260, (255, 140, 80), 0.55),
      (500, 560, 180, (34, 211, 238), 0.45), (60, 640, 160, (255, 122, 217), 0.5)],
     (200, 130, 255)),
]

SKIES = []
STARS = []
for si, (top, horizon, blobs, _fog_tint) in enumerate(SHOT_SKIES):
    sky = vertical_gradient(top, horizon)
    for (cx, cy, sigma, color, strength) in blobs:
        sky = add_blob(sky, cx, cy, sigma, color, strength)
    SKIES.append(sky)
    r = np.random.default_rng(SEED + 100 + si)
    n = 260
    stars = {
        "x": r.uniform(0, W, n),
        "y": r.uniform(0, H * 0.72, n),
        "r": r.uniform(0.6, 2.4, n),
        "phase": r.uniform(0, 2 * math.pi, n),
        "freq": r.uniform(0.4, 2.2, n),
        "base": r.uniform(0.35, 1.0, n),
        "warm": r.random(n) < 0.3,
    }
    STARS.append(stars)

FOGS = [make_fog(SEED + 7), make_fog(SEED + 8)]

# Soft vignette, precomputed once.
_yy, _xx = np.mgrid[0:H, 0:W]
_dist = np.sqrt((( _xx - W / 2) / (W * 0.62)) ** 2 + ((_yy - H / 2) / (H * 0.62)) ** 2)
VIGNETTE = np.clip(1.0 - 0.32 * np.clip(_dist - 0.55, 0, None) ** 1.5, 0.55, 1.0)
VIGNETTE = VIGNETTE[:, :, None]

GROUND_Y = int(H * 0.74)


def draw_ground(img, t, glow_color, glow_strength=0.5):
    """Dark reflective ground band with a horizon glow line."""
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, GROUND_Y, W, H], fill=(8, 4, 20, 255))
    # Faint star reflections shimmering on the dark ground.
    gr = np.random.default_rng(SEED + 31)
    for _ in range(46):
        gx = gr.uniform(0, W)
        gy = gr.uniform(GROUND_Y + 14, H - 10)
        ga = int(gr.uniform(30, 110))
        grr = gr.uniform(0.8, 2.0)
        d.ellipse([gx - grr, gy - grr, gx + grr, gy + grr],
                  fill=(200, 220, 255, ga))
    pulse = 0.75 + 0.25 * math.sin(t * 1.4)
    for k in range(6, 0, -1):
        a = int(26 * pulse * glow_strength * (7 - k) / 6)
        d.line([(0, GROUND_Y + k), (W, GROUND_Y + k)],
               fill=glow_color + (a,), width=3)
    d.line([(0, GROUND_Y), (W, GROUND_Y)], fill=glow_color + (200,), width=2)


def draw_traveller(d, cx, base_y, scale, t, staff_raise=0.0, facing=1,
                   robe=(26, 10, 48), rim=(255, 122, 217)):
    """The hooded traveller: robe, pointed hood, glowing eyes, lit staff.

    An original silhouette character, drawn from polygons — no reference
    art. `staff_raise` 0..1 lifts the staff arm; `facing` 1/-1 flips him.
    """
    s = scale
    sway = math.sin(t * 0.9) * 4 * s
    # Robe: flared cloak from shoulders to the ground.
    robe_pts = [
        (cx - 52 * s + sway, base_y - 300 * s),
        (cx + 52 * s + sway, base_y - 300 * s),
        (cx + 95 * s, base_y),
        (cx - 95 * s, base_y),
    ]
    d.polygon(robe_pts, fill=robe + (255,))
    # Robe fold shading.
    d.polygon([(cx - 20 * s + sway, base_y - 296 * s),
               (cx + 8 * s + sway, base_y - 296 * s),
               (cx + 30 * s, base_y - 4 * s),
               (cx - 34 * s, base_y - 4 * s)],
              fill=(38, 16, 66, 255))
    # Rim light along the robe edges (airbrush glow).
    d.line([(cx - 52 * s + sway, base_y - 300 * s), (cx - 95 * s, base_y)],
           fill=rim + (220,), width=max(2, int(4 * s)))
    d.line([(cx + 52 * s + sway, base_y - 300 * s), (cx + 95 * s, base_y)],
           fill=(34, 211, 238, 200), width=max(2, int(3 * s)))
    # Hood: pointed cowl over a dark face.
    hood_cx = cx + sway
    hood_cy = base_y - 330 * s
    d.ellipse([hood_cx - 46 * s, hood_cy - 42 * s,
               hood_cx + 46 * s, hood_cy + 46 * s], fill=robe + (255,))
    d.polygon([(hood_cx - 40 * s, hood_cy - 20 * s),
               (hood_cx + 6 * s, hood_cy - 78 * s),
               (hood_cx + 42 * s, hood_cy - 14 * s)],
              fill=robe + (255,))
    # Face shadow + two glowing eyes.
    d.ellipse([hood_cx - 28 * s, hood_cy - 26 * s,
               hood_cx + 28 * s, hood_cy + 30 * s], fill=(6, 2, 14, 255))
    eye_y = hood_cy + 2 * s
    for ex in (-11, 11):
        exx = hood_cx + ex * s * facing
        d.ellipse([exx - 4 * s, eye_y - 4 * s, exx + 4 * s, eye_y + 4 * s],
                  fill=(120, 240, 255, 255))
        d.ellipse([exx - 8 * s, eye_y - 8 * s, exx + 8 * s, eye_y + 8 * s],
                  outline=(34, 211, 238, 140), width=2)
    # Belt sash with a small glowing buckle.
    belt_y = base_y - 150 * s
    d.line([(cx - 62 * s + sway, belt_y), (cx + 62 * s + sway, belt_y)],
           fill=(255, 209, 102, 230), width=max(2, int(6 * s)))
    d.ellipse([cx - 9 * s + sway, belt_y - 9 * s,
               cx + 9 * s + sway, belt_y + 9 * s],
              fill=(255, 240, 170, 255))
    # Staff in the right hand, raised by `staff_raise`.
    hand_x = cx + (58 * s) * facing + sway
    hand_y = base_y - 210 * s - staff_raise * 70 * s
    staff_top_x = hand_x + 26 * s * facing
    staff_top_y = hand_y - 190 * s - staff_raise * 40 * s
    d.line([(hand_x, hand_y + 150 * s), (staff_top_x, staff_top_y)],
           fill=(70, 40, 90, 255), width=max(3, int(7 * s)))
    d.line([(hand_x, hand_y + 150 * s), (staff_top_x, staff_top_y)],
           fill=(255, 209, 102, 160), width=2)
    # Staff orb + halo.
    for k in range(5, 0, -1):
        rr = (10 + k * 7) * s
        a = int(46 * (6 - k))
        d.ellipse([staff_top_x - rr, staff_top_y - rr,
                   staff_top_x + rr, staff_top_y + rr],
                  fill=(255, 220, 130, a))
    d.ellipse([staff_top_x - 11 * s, staff_top_y - 11 * s,
               staff_top_x + 11 * s, staff_top_y + 11 * s],
              fill=(255, 246, 200, 255))
    return (staff_top_x, staff_top_y)


def make_sigil_layer():
    """Original geometric rune sigil: concentric rings, ticks, inner star."""
    size = 460
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = size // 2
    d.ellipse([14, 14, size - 14, size - 14], outline=(34, 211, 238, 230), width=5)
    d.ellipse([34, 34, size - 34, size - 34], outline=(255, 209, 102, 220), width=3)
    for i in range(24):
        a = 2 * math.pi * i / 24
        r0, r1 = c - 16, c - 46
        x0, y0 = c + r0 * math.cos(a), c + r1 * math.sin(a)
        x1, y1 = c + r1 * math.cos(a), c + r1 * math.sin(a)
        d.line([(x0, y0), (x1, y1)], fill=(255, 209, 102, 200), width=3)
    # Inner eight-point star.
    pts = []
    for i in range(16):
        r = 150 if i % 2 == 0 else 62
        a = 2 * math.pi * i / 16 - math.pi / 2
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, outline=(255, 122, 217, 240), width=4)
    d.polygon(pts, fill=(255, 122, 217, 26))
    # Rune dashes around the inner ring.
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.26
        r0, r1 = 96, 122
        x0, y0 = c + r0 * math.cos(a), c + r0 * math.sin(a)
        x1, y1 = c + r1 * math.cos(a + 0.18), c + r1 * math.sin(a + 0.18)
        d.line([(x0, y0), (x1, y1)], fill=(34, 211, 238, 220), width=4)
    d.ellipse([c - 26, c - 26, c + 26, c + 26], outline=(255, 240, 170, 255), width=4)
    return layer


SIGIL = make_sigil_layer()
SIGIL_GLOW = SIGIL.filter(ImageFilter.GaussianBlur(10))


def draw_portal(d, cx, cy, t, progress):
    """Chrome/neon geometric portal: rotating triangle + square rings."""
    # Bright core.
    core_r = 150 + 40 * math.sin(t * 1.1)
    for k in range(6, 0, -1):
        rr = core_r + k * 22
        a = int(30 * (7 - k))
        d.ellipse([cx - rr, cy - rr * 1.25, cx + rr, cy + rr * 1.25],
                  fill=(255, 122, 217, a))
    d.ellipse([cx - core_r, cy - core_r * 1.25,
               cx + core_r, cy + core_r * 1.25],
              fill=(255, 235, 250, 235))
    # Rotating triangle ring (chrome white + neon cyan).
    for sides, radius, speed, color, width in [
            (3, 205, 0.35, (240, 250, 255, 255), 7),
            (4, 255, -0.22, (34, 211, 238, 230), 6),
            (3, 300, 0.15, (255, 122, 217, 200), 5)]:
        pts = []
        for i in range(sides):
            a = 2 * math.pi * i / sides + t * speed - math.pi / 2
            pts.append((cx + radius * math.cos(a), cy + radius * 1.25 * math.sin(a)))
        d.polygon(pts, outline=color, width=width)
    # Small orbiting sparks.
    for i in range(10):
        a = t * 0.8 + 2 * math.pi * i / 10
        x = cx + 330 * math.cos(a)
        y = cy + 330 * 1.15 * math.sin(a)
        r = 5 + 3 * math.sin(t * 3 + i)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 240, 170, 230))


CRYSTALS = []
_cr = np.random.default_rng(SEED + 55)
for _ in range(9):
    CRYSTALS.append({
        "x": _cr.uniform(40, W - 40),
        "y": _cr.uniform(120, H - 260),
        "w": _cr.uniform(34, 78),
        "h": _cr.uniform(120, 300),
        "phase": _cr.uniform(0, 2 * math.pi),
        "speed": _cr.uniform(0.3, 0.9),
        "pink": bool(_cr.integers(0, 2)),
    })


def draw_crystal(d, cr, t):
    bob = 14 * math.sin(t * cr["speed"] + cr["phase"])
    x, y, w, h = cr["x"], cr["y"] + bob, cr["w"], cr["h"]
    top = (255, 122, 217) if cr["pink"] else (34, 211, 238)
    base = (120, 40, 160) if cr["pink"] else (30, 90, 160)
    # Glow halo.
    d.polygon([(x, y - h / 2 - 14), (x + w / 2 + 12, y), (x, y + h / 2 + 14),
               (x - w / 2 - 12, y)], fill=top + (40,))
    # Body: two facets.
    d.polygon([(x, y - h / 2), (x + w / 2, y), (x, y + h / 2), (x - w / 2, y)],
              fill=base + (255,))
    d.polygon([(x, y - h / 2), (x + w / 2, y), (x, y + h / 2)],
              fill=top + (200,))
    d.line([(x, y - h / 2), (x, y + h / 2)], fill=(255, 255, 255, 220), width=3)
    d.line([(x, y - h / 2), (x + w / 2, y)], fill=(255, 255, 255, 160), width=2)


def draw_beams(d, t, colors):
    """Soft airbrush light beams from the top corners."""
    for i, col in enumerate(colors):
        x0 = 60 + i * 210
        sway = 30 * math.sin(t * 0.5 + i * 1.7)
        d.polygon([(x0 + sway, -10), (x0 + 90 + sway, -10),
                   (x0 + 240, H), (x0 + 90, H)], fill=col + (6,))


# ---------------------------------------------------------------- frames

def render_frame(f):
    shot = min(f // SHOT_FRAMES, 4)
    local = f % SHOT_FRAMES
    t = f / FPS
    lt = local / FPS
    prog = local / SHOT_FRAMES

    base = SKIES[shot].copy()
    # Slow breathing pulse of the whole sky.
    pulse = 1.0 + 0.03 * math.sin(t * 0.8 + shot)
    base *= pulse
    # Drifting fog, two layers moving opposite ways.
    for fog, speed, tint, alpha in [
            (FOGS[0], 6, (200, 120, 255), 0.10),
            (FOGS[1], -4, (255, 150, 90), 0.07)]:
        shift = int(t * speed) % W
        layer = np.roll(fog, shift, axis=1)
        for c in range(3):
            base[:, :, c] += layer * tint[c] * alpha
    # Horizon glow band.
    base[GROUND_Y - 40:GROUND_Y + 10, :, :] += 18 * (0.8 + 0.2 * math.sin(t))

    img = Image.fromarray(clamp255(base)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")

    # Twinkling stars.
    st = STARS[shot]
    bright = st["base"] * (0.55 + 0.45 * np.sin(2 * math.pi * st["freq"] * t + st["phase"]))
    for x, y, r, b, warm in zip(st["x"], st["y"], st["r"], bright, st["warm"]):
        col = (255, 220, 170) if warm else (200, 230, 255)
        v = int(255 * min(1.0, b))
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (v,))
        if r > 1.9 and b > 0.85:
            d.line([(x - r * 3, y), (x + r * 3, y)], fill=col + (120,), width=1)
            d.line([(x, y - r * 3), (x, y + r * 3)], fill=col + (120,), width=1)

    draw_beams(d, t, [(255, 122, 217), (34, 211, 238)])

    if shot == 0:
        # Shot 1: traveller under the nebula, slow push-in.
        draw_ground(img, t, (255, 122, 24))
        scale = 0.92 + 0.10 * prog
        draw_traveller(d, W // 2, int(H * 0.94), scale, t)
        # Shooting star every ~4 s.
        if int(t) % 4 == 2 and (t % 1) < 0.7:
            p = (t % 1) / 0.7
            x0, y0 = 90 + p * 300, 140 + p * 120
            d.line([(x0, y0), (x0 - 70, y0 - 26)], fill=(255, 255, 255, 220), width=3)
    elif shot == 1:
        # Shot 2: the sigil ignites; traveller raises the staff.
        draw_ground(img, t, (34, 211, 238))
        angle = lt * 9.0  # slow rotation
        sig = SIGIL.rotate(angle, resample=Image.BICUBIC, center=(230, 230))
        glow = SIGIL_GLOW.rotate(angle, resample=Image.BICUBIC, center=(230, 230))
        ignite = min(1.0, lt / 2.5)
        glow_a = glow.copy()
        glow_a.putalpha(glow.split()[3].point(lambda v: int(v * ignite * (0.75 + 0.25 * math.sin(t * 2.2)))))
        img.alpha_composite(glow_a, (W // 2 - 230, GROUND_Y - 190))
        sig_a = sig.copy()
        sig_a.putalpha(sig.split()[3].point(lambda v: int(v * ignite)))
        img.alpha_composite(sig_a, (W // 2 - 230, GROUND_Y - 190))
        raise_amt = min(1.0, lt / 4.0)
        draw_traveller(d, W // 2, int(H * 0.60), 0.62, t, staff_raise=raise_amt)
        # Light rising from the sigil to the staff orb.
        if ignite > 0.5:
            d.line([(W // 2, GROUND_Y - 40), (W // 2 + 40, int(H * 0.60) - 330)],
                   fill=(255, 240, 170, int(120 * ignite)), width=4)
    elif shot == 2:
        # Shot 3: chrome portal opens; traveller steps through.
        draw_ground(img, t, (255, 46, 136))
        portal_cy = int(H * 0.44)
        open_amt = min(1.0, lt / 3.0)
        # The traveller walks toward the portal and fades into it.
        walk = min(1.0, lt / 8.0)
        trav_y = int(H * 0.94) - walk * int(H * 0.30)
        trav_scale = 0.92 - walk * 0.35
        trav_alpha = 1.0 - max(0.0, (walk - 0.85) / 0.15) * 0.85
        # Portal drawn behind the traveller, growing as it opens.
        draw_portal(d, W // 2, portal_cy, t, prog)
        if trav_alpha > 0.05:
            tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            td = ImageDraw.Draw(tmp)
            draw_traveller(td, W // 2, trav_y, trav_scale, t)
            tmp.putalpha(tmp.split()[3].point(lambda v: int(v * trav_alpha)))
            img.alpha_composite(tmp)
        # Colour wash as the portal swallows the scene.
        wash = Image.new("RGBA", (W, H), (255, 46, 136, int(26 * open_amt * (0.5 + 0.5 * math.sin(t * 1.5)))))
        img.alpha_composite(wash)
    elif shot == 3:
        # Shot 4: crystal ascent — traveller floats up among crystals.
        for cr in CRYSTALS:
            draw_crystal(d, cr, t)
        rise = prog * 120
        draw_traveller(d, W // 2 + int(20 * math.sin(t * 0.6)), int(H * 0.86) - int(rise),
                       0.72, t, staff_raise=0.6)
        # Rising light motes.
        for i in range(14):
            mx = (60 + i * 36 + 8 * math.sin(t + i)) % W
            my = (H - ((t * 26 + i * 67) % (H * 0.8))) 
            d.ellipse([mx - 3, my - 3, mx + 3, my + 3], fill=(255, 240, 170, 170))
    else:
        # Shot 5: home again — traveller faces the viewer, sigil in the sky.
        draw_ground(img, t, (255, 110, 90))
        small = SIGIL.resize((150, 150), Image.LANCZOS)
        small = small.rotate(lt * 6.0, resample=Image.BICUBIC, center=(75, 75))
        glow_s = small.filter(ImageFilter.GaussianBlur(8))
        img.alpha_composite(glow_s, (W // 2 - 75, 120))
        img.alpha_composite(small, (W // 2 - 75, 120))
        draw_traveller(d, W // 2, int(H * 0.94), 0.95, t, facing=1)
        # Gentle farewell sparkle around the staff orb.
        for i in range(8):
            a = t * 1.2 + 2 * math.pi * i / 8
            x = W // 2 + 84 + 26 * math.cos(a)
            y = int(H * 0.94) - 520 + 26 * math.sin(a)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 240, 170, 200))

    # Vignette + gentle camera zoom within the shot.
    arr = np.asarray(img.convert("RGB")).astype(float) * VIGNETTE
    frame = Image.fromarray(clamp255(arr))
    zoom = 1.0 + 0.055 * prog
    zw, zh = int(W * zoom), int(H * zoom)
    frame = frame.resize((zw, zh), Image.LANCZOS)
    left, top = (zw - W) // 2, (zh - H) // 2
    return frame.crop((left, top, left + W, top + H))


# ---------------------------------------------------------------- audio

# One chord per shot (Hz): slow synth pads, A-minor-flavoured progression.
CHORDS = [
    [110.00, 164.81, 196.00, 246.94, 329.63],   # Am9
    [87.31, 110.00, 130.81, 164.81, 196.00],   # Fmaj7
    [130.81, 164.81, 196.00, 246.94, 329.63],  # Cmaj7
    [98.00, 123.47, 146.83, 185.00, 246.94],   # G add9
    [110.00, 164.81, 196.00, 246.94, 329.63],  # Am9, home again
]


def make_audio(path):
    sr = 44100
    n = sr * SECONDS
    t = np.arange(n) / sr
    out = np.zeros(n)
    for shot, chord in enumerate(CHORDS):
        start = shot * SHOT_SECONDS * sr
        end = min(n, (shot + 1) * SHOT_SECONDS * sr)
        seg_t = t[start:end] - shot * SHOT_SECONDS
        seg = np.zeros(end - start)
        # Pad: detuned sine pairs per chord tone, slow attack.
        for freq in chord:
            for det in (-1.5, 1.5):
                seg += 0.16 * np.sin(2 * math.pi * (freq + det * 0.02) * seg_t)
            # Shimmer an octave + a fifth above.
            seg += 0.05 * np.sin(2 * math.pi * freq * 4 * seg_t) * (
                0.5 + 0.5 * np.sin(2 * math.pi * 0.11 * seg_t))
        # Low drone.
        seg += 0.10 * np.sin(2 * math.pi * 55.0 * seg_t)
        seg += 0.06 * np.sin(2 * math.pi * 82.41 * seg_t)
        # Envelope: 1.5 s attack, 1.5 s release into the next chord.
        env = np.ones_like(seg)
        a = int(1.5 * sr)
        env[:a] = np.linspace(0, 1, a) ** 2
        env[-a:] = np.linspace(1, 0, a) ** 2
        out[start:end] += seg * env
    # Gentle stereo: right channel delayed a hair, both normalised.
    stereo = np.stack([out, np.roll(out, 220)], axis=1)
    peak = np.max(np.abs(stereo))
    stereo = (stereo / peak * 0.72 * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())
    return path


# ---------------------------------------------------------------- encode

def main():
    print("rendering frames ...", flush=True)
    with tempfile.TemporaryDirectory(prefix="astral-frames-") as tmp:
        pattern = os.path.join(tmp, "frame_%04d.png")
        for f in range(FRAMES):
            render_frame(f).save(pattern % (f + 1))
            if (f + 1) % 240 == 0:
                print(f"  {f + 1}/{FRAMES} frames", flush=True)
        print("synthesising audio ...", flush=True)
        make_audio(AUDIO_PATH)
        print("encoding video.mp4 ...", flush=True)
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-framerate", str(FPS), "-i", pattern,
            "-i", AUDIO_PATH,
            "-vf", "scale=1080:1920:flags=lanczos,unsharp=3:3:0.4:3:3:0.0",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-preset", "medium", "-crf", "20",
            "-threads", "1",
            "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact",
            "-metadata", "creation_time=2026-12-07T00:00:00Z",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", "-movflags", "+faststart",
            VIDEO_PATH,
        ]
        subprocess.run(cmd, check=True)
    print(VIDEO_PATH)


if __name__ == "__main__":
    main()
