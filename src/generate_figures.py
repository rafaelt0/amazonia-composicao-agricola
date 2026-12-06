"""Generate publication-quality figures in PT-BR for the final paper (PAM x MapBiomas).

Figures:
  0. fig0_series_temporais.png     : Annual time series (2000-2024) of F, F_sem_arroz, G, and s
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
        "axes.edgecolor": "#444444",
        "axes.linewidth": 0.75,
        "xtick.color": "#2b2b2b",
        "ytick.color": "#2b2b2b",
        "axes.labelcolor": "#222222",
        "axes.grid": False,
        "figure.dpi": 260,
        "savefig.facecolor": "white",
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

    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.45), sharey=False)
    windows = ["2000-2024", "2017-2024"]
    titles = [
        "A. Janela longa (2000\u20132024)",
        "B. Janela curta (2017\u20132024)",
    ]
    scale_notes = ["Escala: 0 a \u221270 p.p.", "Escala: 0 a \u221212 p.p."]

    c_cf = "#2c7fb8"
    c_cg = "#c94a38"
    c_ds = "#6e7681"

    for ax, win, title, snote in zip(axes, windows, titles, scale_notes):
        wdf = sub[sub["janela"] == win].set_index("grupo").loc[["Metropolitanos", "Demais municípios"]]
        x = np.arange(2)
        width = 0.23
        step = 0.255

        cf = wdf["CF_pp"].values
        cg = wdf["CG_pp"].values
        ds = wdf["ds_pp"].values

        cf_err = np.vstack([cf - wdf["CF_min_pp"].values, wdf["CF_max_pp"].values - cf])
        cg_err = np.vstack([cg - wdf["CG_min_pp"].values, wdf["CG_max_pp"].values - cg])

        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=0.28, linestyle="--", color="#aaaaaa", linewidth=0.65)

        ax.bar(x - step, cf, width, label=r"$C_F$ (alimentos)", color=c_cf, edgecolor="#222222", linewidth=0.55, zorder=3)
        ax.bar(x, cg, width, label=r"$C_G$ (soja)", color=c_cg, edgecolor="#222222", linewidth=0.55, zorder=3)
        ax.bar(
            x + step,
            ds,
            width,
            label=r"$\Delta s$ (total $= C_F + C_G$)",
            color=c_ds,
            edgecolor="#222222",
            linewidth=0.55,
            alpha=0.88,
            zorder=3,
        )

        ax.errorbar(
            x - step,
            cf,
            yerr=cf_err,
            fmt="none",
            ecolor="#1a1a1a",
            elinewidth=1.3,
            capsize=4,
            capthick=1.1,
            zorder=5,
        )
        ax.errorbar(
            x,
            cg,
            yerr=cg_err,
            fmt="none",
            ecolor="#1a1a1a",
            elinewidth=1.3,
            capsize=4,
            capthick=1.1,
            zorder=5,
        )

        ax.axhline(0, color="#222222", linewidth=0.9, zorder=4)
        ax.set_xticks(x)
        ax.set_xticklabels(["Metropolitanos\n(n = 133)", "Demais municípios\n(n = 613)"], fontsize=9.8)
        ax.set_xlim(-0.52, 1.52)
        ax.set_ylabel("Variação da participação alimentar (p.p.)", fontsize=9.6)
        ax.yaxis.set_major_formatter(pt_axis_formatter(0))
        ax.set_title(title, fontsize=11.0, fontweight="bold", pad=10, color="#1a1a1a")
        ax.text(
            0.98,
            0.04,
            snote,
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=8.1,
            color="#555555",
            style="italic",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#f7f7f7", edgecolor="#dddddd", linewidth=0.6),
        )

        pad = 1.8 if win == "2000-2024" else 0.30
        line_gap = 4.2 if win == "2000-2024" else 0.72
        for i in range(2):
            share_g = wdf["CG_over_ds_pct"].values[i]
            y_cf = wdf["CF_min_pp"].values[i] - pad
            y_cg = wdf["CG_min_pp"].values[i] - pad
            y_ds = ds[i] - pad
            ax.text(x[i] - step, y_cf, fmt_pt(cf[i], 1), ha="center", va="top", fontsize=8.8, color="#1a5276", fontweight="bold")
            ax.text(x[i], y_cg, fmt_pt(cg[i], 1), ha="center", va="top", fontsize=8.8, color="#922b21", fontweight="bold")
            ax.text(x[i], y_cg - line_gap, f"({fmt_pt(share_g, 1)}%)", ha="center", va="top", fontsize=8.0, color="#7b241c")
            ax.text(x[i] + step, y_ds, fmt_pt(ds[i], 1), ha="center", va="top", fontsize=8.8, color="#333333", fontweight="bold")

        ymin = -74.0 if win == "2000-2024" else -12.8
        ax.set_ylim(ymin, 2.5 if win == "2000-2024" else 0.65)

    handles, labels = axes[0].get_legend_handles_labels()
    whisker_proxy = plt.Line2D([0], [0], color="#1a1a1a", linewidth=1.3, marker="_", markersize=7, label="Faixa entre ordens")
    handles.append(whisker_proxy)
    labels.append("Faixa entre ordens")
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, fontsize=9.5, bbox_to_anchor=(0.5, 0.0))
    plt.tight_layout(rect=[0, 0.08, 1, 1.0], w_pad=2.4)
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
                fontsize=8.0,
                fontweight="bold",
                color="#1a1a1a",
                ha="center",
                va="center",
                zorder=6,
                bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#cccccc", linewidth=0.45, alpha=0.84),
            )


def plot_fig2_map_amazonia() -> None:
    mun_gj = json.loads((RAW_DIR / "malha_municipios_amazonia_legal.geojson").read_text(encoding="utf-8"))
    uf_gj = json.loads((RAW_DIR / "malha_estados_amazonia_legal.geojson").read_text(encoding="utf-8"))

    df = pd.read_csv(PROCESSED_DIR / "mun_746_F_and_mapbiomas.csv", dtype={"cd_mun": str})
    df["dF_00_24"] = df["F_2024"] - df["F_2000"]
    df["dSoja_00_24"] = df["soja_2024"] - df["soja_2000"]
    lookup = df.set_index("cd_mun").to_dict(orient="index")

    # Discrete bins for Delta F (ha) - refined ColorBrewer RdBu palette
    df_bounds = [-1e9, -5000, -1000, -100, 100, 1000, 5000, 1e9]
    df_colors = ["#9e2024", "#d6453a", "#f4976c", "#f5f5f5", "#92c5de", "#4393c3", "#1d5b96"]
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

    # Discrete bins for Delta Soja mapeada (ha) - refined OrRd sequential palette + distinct contraction class
    soja_bounds = [-1e9, -1e-6, 100, 1000, 10000, 50000, 150000, 1e9]
    soja_colors = ["#bdd7e7", "#f5f5f5", "#fef0d9", "#fdd49e", "#fdbb84", "#e34a33", "#99000d"]
    soja_labels = [
        "Recuo (< 0)",
        "0 a 100",
        "100 a 1.000",
        "1.000 a 10.000",
        "10.000 a 50.000",
        "50.000 a 150.000",
        "Acima de 150.000",
    ]
    soja_cmap = mcolors.ListedColormap(soja_colors)
    soja_norm = mcolors.BoundaryNorm(soja_bounds, soja_cmap.N)

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.9))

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
        (axes[0], patches_a, colors_a, df_colors, df_labels, "A. Variação da área alimentar municipal (\u0394F, ha)", "Variação de F (ha)"),
        (axes[1], patches_b, colors_b, soja_colors, soja_labels, "B. Avanço da soja mapeada no MapBiomas (\u0394Soja, ha)", "Avanço da soja (ha)"),
    ]

    for ax, patches, colors, leg_cols, leg_lbls, title, leg_title in panels:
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
        ax.set_title(title, fontsize=11.2, fontweight="bold", pad=8, color="#1a1a1a")

        handles = [
            mpatches.Patch(facecolor=c, edgecolor="#555555", linewidth=0.5, label=lbl)
            for c, lbl in zip(leg_cols, leg_lbls)
        ]
        handles.append(mpatches.Patch(facecolor="#d9d9d9", edgecolor="#555555", linewidth=0.5, label="Fora da amostra (n = 26)"))
        handles.append(
            mpatches.Patch(facecolor="white", edgecolor="#111111", linewidth=0.8, linestyle="--", hatch="///", alpha=0.75, label="Predominância Cerrado")
        )
        leg = ax.legend(
            handles=handles,
            title=leg_title,
            title_fontsize=9.6,
            loc="lower left",
            frameon=True,
            facecolor="white",
            framealpha=0.95,
            edgecolor="#d0d0d0",
            fontsize=9.2,
            handlelength=1.45,
            labelspacing=0.34,
            borderpad=0.55,
        )
        leg.get_title().set_fontweight("bold")

    plt.tight_layout(w_pad=0.8)
    out = FIGURES_DIR / "fig2_mapa_amazonia_legal.png"
    plt.savefig(out, bbox_inches="tight")
    plt.close()
    print(f"Saved {out}")


# ---------------------------------------------------------------------------
# Figure 3: Land-cover changes by predominant biome across 3 institutional subperiods
# ---------------------------------------------------------------------------
def plot_fig3_biomes() -> None:
    df = pd.read_csv(TABLES_DIR / "extra_subperiods_2000_2008_2017_2024.csv")
    sub = df[df["grupo"].isin(["Bioma Amazônia", "Bioma Cerrado"])].copy()

    fig, axes = plt.subplots(1, 3, figsize=(13.4, 4.35))
    windows = ["2000-2008", "2008-2017", "2017-2024"]
    xlabels = ["2000\u201308", "2008\u201317", "2017\u201324"]
    x = np.arange(3)
    w = 0.34
    gap = 0.025

    c_amz = "#1f7a5a"
    c_cer = "#d96528"
    t_amz = "#13523c"
    t_cer = "#9e3f0e"

    def get_vals(grupo: str, col: str) -> list[float]:
        s = sub[sub["grupo"] == grupo].set_index("janela")
        return [float(s.loc[win, col]) for win in windows]

    # Panel A: Native vegetation (%)
    ax = axes[0]
    amz_v = get_vals("Bioma Amazônia", "dNat_pct")
    cer_v = get_vals("Bioma Cerrado", "dNat_pct")
    amz_v_mha = get_vals("Bioma Amazônia", "dNat_Mha")
    cer_v_mha = get_vals("Bioma Cerrado", "dNat_Mha")

    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.28, linestyle="--", color="#aaaaaa", linewidth=0.65)
    ax.bar(x - w / 2 - gap, amz_v, w, label="Bioma Amazônia (n = 484)", color=c_amz, edgecolor="#222222", linewidth=0.55, zorder=3)
    ax.bar(x + w / 2 + gap, cer_v, w, label="Bioma Cerrado (n = 258)", color=c_cer, edgecolor="#222222", linewidth=0.55, zorder=3)
    ax.axhline(0, color="#222222", linewidth=0.9, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels(xlabels, fontsize=9.6)
    ax.set_xlim(-0.56, 2.56)
    ax.set_ylabel("Variação proporcional (%)", fontsize=9.4)
    ax.yaxis.set_major_formatter(pt_axis_formatter(0, "%"))
    ax.set_title("A. Vegetação nativa", fontsize=10.8, fontweight="bold", pad=10, color="#1a1a1a")
    ax.set_ylim(-9.1, 0.7)
    ax.set_yticks([-8, -6, -4, -2, 0])
    for i in range(3):
        xa = x[i] - w / 2 - gap - 0.01
        xc = x[i] + w / 2 + gap + 0.01
        ax.text(xa, amz_v[i] - 0.22, f"{fmt_pt(amz_v[i], 1)}%", ha="center", va="top", fontsize=7.8, fontweight="bold", color=t_amz)
        ax.text(xa, amz_v[i] - 0.85, f"({fmt_pt(amz_v_mha[i], 1)})", ha="center", va="top", fontsize=6.9, color=t_amz)
        ax.text(xc, cer_v[i] - 0.22, f"{fmt_pt(cer_v[i], 1)}%", ha="center", va="top", fontsize=7.8, fontweight="bold", color=t_cer)
        ax.text(xc, cer_v[i] - 0.85, f"({fmt_pt(cer_v_mha[i], 1)})", ha="center", va="top", fontsize=6.9, color=t_cer)
    ax.text(0.02, 0.03, "Entre parênteses: Mha", transform=ax.transAxes, fontsize=7.0, style="italic", color="#555555")

    # Panel B: Pasture (%)
    ax = axes[1]
    amz_p = get_vals("Bioma Amazônia", "dPast_pct")
    cer_p = get_vals("Bioma Cerrado", "dPast_pct")
    amz_p_mha = get_vals("Bioma Amazônia", "dPast_Mha")
    cer_p_mha = get_vals("Bioma Cerrado", "dPast_Mha")

    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.28, linestyle="--", color="#aaaaaa", linewidth=0.65)
    ax.bar(x - w / 2 - gap, amz_p, w, color=c_amz, edgecolor="#222222", linewidth=0.55, zorder=3)
    ax.bar(x + w / 2 + gap, cer_p, w, color=c_cer, edgecolor="#222222", linewidth=0.55, zorder=3)
    ax.axhline(0, color="#222222", linewidth=0.9, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels(xlabels, fontsize=9.6)
    ax.set_xlim(-0.56, 2.56)
    ax.set_ylabel("Variação proporcional (%)", fontsize=9.4)
    ax.yaxis.set_major_formatter(pt_axis_formatter(0, "%"))
    ax.set_title("B. Pastagem", fontsize=10.8, fontweight="bold", pad=10, color="#1a1a1a")
    ax.set_ylim(-10.5, 49.0)
    ax.set_yticks([-10, 0, 10, 20, 30, 40])
    for i in range(3):
        xa = x[i] - w / 2 - gap
        xc = x[i] + w / 2 + gap
        ax.text(xa, amz_p[i] + 4.3, f"{fmt_pt(amz_p[i], 1, signed=True)}%", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=t_amz)
        ax.text(xa, amz_p[i] + 1.0, f"({fmt_pt(amz_p_mha[i], 1, signed=True)})", ha="center", va="bottom", fontsize=6.9, color=t_amz)
        if cer_p[i] >= 0:
            ax.text(xc, cer_p[i] + 4.3, f"{fmt_pt(cer_p[i], 1, signed=True)}%", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=t_cer)
            ax.text(xc, cer_p[i] + 1.0, f"({fmt_pt(cer_p_mha[i], 1, signed=True)})", ha="center", va="bottom", fontsize=6.9, color=t_cer)
        else:
            ax.text(xc, cer_p[i] - 1.2, f"{fmt_pt(cer_p[i], 1, signed=True)}%", ha="center", va="top", fontsize=7.8, fontweight="bold", color=t_cer)
            ax.text(xc, cer_p[i] - 4.8, f"({fmt_pt(cer_p_mha[i], 2, signed=True)})", ha="center", va="top", fontsize=6.9, color=t_cer)
    ax.text(0.02, 0.03, "Entre parênteses: Mha", transform=ax.transAxes, fontsize=7.0, style="italic", color="#555555")

    # Panel C: Mapped soy (absolute Mha)
    ax = axes[2]
    amz_s = get_vals("Bioma Amazônia", "dSoyMB_Mha")
    cer_s = get_vals("Bioma Cerrado", "dSoyMB_Mha")

    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.28, linestyle="--", color="#aaaaaa", linewidth=0.65)
    ax.bar(x - w / 2 - gap, amz_s, w, color=c_amz, edgecolor="#222222", linewidth=0.55, zorder=3)
    ax.bar(x + w / 2 + gap, cer_s, w, color=c_cer, edgecolor="#222222", linewidth=0.55, zorder=3)
    ax.axhline(0, color="#222222", linewidth=0.9, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels(xlabels, fontsize=9.6)
    ax.set_xlim(-0.56, 2.56)
    ax.set_ylabel("Expansão absoluta (milhões de ha)", fontsize=9.4)
    ax.yaxis.set_major_formatter(pt_axis_formatter(1))
    ax.set_title("C. Soja mapeada", fontsize=10.8, fontweight="bold", pad=10, color="#1a1a1a")
    ax.set_ylim(0, 2.85)
    ax.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0, 2.5])
    for i in range(3):
        xa = x[i] - w / 2 - gap
        xc = x[i] + w / 2 + gap
        ax.text(xa, amz_s[i] + 0.06, f"+{fmt_pt(amz_s[i], 2)}", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=t_amz)
        ax.text(xc, cer_s[i] + 0.06, f"+{fmt_pt(cer_s[i], 2)}", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=t_cer)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, fontsize=9.8, bbox_to_anchor=(0.5, 0.0))
    plt.tight_layout(rect=[0, 0.08, 1, 1.0], w_pad=2.0)
    out = FIGURES_DIR / "fig3_biomas_cobertura.png"
    plt.savefig(out, bbox_inches="tight")
    plt.close()
    print(f"Saved {out}")


# ---------------------------------------------------------------------------
# Figure 0: Annual time series 2000-2024 (F, F_sem_arroz, G, and s)
# ---------------------------------------------------------------------------
def plot_fig0_time_series() -> None:
    u = pd.read_csv(PROCESSED_DIR / "municipalities_universe.csv", dtype={"cd_mun": str})
    u746 = u[u["in_sample_746"]].copy()
    pam = pd.read_csv(
        PROCESSED_DIR / "pam_core_2000_2024.csv",
        dtype={"cd_mun": str, "crop_id": str, "var_id": str},
    )
    pam = pam[pam["cd_mun"].isin(set(u746["cd_mun"])) & (pam["var_id"] == "8331")].copy()
    pam["val"] = pd.to_numeric(pam["raw_val"], errors="coerce").fillna(0.0)
    pam = pam.merge(u746[["cd_mun", "is_metro"]], on="cd_mun", how="left")

    f_ids = {"40102", "40112", "40119", "40104", "40136", "40092", "40120", "40151", "40261"}
    f_no_rice = f_ids - {"40102"}

    def agg_group(is_metro: bool) -> pd.DataFrame:
        sub = pam[pam["is_metro"] == is_metro]
        yrs = sorted(sub["year"].unique())
        f_s = sub[sub["crop_id"].isin(f_ids)].groupby("year")["val"].sum().reindex(yrs, fill_value=0.0)
        fnr_s = sub[sub["crop_id"].isin(f_no_rice)].groupby("year")["val"].sum().reindex(yrs, fill_value=0.0)
        g_s = sub[sub["crop_id"] == "40124"].groupby("year")["val"].sum().reindex(yrs, fill_value=0.0)
        s_pct = 100.0 * f_s / (f_s + g_s)
        return pd.DataFrame(
            {
                "year": yrs,
                "F_Mha": f_s.values / 1e6,
                "Fnr_Mha": fnr_s.values / 1e6,
                "G_Mha": g_s.values / 1e6,
                "s_pct": s_pct.values,
            }
        )

    dm = agg_group(True)
    dd = agg_group(False)

    fig, axes = plt.subplots(1, 3, figsize=(12.4, 4.15))
    c_f = "#2c7fb8"
    c_g = "#c94a38"
    c_metro = "#1f4e79"
    c_demais = "#b86b24"

    # Panel A: Metropolitanos
    ax = axes[0]
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.28, linestyle="--", color="#aaaaaa", linewidth=0.65)
    for yr_mark in (2008, 2017):
        ax.axvline(yr_mark, color="#777777", linestyle=":", linewidth=0.95, zorder=2)
    ax.text(2008, 1.82, "2008", ha="center", va="bottom", fontsize=7.6, color="#555555", bbox=dict(facecolor="white", edgecolor="none", pad=1.0, alpha=0.85))
    ax.text(2017, 1.82, "2017", ha="center", va="bottom", fontsize=7.6, color="#555555", bbox=dict(facecolor="white", edgecolor="none", pad=1.0, alpha=0.85))

    ax.plot(dm["year"], dm["G_Mha"], color=c_g, linewidth=2.2, label="Soja ($G$)", zorder=4)
    ax.plot(dm["year"], dm["F_Mha"], color=c_f, linewidth=2.1, label="Alimentos ($F$)", zorder=4)
    ax.plot(
        dm["year"],
        dm["Fnr_Mha"],
        color=c_f,
        linewidth=1.4,
        linestyle="--",
        alpha=0.85,
        label=r"$F_{\mathrm{sem\ arroz}}$",
        zorder=3,
    )
    ax.set_title("A. Metropolitanos ($n = 133$)", fontsize=10.4, fontweight="bold", pad=12, color="#1a1a1a")
    ax.set_ylabel("Área plantada (milhões de ha)", fontsize=9.2)
    ax.set_xlim(2000, 2024.8)
    ax.set_ylim(0, 1.96)
    ax.set_yticks([0.0, 0.4, 0.8, 1.2, 1.6])
    ax.set_xticks([2000, 2006, 2012, 2018, 2024])
    ax.yaxis.set_major_formatter(pt_axis_formatter(1))
    ax.text(2024.2, dm["G_Mha"].iloc[-1], fmt_pt(dm["G_Mha"].iloc[-1], 2), va="center", ha="left", fontsize=7.8, fontweight="bold", color=c_g)
    ax.text(2024.2, dm["F_Mha"].iloc[-1] + 0.03, fmt_pt(dm["F_Mha"].iloc[-1], 2), va="center", ha="left", fontsize=7.8, fontweight="bold", color=c_f)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.90), frameon=True, facecolor="white", framealpha=0.9, edgecolor="none", fontsize=8.0)

    # Panel B: Demais municípios
    ax = axes[1]
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.28, linestyle="--", color="#aaaaaa", linewidth=0.65)
    for yr_mark in (2008, 2017):
        ax.axvline(yr_mark, color="#777777", linestyle=":", linewidth=0.95, zorder=2)
    ax.text(2008, 15.7, "2008", ha="center", va="bottom", fontsize=7.6, color="#555555", bbox=dict(facecolor="white", edgecolor="none", pad=1.0, alpha=0.85))
    ax.text(2017, 15.7, "2017", ha="center", va="bottom", fontsize=7.6, color="#555555", bbox=dict(facecolor="white", edgecolor="none", pad=1.0, alpha=0.85))

    ax.plot(dd["year"], dd["G_Mha"], color=c_g, linewidth=2.2, label="Soja ($G$)", zorder=4)
    ax.plot(dd["year"], dd["F_Mha"], color=c_f, linewidth=2.1, label="Alimentos ($F$)", zorder=4)
    ax.plot(
        dd["year"],
        dd["Fnr_Mha"],
        color=c_f,
        linewidth=1.4,
        linestyle="--",
        alpha=0.85,
        label=r"$F_{\mathrm{sem\ arroz}}$",
        zorder=3,
    )
    ax.set_title("B. Demais municípios ($n = 613$)", fontsize=10.4, fontweight="bold", pad=12, color="#1a1a1a")
    ax.set_xlim(2000, 2024.8)
    ax.set_ylim(0, 17.0)
    ax.set_yticks([0, 4, 8, 12, 16])
    ax.set_xticks([2000, 2006, 2012, 2018, 2024])
    ax.yaxis.set_major_formatter(pt_axis_formatter(0))
    ax.text(2024.2, dd["G_Mha"].iloc[-1], fmt_pt(dd["G_Mha"].iloc[-1], 1), va="center", ha="left", fontsize=7.8, fontweight="bold", color=c_g)
    ax.text(2024.2, dd["F_Mha"].iloc[-1] + 0.15, fmt_pt(dd["F_Mha"].iloc[-1], 2), va="center", ha="left", fontsize=7.8, fontweight="bold", color=c_f)

    # Panel C: Participação alimentar s (%)
    ax = axes[2]
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.28, linestyle="--", color="#aaaaaa", linewidth=0.65)
    for yr_mark in (2008, 2017):
        ax.axvline(yr_mark, color="#777777", linestyle=":", linewidth=0.95, zorder=2)
    ax.text(2008, 79.0, "2008", ha="center", va="bottom", fontsize=7.6, color="#555555", bbox=dict(facecolor="white", edgecolor="none", pad=1.0, alpha=0.85))
    ax.text(2017, 79.0, "2017", ha="center", va="bottom", fontsize=7.6, color="#555555", bbox=dict(facecolor="white", edgecolor="none", pad=1.0, alpha=0.85))

    ax.plot(dm["year"], dm["s_pct"], color=c_metro, linewidth=2.2, label="Metropolitanos", zorder=4)
    ax.plot(dd["year"], dd["s_pct"], color=c_demais, linewidth=2.2, label="Demais municípios", zorder=4)
    ax.set_title("C. Participação alimentar $s$ (%)", fontsize=10.4, fontweight="bold", pad=12, color="#1a1a1a")
    ax.set_ylabel("Participação alimentar (%)", fontsize=9.2)
    ax.set_xlim(2000, 2024.8)
    ax.set_ylim(0, 85.0)
    ax.set_yticks([0, 20, 40, 60, 80])
    ax.set_xticks([2000, 2006, 2012, 2018, 2024])
    ax.yaxis.set_major_formatter(pt_axis_formatter(0, "%"))
    ax.text(2024.2, dm["s_pct"].iloc[-1] + 1.0, f"{fmt_pt(dm['s_pct'].iloc[-1], 1)}%", va="center", ha="left", fontsize=7.8, fontweight="bold", color=c_metro)
    ax.text(2024.2, dd["s_pct"].iloc[-1] - 0.5, f"{fmt_pt(dd['s_pct'].iloc[-1], 1)}%", va="center", ha="left", fontsize=7.8, fontweight="bold", color=c_demais)
    ax.legend(loc="upper right", bbox_to_anchor=(1.0, 0.88), frameon=True, facecolor="white", framealpha=0.9, edgecolor="none", fontsize=8.0)

    plt.tight_layout(w_pad=2.1)
    out = FIGURES_DIR / "fig0_series_temporais.png"
    plt.savefig(out, bbox_inches="tight")
    plt.close()
    print(f"Saved {out}")


if __name__ == "__main__":
    plot_fig0_time_series()
    plot_fig1_shapley()
    plot_fig2_map_amazonia()
    plot_fig3_biomes()
