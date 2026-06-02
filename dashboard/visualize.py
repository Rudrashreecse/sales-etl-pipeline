"""
dashboard/visualize.py
Generates sales analytics charts using Matplotlib and saves them as PNG.
"""

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import os
import logging

logger = logging.getLogger(__name__)
OUTPUT_DIR = "dashboard/charts"


def _save(fig, filename: str):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, filename)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"📊 Chart saved: {path}")


def plot_monthly_revenue(df: pd.DataFrame):
    """Line chart: Monthly revenue trend."""
    if df.empty:
        return
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df["month"], df["revenue"], marker="o", color="#2563EB", linewidth=2.5)
    ax.fill_between(df["month"], df["revenue"], alpha=0.1, color="#2563EB")
    ax.set_title("Monthly Revenue Trend", fontsize=16, fontweight="bold", pad=15)
    ax.set_xlabel("Month")
    ax.set_ylabel("Revenue (₹)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x:,.0f}"))
    plt.xticks(rotation=45)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    fig.tight_layout()
    _save(fig, "monthly_revenue.png")


def plot_revenue_by_region(df: pd.DataFrame):
    """Horizontal bar chart: Revenue by region."""
    if df.empty:
        return
    colors = ["#2563EB", "#16A34A", "#D97706", "#DC2626"]
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.barh(df["region_name"], df["total_revenue"], color=colors[:len(df)])
    ax.set_title("Revenue by Region", fontsize=16, fontweight="bold", pad=15)
    ax.set_xlabel("Total Revenue (₹)")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x:,.0f}"))
    for bar in bars:
        width = bar.get_width()
        ax.text(width * 1.01, bar.get_y() + bar.get_height() / 2,
                f"₹{width:,.0f}", va="center", fontsize=9)
    fig.tight_layout()
    _save(fig, "revenue_by_region.png")


def plot_top_products(df: pd.DataFrame):
    """Bar chart: Top products by revenue."""
    if df.empty:
        return
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(df["product_name"], df["total_revenue"], color="#7C3AED")
    ax.set_title("Top Products by Revenue", fontsize=16, fontweight="bold", pad=15)
    ax.set_xlabel("Product")
    ax.set_ylabel("Revenue (₹)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x:,.0f}"))
    plt.xticks(rotation=30, ha="right")
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    fig.tight_layout()
    _save(fig, "top_products.png")


def plot_category_pie(df: pd.DataFrame):
    """Pie chart: Revenue share by category."""
    if df.empty:
        return
    fig, ax = plt.subplots(figsize=(7, 7))
    wedges, texts, autotexts = ax.pie(
        df["total_revenue"],
        labels=df["category"],
        autopct="%1.1f%%",
        startangle=140,
        colors=["#2563EB", "#16A34A", "#D97706", "#DC2626", "#7C3AED"],
        pctdistance=0.82,
    )
    for t in autotexts:
        t.set_fontsize(11)
    ax.set_title("Revenue Share by Category", fontsize=16, fontweight="bold", pad=15)
    fig.tight_layout()
    _save(fig, "category_pie.png")


def plot_salesperson_leaderboard(df: pd.DataFrame):
    """Bar chart: Salesperson leaderboard."""
    if df.empty:
        return
    fig, ax = plt.subplots(figsize=(9, 5))
    colors = ["#FFD700" if i == 0 else "#C0C0C0" if i == 1 else "#CD7F32" if i == 2 else "#2563EB"
              for i in range(len(df))]
    ax.bar(df["salesperson_name"], df["total_revenue"], color=colors)
    ax.set_title("Salesperson Revenue Leaderboard", fontsize=16, fontweight="bold", pad=15)
    ax.set_xlabel("Salesperson")
    ax.set_ylabel("Revenue (₹)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x:,.0f}"))
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    fig.tight_layout()
    _save(fig, "salesperson_leaderboard.png")


def generate_all_charts(csv_dir: str = "reports/output"):
    """Reads all report CSVs and generates all charts."""
    files = {
        "monthly":     "monthly_revenue.csv",
        "region":      "revenue_by_region.csv",
        "products":    "top_products.csv",
        "category":    "category_breakdown.csv",
        "salesperson": "salesperson_leaderboard.csv",
    }

    dfs = {}
    for key, fname in files.items():
        path = os.path.join(csv_dir, fname)
        if os.path.exists(path):
            dfs[key] = pd.read_csv(path)
        else:
            logger.warning(f"⚠️  {path} not found — skipping chart.")
            dfs[key] = pd.DataFrame()

    plot_monthly_revenue(dfs["monthly"])
    plot_revenue_by_region(dfs["region"])
    plot_top_products(dfs["products"])
    plot_category_pie(dfs["category"])
    plot_salesperson_leaderboard(dfs["salesperson"])

    print(f"\n✅ All charts saved to: {OUTPUT_DIR}/")


if __name__ == "__main__":
    generate_all_charts()
