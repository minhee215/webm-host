"""S-WELL hero v12 = v11 + tunnel scene (2nd) + station stop scene + live TCPS position card.
Env RES=480 for a sample. Station stop time: STOP_T (output seconds into the station segment)."""
import os, subprocess, json
import numpy as np
from PIL import Image
import composite_v6 as v6
from grade import grade
from coord_card import Track, card
import tcps_ground

W, H, FPS = 1920, 1080, 24
RES = int(os.environ.get("RES", "1080"))
STOP_T = 3.6          # station: output seconds until the train stops
STA_HOLD = 0.8
STA_SRC = 4.6
os.makedirs("tmp", exist_ok=True); os.makedirs("out", exist_ok=True)

V = 83.3   # 300 km/h
TR_TUNNEL = Track(24, 120.0, 310.0, 185526.0, 35.136700, 126.791000, 40, V, tunnel=True)
TR_RAIL = Track(31, 40.0, 290.0, 187840.0, 35.152800, 126.804300, 38, V)
TR_AERIAL = Track(47, 85.0, 305.0, 192310.0, 35.185300, 126.833600, 36, V)
TR_STATION = Track(837, 18.0, 260.0, 217330.0, 35.133500, 126.792300, 12,
                   lambda t: 22.0 * max(0.0, 1 - t / STOP_T))
TR_VIADUCT = Track(1102, 210.0, 300.0, 238450.0, 35.241000, 126.870200, 42, V)   # shared by the last 3 segments

PTS_LOGO = "if(lt(T,2.7),T/1.8,1.5+(T-2.7))"
PTS_STA = f"{STOP_T}*(1-sqrt(max(0,1-T/{STA_SRC})))"   # linear deceleration to a stop
# (clip, src start, src length, grade, setpts, track, track time offset)
SEG = [("clips/c1.mp4", 0.3, 2.4, 0.45, "T", None, 0),
       ("clips/v12_tunnel2.mp4", 1.6, 3.4, 1.0, "T/1.4", TR_TUNNEL, 0),
       ("clips/v9_a.mp4", 0.4, 3.8, 1.0, "T/2", TR_RAIL, 0),
       ("clips/v12_aerial.mp4", 0.2, 4.8, 1.0, "T", TR_AERIAL, 0),
       ("clips/v12_station4.mp4", 0.1, 4.9, 0.8, "T", TR_STATION, 0),
       ("clips/v9_c.mp4", 0.2, 4.8, 1.0, "T/3", TR_VIADUCT, 0),
       ("clips/v9_d.mp4", 0.0, 5.0, 1.0, "T/3", TR_VIADUCT, None),
       ("clips/v9_e.mp4", 0.0, 5.0, 1.0, PTS_LOGO, TR_VIADUCT, None)]
LOGO_SEG, LOGO_T0 = 7, 1.1
CARD_OUT = (0.55, 0.85)   # card wipes out in the logo segment, before the logo draws


def out_len(expr, ln):
    T = ln
    if expr == PTS_STA:
        return STOP_T + STA_HOLD
    if expr == PTS_LOGO:
        return T / 1.8 if T < 2.7 else 1.5 + (T - 2.7)
    return eval(expr)


def dur(p):
    return float(json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                     "-of", "json", p]))["format"]["duration"])


GROUND = {1: tcps_ground.Tunnel(SEG[1][0], SEG[1][1], SEG[1][2], SEG[1][4]),
          4: tcps_ground.Station(SEG[4][0], SEG[4][1], SEG[4][2], SEG[4][4])}
parts, carry = [], 0.0
for i, (src, ss, ln, k, pts, tr, toff) in enumerate(SEG):
    o = f"tmp/v12_p{i}.mp4"
    L = out_len(pts, ln)
    n = int(round(L * FPS)) - 1
    if toff is None: toff = carry           # continue the same track across the one-take segments
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str(ln), "-i", src, "-vf",
                            f"setpts='({pts})/TB',scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", o],
                           stdin=subprocess.PIPE)
    last = None
    for f in range(n):
        b = dec.stdout.read(W * H * 3)
        if len(b) < W * H * 3: b = last
        last = b
        t = f / FPS
        img = Image.fromarray(grade(np.frombuffer(b, np.uint8).reshape(H, W, 3), k))
        if i == 1:
            img = GROUND[1].draw(img, f, t, TR_TUNNEL.values(0)[0] + 1)
        elif i == 4:
            img = GROUND[4].draw(img, f, t, TR_STATION.values(t)[1])
        if tr is not None:
            if i == 1:
                rev = v6.win(t, 0.15, 0.45)
            elif i == LOGO_SEG:
                rev = 1 - v6.win(t, *CARD_OUT)
            else:
                rev = 1.0
            img = card(img, tr, toff + t, rev)
        if i == LOGO_SEG:
            img = v6.logo(img, 10.4 + (t - LOGO_T0))
        enc.stdin.write(np.asarray(img).tobytes())
    enc.stdin.close(); enc.wait(); dec.kill()
    carry = toff + n / FPS
    parts.append(o); print("seg", i, "done", round(L, 2), flush=True)

ins = sum([["-i", p] for p in parts], [])
fc = "".join(f"[{i}:v]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=1[v]"
subprocess.run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", fc, "-map", "[v]", "-an",
                "-c:v", "libx264", "-crf", "12", "-preset", "slow", "tmp/v12_master.mp4"], check=True)
tag = "_480p" if RES == 480 else ""
scale = ["-vf", "scale=-2:480:flags=lanczos"] if RES == 480 else []
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "tmp/v12_master.mp4", *scale, "-an", "-c:v", "libx264",
                "-profile:v", "high", "-pix_fmt", "yuv420p", "-crf", "22" if RES == 480 else "23", "-preset", "slow",
                "-movflags", "+faststart", f"out/swell_hero_v12{tag}.mp4"], check=True)
if RES != 480:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "tmp/v12_master.mp4", "-an", "-c:v", "libvpx-vp9", "-b:v", "0",
                    "-crf", "34", "-row-mt", "1", "-deadline", "good", "-cpu-used", "2", "out/swell_hero_v12.webm"], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "tmp/v12_master.mp4", "-frames:v", "1", "-q:v", "3",
                    "out/swell_hero_v12_poster.jpg"], check=True)
print("TOTAL", round(dur(f"out/swell_hero_v12{tag}.mp4"), 2))
