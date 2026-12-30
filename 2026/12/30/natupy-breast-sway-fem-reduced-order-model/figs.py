"""Measure NatuPy step time and draw article figures. Usage: figs.py <repo> <outdir>"""
import csv
import json
import math
import platform
import statistics
import sys
import time
from pathlib import Path

REPO, OUT = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(REPO / "src"))
from natupy import AT_REST, POINTS, SwayModel  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

plt.rcParams["font.family"] = ["Hiragino Sans", "sans-serif"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, ORANGE, INK, SUB, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
VAL = REPO / "validation"
PERIOD = {"run_fitted": 0.74, "run_unseen": 2 / 3}
TIP = 3 * POINTS.index("N3") + 1
LABEL = {"none": "なし", "bra": "ブラ", "bikini": "ビキニ", "sports": "スポブラ"}


def table(path):
    with open(path, encoding="utf-8", newline="") as f:
        return [[float(x) for x in row] for row in list(csv.reader(f))[1:]]


def last_lap(volume, condition, run, laps=4):
    """Same procedure as validation/validate.py."""
    lap = [row[1:] for row in table(VAL / f"{run}.csv")]
    n, rest = len(lap), list(AT_REST) + [0.0]
    model, out = SwayModel(volume, condition, adult=True), []
    for i in range(laps * n):
        u = min(1.0, 2 * i / n)
        u = u * u * (3 - 2 * u)
        *drive, p = [a + (b - a) * u for a, b in zip(rest, lap[i % n])]
        moved = model.step(PERIOD[run] / n, drive, p)
        out.append([1000 * x for k in POINTS for x in moved[k]])
    return out[-n:]


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=SUB, labelsize=11)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    png = OUT / f"{name}.png"
    fig.savefig(png, dpi=100, facecolor="white")
    plt.close(fig)
    Image.open(png).convert("RGB").save(OUT / f"{name}.webp", "WEBP", quality=82, method=6)
    png.unlink()
    print("saved", name, (OUT / f"{name}.webp").stat().st_size // 1024, "KB")


# ---------- timing ----------
def timing():
    lap = [row[1:] for row in table(VAL / "run_unseen.csv")]
    n = len(lap)
    print("python", platform.python_version(), platform.machine())
    for fps_name, frames in (("166.5fps(原データ111コマ)", n), ("60fps(40コマに間引き)", 40)):
        for volume, condition in ((400.0, "bra"), (400.0, "none"), (743.54, "none"), (100.0, "sports")):
            model = SwayModel(volume, condition, adult=True)
            dt = PERIOD["run_unseen"] / frames
            per = []
            for rep in range(5):
                t0 = time.perf_counter()
                for i in range(4 * frames):
                    x = (i % frames) * n / frames
                    a, b = lap[int(x) % n], lap[(int(x) + 1) % n]
                    row = [p + (q - p) * (x - int(x)) for p, q in zip(a, b)]
                    model.step(dt, row[:9], row[9])
                per.append((time.perf_counter() - t0) / (4 * frames) * 1000)
            print(f"{fps_name:28s} {volume:g} {condition:7s} median {statistics.median(per):.3f} ms/step "
                  f"(min {min(per):.3f}, max {max(per):.3f}), 4 laps = {statistics.median(per) * 4 * frames / 1000:.2f} s")


# ---------- fig A: 19 points ----------
def fig_points():
    m = SwayModel(400, "bra", adult=True)
    fig, ax = plt.subplots(figsize=(10, 5.6))
    for k in POINTS:
        x, y, z = (1000 * t for t in m.rest[k])
        tip = k == "N3"
        ax.scatter([x], [y], s=150 if tip else 80, color=ORANGE if tip else BLUE, zorder=3,
                   edgecolors="white", linewidths=2)
        ax.annotate(k, (x, y), xytext=(8, 7), textcoords="offset points", fontsize=12, color=INK)
    x, y, _ = (1000 * t for t in m.rest["N3"])
    ax.annotate("N3（先端）", (x, y), xytext=(30, -28), textcoords="offset points", fontsize=12, color=INK,
                arrowprops=dict(arrowstyle="-", color=SUB, lw=1))
    ax.axvline(0, color="#999999", lw=1, ls=(0, (4, 3)))
    ax.text(1, ax.get_ylim()[1], " 体の中心線", color=SUB, fontsize=11, va="top")
    ax.set_aspect("equal")
    ax.set_xlabel("x：体の左方向（mm）", color=SUB, fontsize=12)
    ax.set_ylabel("y：上方向（mm）", color=SUB, fontsize=12)
    ax.set_title("NatuPyが返す表面19点の立位での位置（400 mL・ブラ、左側を正面から見た配置）",
                 fontsize=13, color=INK, loc="left", pad=12)
    style(ax)
    fig.tight_layout()
    save(fig, "natupy-points-19")


# ---------- fig B: one-sided strap ----------
def fig_hinge():
    c = json.loads((REPO / "src/natupy/data/400_bra.json").read_text())["dynamics"]
    w = c["corner"]
    print("corner w =", w, "straps:", len(c["straps"]), "slack range",
          min(s["slack"] for s in c["straps"]), max(s["slack"] for s in c["straps"]))
    xs = [(-6 + 12 * i / 400) * w for i in range(401)]
    h = [0.5 * (x + math.sqrt(x * x + w * w)) for x in xs]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    u = [x / w for x in xs]
    ax.plot(u, [max(x, 0) / w for x in xs], color=SUB, lw=1.5, ls=(0, (4, 3)), label="max(x, 0)：角のある折れ線")
    ax.plot(u, [v / w for v in h], color=BLUE, lw=2.5, label="h(x) = (x + √(x² + w²)) / 2")
    ax.axvline(0, color="#999999", lw=1)
    ax.text(-3.2, 2.6, "たるんでいる側\n引く力はほぼ0", ha="center", fontsize=12, color=INK)
    ax.text(3.4, 0.9, "張っている側\n伸びに比例して引く", ha="center", fontsize=12, color=INK)
    ax.set_xlabel("拘束の伸び x = n·z − b（平滑幅 w の何倍か）", color=SUB, fontsize=12)
    ax.set_ylabel("h(x) / w", color=SUB, fontsize=12)
    ax.set_title("片効き拘束に使われている関数 h(x)。引っぱる向きにだけ力が出る", fontsize=13, color=INK, loc="left", pad=12)
    ax.legend(frameon=False, fontsize=12, loc="upper left")
    style(ax)
    fig.tight_layout()
    save(fig, "natupy-one-sided-strap")


# ---------- fig C: N3 waveform ----------
def fig_wave():
    cases = [(400.0, "bra"), (400.0, "sports")]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), sharey=True)
    for ax, (volume, cond) in zip(axes, cases):
        fem = table(VAL / "fem" / f"{volume:g}_{cond}_run_unseen.csv")
        got = last_lap(volume, cond, "run_unseen")
        n = len(fem)
        t = [PERIOD["run_unseen"] * i / n for i in range(n)]
        f, g = [r[TIP] for r in fem], [r[TIP] for r in got]
        ax.plot(t, f, color=BLUE, lw=2.2, label="FEM")
        ax.plot(t, g, color=ORANGE, lw=2.2, label="NatuPy")
        rf, rg = max(f) - min(f), max(g) - min(g)
        print(cond, "fem range", round(rf, 3), "model range", round(rg, 3), "ratio", round(100 * (rg / rf - 1), 1))
        note = "　※FEM側に要注意の印" if cond == "sports" else ""
        ax.set_title(f"400 mL・{LABEL[cond]}{note}\n上下幅 FEM {rf:.1f} mm → NatuPy {rg:.1f} mm",
                     fontsize=12, color=INK, loc="left")
        ax.set_xlabel("時刻（秒、走り1周期）", color=SUB, fontsize=12)
        style(ax)
    axes[0].set_ylabel("先端N3の上下のずれ（mm）", color=SUB, fontsize=12)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=12, loc="upper right", ncols=2)
    fig.suptitle("調整に使っていない走りでの先端N3の上下動（最後の1周）", fontsize=13, color=INK, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    save(fig, "natupy-n3-waveform-run-unseen")


# ---------- fig D: ranges ----------
def fig_ranges():
    rows = [r for r in csv.DictReader(open(VAL / "results.csv", encoding="utf-8"))
            if r["motion"] == "run" and r["role"] == "unseen"]
    order = {"none": 0, "bra": 1, "bikini": 2, "sports": 3}
    rows.sort(key=lambda r: (float(r["volume_ml"]), order[r["condition"]]))
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bw = 0.36
    for i, r in enumerate(rows):
        f, g = float(r["fem_tip_range_mm"]), float(r["model_tip_range_mm"])
        ax.bar(i - bw / 2 - 0.01, f, bw, color=BLUE, label="FEM" if i == 0 else None)
        ax.bar(i + bw / 2 + 0.01, g, bw, color=ORANGE, label="NatuPy" if i == 0 else None)
        ax.text(i, max(f, g) + 2.5, f"{100 * (g / f - 1):+.0f}%", ha="center", fontsize=12, color=INK)
    names = [f"{float(r['volume_ml']):g} mL\n{LABEL[r['condition']]}" + ("※" if r["fem_quality"] == "doubtful" else "")
             for r in rows]
    ax.set_xticks(range(len(rows)), names, fontsize=11)
    ax.set_ylabel("先端N3の上下幅（mm）", color=SUB, fontsize=12)
    ax.set_ylim(0, 112)
    ax.set_title("調整に使っていない走りでの先端の上下幅。数字はFEMに対するNatuPyの差\n※はFEM側の計算に要注意の印が付いた組",
                 fontsize=13, color=INK, loc="left", pad=10)
    ax.legend(frameon=False, fontsize=12, loc="upper left", ncols=2)
    style(ax)
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    save(fig, "natupy-run-unseen-tip-range")


OUT.mkdir(parents=True, exist_ok=True)
fig_points()
fig_hinge()
fig_wave()
fig_ranges()
