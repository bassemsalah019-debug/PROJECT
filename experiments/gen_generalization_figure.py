"""
gen_generalization_figure.py — ONE defense-slide figure proving cross-dataset
generalization (train once on synthetic, infer-only on two real surveys).

Top: the train-once / infer-twice pipeline diagram (no labels, no fine-tuning on real).
Bottom: the head-to-head evidence table. All numbers are the final verified project numbers
(promoted epoch-207 model; F3/Penobscot at the 0.25 operating point, per penobscot_eval.json).
Writes outputs/figures/generalization_evidence.png. No model run; pure plotting.
"""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "outputs", "figures")

BLUE, GREEN, RED, GREY, DARK = "#1f77b4", "#2ca02c", "#d62728", "#e8edf3", "#243b53"

fig = plt.figure(figsize=(14, 8), facecolor="white")
gs = fig.add_gridspec(2, 1, height_ratios=[1.05, 1.0], hspace=0.18)

# ---------------- TOP: pipeline diagram ----------------
ax = fig.add_subplot(gs[0]); ax.set_xlim(0, 100); ax.set_ylim(0, 40); ax.axis("off")
ax.set_title("Train once on synthetic — infer only on two real surveys (no fine-tuning)",
             fontsize=15, fontweight="bold", color=DARK, pad=10)


def box(x, y, w, h, text, fc, ec, tc="white", fs=10, bold=True):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=2",
                                fc=fc, ec=ec, lw=2, mutation_aspect=0.5))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=tc, fontweight="bold" if bold else "normal")


def arrow(x1, y1, x2, y2, color=DARK):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=22,
                                 lw=2.5, color=color, shrinkA=0, shrinkB=0))


# train pathway
box(1, 16, 19, 9, "Synthetic\nFaultSeg3D\n200 vols (160/20/20)\nDENSE fault labels", BLUE, BLUE, fs=9.5)
arrow(20, 20.5, 25, 20.5)
box(25, 16, 18, 9, "Training\nAdam · BCEDice\nseed 42 · 300 ep\nbest epoch 207", "#3b6ea5", "#3b6ea5", fs=9.5)
arrow(43, 20.5, 48, 20.5)
box(48, 16, 17, 9, "FINAL MODEL\nbest_model.pth\nval F1 0.858\n6.47 M params", DARK, DARK, fs=9.5)
# split to two inference-only branches
arrow(65, 22, 72, 30)
arrow(65, 19, 72, 11)
box(72, 26, 27, 9, "F3  (North Sea)\nINFERENCE ONLY\nno labels · no fine-tune\ncoherent frac 0.937", GREEN, GREEN, fs=9.5)
box(72, 6, 27, 9, "Penobscot (Nova Scotia)\nINFERENCE ONLY\nno labels · no fine-tune\ncoherent frac 0.987", RED, RED, fs=9.5)
ax.text(50, 1.5, "Real surveys are used for INFERENCE ONLY — zero gradient steps, zero labels, zero fine-tuning.",
        ha="center", va="center", fontsize=10.5, style="italic", color=DARK)

# ---------------- BOTTOM: evidence table ----------------
axt = fig.add_subplot(gs[1]); axt.axis("off")
axt.set_title("Head-to-head evidence (same model, same pipeline)", fontsize=14,
              fontweight="bold", color=DARK, pad=6)

cols = ["", "Synthetic test\n(20 held-out)", "F3 survey\n(North Sea)", "Penobscot survey\n(Nova Scotia)"]
rows = [
    ["Dense fault labels", "YES", "NO", "NO"],
    ["Used in training?", "TRAIN/VAL/TEST", "NEVER (inference)", "NEVER (inference)"],
    ["Fine-tuned on it?", "n/a", "NO", "NO"],
    ["F1 (labeled only)", "0.8625  (0.8773 tuned)", "— (no labels)", "— (no labels)"],
    ["Threshold used", "0.50  /  0.84 (tuned)", "0.25", "0.25"],
    ["Mean fault prob.", "—", "0.0051", "0.0030"],
    ["Coherent fraction", "—", "0.937", "0.987"],
    ["Largest component", "—", "41,690 vox", "23,037 vox"],
    ["Volume size", "128³", "651×951×462", "601×481×1501"],
]
table = axt.table(cellText=rows, colLabels=cols, cellLoc="center", loc="center",
                  bbox=[0.0, 0.0, 1.0, 0.92])
table.auto_set_font_size(False); table.set_fontsize(9.5); table.scale(1, 1.55)
colmap = {1: BLUE, 2: GREEN, 3: RED}
for (r, c), cell in table.get_celld().items():
    cell.set_edgecolor("#c7d0da")
    if r == 0:
        cell.set_facecolor(colmap.get(c, DARK)); cell.set_text_props(color="white", fontweight="bold")
    elif c == 0:
        cell.set_facecolor("#f2f5f8"); cell.set_text_props(color=DARK, fontweight="bold", ha="left")
        cell.PAD = 0.04
    else:
        cell.set_facecolor("white" if r % 2 else GREY)

fig.text(0.5, 0.015, "Promoted model best_model.pth (epoch 207, val F1 0.858). Real-survey metrics at the 0.25 operating point "
         "(penobscot_eval.json). Synthetic test F1 meets the published FaultSeg3D 0.87.",
         ha="center", fontsize=8.5, color="#56657a")

plt.savefig(os.path.join(FIG, "generalization_evidence.png"), dpi=200, bbox_inches="tight", facecolor="white")
print("saved generalization_evidence.png")
