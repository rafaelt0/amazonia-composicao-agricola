"""Step 4: Compute F, G, O, s, excluded food crops, and Shapley decompositions
for both windows (2000-2024 and 2017-2024) and both robustness tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

PROCESSED_DIR = Path("data/processed")
TABLES_DIR = Path("outputs/tables")
TABLES_DIR.mkdir(parents=True, exist_ok=True)

F_CROPS = {
    "40102": "Arroz (em casca)",
    "40112": "Feijão (em grão)",
    "40119": "Mandioca",
    "40104": "Batata-doce",
    "40136": "Banana (cacho)",
    "40092": "Abacaxi",
    "40120": "Melancia",
    "40151": "Laranja",
    "40261": "Mamão",
}

G_CROPS = {
    "40124": "Soja (em grão)",
    "40122": "Milho (em grão)",
}

# Excluded direct food crops with complete PAM series since 2000
EXCLUDED_FOOD_SERIES_2000 = {
    "40145": "Coco-da-baía*",
    "40152": "Limão",
    "40263": "Maracujá",
    "40143": "Castanha de caju",
    "40101": "Amendoim (em casca)",
    "40126": "Tomate",
    "40149": "Goiaba",
    "40266": "Palmito",
    "40262": "Manga",
    "40111": "Fava (em grão)",
    "40271": "Tangerina",
    "40121": "Melão",
    "40129": "Abacate",
    "40274": "Uva",
    "40107": "Cebola",
    "40105": "Batata-inglesa",
    "40260": "Maçã",
    "40148": "Figo",
}

ACAI_ID = "45982"


def shapley_decomp(f0: float, g0: float, f1: float, g1: float) -> dict:
    """Exact two-component Shapley decomposition of h(F, G) = F / (F + G)."""
    def h(f: float, g: float) -> float:
        return f / (f + g)

    s0 = h(f0, g0)
    s1 = h(f1, g1)
    ds = s1 - s0

    # Order 1: update F first, then G
    df_ord1 = h(f1, g0) - h(f0, g0)
    dg_ord1 = h(f1, g1) - h(f1, g0)

    # Order 2: update G first, then F
    dg_ord2 = h(f0, g1) - h(f0, g0)
    df_ord2 = h(f1, g1) - h(f0, g1)

    cf = 0.5 * (df_ord1 + df_ord2)
    cg = 0.5 * (dg_ord1 + dg_ord2)

    same_sign = (cf * cg) > 0 and abs(ds) > 1e-12
    cg_share = (cg / ds) * 100.0 if same_sign else np.nan

    return {
        "s0_pct": s0 * 100.0,
        "s1_pct": s1 * 100.0,
        "ds_pp": ds * 100.0,
        "CF_pp": cf * 100.0,
        "CF_ord1_pp": df_ord1 * 100.0,
        "CF_ord2_pp": df_ord2 * 100.0,
        "CF_min_pp": min(df_ord1, df_ord2) * 100.0,
        "CF_max_pp": max(df_ord1, df_ord2) * 100.0,
        "CG_pp": cg * 100.0,
        "CG_ord1_pp": dg_ord1 * 100.0,
        "CG_ord2_pp": dg_ord2 * 100.0,
        "CG_min_pp": min(dg_ord1, dg_ord2) * 100.0,
        "CG_max_pp": max(dg_ord1, dg_ord2) * 100.0,
        "same_sign": same_sign,
        "CG_over_ds_pct": cg_share,
    }


def load_clean_pam() -> tuple[pd.DataFrame, pd.DataFrame]:
    u = pd.read_csv(PROCESSED_DIR / "municipalities_universe.csv", dtype={"cd_mun": str})
    p = pd.read_csv(
        PROCESSED_DIR / "pam_all_crops_2000_2017_2024.csv",
        dtype={"cd_mun": str, "crop_id": str, "var_id": str},
    )
    p["val"] = pd.to_numeric(p["raw_val"].replace({"-": "0"}), errors="coerce")
    p = p.merge(u[["cd_mun", "uf", "nm_mun", "is_metro", "in_sample_746", "in_sample_754"]], on="cd_mun")
    return u, p


def build_mun_year_panel(p: pd.DataFrame, sample_col: str) -> pd.DataFrame:
    sub = p[p[sample_col]].copy()
    sub["val_z"] = sub["val"].fillna(0.0)

    def agg_group(crop_ids: set[str], name: str) -> pd.DataFrame:
        return (
            sub[sub["crop_id"].isin(crop_ids)]
            .groupby(["cd_mun", "is_metro", "year"], as_index=False)["val_z"]
            .sum()
            .rename(columns={"val_z": name})
        )

    df_f = agg_group(set(F_CROPS.keys()), "F")
    df_g = agg_group(set(G_CROPS.keys()), "G")
    df_tot = agg_group({"0"}, "Total_PAM")
    df_soja = agg_group({"40124"}, "Soja")
    df_milho = agg_group({"40122"}, "Milho")
    df_mand = agg_group({"40119"}, "Mandioca")
    df_arr = agg_group({"40102"}, "Arroz")
    df_excl = agg_group(set(EXCLUDED_FOOD_SERIES_2000.keys()), "Excl_food_2000")
    df_acai = agg_group({ACAI_ID}, "Acai")

    panel = df_tot
    for d in [df_f, df_g, df_soja, df_milho, df_mand, df_arr, df_excl, df_acai]:
        panel = panel.merge(d, on=["cd_mun", "is_metro", "year"], how="left")
    panel = panel.fillna(0.0)
    panel["O"] = panel["Total_PAM"] - panel["F"]
    return panel


def main() -> None:
    u, p = load_clean_pam()

    # 1. Aggregate summary of F, G, O, s, excluded food crops (746 and 754)
    summary_rows = []
    shapley_rows = []

    for sample_name, sample_col in [("principal_746", "in_sample_746"), ("robustez_754", "in_sample_754")]:
        panel = build_mun_year_panel(p, sample_col)
        panel.to_csv(PROCESSED_DIR / f"mun_panel_{sample_name}.csv", index=False)

        groups = [
            ("Metropolitanos", panel[panel["is_metro"]]),
            ("Demais municípios", panel[~panel["is_metro"]]),
            ("Amazônia Legal (total)", panel),
        ]

        for g_label, gdf in groups:
            n_muns = gdf["cd_mun"].nunique()
            agg = gdf.groupby("year")[["Total_PAM", "F", "G", "O", "Soja", "Milho", "Mandioca", "Arroz", "Excl_food_2000", "Acai"]].sum()

            for yr in [2000, 2017, 2024]:
                r = agg.loc[yr]
                s_fg = r["F"] / (r["F"] + r["G"]) * 100.0
                s_fo = r["F"] / r["Total_PAM"] * 100.0
                summary_rows.append(
                    {
                        "amostra": sample_name,
                        "grupo": g_label,
                        "n_municipios": n_muns,
                        "ano": yr,
                        "F_ha": r["F"],
                        "G_ha": r["G"],
                        "Soja_ha": r["Soja"],
                        "Milho_ha": r["Milho"],
                        "Total_PAM_ha": r["Total_PAM"],
                        "O_ha": r["O"],
                        "s_FG_pct": s_fg,
                        "s_Total_pct": s_fo,
                        "Mandioca_Arroz_pct_F": (r["Mandioca"] + r["Arroz"]) / r["F"] * 100.0,
                        "Excl_food_2000_ha": r["Excl_food_2000"],
                        "Excl_food_2000_pct_F": r["Excl_food_2000"] / r["F"] * 100.0,
                        "Acai_ha": r["Acai"],
                        "Acai_pct_F": r["Acai"] / r["F"] * 100.0,
                    }
                )

            # Shapley decompositions for both windows
            for y0, y1 in [(2000, 2024), (2017, 2024)]:
                # Main denominator: G = Soja + Milho
                res_g = shapley_decomp(agg.loc[y0, "F"], agg.loc[y0, "G"], agg.loc[y1, "F"], agg.loc[y1, "G"])
                shapley_rows.append(
                    {
                        "especificacao": f"{sample_name}_G",
                        "amostra": sample_name,
                        "denominador": "F + G (Soja + Milho)",
                        "grupo": g_label,
                        "n_municipios": n_muns,
                        "janela": f"{y0}-{y1}",
                        "F0_ha": agg.loc[y0, "F"],
                        "F1_ha": agg.loc[y1, "F"],
                        "dF_pct": (agg.loc[y1, "F"] / agg.loc[y0, "F"] - 1.0) * 100.0,
                        "X0_ha": agg.loc[y0, "G"],
                        "X1_ha": agg.loc[y1, "G"],
                        "dX_pct": (agg.loc[y1, "G"] / agg.loc[y0, "G"] - 1.0) * 100.0,
                        **res_g,
                    }
                )

                # Robustness denominator: O = Total PAM - F (main 746, plus 754 for completeness)
                res_o = shapley_decomp(agg.loc[y0, "F"], agg.loc[y0, "O"], agg.loc[y1, "F"], agg.loc[y1, "O"])
                shapley_rows.append(
                    {
                        "especificacao": f"{sample_name}_O",
                        "amostra": sample_name,
                        "denominador": "Total PAM (F + O)",
                        "grupo": g_label,
                        "n_municipios": n_muns,
                        "janela": f"{y0}-{y1}",
                        "F0_ha": agg.loc[y0, "F"],
                        "F1_ha": agg.loc[y1, "F"],
                        "dF_pct": (agg.loc[y1, "F"] / agg.loc[y0, "F"] - 1.0) * 100.0,
                        "X0_ha": agg.loc[y0, "O"],
                        "X1_ha": agg.loc[y1, "O"],
                        "dX_pct": (agg.loc[y1, "O"] / agg.loc[y0, "O"] - 1.0) * 100.0,
                        **res_o,
                    }
                )

    df_summary = pd.DataFrame(summary_rows)
    df_shapley = pd.DataFrame(shapley_rows)
    df_summary.to_csv(TABLES_DIR / "tabela1_areas_F_G_s.csv", index=False)
    df_shapley.to_csv(TABLES_DIR / "tabela2_shapley_decomposicoes.csv", index=False)

    # 2. Detailed breakdown of F crops and excluded food crops (principal 746)
    sub746 = p[p["in_sample_746"]].copy()
    sub746["val_z"] = sub746["val"].fillna(0.0)
    crop_rows = []
    for cat_label, crop_dict in [
        ("Grupo F (9 alimentares)", F_CROPS),
        ("Grupo G (soja e milho)", G_CROPS),
        ("Alimentares excluídas (série 2000-2024)", EXCLUDED_FOOD_SERIES_2000),
        ("Açaí (série incompleta desde 2000)", {ACAI_ID: "Açaí"}),
    ]:
        for cid, cname in crop_dict.items():
            csub = sub746[sub746["crop_id"] == cid]
            for is_m, g_lbl in [(True, "Metropolitanos"), (False, "Demais municípios")]:
                gdf = csub[csub["is_metro"] == is_m].groupby("year")["val_z"].sum()
                a00 = float(gdf.get(2000, 0.0))
                a17 = float(gdf.get(2017, 0.0))
                a24 = float(gdf.get(2024, 0.0))
                crop_rows.append(
                    {
                        "categoria": cat_label,
                        "crop_id": cid,
                        "cultura": cname,
                        "grupo": g_lbl,
                        "ha_2000": a00,
                        "ha_2017": a17,
                        "ha_2024": a24,
                        "var_2000_2024_pct": ((a24 / a00) - 1.0) * 100.0 if a00 > 0 else np.nan,
                        "var_2017_2024_pct": ((a24 / a17) - 1.0) * 100.0 if a17 > 0 else np.nan,
                    }
                )
    df_crops = pd.DataFrame(crop_rows)
    df_crops.to_csv(TABLES_DIR / "tabela1b_culturas_detalhado.csv", index=False)

    # Print formatted results
    pd.set_option("display.max_columns", 30)
    pd.set_option("display.width", 180)
    print("\n=== TABELA 1: F, G, s E CULTURAS ALIMENTARES EXCLUÍDAS (AMOSTRA PRINCIPAL 746) ===")
    t1 = df_summary[df_summary["amostra"] == "principal_746"].copy()
    print(
        t1[
            [
                "grupo",
                "ano",
                "F_ha",
                "G_ha",
                "Total_PAM_ha",
                "s_FG_pct",
                "s_Total_pct",
                "Excl_food_2000_ha",
                "Excl_food_2000_pct_F",
                "Acai_ha",
                "Acai_pct_F",
            ]
        ].to_string(index=False)
    )

    print("\n=== TABELA 2: DECOMPOSIÇÃO DE SHAPLEY (PRINCIPAL 746 + ROBUSTEZ 754 + ROBUSTEZ O) ===")
    cols_sh = [
        "especificacao",
        "grupo",
        "janela",
        "s0_pct",
        "s1_pct",
        "ds_pp",
        "CF_pp",
        "CF_min_pp",
        "CF_max_pp",
        "CG_pp",
        "CG_min_pp",
        "CG_max_pp",
        "CG_over_ds_pct",
    ]
    print(df_shapley[df_shapley["especificacao"].isin(["principal_746_G", "robustez_754_G", "principal_746_O"])][cols_sh].to_string(index=False))


if __name__ == "__main__":
    main()
