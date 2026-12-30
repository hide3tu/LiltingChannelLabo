"""NatuPyの19点と、19点から広げた簡易メッシュを動かして見るビューア。

  python natupy_viewer.py <NatuPyのリポジトリ>                 tkinterの窓でリアルタイム表示
  python natupy_viewer.py <repo> --seconds 8                  8秒で閉じて時間の内訳を表示
  python natupy_viewer.py <repo> --record out_dir             4条件を並べたPNG連番を書き出す（Pillowが必要）
  python natupy_viewer.py <repo> --bench                      描画なしでメッシュの頂点数ごとの時間を測る

メッシュはNatuPyに入っているものではなく、19点の立位座標から作った仮の曲面。
頂点への広げ方は examples/character.py の vertex_weights() と同じ式。
"""
import argparse
import csv
import math
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("repo")
ap.add_argument("--volume", type=float, default=400)
ap.add_argument("--condition", default="bra")
ap.add_argument("--softness", type=float, default=1.0)
ap.add_argument("--grid", type=int, default=34, help="片側メッシュの1辺の頂点数")
ap.add_argument("--seconds", type=float, default=0)
ap.add_argument("--record")
ap.add_argument("--bench", action="store_true")
args = ap.parse_args()
REPO = Path(args.repo)
sys.path.insert(0, str(REPO / "src"))
from natupy import POINTS, SwayModel  # noqa: E402

FPS, PERIOD, FRAMES = 60, 2 / 3, 40
SPREAD, REACH = 0.022, 0.05


def run_input():
    """調整に使っていない走り1周期（111コマ）を60 fps相当の40コマへ線形補間する。"""
    with open(REPO / "validation" / "run_unseen.csv", encoding="utf-8", newline="") as f:
        lap = [[float(x) for x in row[1:]] for row in list(csv.reader(f))[1:]]
    n, out = len(lap), []
    for i in range(FRAMES):
        x = i * n / FRAMES
        a, b = lap[int(x) % n], lap[(int(x) + 1) % n]
        out.append([p + (q - p) * (x - int(x)) for p, q in zip(a, b)])
    return out


def build_mesh(rest, grid):
    """19点の立位座標のまわりに格子を張り、奥行きは19点からガウス重みで補間する。"""
    xs, ys = [p[0] for p in rest.values()], [p[1] for p in rest.values()]
    x0, x1, y0, y1 = min(xs) - 0.03, max(xs) + 0.03, min(ys) - 0.03, max(ys) + 0.03
    verts, weights = [], []
    for j in range(grid):
        for i in range(grid):
            x, y = x0 + (x1 - x0) * i / (grid - 1), y0 + (y1 - y0) * j / (grid - 1)
            w = {k: math.exp(-0.5 * (math.hypot(x - p[0], y - p[1]) / 0.03) ** 2) for k, p in rest.items()}
            total = sum(w.values())
            near = min(math.hypot(x - p[0], y - p[1]) for p in rest.values())
            z = sum(w[k] * rest[k][2] for k in rest) / total if total > 1e-12 else 0.0
            z = z * max(0.0, 1 - near / 0.06) + min(p[2] for p in rest.values()) * min(1.0, near / 0.06)
            v = (x, y, z)
            # examples/character.py の vertex_weights() と同じ式（tip=N3、size=1）
            dist = {k: math.dist(v, p) for k, p in rest.items()}
            g = {k: math.exp(-0.5 * (d / SPREAD) ** 2) for k, d in dist.items()}
            q = max(0.0, 1 - min(dist.values()) / REACH)
            fade, tot = q * q * (3 - 2 * q), sum(g.values()) or 1.0
            verts.append(v)
            weights.append([(POINTS.index(k), fade * s / tot) for k, s in g.items() if fade * s / tot > 1e-4])
    return verts, weights


def deform(verts, weights, moved):
    out = []
    for (x, y, z), ws in zip(verts, weights):
        for k, w in ws:
            m = moved[k]
            x += w * m[0]
            y += w * m[1]
            z += w * m[2]
        out.append((x, y, z))
    return out


CA, SA = math.cos(math.radians(32)), math.sin(math.radians(32))


def project(p, scale, cx, cy):
    """体の正面やや左から見た平行投影。"""
    x, y, z = p
    return cx + scale * (x * CA - z * SA), cy - scale * (y + 0.12 * (x * SA + z * CA))


class Scene:
    def __init__(self, volume, condition, softness, grid):
        self.models = [SwayModel(volume, condition, adult=True, side=s, softness=softness) for s in "LR"]
        self.meshes = [build_mesh(m.rest, grid) for m in self.models]
        self.rest = [[m.rest[k] for k in POINTS] for m in self.models]
        self.grid, self.drive, self.i = grid, run_input(), 0
        self.t_model = self.t_mesh = 0.0

    def warm(self, laps=3):
        for _ in range(laps * FRAMES):
            self.step(False)

    def step(self, with_mesh=True):
        row = self.drive[self.i % FRAMES]
        self.i += 1
        t0 = time.perf_counter()
        moved = []
        for m in self.models:
            out = m.step(1 / FPS, row[:9], row[9])
            moved.append([out[k] for k in POINTS])
        t1 = time.perf_counter()
        pts = [[tuple(a + b for a, b in zip(r, d)) for r, d in zip(rest, mv)] for rest, mv in zip(self.rest, moved)]
        mesh = [deform(v, w, mv) for (v, w), mv in zip(self.meshes, moved)] if with_mesh else None
        t2 = time.perf_counter()
        self.t_model, self.t_mesh = (t1 - t0) * 1000, (t2 - t1) * 1000
        return pts, mesh, moved


def lines_of(mesh, grid, scale, cx, cy):
    p = [project(v, scale, cx, cy) for v in mesh]
    rows = [[c for q in p[j * grid:(j + 1) * grid] for c in q] for j in range(grid)]
    cols = [[c for q in p[i::grid] for c in q] for i in range(grid)]
    return rows + cols


def live():
    import tkinter as tk
    W, H, scale = 900, 640, 2300
    scene = Scene(args.volume, args.condition, args.softness, args.grid)
    scene.warm()
    root = tk.Tk()
    root.title(f"NatuPy {args.volume:g} mL {args.condition} softness={args.softness:g}")
    cv = tk.Canvas(root, width=W, height=H, bg="white", highlightthickness=0)
    cv.pack()
    n = args.grid
    line_ids = [[cv.create_line(0, 0, 1, 1, fill="#9dc8f7") for _ in range(2 * n)] for _ in range(2)]
    dot_ids = [[cv.create_oval(0, 0, 1, 1, fill="#f47230" if k == "N3" else "#257de0", outline="white")
                for k in POINTS] for _ in range(2)]
    label = cv.create_text(12, 12, anchor="nw", fill="#191919", font=("Helvetica", 14), text="")
    stats, start, nxt = [], time.perf_counter(), [time.perf_counter()]

    def tick():
        t0 = time.perf_counter()
        pts, mesh, _ = scene.step()
        t1 = time.perf_counter()
        for s in range(2):
            for lid, coords in zip(line_ids[s], lines_of(mesh[s], n, scale, W / 2, H * 0.62)):
                cv.coords(lid, *coords)
            for did, p in zip(dot_ids[s], pts[s]):
                x, y = project(p, scale, W / 2, H * 0.62)
                cv.coords(did, x - 5, y - 5, x + 5, y + 5)
        root.update_idletasks()
        t2 = time.perf_counter()
        stats.append((scene.t_model, scene.t_mesh, (t2 - t1) * 1000, (t2 - t0) * 1000))
        if len(stats) % 15 == 0:
            m = [sum(s[i] for s in stats[-60:]) / len(stats[-60:]) for i in range(4)]
            cv.itemconfigure(label, text=f"式 {m[0]:.2f} ms   メッシュ {m[1]:.2f} ms   描画 {m[2]:.2f} ms   "
                                         f"計 {m[3]:.2f} ms / 16.7 ms   頂点 {2 * n * n}")
        if args.seconds and t2 - start > args.seconds:
            root.destroy()
            return
        nxt[0] += 1 / FPS
        root.after(max(1, int((nxt[0] - time.perf_counter()) * 1000)), tick)

    root.after(0, tick)
    root.mainloop()
    body = stats[30:] or stats
    med = [sorted(s[i] for s in body)[len(body) // 2] for i in range(4)]
    wall = time.perf_counter() - start
    print(f"frames {len(stats)} in {wall:.2f} s = {len(stats) / wall:.1f} fps, vertices {2 * n * n}")
    print(f"median ms: model(L+R) {med[0]:.2f}, mesh {med[1]:.2f}, draw {med[2]:.2f}, total {med[3]:.2f}")
    over = sum(1 for s in body if s[3] > 1000 / FPS)
    print(f"frames over 16.7 ms: {over}/{len(body)}")


def record():
    from PIL import Image, ImageDraw, ImageFont
    out = Path(args.record)
    out.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype("/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc", 26)
    small = ImageFont.truetype("/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc", 19)
    names = [("none", "なし"), ("bra", "ブラ"), ("bikini", "ビキニ"), ("sports", "スポブラ")]
    scenes = [Scene(args.volume, c, args.softness, args.grid) for c, _ in names]
    for s in scenes:
        s.warm()
    PW, PH, scale, n = 640, 440, 1650, args.grid
    for f in range(FRAMES):
        im = Image.new("RGB", (2 * PW, 2 * PH), "white")
        d = ImageDraw.Draw(im)
        for idx, (s, (_, name)) in enumerate(zip(scenes, names)):
            ox, oy = (idx % 2) * PW, (idx // 2) * PH
            pts, mesh, moved = s.step()
            for side in range(2):
                for coords in lines_of(mesh[side], n, scale, ox + PW / 2, oy + PH * 0.66):
                    d.line(coords, fill="#b6d5f8", width=1)
                for k, p in zip(POINTS, pts[side]):
                    x, y = project(p, scale, ox + PW / 2, oy + PH * 0.66)
                    r = 6 if k == "N3" else 4
                    d.ellipse((x - r, y - r, x + r, y + r), fill="#f47230" if k == "N3" else "#257de0", outline="white")
            tip = 1000 * moved[0][POINTS.index("N3")][1]
            d.text((ox + 18, oy + 14), f"{args.volume:g} mL・{name}", fill="#191919", font=font)
            d.text((ox + 18, oy + 50), f"先端N3の上下のずれ {tip:+6.1f} mm", fill="#666666", font=small)
        d.line((PW, 0, PW, 2 * PH), fill="#e4e4e4")
        d.line((0, PH, 2 * PW, PH), fill="#e4e4e4")
        im.save(out / f"f{f:03d}.png")
    print("frames written", FRAMES)


def bench():
    for grid in (34, 71, 100, 158):
        s = Scene(args.volume, args.condition, args.softness, grid)
        s.warm(1)
        tm, tv = [], []
        for _ in range(2 * FRAMES):
            s.step()
            tm.append(s.t_model)
            tv.append(s.t_mesh)
        moving = sum(1 for _, w in s.meshes for ws in w if ws)
        links = sum(len(ws) for _, w in s.meshes for ws in w)
        print(f"vertices {2 * grid * grid:6d} (moving {moving:6d}, links {links:7d})  "
              f"model {sorted(tm)[len(tm) // 2]:.2f} ms  mesh {sorted(tv)[len(tv) // 2]:.2f} ms")
    try:
        import numpy as np
    except ImportError:
        return
    for grid in (34, 71, 100, 158, 316):
        s = Scene(args.volume, args.condition, args.softness, 4)
        verts, weights = build_mesh(s.models[0].rest, grid)
        W = np.zeros((len(verts), 19))
        for i, ws in enumerate(weights):
            for k, w in ws:
                W[i, k] = w
        V = np.array(verts)
        mv = np.random.rand(19, 3) * 0.01
        t0 = time.perf_counter()
        for _ in range(200):
            V + W @ mv
        print(f"numpy: vertices(one side) {len(verts):6d}  {(time.perf_counter() - t0) / 200 * 1000:.3f} ms")


if args.bench:
    bench()
elif args.record:
    record()
else:
    live()
