"""Generate publication-quality figures in PT-BR for the final paper (PAM x MapBiomas).

Figures:
  1. fig1_shapley_decomposicao.png : Shapley decomposition (2000-2024 and 2017-2024)
  2. fig2_mapa_amazonia_legal.png  : Two-panel municipal map (Delta F_m and Delta Soy_m, 2000-2024)
  3. fig3_biomas_cobertura.png     : Comparable-scale land-cover changes by predominant biome (Amazonia vs. Cerrado)
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Polygon
from matplotlib.ticker import FuncFormatter

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
TABLES_DIR = Path("outputs/tables")
FIGURES_DIR = Path("outputs/figures")
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "figure.dpi": 220,
    }
)


def fmt_pt(val: float, decimals: int = 1, signed: bool = False) -> str:
    """Format number in Brazilian Portuguese (comma decimal, dot thousands, Unicode minus)."""
    if pd.isna(val):
        return "n/d"
    if abs(val) < 0.5 * (10 ** (-decimals)):
        val = 0.0
    sign = ""
    if val < 0:
        sign = "\u2212"
        val = -val
    elif signed and val > 0:
        sign = "+"
    s = f"{val:,.{decimals}f}"
    # Swap ',' and '.' for PT-BR
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sign}{s}"


def pt_axis_formatter(decimals: int = 0, suffix: str = "") -> FuncFormatter:
    return FuncFormatter(lambda x, _: f"{fmt_pt(x, decimals)}{suffix}")


# ---------------------------------------------------------------------------
# Figure 1: Shapley decomposition (PT-BR)
# ---------------------------------------------------------------------------
def plot_fig1_shapley() -> None:
    df = pd.read_csv(TABLES_DIR / "tabela2_shapley_decomposicoes.csv")
    sub = df[
        (df["especificacao"] == "principal_746_G")
        & (df["grupo"].isin(["Metropolitanos", "Demais municípios"]))
    ].copy()

    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.7), sharey=False)
    windows = ["2000-2024", "2017-2024"]
    titles = ["Janela longa: 2000\u20132024", "Janela curta: 2017\u20132024"]

    for ax, win, title in zip(axes, windows, titles):
        wdf = sub[sub["janela"] == win].set_index("grupo").loc[["Metropolitanos", "Demais municípios"]]
        x = np.arange(2)
        width = 0.26

        cf = wdf["CF_pp"].values
        cg = wdf["CG_pp"].values
        ds = wdf["ds_pp"].values

        cf_err = np.vstack([cf - wdf["CF_min_pp"].values, wdf["CF_max_pp"].values - cf])
        cg_err = np.vstack([cg - wdf["CG_min_pp"].values, wdf["CG_max_pp"].values - cg])

        ax.bar(x - width, cf, width, label=r"$C_F$ (alimentos)", color="#2b8cbe", edgecolor="#222222", linewidth=0.6)
        ax.bar(x, cg, width, label=r"$C_G$ (soja)", color="#d7301f", edgecolor="#222222", linewidth=0.6)
        ax.bar(x + width, ds, width, label=r"$\Delta s$ (total)", color="#636363", edgecolor="#222222", linewidth=0.6)

        ax.errorbar(x - width, cf, yerr=cf_err, fmt="none", ecolor="#111111", elinewidth=1.2, capsize=4)
        ax.errorbar(x, cg, yerr=cg_err, fmt="none", ecolor="#111111", elinewidth=1.2, capsize=4)

        ax.axhline(0, color="#111111", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(["Metropolitanos\n(n = 133)", "Demais municípios\n(n = 613)"], fontsize=9.8)
        ax.set_ylabel("Variação da participação alimentar (p.p.)", fontsize=9.8)
        ax.yaxis.set_major_formatter(pt_axis_formatter(0))
        ax.set_title(title, fontsize=11, fontweight="bold", pad=8)

        pad = 1.6 if win == "2000-2024" else 0.28
        for i in range(2):
            share_g = wdf["CG_over_ds_pct"].values[i]
            y_cf = wdf["CF_min_pp"].values[i] - pad
            y_cg = wdf["CG_min_pp"].values[i] - pad
            y_ds = ds[i] - pad
            ax.text(x[i] - width, y_cf, fmt_pt(cf[i], 1), ha="center", va="top", fontsize=8.6, color="#1a5276", fontweight="bold")
            ax.text(
                x[i],
                y_cg,
                f"{fmt_pt(cg[i], 1)}\n({fmt_pt(share_g, 1)}%)",
                ha="center",
                va="top",
                fontsize=8.6,
                color="#922b21",
                fontweight="bold",
            )
            ax.text(x[i] + width, y_ds, fmt_pt(ds[i], 1), ha="center", va="top", fontsize=8.6, color="#333333", fontweight="bold")

        ymin = min(ds.min(), wdf["CG_min_pp"].min()) * 1.32
        ax.set_ylim(ymin, 2.5 if win == "2000-2024" else 0.7)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=9.8, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle(
        "Decomposição de Shapley da variação da participação alimentar (amostra principal, n = 746)",
        fontsize=11.8,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0.07, 1, 0.94])
    out = FIGURES_DIR / "fig1_shapley_decomposicao.png"
    plt.savefig(out, bbox_inches="tight")
    plt.close()
    print(f"Saved {out}")


# ---------------------------------------------------------------------------
# Figure 2: Two-panel municipal map of the Legal Amazon (2000-2024)
# ---------------------------------------------------------------------------
def _iter_rings(geometry: dict) -> list[np.ndarray]:
    gtype = geometry.get("type")
    coords = geometry.get("coordinates", [])
    rings = []
    if gtype == "Polygon":
        if coords:
            rings.append(np.asarray(coords[0], dtype=float))
    elif gtype == "MultiPolygon":
        for poly in coords:
            if poly:
                rings.append(np.asarray(poly[0], dtype=float))
    return rings


def _draw_state_borders(ax: plt.Axes, uf_gj: dict) -> None:
    # Approximate label positions (lon, lat) for the 9 Legal Amazon states
    uf_labels = {
        "11": ("RO", -63.0, -10.8),
        "12": ("AC", -70.4, -9.2),
        "13": ("AM", -64.5, -4.0),
        "14": ("RR", -61.3, 2.0),
        "15": ("PA", -52.5, -4.5),
        "16": ("AP", -51.8, 1.4),
        "17": ("TO", -48.3, -10.0),
        "21": ("MA", -45.3, -5.0),
        "51": ("MT", -55.8, -13.0),
    }
    for feat in uf_gj.get("features", []):
        cod = str(feat.get("properties", {}).get("codarea", "")).strip()
        for ring in _iter_rings(feat["geometry"]):
            ax.plot(ring[:, 0], ring[:, 1], color="#222222", linewidth=0.75, zorder=4)
        if cod in uf_labels:
            sigla, lon, lat = uf_labels[cod]
            ax.text(
                lon,
                lat,
                sigla,
                fontsize=7.8,
                fontweight="bold",
                color="#1a1a1a",
                ha="center",
                va="center",
                zorder=6,
                bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.65),
            )


def plot_fig2_map_amazonia() -> None:
    mun_gj = json.loads((RAW_DIR / "malha_municipios_amazonia_legal.geojson").read_text(encoding="utf-8"))
    uf_gj = json.loads((RAW_DIR / "malha_estados_amazonia_legal.geojson").read_text(encoding="utf-8"))

    df = pd.read_csv(PROCESSED_DIR / "mun_746_F_and_mapbiomas.csv", dtype={"cd_mun": str})
    df["dF_00_24"] = df["F_2024"] - df["F_2000"]
    df["dSoja_00_24"] = df["soja_2024"] - df["soja_2000"]
    lookup = df.set_index("cd_mun").to_dict(orient="index")

    # Discrete bins for Delta F (ha)
    df_bounds = [-1e9, -5000, -1000, -100, 100, 1000, 5000, 1e9]
    df_colors = ["#8c1d18", "#d7301f", "#fc8d59", "#f2f2f2", "#91bfdb", "#4575b4", "#1d4e89"]
    df_labels = [
        "Menor que \u22125.000",
        "\u22125.000 a \u22121.000",
        "\u22121.000 a \u2212100",
        "\u2212100 a +100",
        "+100 a +1.000",
        "+1.000 a +5.000",
        "Acima de +5.000",
    ]
    df_cmap = mcolors.ListedColormap(df_colors)
    df_norm = mcolors.BoundaryNorm(df_bounds, df_cmap.N)

    # Discrete bins for Delta Soja mapeada (ha)
    soja_bounds = [-1e9, 100, 1000, 10000, 50000, 150000, 1e9]
    soja_colors = ["#f5f5f5", "#fef0d9", "#fdcc8a", "#fc8d59", "#e34a33", "#99000d"]
    soja_labels = [
        "Até 100 (ou recuo)",
        "100 a 1.000",
        "1.000 a 10.000",
        "10.000 a 50.000",
        "50.000 a 150.000",
        "Acima de 150.000",
    ]
    soja_cmap = mcolors.ListedColormap(soja_colors)
    soja_norm = mcolors.BoundaryNorm(soja_bounds, soja_cmap.N)

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 6.2))

    # Build polygon lists
    patches_a, colors_a = [], []
    patches_b, colors_b = [], []
    cerrado_patches = []
    cerrado_edge_counts: dict[tuple[tuple[float, float], tuple[float, float]], int] = {}

    for feat in mun_gj.get("features", []):
        cod = str(feat.get("properties", {}).get("codarea", "")).strip()
        rec = lookup.get(cod)
        rings = _iter_rings(feat["geometry"])
        if rec is None:
            col_a = "#d9d9d9"
            col_b = "#d9d9d9"
            is_cerrado = False
        else:
            col_a = df_cmap(df_norm(rec["dF_00_24"]))
            col_b = soja_cmap(soja_norm(rec["dSoja_00_24"]))
            is_cerrado = rec.get("bioma_predom") == "Cerrado"

        for ring in rings:
            patches_a.append(Polygon(ring, closed=True))
            colors_a.append(col_a)
            patches_b.append(Polygon(ring, closed=True))
            colors_b.append(col_b)
            if is_cerrado:
                cerrado_patches.append(Polygon(ring, closed=True))
                pts = [(round(float(x), 4), round(float(y), 4)) for x, y in ring]
                for p1, p2 in zip(pts[:-1], pts[1:]):
                    if p1 == p2:
                        continue
                    edge = (p1, p2) if p1 < p2 else (p2, p1)
                    cerrado_edge_counts[edge] = cerrado_edge_counts.get(edge, 0) + 1

    cerrado_boundary_segs = [list(edge) for edge, cnt in cerrado_edge_counts.items() if cnt == 1]

    panels = [
        (axes[0], patches_a, colors_a, df_colors, df_labels, "A. Variação da área alimentar municipal (\u0394F, ha)"),
        (axes[1], patches_b, colors_b, soja_colors, soja_labels, "B. Avanço da soja mapeada no MapBiomas (\u0394Soja, ha)"),
    ]

    for ax, patches, colors, leg_cols, leg_lbls, title in panels:
        pc = PatchCollection(patches, facecolors=colors, edgecolors="#888888", linewidths=0.14, zorder=2)
        ax.add_collection(pc)

        # High-contrast hatching + haloed boundary contour over Cerrado municipalities
        if cerrado_patches:
            pc_cer_light = PatchCollection(
                cerrado_patches,
                facecolors="none",
                edgecolors="#ffffff",
                linewidths=0.0,
                hatch="///",
                alpha=0.34,
                zorder=3,
            )
            ax.add_collection(pc_cer_light)
            pc_cer_dark = PatchCollection(
                cerrado_patches,
                facecolors="none",
                edgecolors="#1a1a1a",
                linewidths=0.0,
                hatch="///",
                alpha=0.38,
                zorder=3.1,
            )
            ax.add_collection(pc_cer_dark)

        _draw_state_borders(ax, uf_gj)

        if cerrado_boundary_segs:
            lc_halo = LineCollection(
                cerrado_boundary_segs,
                colors="#ffffff",
                linewidths=2.1,
                alpha=0.85,
                zorder=4.5,
            )
            lc_border = LineCollection(
                cerrado_boundary_segs,
                colors="#111111",
                linewidths=1.15,
                linestyles="--",
                zorder=4.6,
            )
            ax.add_collection(lc_halo)
            ax.add_collection(lc_border)

        ax.set_xlim(-74.5, -43.5)
        ax.set_ylim(-18.5, 5.8)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_title(title, fontsize=10.8, fontweight="bold", pad=6)

        handles = [
            mpatches.Patch(facecolor=c, edgecolor="#555555", linewidth=0.5, label=lbl)
            for c, lbl in zip(leg_cols, leg_lbls)
        ]
        handles.append(mpatches.Patch(facecolor="#d9d9d9", edgecolor="#555555", linewidth=0.5, label="Fora da amostra (n = 26)"))
        handles.append(
            mpatches.Patch(facecolor="white", edgecolor="#111111", linewidth=0.8, linestyle="--", hatch="///", alpha=0.75, label="Predominância Cerrado")
        )
        ax.legend(
            handles=handles,
            loc="lower left",
            frameon=True,
            facecolor="white",
            framealpha=0.92,
            edgecolor="#cccccc",
            fontsize=7.6,
            handlelength=1.4,
            labelspacing=0.35,
            borderpad=0.5,
        )

    fig.suptitle(
        "Distribuição espacial da variação da área alimentar e do avanço da soja na Amazônia Legal (2000\u20132024)",
        fontsize=12.2,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0.0, 1, 0.94])
    out = FIGURES_DIR / "fig2_mapa_amazonia_legal.png"
    plt.savefig(out, bbox_inches="tight")
    plt.close()
    print(f"Saved {out}")


# ---------------------------------------------------------------------------
# Figure 3: Land-cover changes by predominant biome (comparable scales)
# ---------------------------------------------------------------------------
def plot_fig3_biomes() -> None:
    df = pd.read_csv(TABLES_DIR / "tabela_bioma_shapley_mapbiomas.csv")
    sub = df[df["bioma"].isin(["Amazônia", "Cerrado"])].copy()

    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.5))
    windows = ["2000-2024", "2017-2024"]
    x = np.arange(2)
    w = 0.30
    gap = 0.035

    c_amz = "#1b7837"
    c_cer = "#d95f02"

    def get_vals(bioma: str, col: str) -> list[float]:
        s = sub[sub["bioma"] == bioma].set_index("janela")
        return [float(s.loc[win, col]) for win in windows]

    # Panel A: Native vegetation (%)
    ax = axes[0]
    amz_v = get_vals("Amazônia", "d_veg_pct")
    cer_v = get_vals("Cerrado", "d_veg_pct")
    amz_v_mha = [v / 1e6 for v in get_vals("Amazônia", "d_veg_ha")]
    cer_v_mha = [v / 1e6 for v in get_vals("Cerrado", "d_veg_ha")]

    ax.bar(x - w / 2 - gap, amz_v, w, label="Bioma Amazônia (n = 484)", color=c_amz, edgecolor="#222222", linewidth=0.6)
    ax.bar(x + w / 2 + gap, cer_v, w, label="Bioma Cerrado (n = 258)", color=c_cer, edgecolor="#222222", linewidth=0.6)
    ax.axhline(0, color="#111111", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(["2000\u20132024", "2017\u20132024"], fontsize=9.8)
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylabel("Variação proporcional (%)", fontsize=9.6)
    ax.yaxis.set_major_formatter(pt_axis_formatter(0, "%"))
    ax.set_title("A. Vegetação nativa", fontsize=10.6, fontweight="bold", pad=8)
    ax.set_ylim(-21.5, 1.5)
    for i in range(2):
        ax.text(
            x[i] - w / 2 - gap,
            amz_v[i] - 0.55,
            f"{fmt_pt(amz_v[i], 1)}%\n({fmt_pt(amz_v_mha[i], 1)} Mha)",
            ha="center",
            va="top",
            fontsize=7.8,
            fontweight="bold",
            color="#115326",
        )
        ax.text(
            x[i] + w / 2 + gap,
            cer_v[i] - 0.55,
            f"{fmt_pt(cer_v[i], 1)}%\n({fmt_pt(cer_v_mha[i], 1)} Mha)",
            ha="center",
            va="top",
            fontsize=7.8,
            fontweight="bold",
            color="#a63603",
        )

    # Panel B: Pasture (%)
    ax = axes[1]
    amz_p = get_vals("Amazônia", "d_past_pct")
    cer_p = get_vals("Cerrado", "d_past_pct")
    amz_p_mha = [v / 1e6 for v in get_vals("Amazônia", "d_past_ha")]
    cer_p_mha = [v / 1e6 for v in get_vals("Cerrado", "d_past_ha")]

    ax.bar(x - w / 2 - gap, amz_p, w, color=c_amz, edgecolor="#222222", linewidth=0.6)
    ax.bar(x + w / 2 + gap, cer_p, w, color=c_cer, edgecolor="#222222", linewidth=0.6)
    ax.axhline(0, color="#111111", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(["2000\u20132024", "2017\u20132024"], fontsize=9.8)
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylabel("Variação proporcional (%)", fontsize=9.6)
    ax.yaxis.set_major_formatter(pt_axis_formatter(0, "%"))
    ax.set_title("B. Pastagem", fontsize=10.6, fontweight="bold", pad=8)
    ax.set_ylim(-15, 88)
    for i in range(2):
        ax.text(
            x[i] - w / 2 - gap,
            amz_p[i] + 2.0,
            f"{fmt_pt(amz_p[i], 1, signed=True)}%\n({fmt_pt(amz_p_mha[i], 1, signed=True)} Mha)",
            ha="center",
            va="bottom",
            fontsize=7.8,
            fontweight="bold",
            color="#115326",
        )
        va_c = "bottom" if cer_p[i] >= 0 else "top"
        off_c = 2.0 if cer_p[i] >= 0 else -2.0
        ax.text(
            x[i] + w / 2 + gap,
            cer_p[i] + off_c,
            f"{fmt_pt(cer_p[i], 1, signed=True)}%\n({fmt_pt(cer_p_mha[i], 1, signed=True)} Mha)",
            ha="center",
            va=va_c,
            fontsize=7.8,
            fontweight="bold",
            color="#a63603",
        )

    # Panel C: Mapped soy (absolute Mha)
    ax = axes[2]
    amz_s = [v / 1e6 for v in get_vals("Amazônia", "d_soja_ha")]
    cer_s = [v / 1e6 for v in get_vals("Cerrado", "d_soja_ha")]
    amz_s_pct = get_vals("Amazônia", "d_soja_pct")
    cer_s_pct = get_vals("Cerrado", "d_soja_pct")

    ax.bar(x - w / 2 - gap, amz_s, w, color=c_amz, edgecolor="#222222", linewidth=0.6)
    ax.bar(x + w / 2 + gap, cer_s, w, color=c_cer, edgecolor="#222222", linewidth=0.6)
    ax.axhline(0, color="#111111", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(["2000\u20132024", "2017\u20132024"], fontsize=9.8)
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylabel("Expansão absoluta (milhões de ha)", fontsize=9.6)
    ax.yaxis.set_major_formatter(pt_axis_formatter(1))
    ax.set_title("C. Soja mapeada", fontsize=10.6, fontweight="bold", pad=8)
    ax.set_ylim(0, 6.0)
    for i in range(2):
        ax.text(
            x[i] - w / 2 - gap,
            amz_s[i] + 0.12,
            f"+{fmt_pt(amz_s[i], 2)} Mha\n({fmt_pt(amz_s_pct[i], 0, signed=True)}%)",
            ha="center",
            va="bottom",
            fontsize=7.8,
            fontweight="bold",
            color="#115326",
        )
        ax.text(
            x[i] + w / 2 + gap,
            cer_s[i] + 0.12,
            f"+{fmt_pt(cer_s[i], 2)} Mha\n({fmt_pt(cer_s_pct[i], 0, signed=True)}%)",
            ha="center",
            va="bottom",
            fontsize=7.8,
            fontweight="bold",
            color="#a63603",
        )

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, fontsize=10, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle(
        "Mudanças na cobertura da terra (MapBiomas Col. 10.1) por bioma predominante na Amazônia Legal",
        fontsize=11.8,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0.07, 1, 0.94])
    out = FIGURES_DIR / "fig3_biomas_cobertura.png"
    plt.savefig(out, bbox_inches="tight")
    plt.close()
    print(f"Saved {out}")


if __name__ == "__main__":
    plot_fig1_shapley()
    plot_fig2_map_amazonia()
    plot_fig3_biomes()
