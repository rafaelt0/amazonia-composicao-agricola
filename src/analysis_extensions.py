"""Step 6: Analytical extensions using PAM & MapBiomas data:
1. Biome disaggregation (Amazônia vs. Cerrado): Shapley + MapBiomas coverage changes.
2. Frontier rice sensitivity (F without rice): areas and Shapley decomposition.
3. Physical production (tonnes) and implicit yield (t/ha) for key food crops & soy.
4. Spatial geography: top states/RMs in metropolitan soy, top expanding metro municipalities,
   and where interior rice contracted.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from analysis_shapley import shapley_decomp

PROCESSED_DIR = Path("data/processed")
TABLES_DIR = Path("outputs/tables")
TABLES_DIR.mkdir(parents=True, exist_ok=True)


def pct_change(v0: float, v1: float) -> float:
    if v0 <= 0:
        return np.nan
    return (v1 - v0) / v0 * 100.0


def run_biome_analysis(panel: pd.DataFrame, mb: pd.DataFrame) -> pd.DataFrame:
    """Shapley decomposition and MapBiomas land-cover changes by predominant biome."""
    df_p = panel.merge(mb[["cd_mun", "bioma_predom"]], on="cd_mun", how="inner")
    assert df_p["cd_mun"].nunique() == 746

    print("\n=== CONTAGEM DE MUNICÍPIOS POR BIOMA PREDOMINANTE (n = 746) ===")
    counts = df_p[df_p["year"] == 2024].groupby(["bioma_predom", "is_metro"]).size().unstack(fill_value=0)
    counts["Total"] = counts.sum(axis=1)
    print(counts)

    rows = []
    # Main biome groups: Amazônia, Cerrado (and Pantanal reported for completeness)
    for bioma in ["Amazônia", "Cerrado", "Pantanal"]:
        sub_p = df_p[df_p["bioma_predom"] == bioma]
        sub_mb = mb[mb["bioma_predom"] == bioma]
        n_muns = sub_p["cd_mun"].nunique()
        n_metro = sub_p[sub_p["year"] == 2024]["is_metro"].sum()

        agg = sub_p.groupby("year")[["F", "G", "Arroz", "Mandioca", "Total_PAM"]].sum()
        for y0, y1 in [(2000, 2024), (2017, 2024)]:
            f0, f1 = float(agg.loc[y0, "F"]), float(agg.loc[y1, "F"])
            g0, g1 = float(agg.loc[y0, "G"]), float(agg.loc[y1, "G"])
            res = shapley_decomp(f0, g0, f1, g1)

            veg0, veg1 = float(sub_mb[f"veg_{y0}"].sum()), float(sub_mb[f"veg_{y1}"].sum())
            past0, past1 = float(sub_mb[f"past_{y0}"].sum()), float(sub_mb[f"past_{y1}"].sum())
            soja0, soja1 = float(sub_mb[f"soja_{y0}"].sum()), float(sub_mb[f"soja_{y1}"].sum())

            rows.append(
                {
                    "bioma": bioma,
                    "n_municipios": n_muns,
                    "n_metro": int(n_metro),
                    "janela": f"{y0}-{y1}",
                    "F0_ha": f0,
                    "F1_ha": f1,
                    "dF_pct": pct_change(f0, f1),
                    "G0_ha": g0,
                    "G1_ha": g1,
                    "dG_pct": pct_change(g0, g1),
                    "s0_pct": res["s0_pct"],
                    "s1_pct": res["s1_pct"],
                    "ds_pp": res["ds_pp"],
                    "CF_pp": res["CF_pp"],
                    "CG_pp": res["CG_pp"],
                    "CG_over_ds_pct": res["CG_over_ds_pct"],
                    "veg0_ha": veg0,
                    "veg1_ha": veg1,
                    "d_veg_ha": veg1 - veg0,
                    "d_veg_pct": pct_change(veg0, veg1),
                    "past0_ha": past0,
                    "past1_ha": past1,
                    "d_past_ha": past1 - past0,
                    "d_past_pct": pct_change(past0, past1),
                    "soja0_ha": soja0,
                    "soja1_ha": soja1,
                    "d_soja_ha": soja1 - soja0,
                    "d_soja_pct": pct_change(soja0, soja1),
                }
            )

    df_bio = pd.DataFrame(rows)
    df_bio.to_csv(TABLES_DIR / "tabela_bioma_shapley_mapbiomas.csv", index=False)
    print("\n=== DESAGREGAÇÃO POR BIOMA (SHAPLEY + MAPBIOMAS) ===")
    cols = [
        "bioma",
        "n_municipios",
        "janela",
        "dF_pct",
        "dG_pct",
        "s0_pct",
        "s1_pct",
        "ds_pp",
        "CF_pp",
        "CG_pp",
        "CG_over_ds_pct",
        "d_veg_pct",
        "d_veg_ha",
        "d_past_pct",
        "d_past_ha",
        "d_soja_pct",
        "d_soja_ha",
    ]
    print(df_bio[cols].to_string(index=False))
    return df_bio


def run_rice_sensitivity(panel: pd.DataFrame) -> pd.DataFrame:
    """Sensitivity analysis: F without rice (F_sem_arroz = F - Arroz) and Shapley."""
    p = panel.copy()
    p["F_sem_arroz"] = p["F"] - p["Arroz"]

    rows = []
    groups = [
        ("Metropolitanos", p[p["is_metro"]]),
        ("Demais municípios", p[~p["is_metro"]]),
        ("Amazônia Legal (total)", p),
    ]
    for g_label, gdf in groups:
        n_muns = gdf["cd_mun"].nunique()
        agg = gdf.groupby("year")[["F", "Arroz", "F_sem_arroz", "G"]].sum()
        for y0, y1 in [(2000, 2024), (2017, 2024)]:
            f0, f1 = float(agg.loc[y0, "F_sem_arroz"]), float(agg.loc[y1, "F_sem_arroz"])
            g0, g1 = float(agg.loc[y0, "G"]), float(agg.loc[y1, "G"])
            res = shapley_decomp(f0, g0, f1, g1)
            df_tot = float(agg.loc[y1, "F"] - agg.loc[y0, "F"])
            d_arr = float(agg.loc[y1, "Arroz"] - agg.loc[y0, "Arroz"])
            rows.append(
                {
                    "grupo": g_label,
                    "n_municipios": n_muns,
                    "janela": f"{y0}-{y1}",
                    "F_sem_arroz_0_ha": f0,
                    "F_sem_arroz_1_ha": f1,
                    "dF_sem_arroz_ha": f1 - f0,
                    "dF_sem_arroz_pct": pct_change(f0, f1),
                    "dArroz_ha": d_arr,
                    "arroz_share_of_dF_pct": (d_arr / df_tot * 100.0) if abs(df_tot) > 0 else np.nan,
                    **res,
                }
            )

    df_rice = pd.DataFrame(rows)
    df_rice.to_csv(TABLES_DIR / "tabela_sensibilidade_sem_arroz.csv", index=False)
    print("\n=== SENSIBILIDADE SEM ARROZ (F_sem_arroz E SHAPLEY) ===")
    cols = [
        "grupo",
        "janela",
        "F_sem_arroz_0_ha",
        "F_sem_arroz_1_ha",
        "dF_sem_arroz_pct",
        "arroz_share_of_dF_pct",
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
    print(df_rice[cols].to_string(index=False))
    return df_rice


def run_production_and_yield(u: pd.DataFrame) -> pd.DataFrame:
    """Physical production (tonnes) and implicit yield (t/ha) for key food crops and soy."""
    area = pd.read_csv(
        PROCESSED_DIR / "pam_all_crops_2000_2017_2024.csv",
        dtype={"cd_mun": str, "crop_id": str, "var_id": str},
    )
    prod = pd.read_csv(
        PROCESSED_DIR / "pam_production_2000_2017_2024.csv",
        dtype={"cd_mun": str, "crop_id": str, "var_id": str},
    )

    u746 = u[u["in_sample_746"]][["cd_mun", "is_metro"]].copy()

    # Key crops with consistent tonnes across 2000-2024 + Banana (tonnes in 2017-2024 only)
    crops_meta = [
        ("40119", "Mandioca", True),
        ("40102", "Arroz (em casca)", True),
        ("40112", "Feijão (em grão)", True),
        ("40104", "Batata-doce", True),
        ("40136", "Banana (cacho)", False),  # 2000 was mil cachos; 2017 & 2024 are tonnes
        ("40124", "Soja (em grão)", True),
    ]
    target_ids = {c[0] for c in crops_meta}

    area = area[area["crop_id"].isin(target_ids)].merge(u746, on="cd_mun", how="inner")
    prod = prod[prod["crop_id"].isin(target_ids)].merge(u746, on="cd_mun", how="inner")

    area["val"] = pd.to_numeric(area["raw_val"].replace({"-": "0"}), errors="coerce").fillna(0.0)
    prod["val"] = pd.to_numeric(prod["raw_val"].replace({"-": "0"}), errors="coerce").fillna(0.0)

    rows = []
    for cid, cname, tonnes_2000_ok in crops_meta:
        for is_m, g_lbl in [(True, "Metropolitanos"), (False, "Demais municípios")]:
            a_ser = area[(area["crop_id"] == cid) & (area["is_metro"] == is_m)].groupby("year")["val"].sum()
            q_ser = prod[(prod["crop_id"] == cid) & (prod["is_metro"] == is_m)].groupby("year")["val"].sum()

            a00, a17, a24 = float(a_ser.get(2000, 0.0)), float(a_ser.get(2017, 0.0)), float(a_ser.get(2024, 0.0))
            q00 = float(q_ser.get(2000, 0.0)) if tonnes_2000_ok else np.nan
            q17, q24 = float(q_ser.get(2017, 0.0)), float(q_ser.get(2024, 0.0))

            y00 = (q00 / a00) if (tonnes_2000_ok and a00 > 0) else np.nan
            y17 = (q17 / a17) if a17 > 0 else np.nan
            y24 = (q24 / a24) if a24 > 0 else np.nan

            rows.append(
                {
                    "grupo": g_lbl,
                    "cultura": cname,
                    "area_2000_ha": a00,
                    "area_2017_ha": a17,
                    "area_2024_ha": a24,
                    "dArea_00_24_pct": pct_change(a00, a24),
                    "dArea_17_24_pct": pct_change(a17, a24),
                    "prod_2000_t": q00,
                    "prod_2017_t": q17,
                    "prod_2024_t": q24,
                    "dProd_00_24_pct": pct_change(q00, q24) if tonnes_2000_ok else np.nan,
                    "dProd_17_24_pct": pct_change(q17, q24),
                    "rend_2000_t_ha": y00,
                    "rend_2017_t_ha": y17,
                    "rend_2024_t_ha": y24,
                    "dRend_00_24_pct": pct_change(y00, y24) if tonnes_2000_ok else np.nan,
                    "dRend_17_24_pct": pct_change(y17, y24),
                }
            )

    df_prod = pd.DataFrame(rows)
    df_prod.to_csv(TABLES_DIR / "tabela_producao_produtividade.csv", index=False)
    print("\n=== PRODUÇÃO FÍSICA (TONELADAS) E PRODUTIVIDADE IMPLÍCITA (t/ha) ===")
    cols = [
        "grupo",
        "cultura",
        "dArea_00_24_pct",
        "dProd_00_24_pct",
        "dRend_00_24_pct",
        "dArea_17_24_pct",
        "dProd_17_24_pct",
        "dRend_17_24_pct",
        "prod_2024_t",
        "rend_2024_t_ha",
    ]
    print(df_prod[cols].to_string(index=False))
    return df_prod


def run_geography_breakdown(panel: pd.DataFrame, u: pd.DataFrame) -> None:
    """Identify specific states, RMs, and municipalities driving the key empirical patterns."""
    meta = u[u["in_sample_746"]][["cd_mun", "uf", "nm_mun", "is_metro", "rm_name"]].copy()
    p = panel.merge(meta, on=["cd_mun", "is_metro"], how="inner")

    # 1. Metropolitan soy concentration in 2024 by RM and UF
    metro_24 = p[(p["is_metro"]) & (p["year"] == 2024)]
    tot_metro_soy = metro_24["G"].sum()
    print("\n=== 1. CONCENTRAÇÃO DA SOJA METROPOLITANA EM 2024 POR RM ===")
    by_rm = metro_24.groupby(["rm_name", "uf"], as_index=False)["G"].sum().sort_values("G", ascending=False)
    by_rm["share_pct"] = by_rm["G"] / tot_metro_soy * 100.0
    print(by_rm.head(10).to_string(index=False))

    print("\n=== 1b. TOP MUNICÍPIOS METROPOLITANOS EM SOJA (2024) ===")
    top_m_soy = metro_24[["nm_mun", "uf", "rm_name", "G"]].sort_values("G", ascending=False).head(10)
    top_m_soy["share_pct"] = top_m_soy["G"] / tot_metro_soy * 100.0
    print(top_m_soy.to_string(index=False))

    # 2. Top expanding municipalities among the 28 metro municipalities with Delta F > 0 (2000-2024)
    p_wide = p.pivot(index=["cd_mun", "uf", "nm_mun", "is_metro", "rm_name"], columns="year", values=["F", "Arroz", "Mandioca", "G"]).reset_index()
    p_wide.columns = [f"{a}_{b}" if b != "" else a for a, b in p_wide.columns]
    p_wide["dF_00_24"] = p_wide["F_2024"] - p_wide["F_2000"]
    p_wide["dArroz_00_24"] = p_wide["Arroz_2024"] - p_wide["Arroz_2000"]
    p_wide["dMand_00_24"] = p_wide["Mandioca_2024"] - p_wide["Mandioca_2000"]

    metro_exp = p_wide[(p_wide["is_metro"]) & (p_wide["dF_00_24"] > 0)].sort_values("dF_00_24", ascending=False)
    tot_exp = metro_exp["dF_00_24"].sum()
    metro_exp["share_exp_pct"] = metro_exp["dF_00_24"] / tot_exp * 100.0
    print(f"\n=== 2. TOP ENTRE OS {len(metro_exp)} MUNICÍPIOS METROPOLITANOS EM EXPANSÃO DE F (2000-2024, total +{tot_exp:,.0f} ha) ===")
    print(metro_exp[["nm_mun", "uf", "rm_name", "F_2000", "F_2024", "dF_00_24", "share_exp_pct", "dArroz_00_24", "dMand_00_24"]].head(10).to_string(index=False))

    # 3. Where interior rice contracted (613 demais municípios, 2000-2024)
    demais = p_wide[~p_wide["is_metro"]].copy()
    tot_d_arr = demais["dArroz_00_24"].sum()
    by_uf_arr = demais.groupby("uf", as_index=False)[["Arroz_2000", "Arroz_2024", "dArroz_00_24"]].sum().sort_values("dArroz_00_24")
    by_uf_arr["share_drop_pct"] = by_uf_arr["dArroz_00_24"] / tot_d_arr * 100.0
    print(f"\n=== 3. RECUO DO ARROZ NOS DEMAIS MUNICÍPIOS POR UF (2000-2024, total {tot_d_arr:,.0f} ha) ===")
    print(by_uf_arr.to_string(index=False))

    # Save concise geography tables
    by_rm.to_csv(TABLES_DIR / "tabela_geo_soja_metro_rm.csv", index=False)
    metro_exp[["cd_mun", "nm_mun", "uf", "rm_name", "F_2000", "F_2024", "dF_00_24", "share_exp_pct"]].to_csv(
        TABLES_DIR / "tabela_geo_metro_expansao_F.csv", index=False
    )
    by_uf_arr.to_csv(TABLES_DIR / "tabela_geo_arroz_demais_uf.csv", index=False)


def main() -> None:
    pd.set_option("display.max_columns", 30)
    pd.set_option("display.width", 200)

    u = pd.read_csv(PROCESSED_DIR / "municipalities_universe.csv", dtype={"cd_mun": str})
    panel = pd.read_csv(PROCESSED_DIR / "mun_panel_principal_746.csv", dtype={"cd_mun": str})
    mb = pd.read_csv(PROCESSED_DIR / "mapbiomas_746_2000_2017_2024.csv", dtype={"cd_mun": str})

    run_biome_analysis(panel, mb)
    run_rice_sensitivity(panel)
    run_production_and_yield(u)
    run_geography_breakdown(panel, u)


if __name__ == "__main__":
    main()
