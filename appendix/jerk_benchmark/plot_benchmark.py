import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with (root / "So_sanh_thuat_toan_jerk_2R.csv").open(encoding="utf-8-sig") as stream:
    timing = [r for r in csv.DictReader(stream) if float(r["T_s"]) == 14.2]
checks = json.loads((root / "Kiem_chung_nghiem_jerk_2R.json").read_text())
colors = ["#0d7667", "#406597", "#985129"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "text.color": "#14263a"})
fig, (left, right) = plt.subplots(1, 2, figsize=(12.2, 4.4))
fig.subplots_adjust(left=.16, right=.95, bottom=.24, top=.72, wspace=.65)
fig.text(.042, .925, "Tối ưu minimax jerk cho robot 2R", fontsize=22, weight="bold")
fig.text(.042, .835, "Quỹ đạo ngôi sao · 5 đoạn · Tổng thời gian 14,2 s", color="#496070")
left.set_title("A. Thời gian phân bổ", loc="left", fontweight="bold", pad=12)
for y, (row, color) in enumerate(zip(timing, colors)):
    val = float(row["median_us"])
    left.plot([1, val], [y, y], color=color, lw=8, solid_capstyle="round")
    left.annotate(f"{val:.2f}".replace(".", ","), (val, y), xytext=(7, 0),
                  textcoords="offset points", va="center", fontsize=10)
left.set_yticks(range(3), ["Tập hoạt động", "Chia đôi", "SciPy SLSQP"])
left.set_ylim(2.5, -.5)
left.set_xscale("log")
left.set_xlim(.9, 1900)
left.set_xlabel("Thời gian trung vị (µs, thang log)")
right.set_title("B. Khoảng chứa jerk tối ưu", loc="left", fontweight="bold", pad=12)
for i, key in enumerate(("original", "refined")):
    row = checks[key][0]
    lo, hi = row["z_lower"], row["z_upper"]
    right.plot([lo, hi], [i, i], color=colors[1-i], lw=3, marker="o", ms=5)
    for value in (lo, hi):
        tick = int(value*10**6)+(value==hi)
        label = f"{tick/10**6:.6f}".replace(".", ",")
        right.annotate(label, (value, i), xytext=(0, -16), textcoords="offset points",
                       ha="center", fontsize=9)
right.set_yticks([0, 1], ["Cận ban đầu", "Cận siết chặt"])
right.set_ylim(1.47, -.52)
right.set_xlim(2.3505, 2.3574)
right.set_xticks([2.351, 2.353, 2.355, 2.357], ["2,351", "2,353", "2,355", "2,357"])
right.set_xlabel("Jerk khớp cực đại (rad/s³)")
for ax in (left, right):
    ax.grid(axis="x", alpha=.2)
    ax.tick_params(axis="y", length=0)
fig.text(.042, .065, "A dùng chung hệ số và cận thời lượng. B thay đổi độ chặt của cận số học khoảng.",
         color="#496070", fontsize=10)
fig.savefig(root / "So_sanh_thuat_toan_jerk_2R.png", dpi=165, facecolor="white")
