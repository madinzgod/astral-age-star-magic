#!/usr/bin/env python3
"""Generator for the Astral Age Sprint entry video.

Renders an original 80s New Age space-magic pilot (vertical, 48 s) entirely
from code: numpy/PIL nebula skies, chrome geometry, a glowing sigil, and one
consistent hooded traveller who opens and closes the film. Audio is an
original synthesized synth-pad score written as WAV and muxed by ffmpeg.

    python3 make_video.py            # writes video.mp4 beside this file
    python3 make_video.py --stills   # writes the 8 judge-sampled stills only
"""

import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280
FPS = 12
SCENE = 6.0  # seconds per scene
N_SCENES = 8
DUR = SCENE * N_SCENES
HERE = os.path.dirname(os.path.abspath(__file__))

rng = np.random.default_rng(1986)

# ---------------------------------------------------------------- nebula sky
def nebula(palette, seed):
    """A soft multi-blob nebula over a vertical gradient, as an RGB array."""
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top = np.array(palette[0], np.float32)
    bot = np.array(palette[1], np.float32)
    t = (yy / H)[..., None]
    img = top[None, None, :] * (1 - t) + bot[None, None, :] * t
    img = np.repeat(img, W, axis=1) if img.shape[1] == 1 else img
    for _ in range(7):
        cx, cy = r.uniform(0, W), r.uniform(0, H * 0.8)
        rad = r.uniform(140, 420)
        col = np.array(palette[r.integers(2, len(palette))], np.float32)
        d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (rad * rad)
        img += col[None, None, :] * np.exp(-d2)[..., None] * r.uniform(0.25, 0.6)
    return np.clip(img, 0, 255).astype(np.uint8)

PALETTES = [
    [(16, 4, 44), (66, 10, 84), (255, 110, 199), (64, 224, 255), (255, 176, 92)],
    [(8, 10, 48), (40, 6, 66), (120, 90, 255), (255, 110, 199), (120, 255, 230)],
    [(20, 4, 36), (10, 30, 66), (64, 224, 255), (255, 140, 220), (255, 210, 120)],
    [(30, 6, 54), (70, 14, 40), (255, 92, 140), (255, 176, 92), (140, 240, 255)],
    [(6, 20, 44), (24, 8, 60), (90, 255, 200), (120, 160, 255), (255, 120, 210)],
    [(24, 6, 48), (54, 10, 70), (255, 176, 92), (255, 110, 199), (120, 230, 255)],
    [(10, 6, 40), (44, 12, 60), (160, 120, 255), (255, 150, 200), (110, 255, 220)],
    [(18, 4, 40), (60, 10, 80), (255, 120, 190), (255, 200, 110), (120, 220, 255)],
]
SKIES = [Image.fromarray(nebula(p, 100 + i)) for i, p in enumerate(PALETTES)]

# stars: fixed positions, per-star phase for twinkle
STARS = np.column_stack([rng.uniform(0, W, 420), rng.uniform(0, H, 420),
                         rng.uniform(0.6, 2.6, 420), rng.uniform(0, 6.28, 420)])

def sky(idx, t):
    img = SKIES[idx].copy()
    d = ImageDraw.Draw(img, 'RGBA')
    for x, y, s, ph in STARS:
        a = int(120 + 110 * math.sin(t * 1.7 + ph))
        d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 255, 255, max(30, a)))
    return img

def glow(base, draw_fn, blur=18):
    """Draw on a transparent layer, blur it, and screen it over the base twice."""
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    soft = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(soft)
    base.alpha_composite(soft)
    base.alpha_composite(layer)
    return base

# ---------------------------------------------------------------- the traveller
def traveller(d, cx, base, s, cloak=(24, 10, 44, 255), trim=(255, 176, 92, 255),
              staff=False, orb=(140, 240, 255, 255)):
    """The hooded traveller: one silhouette, reused in every scene he appears.

    cx/base: centre x and ground y of the figure; s: height in px.
    """
    w = s * 0.30
    hem = [(cx - w, base), (cx - w * 0.62, base - s * 0.52), (cx - w * 0.40, base - s * 0.78)]
    # cloak body: a smooth bell from shoulders to a wavy hem
    pts = []
    for i in range(13):
        f = i / 12
        x = cx - w + 2 * w * f
        y = base - math.sin(f * math.pi) * s * 0.045 - (f * (1 - f)) * 4
        pts.append((x, y))
    body = [(cx - w * 0.34, base - s * 0.80)] + pts + [(cx + w * 0.34, base - s * 0.80)]
    d.polygon(body, fill=cloak)
    # shoulders + hood
    d.ellipse([cx - w * 0.46, base - s * 0.86, cx + w * 0.46, base - s * 0.60], fill=cloak)
    d.ellipse([cx - w * 0.34, base - s * 1.02, cx + w * 0.34, base - s * 0.66], fill=cloak)
    # face shadow with two faint star-eyes, set inside the face oval
    d.ellipse([cx - w * 0.20, base - s * 0.94, cx + w * 0.20, base - s * 0.70], fill=(6, 2, 14, 255))
    for ex in (-0.034, 0.034):
        d.ellipse([cx + ex * s - 3.5, base - s * 0.85, cx + ex * s + 3.5, base - s * 0.85 + 7],
                  fill=(190, 245, 255, 255))
    # gold trim down the cloak opening, starting below the chin
    d.line([cx, base - s * 0.68, cx - w * 0.05, base - s * 0.30, cx, base - s * 0.03],
           fill=trim, width=max(3, int(s * 0.012)))
    if staff:
        sx = cx + w * 0.52
        d.line([sx, base - s * 0.10, sx + s * 0.05, base - s * 1.06], fill=(70, 44, 20, 255),
               width=max(4, int(s * 0.016)))
        r = s * 0.055
        d.ellipse([sx + s * 0.05 - r, base - s * 1.06 - r, sx + s * 0.05 + r, base - s * 1.06 + r],
                  fill=orb)

def ground_mist(img, y, col=(200, 170, 255), alpha=70):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(5):
        yy = y + i * 26
        d.ellipse([-160, yy, W + 160, yy + 90], fill=col + (alpha - i * 10,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(24)))
    return img

def chrome_ring(d, cx, cy, r, wdt, phase=0.0):
    """A chrome torus look: concentric arcs in spectral bands + white specular."""
    bands = [(255, 110, 199), (160, 120, 255), (64, 224, 255), (140, 255, 210), (255, 200, 110)]
    for i, col in enumerate(bands):
        rr = r - i * (wdt / len(bands))
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], start=phase + i * 26, end=phase + 300 + i * 26,
              fill=col + (255,), width=max(3, int(wdt / len(bands)) + 1))
    d.arc([cx - r, cy - r, cx + r, cy + r], start=phase + 200, end=phase + 262,
          fill=(255, 255, 255, 255), width=max(3, int(wdt * 0.22)))

def sigil(d, cx, cy, r, rot, col=(140, 240, 255, 255)):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=5)
    d.ellipse([cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78], outline=col, width=3)
    for k in range(12):
        a = rot + k * math.pi / 6
        x1, y1 = cx + math.cos(a) * r * 0.78, cy + math.sin(a) * r * 0.78
        x2, y2 = cx + math.cos(a) * r, cy + math.sin(a) * r
        d.line([x1, y1, x2, y2], fill=col, width=4)
    tri = [(cx + math.cos(rot + k * 2.1) * r * 0.55, cy + math.sin(rot + k * 2.1) * r * 0.55)
           for k in range(3)]
    d.polygon(tri, outline=(255, 150, 220, 255), width=4)
    tri2 = [(cx + math.cos(-rot + k * 2.1 + 1.05) * r * 0.55, cy + math.sin(-rot + k * 2.1 + 1.05) * r * 0.55)
            for k in range(3)]
    d.polygon(tri2, outline=(255, 200, 110, 255), width=4)

def grid_floor(img, horizon, col=(255, 110, 199)):
    """80s perspective grid floor below the horizon line."""
    d = ImageDraw.Draw(img, 'RGBA')
    for i in range(-8, 9):
        d.line([W / 2 + i * 26, horizon, W / 2 + i * 210, H], fill=col + (130,), width=3)
    for j in range(9):
        f = (j / 9) ** 2.2
        y = horizon + f * (H - horizon)
        d.line([0, y, W, y], fill=col + (150,), width=3)
    d.line([0, horizon, W, horizon], fill=(255, 220, 250, 220), width=3)
    return img

# ---------------------------------------------------------------- scenes
def scene(i, lt):
    """lt: local time in seconds within the scene."""
    img = sky(i, lt + i * SCENE).convert('RGBA')
    d = ImageDraw.Draw(img, 'RGBA')
    bob = math.sin(lt * 0.9) * 8
    if i == 0:  # opening: chrome ring planet + traveller enters
        chrome_ring(d, W * 0.5, 400, 210, 46, phase=lt * 6)
        # planet: lit disc with an inner offset shadow, so a crescent of light survives
        d.ellipse([W * 0.5 - 128, 272, W * 0.5 + 128, 528], fill=(86, 42, 128, 255))
        d.ellipse([W * 0.5 - 84, 306, W * 0.5 + 118, 512], fill=(26, 8, 50, 255))
        d.arc([W * 0.5 - 128, 272, W * 0.5 + 128, 528], start=140, end=330,
              fill=(255, 190, 240, 255), width=5)
        img = grid_floor(img, 1010)
        d = ImageDraw.Draw(img, 'RGBA')
        traveller(d, W * 0.5, 1180, 430)
        img = ground_mist(img, 1120)
    elif i == 1:  # the sigil is raised
        glow(img, lambda dd: sigil(dd, W * 0.5, 470, 215, lt * 0.25), blur=14)
        d = ImageDraw.Draw(img, 'RGBA')
        sigil(d, W * 0.5, 470, 215, lt * 0.25)
        traveller(d, W * 0.5, 1150, 470, staff=True)
        img = ground_mist(img, 1090, col=(140, 220, 255))
    elif i == 2:  # chrome geometry field
        for k, (fx, fy, fr) in enumerate([(0.24, 0.30, 66), (0.72, 0.24, 88), (0.52, 0.44, 52)]):
            yy = fy * H + math.sin(lt * 0.8 + k * 2.1) * 14
            chrome_ring(d, fx * W, yy, fr, 20, phase=lt * 14 + k * 40)
        img = grid_floor(img, 900, col=(64, 224, 255))
        d = ImageDraw.Draw(img, 'RGBA')
        # chrome pyramid
        d.polygon([(W * 0.5, 560), (W * 0.5 - 190, 900), (W * 0.5 + 190, 900)], fill=(120, 90, 200, 235))
        d.polygon([(W * 0.5, 560), (W * 0.5, 900), (W * 0.5 + 190, 900)], fill=(190, 150, 255, 235))
        d.line([W * 0.5, 560, W * 0.5, 900], fill=(255, 255, 255, 200), width=4)
    elif i == 3:  # the star gate
        for k in range(4):
            chrome_ring(d, W * 0.5, 560, 300 - k * 58, 17, phase=lt * (8 + k * 3) * (1 if k % 2 == 0 else -1))
        glow(img, lambda dd: dd.ellipse([W * 0.5 - 62, 498, W * 0.5 + 62, 622], fill=(255, 240, 210, 255)), blur=26)
        d = ImageDraw.Draw(img, 'RGBA')
        traveller(d, W * 0.5, 1090, 300)
        img = ground_mist(img, 1030, col=(255, 190, 140))
    elif i == 4:  # crystal cavern
        for k, (fx, fh, col) in enumerate([(0.16, 0.42, (120, 255, 230)), (0.84, 0.5, (255, 120, 210)),
                                            (0.62, 0.34, (140, 200, 255)), (0.36, 0.26, (200, 160, 255))]):
            x, base = fx * W, 1120
            top = base - fh * H + math.sin(lt * 0.7 + k) * 6
            d.polygon([(x - 52, base), (x, top), (x + 52, base)], fill=col + (190,))
            d.polygon([(x, top), (x + 52, base), (x + 8, base)], fill=(255, 255, 255, 70))
        glow(img, lambda dd: dd.ellipse([W * 0.5 - 40, 700, W * 0.5 + 40, 780], fill=(190, 255, 240, 255)), blur=20)
        d = ImageDraw.Draw(img, 'RGBA')
        traveller(d, W * 0.5, 1140, 380, staff=True, orb=(160, 255, 220, 255))
    elif i == 5:  # the great wheel in the sky
        glow(img, lambda dd: sigil(dd, W * 0.5, 430, 300, -lt * 0.1, col=(255, 190, 120, 255)), blur=16)
        d = ImageDraw.Draw(img, 'RGBA')
        sigil(d, W * 0.5, 430, 300, -lt * 0.1, col=(255, 190, 120, 255))
        d.polygon([(0, H), (0, 1080), (300, 980), (520, 1080), (W, 1000), (W, H)], fill=(14, 4, 30, 255))
        traveller(d, W * 0.40, 1035, 240)
    elif i == 6:  # comet ride
        for k in range(3):
            f = ((lt * 0.22 + k * 0.37) % 1.2) - 0.1
            x, y = f * (W + 300) - 150, 240 + k * 190 + f * 260
            glow(img, lambda dd, x=x, y=y: dd.line([x - 190, y - 66, x, y], fill=(190, 245, 255, 255), width=7), blur=10)
            d2 = ImageDraw.Draw(img, 'RGBA')
            d2.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(255, 255, 255, 255))
        img = grid_floor(img, 1060, col=(160, 120, 255))
        d = ImageDraw.Draw(img, 'RGBA')
        traveller(d, W * 0.54, 1190, 450, staff=True, orb=(255, 170, 220, 255))
        img = ground_mist(img, 1130, col=(200, 160, 255))
    else:  # finale: the portal dawn, echoing the opening composition
        glow(img, lambda dd: dd.ellipse([W * 0.5 - 235, 165, W * 0.5 + 235, 635], fill=(255, 170, 90, 160)), blur=30)
        d = ImageDraw.Draw(img, 'RGBA')
        chrome_ring(d, W * 0.5, 400, 235, 50, phase=-lt * 6)
        d.ellipse([W * 0.5 - 150, 250, W * 0.5 + 150, 550], fill=(255, 196, 110, 255))
        d.ellipse([W * 0.5 - 150, 250, W * 0.5 + 30, 380], fill=(255, 230, 170, 255))
        img = grid_floor(img, 1010)
        d = ImageDraw.Draw(img, 'RGBA')
        traveller(d, W * 0.5, 1180, 430)
        img = ground_mist(img, 1120, col=(255, 200, 150))
    return img.convert('RGB')

# ---------------------------------------------------------------- audio
def synth_wav(path):
    sr = 22050
    n = int(DUR * sr)
    t = np.arange(n) / sr
    # Am - F - C - G pads, one chord per 12 s, detuned saws softened by averaging
    chords = [[110.0, 164.81, 261.63], [87.31, 174.61, 220.0],
              [130.81, 196.0, 261.63], [98.0, 196.0, 246.94]]
    out = np.zeros(n)
    for ci, chord in enumerate(chords):
        a, b = int(ci * 12 * sr), int(min(DUR, (ci + 1) * 12) * sr)
        seg = np.zeros(b - a)
        for f in chord:
            for det in (-0.6, 0.0, 0.6):
                ph = 2 * np.pi * (f + det) * t[a:b]
                seg += np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
        k = 900  # crude low-pass: moving average
        seg = np.convolve(seg, np.ones(k) / k, mode='same')
        env = np.minimum(1, np.minimum(np.arange(b - a) / (2 * sr), (b - a - np.arange(b - a)) / (2 * sr)))
        out[a:b] += seg * env * 0.16
    # slow pentatonic arpeggio sparkle
    scale = [440.0, 523.25, 587.33, 659.25, 783.99, 880.0]
    for step in range(int(DUR * 2)):
        f = scale[(step * 3 + (step // 8)) % len(scale)]
        a = int(step * 0.5 * sr)
        m = int(0.45 * sr)
        if a + m > n:
            break
        tt = np.arange(m) / sr
        out[a:a + m] += (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 6) * 0.10)
    # sub pulse, one soft thump per second
    for beat in range(int(DUR)):
        a = int(beat * sr)
        m = int(0.22 * sr)
        tt = np.arange(m) / sr
        out[a:a + m] += np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 14) * 0.20
    fade = np.minimum(1, np.minimum(t / 2, (DUR - t) / 3))
    out = np.clip(out * fade, -0.9, 0.9)
    stereo = np.repeat(out[:, None], 2, axis=1)
    pcm = (stereo * 32767).astype('<i2')
    with open(path, 'wb') as fh:
        import wave
        w = wave.open(fh, 'wb')
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
        w.close()

# ---------------------------------------------------------------- main
def main():
    if '--stills' in sys.argv:
        for i in range(N_SCENES):
            scene(i, SCENE / 2).save(os.path.join(HERE, f'check-{i}.png'))
        print('stills written')
        return
    wav = os.path.join(HERE, '_score.wav')
    synth_wav(wav)
    cmd = ['ffmpeg', '-v', 'error', '-y',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-i', wav,
           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '20',
           '-c:a', 'aac', '-b:a', '128k', '-shortest', os.path.join(HERE, 'video.mp4')]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DUR * FPS)
    for fr in range(total):
        t = fr / FPS
        img = scene(min(int(t // SCENE), N_SCENES - 1), t % SCENE)
        proc.stdin.write(img.tobytes())
        if fr % 96 == 0:
            print(f'frame {fr}/{total}', flush=True)
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    print('video.mp4 written')

if __name__ == '__main__':
    main()
