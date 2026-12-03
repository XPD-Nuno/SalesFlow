"""Generate Round 1 stakeholder charts. One message per figure."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
CHARTS = Path(__file__).resolve().parent
DATA = ROOT / "data"

sns.set_theme(style="whitegrid", context="talk")
plt.rcParams["axes.titleweight"] = "bold"
plt.rcParams["figure.facecolor"] = "white"


def _save(fig: plt.Figure, name: str) -> None:
    path = CHARTS / name
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {path}")


def chart_response_time() -> None:
    df = pd.DataFrame(
        {
            "Stage": [
                "Buyer forms a preference",
                "DACH industrial top quartile",
                "DACH industrial average",
                "B2B quote average (low)",
                "B2B quote average (high)",
            ],
            "Hours": [4, 2.4, 17.2, 24, 72],
        }
    )
    fig, ax = plt.subplots(figsize=(11, 6))
    colors = ["#1B6B93", "#4CAF50", "#E0A100", "#C44900", "#8B1E3F"]
    sns.barplot(data=df, y="Stage", x="Hours", palette=colors, ax=ax, hue="Stage", legend=False)
    ax.set_xlabel("Hours from enquiry to first useful reply")
    ax.set_ylabel("")
    ax.set_title("Chleo’s team is answering after the buyer has already chosen")
    ax.axvline(4, color="#1B6B93", linestyle="--", linewidth=1.2)
    _save(fig, "01_quote_speed_gap.png")


def chart_conversion() -> None:
    df = pd.DataFrame(
        {
            "Group": ["Lower end of\nB2B quote-to-order", "Upper / faster &\naccurate quartile", "Illustrative lift if\nwin rate +3 pp"],
            "Conversion %": [20, 35, 25],
        }
    )
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=df, x="Group", y="Conversion %", color="#1B6B93", ax=ax)
    ax.set_title("Speed and first-pass accuracy, not a cleverer chatbot, sit in the conversion gap")
    ax.set_xlabel("")
    _save(fig, "02_quote_conversion_band.png")


def chart_sales_time() -> None:
    df = pd.DataFrame(
        {
            "Activity": ["Time selling", "Admin, data entry, quote assembly"],
            "Share of rep time %": [29, 71],
        }
    )
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.barplot(
        data=df,
        y="Activity",
        x="Share of rep time %",
        hue="Activity",
        palette=["#4CAF50", "#C5D5EA"],
        legend=False,
        ax=ax,
    )
    ax.set_xlim(0, 100)
    ax.set_ylabel("")
    ax.set_title("Quoting is competing with selling time")
    _save(fig, "03_sales_time_split.png")


def chart_error_cost() -> None:
    scenario = pd.read_csv(DATA / "company_scenario.csv")
    vals = dict(zip(scenario.assumption, pd.to_numeric(scenario.value)))
    rfqs_year = vals["rfqs_per_month"] * 12
    wrong = rfqs_year * vals["wrong_quote_rate"]
    cost = wrong * vals["cost_per_wrong_order"]
    df = pd.DataFrame(
        {
            "Item": ["RFQs / year", "Wrong-spec or wrong-stock quotes (4%)", "Direct cost at €850 each"],
            "Value": [rfqs_year, wrong, cost],
        }
    )
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=df.iloc[:2], x="Item", y="Value", color="#8B1E3F", ax=ax)
    ax.set_title(f"A 4% error rate is ~€{cost:,.0f} / year before reputational damage")
    ax.set_ylabel("Count")
    ax.set_xlabel("")
    _save(fig, "04_quote_error_volume.png")


def chart_hours_back() -> None:
    scenario = pd.read_csv(DATA / "company_scenario.csv")
    vals = dict(zip(scenario.assumption, pd.to_numeric(scenario.value)))
    hours = vals["inside_sales_fte"] * vals["weeks_per_year"] * vals["hours_per_week_quoting"]
    money = hours * vals["loaded_cost_per_hour"]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(["Hours / year in quote assembly", "Loaded cost of those hours"], [hours, money / 100], color=["#1B6B93", "#E0A100"])
    ax.set_ylabel("Hours (left) / € hundreds (right bar scaled)")
    ax.set_title(f"Six reps × 12h/week quoting ≈ {hours:,.0f} hours and €{money:,.0f} loaded cost")
    # Simpler two-panel
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    axes[0].bar(["Quote assembly"], [hours], color="#1B6B93")
    axes[0].set_ylabel("Hours per year")
    axes[0].set_title(f"{hours:,.0f} hours")
    axes[1].bar(["Loaded cost"], [money], color="#E0A100")
    axes[1].set_ylabel("EUR per year")
    axes[1].set_title(f"€{money:,.0f}")
    fig.suptitle("Capacity locked in assembling quotes this company already has the data for", fontweight="bold")
    _save(fig, "05_quoting_capacity_cost.png")


if __name__ == "__main__":
    chart_response_time()
    chart_conversion()
    chart_sales_time()
    chart_error_cost()
    chart_hours_back()
