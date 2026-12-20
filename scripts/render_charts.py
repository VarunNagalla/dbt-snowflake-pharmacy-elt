"""Draw the README charts from the dbt marts and the dbt manifest (run after `dbt build`).

    python scripts/render_charts.py
"""
import json
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
INK, INK2, GRID, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
})
FOOT = "Synthetic pharmacy data. Built with dbt (DuckDB locally; Snowflake target in profiles.yml)."
money = mt.FuncFormatter(lambda v, _: f"${v / 1e6:.1f}M" if abs(v) >= 1e6 else f"${v / 1e3:.0f}K")


# fixed rows keep every edge short and stop lines crossing boxes
ROW = {"drug_reference": 0, "fills": 1, "members": 2, "pharmacies": 3,
       "stg_fills": 1, "stg_members": 2, "stg_pharmacies": 3,
       "int_fills_enriched": 1, "members_snapshot": 3,
       "dim_drug": 0, "fct_pharmacy_fills": 1, "dim_member": 2,
       "mart_monthly_drug_spend": 1, "mart_member_adherence": 2}


def lineage() -> None:
    m = json.loads((ROOT / "target/manifest.json").read_text())
    nodes = {k: v for k, v in {**m["nodes"], **m["sources"]}.items()
             if v["resource_type"] in ("model", "seed", "source", "snapshot")}
    def column(v: dict) -> int:
        path, name = v.get("original_file_path", ""), v["name"]
        if v["resource_type"] in ("source", "seed"):
            return 0
        if "/staging/" in path:
            return 1
        if "/intermediate/" in path or v["resource_type"] == "snapshot":
            return 2
        return 4 if name.startswith("mart_") else 3

    layer = {k: column(v) for k, v in nodes.items()}
    order = {"seed": 1, "snapshot": 1}
    cols = {i: sorted([k for k in nodes if layer[k] == i],
                      key=lambda k: (order.get(nodes[k]["resource_type"], 0), nodes[k]["name"])) for i in range(5)}
    titles = ["Sources & seed", "Staging (views)", "Intermediate / snapshot", "Core marts", "Reporting marts"]
    kind = {0: 0, 1: 1, 2: 2, 3: 3, 4: 3}
    fill = ["#f6f6f6", "#e6f0fb", "#f2eefc", "#fbefc9"]
    edge = ["#9a9a9a", "#257de0", "#6a4ce2", "#c99700"]
    pos, W, H, DX = {}, 2.55, 0.62, 3.35
    fig, ax = plt.subplots(figsize=(16, 5.6), dpi=120)
    ax.set_xlim(-0.2, 5 * DX)
    ax.set_ylim(1.9, 6.4)
    ax.axis("off")
    for i, keys in cols.items():
        x = i * DX
        ax.text(x, 6.05, titles[i], fontsize=11, fontweight="bold")
        for j, k in enumerate(keys):
            y = 5.2 - ROW.get(nodes[k]["name"], j) * 0.95
            pos[k] = (x, y)
            c = kind[i] if nodes[k]["resource_type"] != "snapshot" else 1
            ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0.02,rounding_size=0.08",
                                        fc=fill[c] if nodes[k]["resource_type"] != "snapshot" else "#e9f6ee",
                                        ec=edge[c] if nodes[k]["resource_type"] != "snapshot" else "#1f8a4c",
                                        lw=1.4))
            name = nodes[k]["name"] if nodes[k]["resource_type"] != "source" else f"raw.{nodes[k]['name']}"
            ax.text(x + 0.12, y + H / 2, name, va="center", fontsize=9.5)
    for k, v in nodes.items():
        for parent in v.get("depends_on", {}).get("nodes", []):
            if parent in pos and k in pos:
                (x1, y1), (x2, y2) = pos[parent], pos[k]
                rad = 0.0 if abs(y1 - y2) < 0.01 else (0.15 if y2 > y1 else -0.2)
                ax.annotate("", xy=(x2 - 0.02, y2 + H / 2), xytext=(x1 + W + 0.04, y1 + H / 2),
                            arrowprops=dict(arrowstyle="-|>", color="#8a8a8a", lw=1, mutation_scale=10,
                                            shrinkA=0, shrinkB=0, connectionstyle=f"arc3,rad={rad}"))
    ax.set_title("dbt lineage — pharmacy claims ELT", fontsize=14, loc="left")
    tests = sum(1 for v in m["nodes"].values() if v["resource_type"] == "test")
    fig.text(0.01, 0.015, f"{tests} data tests run with every `dbt build`.  {FOOT}", fontsize=8.5, color=INK2)
    fig.savefig(ASSETS / "dbt_lineage.png", facecolor="white", bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)


def spend_and_adherence(con: duckdb.DuckDBPyConnection) -> None:
    by_class = con.execute("""
        select therapeutic_class, sum(plan_paid) as paid from marts.mart_monthly_drug_spend
        group by 1 order by paid desc""").df()
    top = by_class.head(6).copy()
    other = by_class["paid"].iloc[6:].sum()
    top.loc[len(top)] = ["All other classes", other]
    monthly = con.execute("""
        select fill_month, sum(generic_fills) * 1.0 / sum(fills) as gdr, sum(plan_paid) / 3000 as pmpm
        from marts.mart_monthly_drug_spend group by 1 order by 1""").df()
    adh = con.execute("""
        select therapeutic_class, avg(case when is_adherent then 1.0 else 0 end) as rate, count(*) as n
        from marts.mart_member_adherence group by 1 order by rate""").df()

    fig = plt.figure(figsize=(16, 8.6), dpi=120)
    gs = fig.add_gridspec(2, 2, hspace=0.45, wspace=0.28, left=0.12, right=0.97, top=0.88, bottom=0.08)
    fig.text(0.02, 0.95, "Pharmacy Benefit Analytics — 2025", fontsize=18, fontweight="bold")
    fig.text(0.02, 0.92, "Marts built by dbt from synthetic prescription fills (3,000 members)", fontsize=10.5,
             color=INK2)

    ax = fig.add_subplot(gs[:, 0])
    t = top.iloc[::-1]
    ax.barh(t["therapeutic_class"], t["paid"], color=BLUE, height=0.6)
    for i, v in enumerate(t["paid"]):
        ax.text(v, i, f"  ${v / 1e6:.2f}M" if v >= 1e6 else f"  ${v / 1e3:.0f}K", va="center", fontsize=9,
                color=INK2)
    ax.xaxis.set_major_formatter(money)
    ax.set_xlim(0, t["paid"].max() * 1.25)
    ax.set_title("Plan paid by therapeutic class")

    ax = fig.add_subplot(gs[0, 1])
    ax.plot(monthly["fill_month"], monthly["pmpm"], color=BLUE, lw=2, marker="o", ms=4)
    ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: f"${v:.0f}"))
    ax.set_title("Plan paid per member per month (PMPM)")

    ax = fig.add_subplot(gs[1, 1])
    ax.barh(adh["therapeutic_class"], adh["rate"], color=ORANGE, height=0.6)
    ax.axvline(0.8, color=INK2, lw=1, ls="--")
    ax.text(0.805, len(adh) - 0.6, "80% target", fontsize=8.5, color=INK2)
    ax.xaxis.set_major_formatter(mt.PercentFormatter(1.0))
    ax.set_xlim(0.5, 0.9)
    ax.set_title("Members adherent (PDC ≥ 80%) by class")
    fig.text(0.02, 0.015, FOOT, fontsize=8.5, color=INK2)
    fig.savefig(ASSETS / "pharmacy_dashboard.png", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    lineage()
    con = duckdb.connect(str(ROOT / "warehouse.duckdb"), read_only=True)
    spend_and_adherence(con)
    print("wrote assets/dbt_lineage.png, assets/pharmacy_dashboard.png")
