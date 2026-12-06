"""Draw the report's charts into output/ as PNG files."""

import os

from pepstudy.config import BDFL_RETIREMENT, OUTPUT_DIR

# Matplotlib writes a font cache to ~/.cache by default. Keep it inside the repository so
# that running the project writes nothing outside it. Must be set before importing pyplot.
os.environ["MPLCONFIGDIR"] = str(OUTPUT_DIR / ".matplotlib")

import matplotlib as mpl  # must come after MPLCONFIGDIR is set

mpl.use("Agg")  # no display needed
import matplotlib.pyplot as plt

from pepstudy.history import Decision

OUTCOME_ORDER = ("accepted", "rejected", "withdrawn", "superseded", "open", "living")
COLORS = {
    "accepted": "#2a7f62",
    "rejected": "#c0392b",
    "withdrawn": "#e08e2b",
    "superseded": "#8e7cc3",
    "open": "#9aa5b1",
    "living": "#4a6fa5",
}
BDFL_YEAR = int(BDFL_RETIREMENT[:4])


def _mark_change(ax: plt.Axes) -> None:
    """Draw a dashed line where the BDFL era ended."""
    ax.axvline(BDFL_YEAR + 0.5, color="black", linestyle="--", linewidth=1)
    ax.text(BDFL_YEAR + 0.7, ax.get_ylim()[1] * 0.92, "BDFL retires\n(Jul 2018)", fontsize=8)


def peps_per_year(yearly: dict[int, dict[str, int]]) -> None:
    """Stacked bars: PEPs created per year, coloured by current outcome."""
    years = list(yearly)
    fig, ax = plt.subplots(figsize=(11, 4.5))
    bottom = [0] * len(years)
    for outcome in OUTCOME_ORDER:
        values = [yearly[y].get(outcome, 0) for y in years]
        ax.bar(years, values, bottom=bottom, label=outcome, color=COLORS[outcome])
        bottom = [b + v for b, v in zip(bottom, values, strict=True)]
    ax.set_title("PEPs created per year, by current outcome")
    ax.set_ylabel("PEPs")
    ax.legend(ncols=6, fontsize=8, loc="upper left")
    _mark_change(ax)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "peps_per_year.png", dpi=120)
    plt.close(fig)


def new_authors_per_year(yearly: dict[int, dict[str, int]]) -> None:
    """Bars: authors whose first PEP was created in each year."""
    years = list(yearly)
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.bar(years, [yearly[y].get("new_authors", 0) for y in years], color="#4a6fa5")
    ax.set_title("First-time PEP authors per year")
    ax.set_ylabel("Authors")
    _mark_change(ax)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "new_authors_per_year.png", dpi=120)
    plt.close(fig)


def days_to_decision(timed: list[Decision]) -> None:
    """Box plots of days to decision, by outcome and era of the decision."""
    eras = ("BDFL", "steering-council")  # the transition era has too few decisions to plot
    groups, labels = [], []
    for outcome in ("accepted", "rejected", "withdrawn"):
        for era in eras:
            groups.append(
                [
                    d.days_to_decision
                    for d in timed
                    if d.outcome == outcome and d.era == era and d.days_to_decision is not None
                ]
            )
            labels.append(f"{outcome}\n{era}")
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.boxplot(groups, tick_labels=labels, showfliers=False)
    ax.set_title("Days from Created to decision (outliers hidden)")
    ax.set_ylabel("Days")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "days_to_decision.png", dpi=120)
    plt.close(fig)
