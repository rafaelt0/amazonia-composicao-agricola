"""Generate publication-quality figures for the final report (Section 5 implementation)."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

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
        "figure.dpi": 180,
    }
)


def plot_fig1_shapley() -> None:
    df = pd.read_csv(TABLES_DIR / "tabela2_shapley_decomposicoes.csv")
    sub = df[
        (df["especificacao"] == "principal_746_G")
        & (df["grupo"].isin(["Metropolitanos", "Demais municípios"]))
    ].copy()

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), sharey=False)
    windows = ["2000-2024", "2017-2024"]
    titles = ["Janela longa: 2000–2024", "Janela curta (Escolhas): 2017–2024"]

    for ax, win, title in zip(axes, windows, titles):
        wdf = sub[sub["janela"] == win].set_index("grupo").loc[["Metropolitanos", "Demais municípios"]]
        x = np.arange(2)
        width = 0.26

        cf = wdf["CF_pp"].values
        cg = wdf["CG_pp"].values
        ds = wdf["ds_pp"].values

        # Error bars representing the range between the two update orders (not CIs)
        cf_err = np.vstack([cf - wdf["CF_min_pp"].values, wdf["CF_max_pp"].values - cf])
        cg_err = np.vstack([cg - wdf["CG_min_pp"].values, wdf["CG_max_pp"].values - cg])

        b1 = ax.bar(x - width, cf, width, label=r"$C_F$ (alimentos)", color="#2b8cbe", edgecolor="black", linewidth=0.6)
        b2 = ax.bar(x, cg, width, label=r"$C_G$ (soja + milho)", color="#e34a33", edgecolor="black", linewidth=0.6)
        b3 = ax.bar(x + width, ds, width, label=r"$\Delta s$ (total)", color="#636363", edgecolor="black", linewidth=0.6)

        ax.errorbar(x - width, cf, yerr=cf_err, fmt="none", ecolor="black", elinewidth=1.2, capsize=4)
        ax.errorbar(x, cg, yerr=cg_err, fmt="none", ecolor="black", elinewidth=1.2, capsize=4)

        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(["Metropolitanos\n(n = 133)", "Demais municípios\n(n = 613)"], fontsize=10)
        ax.set_ylabel("Variação da participação alimentar (p.p.)", fontsize=10)
        ax.set_title(title, fontsize=11, fontweight="bold")

        # Annotate values & CG/ds share below the lower whisker
        pad = 1.6 if win == "2000-2024" else 0.28
        for i in range(2):
            share_g = wdf["CG_over_ds_pct"].values[i]
            y_cf = wdf["CF_min_pp"].values[i] - pad
            y_cg = wdf["CG_min_pp"].values[i] - pad
            y_ds = ds[i] - pad
            ax.text(x[i] - width, y_cf, f"{cf[i]:.1f}", ha="center", va="top", fontsize=8.5, color="#1a5276", fontweight="bold")
            ax.text(x[i], y_cg, f"{cg[i]:.1f}\n({share_g:.0f}%)", ha="center", va="top", fontsize=8.5, color="#922b21", fontweight="bold")
            ax.text(x[i] + width, y_ds, f"{ds[i]:.1f}", ha="center", va="top", fontsize=8.5, color="#333333", fontweight="bold")

        ymin = min(ds.min(), wdf["CG_min_pp"].min()) * 1.32
        ax.set_ylim(ymin, 2.5 if win == "2000-2024" else 0.7)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=10, bbox_to_anchor=(0.5, 0.04))
    fig.suptitle("Decomposição de Shapley da variação da participação alimentar (amostra principal, n = 746)", fontsize=12, fontweight="bold", y=0.98)
    fig.text(0.5, 0.005, "Nota: Barras verticais pretas indicam a faixa entre as duas ordens de atualização (sensibilidade à regra, não intervalo de confiança).", ha="center", fontsize=8.5, color="#555555")
    plt.tight_layout(rect=[0, 0.10, 1, 0.94])
    out = FIGURES_DIR / "fig1_shapley_decomposicao.png"
    plt.savefig(out, bbox_inches="tight")
    plt.close()
    print(f"Saved {out}")


def plot_fig2_mapbiomas() -> None:
    df = pd.read_csv(TABLES_DIR / "tabela3b_mapbiomas_por_classe_dF.csv")
    sub = df[
        (df["grupo"].isin(["Metropolitanos", "Demais municípios"]))
        & (df["classe_dF"].isin(["Retração (ΔF < 0)", "Expansão (ΔF > 0)"]))
    ].copy()

    fig, axes = plt.subplots(2, 2, figsize=(12, 8.2))
    combos = [
        ("Metropolitanos", "2000-2024"),
        ("Demais municípios", "2000-2024"),
        ("Metropolitanos", "2017-2024"),
        ("Demais municípios", "2017-2024"),
    ]

    for ax, (grp, win) in zip(axes.flat, combos):
        cdf = sub[(sub["grupo"] == grp) & (sub["janela"] == win)].set_index("classe_dF")
        classes = ["Retração (ΔF < 0)", "Expansão (ΔF > 0)"]
        x = np.arange(2)
        w = 0.25

        veg = [cdf.loc[c, "d_veg_pct"] for c in classes]
        past = [cdf.loc[c, "d_past_pct"] for c in classes]
        soja = [cdf.loc[c, "d_soja_pct"] for c in classes]

        # Plot veg & pasture on left axis, and annotate soy separately (since soy % grows 500-2000% in 2000-2024)
        ax.bar(x - w / 2, veg, w, label="Vegetação nativa (%)", color="#238b45", edgecolor="black", linewidth=0.6)
        ax.bar(x + w / 2, past, w, label="Pastagem (%)", color="#fe9929", edgecolor="black", linewidth=0.6)
        ax.axhline(0, color="black", linewidth=0.8)

        labels_x = [
            f"Retração (ΔF < 0)\n(n = {int(cdf.loc['Retração (ΔF < 0)', 'n_municipios'])})",
            f"Expansão (ΔF > 0)\n(n = {int(cdf.loc['Expansão (ΔF > 0)', 'n_municipios'])})",
        ]
        ax.set_xticks(x)
        ax.set_xticklabels(labels_x, fontsize=9.5)
        ax.set_ylabel("Variação proporcional (%)", fontsize=9.5)
        ax.set_title(f"{grp} — {win}", fontsize=10.5, fontweight="bold")

        span = max(max(past) - min(veg), 15.0)
        pad_lbl = span * 0.035
        for i in range(2):
            ax.text(x[i] - w / 2, veg[i] - pad_lbl, f"{veg[i]:+.1f}%", ha="center", va="top", fontsize=8.5, fontweight="bold", color="#1b5e20")
            ax.text(x[i] + w / 2, past[i] + pad_lbl, f"{past[i]:+.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#b35806")
            soja_str = f"Soja mapeada: {soja[i]:+,.0f}%" if pd.notna(soja[i]) else "Soja mapeada: n/d"
            ax.text(x[i], 0.95, soja_str, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8.5, bbox=dict(boxstyle="round,pad=0.25", facecolor="#f7f7f7", edgecolor="#cccccc"))

        ymin = min(min(veg), 0) - span * 0.18
        ymax = max(max(past), 10) + span * 0.38
        ax.set_ylim(ymin, ymax)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, fontsize=10, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("Variação proporcional de cobertura da terra (MapBiomas Col. 10.1) segundo sinal de ΔF municipal", fontsize=12, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0.04, 1, 0.95])
    out = FIGURES_DIR / "fig2_mapbiomas_por_classe_dF.png"
    plt.savefig(out, bbox_inches="tight")
    plt.close()
    print(f"Saved {out}")


def plot_fig3_costs() -> None:
    df = pd.read_csv(TABLES_DIR / "tabela4_custos_conab_receitas_pam2024.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6))
    labels = ["Mandioca\nSanta Luzia (MA)\n(Familiar, baixa tec.)", "Soja\nBalsas (MA)\n(Empresarial, alta tec.)"]
    x = np.arange(2)
    w = 0.25

    # Panel A: R$/ha (c_i vs Revenue under PAM yield vs Revenue under Conab yield)
    ci = df["c_i_ha"].values
    rev_pam = df["receita_prod_pam_ha"].values
    rev_conab = df["receita_prod_conab_ha"].values

    ax1.bar(x - w, ci, w, label=r"Custo não fundiário ($c_i$)", color="#d95f02", edgecolor="black", linewidth=0.6)
    ax1.bar(x, rev_pam, w, label="Receita (produtividade PAM)", color="#1b9e77", edgecolor="black", linewidth=0.6)
    ax1.bar(x + w, rev_conab, w, label="Receita (produtividade Conab)", color="#7570b3", edgecolor="black", linewidth=0.6)

    for i in range(2):
        ax1.text(x[i] - w, ci[i] + 300, f"R$ {ci[i]:,.0f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
        ax1.text(x[i], rev_pam[i] + 300, f"R$ {rev_pam[i]:,.0f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
        ax1.text(x[i] + w, rev_conab[i] + 300, f"R$ {rev_conab[i]:,.0f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9.5)
    ax1.set_ylabel("R$ por hectare (preços de 2024)", fontsize=10)
    ax1.set_title("A. Custo não fundiário vs. Receita por hectare", fontsize=10.5, fontweight="bold")
    ax1.set_ylim(0, max(rev_conab.max(), ci.max()) * 1.2)
    ax1.legend(frameon=False, fontsize=8.5, loc="upper right")

    # Panel B: Relative productivity (Break-even vs PAM vs Conab, normalized to Conab = 100% or separate bars)
    # Better: ratio of break-even yield to PAM yield and Conab yield
    r_pam = df["ratio_eq_vs_pam_pct"].values
    r_conab = df["ratio_eq_vs_conab_pct"].values
    w2 = 0.30
    ax2.bar(x - w2 / 2, r_pam, w2, label="Equilíbrio / Prod. PAM (%)", color="#1b9e77", edgecolor="black", linewidth=0.6)
    ax2.bar(x + w2 / 2, r_conab, w2, label="Equilíbrio / Prod. Conab (%)", color="#7570b3", edgecolor="black", linewidth=0.6)
    ax2.axhline(100, color="#b2182b", linestyle="--", linewidth=1.2, label="Limiar de equilíbrio (100%)")

    for i in range(2):
        ax2.text(x[i] - w2 / 2, r_pam[i] + 2.5, f"{r_pam[i]:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax2.text(x[i] + w2 / 2, r_conab[i] + 2.5, f"{r_conab[i]:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9.5)
    ax2.set_ylabel("Produtividade de equilíbrio (% da referência)", fontsize=10)
    ax2.set_title("B. Produtividade de equilíbrio (Receita = $c_i$)", fontsize=10.5, fontweight="bold")
    ax2.set_ylim(0, 148)
    ax2.legend(frameon=False, fontsize=8.5, loc="upper right")

    fig.suptitle("Comparação de custos (Conab mar/2024, safra 2024/25) e receitas implícitas (PAM 2024)", fontsize=12, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = FIGURES_DIR / "fig3_custos_receitas_conab_pam.png"
    plt.savefig(out, bbox_inches="tight")
    plt.close()
    print(f"Saved {out}")


if __name__ == "__main__":
    plot_fig1_shapley()
    plot_fig2_mapbiomas()
    plot_fig3_costs()
