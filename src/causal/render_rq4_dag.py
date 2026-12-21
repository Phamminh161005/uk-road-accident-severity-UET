"""Render the simplified RQ4 DAG used as Figure 1."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from src.config import ROOT

NODES = {
    "context": (1.17, 3.25, 1.86, "Địa bàn và\ntháng"),
    "policy": (1.17, 2, 1.86, "Chính sách\n20 mph"),
    "limit": (3.38, 2, 1.73, "Giới hạn tốc độ\nniêm yết"),
    "speed": (5.49, 2, 1.66, "Tốc độ\ndi chuyển"),
    "traffic": (5.49, .75, 2.20, "Lựa chọn tuyến\nvà lưu lượng"),
    "true": (7.81, 2, 1.75, "Số vụ KSI\nthực tế"),
    "reporting": (7.81, 3.25, 2.24, "Cách cảnh sát\nghi nhận thương tích"),
    "observed": (10.46, 2, 2.63, "Số vụ KSI ước tính\nsau điều chỉnh"),
}


def main():
    fig, ax = plt.subplots(figsize=(14, 5.70))
    fig.subplots_adjust(left=.03, right=.97, bottom=.06, top=.94)
    ax.set(xlim=(0, 12), ylim=(0, 4))
    ax.axis("off")
    height = .69
    for key, (x, y, width, label) in NODES.items():
        color = {"policy": "#fff1dc", "observed": "#dcefe7"}.get(key, "#edf4f6")
        ax.add_patch(FancyBboxPatch(
            (x-width/2, y-height/2), width, height,
            boxstyle="round,pad=0,rounding_size=.12",
            facecolor=color, edgecolor="#345861", linewidth=1.5,
            linestyle="--" if key == "true" else "-", zorder=2))
        ax.text(x, y, label, ha="center", va="center", fontsize=14, zorder=3)

    def arrow(start, end):
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=19,
                                    shrinkA=0, shrinkB=0, color="#34505e", lw=1.6, zorder=4))

    edges = [
        ((1.17,2.905),(1.17,2.345)),
        ((2.10,3.25),(6.69,3.25)),
        ((2.10,3.00),(7.40,2.345)),
        ((2.10,2),(2.515,2)),
        ((4.245,2),(4.66,2)),
        ((6.32,2),(6.935,2)),
        ((8.685,2),(9.145,2)),
        ((1.72,1.655),(4.39,.87)),
        ((6.59,.85),(7.55,1.655)),
        ((8.93,3.13),(10.14,2.345)),
    ]
    for start,end in edges:
        arrow(start,end)
    fig.savefig(ROOT/"docs/causal/dag.png", dpi=175)
    plt.close(fig)


if __name__ == "__main__":
    main()
