"""Ground-locked TCPS track graphics for moving-camera shots.

ground_homographies(frames, mask): homography H_t mapping REFERENCE-frame (last frame) image coords
-> frame t coords, from ground features tracked backward from the last frame (LK + RANSAC).
Graphics are defined as points in the reference frame and re-projected every frame, then drawn as
vector strokes in screen space (stay crisp), labels upright.
"""
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
FI = "/usr/share/fonts/opentype/inter/"
FM = "/usr/share/fonts/truetype/jetbrains-mono/"
f_lab = ImageFont.truetype(FI + "Inter-Medium.otf", 22)
f_lab_s = ImageFont.truetype(FI + "Inter-Regular.otf", 18)
f_num = ImageFont.truetype(FM + "JetBrainsMono-Regular.ttf", 30)
f_seg = ImageFont.truetype(FI + "Inter-Medium.otf", 24)
CYAN = (110, 220, 250)
CORE = np.array([205, 248, 255], np.float32) / 255
GLOW = np.array([40, 195, 255], np.float32) / 255


def ground_homographies(frames, mask):
    """frames: list of BGR; mask: uint8 HxW (255 = usable ground). returns list H_t (ref=last frame -> t)"""
    n = len(frames)
    Hs = [None] * n
    Hs[-1] = np.eye(3)
    g_ref = cv2.cvtColor(frames[-1], cv2.COLOR_BGR2GRAY)
    p_ref = cv2.goodFeaturesToTrack(g_ref, 600, 0.01, 10, mask=mask).reshape(-1, 2)
    p_cur = p_ref.copy()
    prev = g_ref
    Hc = np.eye(3)
    for t in range(n - 2, -1, -1):
        g = cv2.cvtColor(frames[t], cv2.COLOR_BGR2GRAY)
        nxt, st, err = cv2.calcOpticalFlowPyrLK(prev, g, p_cur.reshape(-1, 1, 2).astype(np.float32), None,
                                                winSize=(41, 41), maxLevel=5,
                                                criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 0.01))
        nxt = nxt.reshape(-1, 2); ok = st.reshape(-1).astype(bool)
        ok &= (nxt[:, 0] > 0) & (nxt[:, 0] < W) & (nxt[:, 1] > 0) & (nxt[:, 1] < H)
        if ok.sum() >= 12:
            Hn, inl = cv2.findHomography(p_ref[ok], nxt[ok], cv2.RANSAC, 4.0)
            if Hn is not None:
                Hc = Hn
                keep = np.zeros(len(ok), bool); keep[np.where(ok)[0][inl.reshape(-1).astype(bool)]] = True
                ok = keep
        Hs[t] = Hc.copy()
        p_ref, p_cur = p_ref[ok], nxt[ok]
        if len(p_cur) < 80:   # re-seed: new features in this frame, mapped back into ref coords
            m2 = cv2.warpPerspective(mask, Hc, (W, H))
            new = cv2.goodFeaturesToTrack(g, 500, 0.01, 10, mask=m2)
            if new is not None:
                new = new.reshape(-1, 2)
                back = cv2.perspectiveTransform(new.reshape(-1, 1, 2), np.linalg.inv(Hc)).reshape(-1, 2)
                p_ref = np.vstack([p_ref, back]); p_cur = np.vstack([p_cur, new])
        prev = g
    # light temporal smoothing of the projected reference corners to kill jitter
    return smooth_h(Hs)


def smooth_h(Hs, k=2):
    ref = np.float32([[400, 700], [1500, 700], [1500, 1050], [400, 1050]]).reshape(-1, 1, 2)
    P = np.array([cv2.perspectiveTransform(ref, h).reshape(-1, 2) for h in Hs])
    Ps = P.copy()
    for t in range(len(P)):
        a, b = max(0, t - k), min(len(P), t + k + 1)
        Ps[t] = P[a:b].mean(axis=0)
    Ps[-1] = P[-1]
    return [cv2.getPerspectiveTransform(ref.reshape(-1, 2), Ps[t].astype(np.float32)) for t in range(len(P))]


def proj(Hm, pts):
    a = np.float32(pts).reshape(-1, 1, 2)
    return [tuple(p) for p in cv2.perspectiveTransform(a, Hm).reshape(-1, 2)]


def lerp(a, b, u): return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)


def add_light(img, L, k=1.0):
    base = np.asarray(img).astype(np.float32) / 255
    c = np.asarray(L, np.float32) / 255
    g1 = np.asarray(L.filter(ImageFilter.GaussianBlur(4)), np.float32) / 255
    g2 = np.asarray(L.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
    out = base + (c[..., None] * CORE * 0.9 + g1[..., None] * GLOW * 1.1 + g2[..., None] * GLOW * 0.6) * k
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))


def dashed(d, a, b, v, width, n=14):
    for i in range(n):
        if i % 2: continue
        d.line([lerp(a, b, i / n), lerp(a, b, (i + 1) / n)], fill=v, width=width)


def pin_label(d_txt, d_box, at, lines, up=120, dx=0, alpha=1.0):
    """upright pin: thin stem from ground point `at`, small translucent label on top"""
    x, y = at; tx, ty = x + dx, y - up
    a = int(255 * alpha)
    d_box.line([(x, y), (tx, ty)], fill=CYAN + (int(200 * alpha),), width=2)
    w = max(d_txt.textlength(s, font=f) for s, f in lines) + 28
    h = 14 + sum(f.size + 8 for _, f in lines)
    bx0, by0 = tx - w / 2, ty - h
    d_box.rounded_rectangle([bx0, by0, bx0 + w, ty], radius=6, fill=(8, 22, 48, int(160 * alpha)),
                            outline=CYAN + (int(150 * alpha),), width=1)
    yy = by0 + 8
    for s, f in lines:
        d_txt.text((bx0 + 14, yy), s, font=f, fill=(238, 246, 252, a)); yy += f.size + 8


def ring(d, at, r, v):
    x, y = at
    d.ellipse([x - r, y - r * 0.38, x + r, y + r * 0.38], outline=v, width=2)
    d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=v)
