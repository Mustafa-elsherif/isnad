"""Draw the README chart from docs/results.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

DOCS = Path(__file__).resolve().parent.parent / "docs"
LABELS = {
    "latent": "Latent vectors",
    "stem": "BM25, stems",
    "hybrid": "BM25 fusion",
    "char": "BM25, character n-grams",
    "rerank": "Learned reranker",
}


def main() -> None:
    retrieval = json.loads((DOCS / "results.json").read_text())["test"]["retrieval"]
    fig, ax = plt.subplots(figsize=(8, 3.4), layout="constrained")
    for row, (mode, _label) in enumerate(LABELS.items()):
        for metric, shade in (("recall@5", "#b9d8cf"), ("recall@1", "#0b6e5b")):
            value = retrieval[mode][metric]
            low, high = value["ci95"]
            ax.plot([low, high], [row, row], color=shade, linewidth=3, solid_capstyle="round")
            ax.plot(value["mean"], row, "o", color=shade, markersize=8)
            ax.annotate(
                f"{value['mean']:.1%}",
                (value["mean"], row),
                (0, 9),
                textcoords="offset points",
                ha="center",
                fontsize=9,
                color="#333",
            )
    ax.set_yticks(range(len(LABELS)), LABELS.values())
    ax.set_ylim(-0.5, len(LABELS) - 0.35)
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.set_title(
        "Right passage ranked first (dark) or in the top five (light), 95% intervals",
        loc="left",
        fontsize=10,
    )
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.savefig(DOCS / "images" / "retrieval.png", dpi=160, facecolor="white")


if __name__ == "__main__":
    main()
