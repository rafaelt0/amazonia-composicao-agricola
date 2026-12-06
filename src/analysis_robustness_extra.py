"""Step 7 (Extra Robustness & Diagnostics):
1. Subperiods aligned with the 2006-2012 regulatory shock: 2000-2008, 2008-2017, 2017-2024
   (PAM Shapley + MapBiomas land cover by biome).
2. Intramunicipal soy-producers check: Shapley restricted to soy-producing municipalities
   (avoiding composition fallacy across non-soy RMs) + descriptive OLS of Delta F_m on Delta G_m.
3. PAM vs. MapBiomas soy gap diagnostic (2000, 2008, 2017, 2021-2024): checking class 39
   (Soybean), class 41 (Other Temporary Crops), and class 21 (Mosaic of Uses).
4. Three-year endpoint averages (2000-02, 2016-18, 2022-24) to check sensitivity to the
   2023/2024 El Nino climate shock.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

from analysis_municipal_mapbiomas import NATIVE_VEG_CLASSES, PASTURE_CLASS, SOY_CLASS, norm
from analysis_shapley import F_CROPS, G_CROPS, shapley_decomp

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
TABLES_DIR = Path("outputs/tables")
TABLES_DIR.mkdir(parents=True, exist_ok=True)

OTHER_TEMP_CLASS = 41
MOSAIC_CLASS = 21
SUBPERIOD_YEARS = [2000, 2008, 2017, 2021, 2022, 2023, 2024]


def load_pam_746() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return municipal metadata (746) and annual (cd_mun, year) panel with F, G, Arroz."""
    u_mb = pd.read_csv(PROCESSED_DIR / "mun_746_F_and_mapbiomas.csv", dtype={"cd_mun": str})
    u_uni = pd.read_csv(PROCESSED_DIR / "municipalities_universe.csv", dtype={"cd_mun": str})
    meta = u_mb[["cd_mun", "is_metro", "bioma_predom"]].merge(
        u_uni[["cd_mun", "nm_mun", "uf", "rm_name"]], on="cd_mun", how="left"
    )

    pam = pd.read_csv(
        PROCESSED_DIR / "pam_core_2000_2024.csv",
        dtype={"cd_mun": str, "crop_id": str, "var_id": str},
    )
    pam = pam[pam["cd_mun"].isin(set(meta["cd_mun"])) & (pam["var_id"] == "8331")].copy()
    pam["val"] = pd.to_numeric(pam["raw_val"], errors="coerce").fillna(0.0)

    f_ids = set(F_CROPS.keys())
    g_ids = set(G_CROPS.keys())

    f_df = (
        pam[pam["crop_id"].isin(f_ids)]
        .groupby(["cd_mun", "year"], as_index=False)["val"]
        .sum()
        .rename(columns={"val": "F"})
    )
    g_df = (
        pam[pam["crop_id"].isin(g_ids)]
        .groupby(["cd_mun", "year"], as_index=False)["val"]
        .sum()
        .rename(columns={"val": "G"})
    )
    arroz_df = (
        pam[pam["crop_id"] == "40102"]
        .groupby(["cd_mun", "year"], as_index=False)["val"]
        .sum()
        .rename(columns={"val": "Arroz"})
    )

    grid = pd.MultiIndex.from_product(
        [meta["cd_mun"].unique(), sorted(pam["year"].unique())],
        names=["cd_mun", "year"],
    ).to_frame(index=False)
    panel = (
        grid.merge(f_df, on=["cd_mun", "year"], how="left")
        .merge(g_df, on=["cd_mun", "year"], how="left")
        .merge(arroz_df, on=["cd_mun", "year"], how="left")
        .fillna(0.0)
        .merge(meta, on="cd_mun", how="left")
    )
    return meta, panel


def extract_mapbiomas_extra(meta: pd.DataFrame) -> pd.DataFrame:
    """Extract MapBiomas 10.1 for 746 municipalities across SUBPERIOD_YEARS and extra classes."""
    cache_path = PROCESSED_DIR / "mapbiomas_746_extra_years.csv"
    if cache_path.exists():
        return pd.read_csv(cache_path, dtype={"cd_mun": str})

    m = meta.copy()
    m["key"] = m["uf"] + "|" + m["nm_mun"].map(norm)
    key_to_cd = dict(zip(m["key"], m["cd_mun"]))
    target_ufs = set(m["uf"].unique())

    aliases = {
        "TO|couto magalhaes": "TO|couto de magalhaes",
        "TO|sao valerio da natividade": "TO|sao valerio",
        "TO|pau darco": "TO|pau darco",
        "PA|eldorado dos carajas": "PA|eldorado do carajas",
        "PA|santa isabel do para": "PA|santa izabel do para",
        "MT|poxoreu": "MT|poxoreo",
        "MT|santo antonio de leverger": "MT|santo antonio do leverger",
        "RO|espigao doeste": "RO|espigao doeste",
        "MA|pindare mirim": "MA|pindare mirim",
    }

    print("Reading MapBiomas Collection 10.1 for extra years and crop classes...")
    wb = openpyxl.load_workbook(RAW_DIR / "MAPBIOMAS_COL10.1_MUNICIPALITIES.xlsx", read_only=True)
    ws = wb["COVERAGE_10.1"]
    it = ws.iter_rows(values_only=True)
    hdr = list(next(it))

    idx_st = hdr.index("state_acronym")
    idx_mun = hdr.index("municipality")
    idx_cid = hdr.index("class_id")
    yr_idx = {yr: hdr.index(yr) for yr in SUBPERIOD_YEARS}

    acc: dict[str, dict[str, float]] = {cd: {} for cd in meta["cd_mun"]}
    for row in it:
        st = row[idx_st]
        if st not in target_ufs:
            continue
        k = f"{st}|{norm(row[idx_mun])}"
        cd = key_to_cd.get(k) or key_to_cd.get(aliases.get(k, ""))
        if cd is None:
            continue
        cid = row[idx_cid]
        bucket = None
        if cid in NATIVE_VEG_CLASSES:
            bucket = "nat"
        elif cid == PASTURE_CLASS:
            bucket = "past"
        elif cid == SOY_CLASS:
            bucket = "soy"
        elif cid == OTHER_TEMP_CLASS:
            bucket = "other_temp"
        elif cid == MOSAIC_CLASS:
            bucket = "mosaic"
        else:
            continue
        d = acc[cd]
        for yr, ix in yr_idx.items():
            v = row[ix]
            if v:
                col = f"{bucket}_{yr}"
                d[col] = d.get(col, 0.0) + float(v)
    wb.close()

    rows = []
    for cd, d in acc.items():
        r = {"cd_mun": cd}
        for bucket in ("nat", "past", "soy", "other_temp", "mosaic"):
            for yr in SUBPERIOD_YEARS:
                r[f"{bucket}_{yr}"] = d.get(f"{bucket}_{yr}", 0.0)
        rows.append(r)

    df = meta.merge(pd.DataFrame(rows), on="cd_mun", how="left")
    df.to_csv(cache_path, index=False)
    return df


def run_subperiods(panel: pd.DataFrame, mb: pd.DataFrame) -> pd.DataFrame:
    """Upgrade 1: 2000-2008, 2008-2017, 2017-2024 by group and biome."""
    windows = [(2000, 2008), (2008, 2017), (2017, 2024)]
    groups = [
        ("Metropolitanos", panel["is_metro"], mb["is_metro"]),
        ("Demais", ~panel["is_metro"], ~mb["is_metro"]),
        ("Bioma Amazônia", panel["bioma_predom"] == "Amazônia", mb["bioma_predom"] == "Amazônia"),
        ("Bioma Cerrado", panel["bioma_predom"] == "Cerrado", mb["bioma_predom"] == "Cerrado"),
    ]
    rows = []
    for label, p_mask, m_mask in groups:
        p_sub = panel[p_mask]
        m_sub = mb[m_mask]
        for y0, y1 in windows:
            f0 = p_sub.loc[p_sub["year"] == y0, "F"].sum()
            g0 = p_sub.loc[p_sub["year"] == y0, "G"].sum()
            f1 = p_sub.loc[p_sub["year"] == y1, "F"].sum()
            g1 = p_sub.loc[p_sub["year"] == y1, "G"].sum()
            sh = shapley_decomp(f0, g0, f1, g1)

            nat0, nat1 = m_sub[f"nat_{y0}"].sum(), m_sub[f"nat_{y1}"].sum()
            past0, past1 = m_sub[f"past_{y0}"].sum(), m_sub[f"past_{y1}"].sum()
            soy0, soy1 = m_sub[f"soy_{y0}"].sum(), m_sub[f"soy_{y1}"].sum()

            rows.append(
                {
                    "grupo": label,
                    "janela": f"{y0}-{y1}",
                    "dF_pct": (f1 / f0 - 1) * 100.0,
                    "s0_pct": sh["s0_pct"],
                    "s1_pct": sh["s1_pct"],
                    "ds_pp": sh["ds_pp"],
                    "CF_pp": sh["CF_pp"],
                    "CG_pp": sh["CG_pp"],
                    "CG_share_pct": sh["CG_over_ds_pct"],
                    "dNat_pct": (nat1 / nat0 - 1) * 100.0,
                    "dNat_Mha": (nat1 - nat0) / 1e6,
                    "dPast_pct": (past1 / past0 - 1) * 100.0,
                    "dPast_Mha": (past1 - past0) / 1e6,
                    "dSoyMB_Mha": (soy1 - soy0) / 1e6,
                }
            )
    out = pd.DataFrame(rows)
    out.to_csv(TABLES_DIR / "extra_subperiods_2000_2008_2017_2024.csv", index=False)
    return out


def run_soy_producers(panel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Upgrade 2: Shapley restricted to soy-producing municipalities + descriptive OLS."""
    p00 = panel[panel["year"] == 2000].set_index("cd_mun")
    p17 = panel[panel["year"] == 2017].set_index("cd_mun")
    p24 = panel[panel["year"] == 2024].set_index("cd_mun")

    rows = []
    for label, mask_metro in [("Metropolitanos", True), ("Demais", False)]:
        for janela, pa, pb in [("2000-2024", p00, p24), ("2017-2024", p17, p24)]:
            soy_mask = (pa["is_metro"] == mask_metro) & ((pa["G"] > 0) | (pb["G"] > 0))
            n_soy = int(soy_mask.sum())
            f0, g0 = pa.loc[soy_mask, "F"].sum(), pa.loc[soy_mask, "G"].sum()
            f1, g1 = pb.loc[soy_mask, "F"].sum(), pb.loc[soy_mask, "G"].sum()
            sh = shapley_decomp(f0, g0, f1, g1)
            rows.append(
                {
                    "grupo": label,
                    "janela": janela,
                    "n_sojicultores": n_soy,
                    "dF_pct": (f1 / f0 - 1) * 100.0,
                    "s0_pct": sh["s0_pct"],
                    "s1_pct": sh["s1_pct"],
                    "ds_pp": sh["ds_pp"],
                    "CF_pp": sh["CF_pp"],
                    "CG_pp": sh["CG_pp"],
                    "CG_share_pct": sh["CG_over_ds_pct"],
                }
            )
    sh_df = pd.DataFrame(rows)
    sh_df.to_csv(TABLES_DIR / "extra_shapley_soy_producers.csv", index=False)

    # Descriptive OLS: Delta F_m = a + b * Delta G_m (+ UF FE + Arroz_2000)
    ols_rows = []
    for janela, pa, pb in [("2000-2024", p00, p24), ("2017-2024", p17, p24)]:
        df_m = pd.DataFrame(
            {
                "dF": pb["F"] - pa["F"],
                "dG": pb["G"] - pa["G"],
                "arroz0": pa["Arroz"],
                "uf": pa["uf"],
                "is_metro": pa["is_metro"].astype(int),
            }
        )
        # Model 1: bivariate
        x1 = np.column_stack([np.ones(len(df_m)), df_m["dG"].values])
        b1, *_ = np.linalg.lstsq(x1, df_m["dF"].values, rcond=None)
        res1 = df_m["dF"].values - x1 @ b1
        r2_1 = 1 - np.sum(res1**2) / np.sum((df_m["dF"].values - df_m["dF"].mean()) ** 2)
        x1tx1_inv = np.linalg.inv(x1.T @ x1)
        n1, k1 = x1.shape
        meat1 = (x1 * (res1**2)[:, None]).T @ x1
        vcov1 = (n1 / (n1 - k1)) * x1tx1_inv @ meat1 @ x1tx1_inv
        se1 = np.sqrt(np.diag(vcov1))[1]

        # Model 1b: UF dummies only (intermediate check)
        uf_dum = pd.get_dummies(df_m["uf"], drop_first=True, dtype=float).values
        x1b = np.column_stack([np.ones(len(df_m)), df_m["dG"].values, uf_dum])
        b1b, *_ = np.linalg.lstsq(x1b, df_m["dF"].values, rcond=None)
        res1b = df_m["dF"].values - x1b @ b1b
        r2_1b = 1 - np.sum(res1b**2) / np.sum((df_m["dF"].values - df_m["dF"].mean()) ** 2)
        n1b, k1b = x1b.shape
        x1b_inv = np.linalg.inv(x1b.T @ x1b)
        se1b = np.sqrt(np.diag((n1b / (n1b - k1b)) * x1b_inv @ ((x1b * (res1b**2)[:, None]).T @ x1b) @ x1b_inv))[1]

        # Model 1c: dG + initial rice without UF dummies (reported in Table 5 note)
        x1c = np.column_stack([np.ones(len(df_m)), df_m["dG"].values, df_m["arroz0"].values])
        b1c, *_ = np.linalg.lstsq(x1c, df_m["dF"].values, rcond=None)
        res1c = df_m["dF"].values - x1c @ b1c
        r2_1c = 1 - np.sum(res1c**2) / np.sum((df_m["dF"].values - df_m["dF"].mean()) ** 2)
        n1c, k1c = x1c.shape
        x1c_inv = np.linalg.inv(x1c.T @ x1c)
        se1c = np.sqrt(np.diag((n1c / (n1c - k1c)) * x1c_inv @ ((x1c * (res1c**2)[:, None]).T @ x1c) @ x1c_inv))[1]

        # Model 2: with UF dummies + initial rice
        x2 = np.column_stack(
            [np.ones(len(df_m)), df_m["dG"].values, df_m["arroz0"].values, uf_dum]
        )
        b2, *_ = np.linalg.lstsq(x2, df_m["dF"].values, rcond=None)
        res2 = df_m["dF"].values - x2 @ b2
        r2_2 = 1 - np.sum(res2**2) / np.sum((df_m["dF"].values - df_m["dF"].mean()) ** 2)
        # HC1 SE for b_dG
        xtx_inv = np.linalg.inv(x2.T @ x2)
        n, k = x2.shape
        meat = (x2 * (res2**2)[:, None]).T @ x2
        vcov = (n / (n - k)) * xtx_inv @ meat @ xtx_inv
        se2 = np.sqrt(np.diag(vcov))[1]

        # Model 3: Delta F_sem_arroz on Delta G (bivariate, avoids mechanical arroz0 in LHS)
        df_m["dF_no_rice"] = (pb["F"] - pb["Arroz"]) - (pa["F"] - pa["Arroz"])
        b3, *_ = np.linalg.lstsq(x1, df_m["dF_no_rice"].values, rcond=None)
        res3 = df_m["dF_no_rice"].values - x1 @ b3
        r2_3 = 1 - np.sum(res3**2) / np.sum((df_m["dF_no_rice"].values - df_m["dF_no_rice"].mean()) ** 2)
        meat3 = (x1 * (res3**2)[:, None]).T @ x1
        se3 = np.sqrt(np.diag((n1 / (n1 - k1)) * x1tx1_inv @ meat3 @ x1tx1_inv))[1]

        ols_rows.append(
            {
                "janela": janela,
                "beta_bivar": b1[1],
                "se_bivar_hc1": se1,
                "r2_bivar": r2_1,
                "beta_uf_only": b1b[1],
                "se_uf_only_hc1": se1b,
                "r2_uf_only": r2_1b,
                "beta_arroz0_no_uf": b1c[1],
                "se_arroz0_no_uf_hc1": se1c,
                "r2_arroz0_no_uf": r2_1c,
                "beta_ctrl_uf_arroz": b2[1],
                "se_hc1": se2,
                "r2_ctrl": r2_2,
                "beta_no_rice_bivar": b3[1],
                "se_no_rice_hc1": se3,
                "r2_no_rice": r2_3,
            }
        )
    ols_df = pd.DataFrame(ols_rows)
    ols_df.to_csv(TABLES_DIR / "extra_ols_deltaF_deltaG.csv", index=False)
    return sh_df, ols_df


def run_pam_mb_gap(panel: pd.DataFrame, mb: pd.DataFrame) -> pd.DataFrame:
    """Upgrade 3: Diagnose PAM Soy vs MapBiomas Soy (39), Other Temp (41), Mosaic (21), overall and by biome."""
    groups = [
        ("Amazônia Legal", pd.Series(True, index=panel.index), pd.Series(True, index=mb.index)),
        ("Bioma Amazônia", panel["bioma_predom"] == "Amazônia", mb["bioma_predom"] == "Amazônia"),
        ("Bioma Cerrado", panel["bioma_predom"] == "Cerrado", mb["bioma_predom"] == "Cerrado"),
    ]
    rows = []
    for label, p_mask, m_mask in groups:
        p_sub = panel[p_mask]
        m_sub = mb[m_mask]
        for yr in SUBPERIOD_YEARS:
            pam_soy = p_sub.loc[p_sub["year"] == yr, "G"].sum() / 1e6
            mb_soy = m_sub[f"soy_{yr}"].sum() / 1e6
            mb_other = m_sub[f"other_temp_{yr}"].sum() / 1e6
            mb_mosaic = m_sub[f"mosaic_{yr}"].sum() / 1e6
            rows.append(
                {
                    "grupo": label,
                    "year": yr,
                    "pam_soy_Mha": pam_soy,
                    "mb_soy_39_Mha": mb_soy,
                    "gap_pam_minus_mb39_Mha": pam_soy - mb_soy,
                    "mb_other_temp_41_Mha": mb_other,
                    "mb_soy_plus_41_Mha": mb_soy + mb_other,
                    "mb_mosaic_21_Mha": mb_mosaic,
                }
            )
    out = pd.DataFrame(rows)
    out.to_csv(TABLES_DIR / "extra_pam_vs_mapbiomas_gap.csv", index=False)
    return out


def run_triennial_means(panel: pd.DataFrame) -> pd.DataFrame:
    """Upgrade 4: 3-year endpoint averages (2000-02, 2016-18, 2022-24)."""
    tri = {
        "2000-02": [2000, 2001, 2002],
        "2016-18": [2016, 2017, 2018],
        "2022-24": [2022, 2023, 2024],
    }
    rows = []
    for label, mask_metro in [("Metropolitanos", True), ("Demais", False)]:
        sub = panel[panel["is_metro"] == mask_metro]
        agg = {}
        for k, yrs in tri.items():
            s = sub[sub["year"].isin(yrs)]
            agg[k] = (s["F"].sum() / len(yrs), s["G"].sum() / len(yrs))
        for j, k0, k1 in [
            ("2000-02 a 2022-24", "2000-02", "2022-24"),
            ("2016-18 a 2022-24", "2016-18", "2022-24"),
        ]:
            f0, g0 = agg[k0]
            f1, g1 = agg[k1]
            sh = shapley_decomp(f0, g0, f1, g1)
            rows.append(
                {
                    "grupo": label,
                    "janela": j,
                    "dF_pct": (f1 / f0 - 1) * 100.0,
                    "s0_pct": sh["s0_pct"],
                    "s1_pct": sh["s1_pct"],
                    "ds_pp": sh["ds_pp"],
                    "CF_pp": sh["CF_pp"],
                    "CG_pp": sh["CG_pp"],
                    "CG_share_pct": sh["CG_over_ds_pct"],
                }
            )
    out = pd.DataFrame(rows)
    out.to_csv(TABLES_DIR / "extra_triennial_shapley.csv", index=False)
    return out


def run_paper_sensitivities(panel: pd.DataFrame) -> pd.DataFrame:
    """Export reproducible CSV for paper sensitivities: acai, excl. Lagoa da Confusao, n=770 (2017-2024)."""
    rows = []
    p00 = panel[panel["year"] == 2000].set_index("cd_mun")
    p17 = panel[panel["year"] == 2017].set_index("cd_mun")
    p24 = panel[panel["year"] == 2024].set_index("cd_mun")

    # 1. Acai included in F (2017-2024)
    p746 = pd.read_csv(PROCESSED_DIR / "mun_panel_principal_746.csv", dtype={"cd_mun": str})
    a17 = p746[p746["year"] == 2017].set_index("cd_mun")
    a24 = p746[p746["year"] == 2024].set_index("cd_mun")
    for label, mask_metro in [("Metropolitanos", True), ("Demais", False)]:
        m = a17["is_metro"].astype(bool) == mask_metro
        f0 = a17.loc[m, "F"].sum() + a17.loc[m, "Acai"].sum()
        g0 = a17.loc[m, "G"].sum()
        f1 = a24.loc[m, "F"].sum() + a24.loc[m, "Acai"].sum()
        g1 = a24.loc[m, "G"].sum()
        sh = shapley_decomp(f0, g0, f1, g1)
        rows.append(
            {
                "teste": "com_acai_2017_2024",
                "grupo": label,
                "janela": "2017-2024",
                "n_mun": int(m.sum()),
                "dF_pct": (f1 / f0 - 1) * 100.0,
                "ds_pp": sh["ds_pp"],
                "CF_pp": sh["CF_pp"],
                "CG_pp": sh["CG_pp"],
                "CG_share_pct": sh["CG_over_ds_pct"],
            }
        )

    # 2. Excluding Lagoa da Confusao (1711902) in Metro (2000-2024)
    m_nolagoa = (p00["is_metro"] == True) & (p00.index != "1711902")
    f0, g0 = p00.loc[m_nolagoa, "F"].sum(), p00.loc[m_nolagoa, "G"].sum()
    f1, g1 = p24.loc[m_nolagoa, "F"].sum(), p24.loc[m_nolagoa, "G"].sum()
    sh = shapley_decomp(f0, g0, f1, g1)
    rows.append(
        {
            "teste": "sem_lagoa_da_confusao",
            "grupo": "Metropolitanos",
            "janela": "2000-2024",
            "n_mun": int(m_nolagoa.sum()),
            "dF_pct": (f1 / f0 - 1) * 100.0,
            "ds_pp": sh["ds_pp"],
            "CF_pp": sh["CF_pp"],
            "CG_pp": sh["CG_pp"],
            "CG_share_pct": sh["CG_over_ds_pct"],
        }
    )

    # 3. Full short-window sample observed in 2017 and 2024 (n = 770)
    univ = pd.read_csv(PROCESSED_DIR / "municipalities_universe.csv", dtype={"cd_mun": str})
    metro_map = univ.set_index("cd_mun")["is_metro"].astype(bool).to_dict()
    pam_core = pd.read_csv(PROCESSED_DIR / "pam_core_2000_2024.csv", dtype={"cd_mun": str, "crop_id": str})
    pam_core = pam_core[pam_core["year"].isin([2017, 2024])].copy()
    pam_core["val"] = pam_core["raw_val"].astype(str).str.strip()
    pam_core = pam_core[~pam_core["val"].isin(["", "...", "..", "X", "nan"])].copy()
    pam_core["num"] = np.where(pam_core["val"] == "-", 0.0, pd.to_numeric(pam_core["val"], errors="coerce"))
    food9_ids = {"40092", "40102", "40104", "40112", "40119", "40120", "40136", "40151", "40261"}
    obs_muns = set(pam_core[pam_core["year"] == 2017]["cd_mun"]) & set(pam_core[pam_core["year"] == 2024]["cd_mun"])
    sub = pam_core[pam_core["cd_mun"].isin(obs_muns)].copy()
    sub["is_metro"] = sub["cd_mun"].map(metro_map)
    for label, is_m in [("Metropolitanos", True), ("Demais", False)]:
        g_sub = sub[sub["is_metro"] == is_m]
        n_m = g_sub["cd_mun"].nunique()
        f0 = g_sub[(g_sub["year"] == 2017) & (g_sub["crop_id"].isin(food9_ids))]["num"].sum()
        g0 = g_sub[(g_sub["year"] == 2017) & (g_sub["crop_id"] == "40124")]["num"].sum()
        f1 = g_sub[(g_sub["year"] == 2024) & (g_sub["crop_id"].isin(food9_ids))]["num"].sum()
        g1 = g_sub[(g_sub["year"] == 2024) & (g_sub["crop_id"] == "40124")]["num"].sum()
        sh = shapley_decomp(f0, g0, f1, g1)
        rows.append(
            {
                "teste": "amostra_curta_770",
                "grupo": label,
                "janela": "2017-2024",
                "n_mun": int(n_m),
                "dF_pct": (f1 / f0 - 1) * 100.0,
                "ds_pp": sh["ds_pp"],
                "CF_pp": sh["CF_pp"],
                "CG_pp": sh["CG_pp"],
                "CG_share_pct": sh["CG_over_ds_pct"],
            }
        )

    # 4. Pure-biome sensitivity (>=90% of municipal area in a single biome)
    mb_df = pd.read_csv(PROCESSED_DIR / "mun_746_F_and_mapbiomas.csv", dtype={"cd_mun": str})
    for b_lbl, col in [("Amazônia", "pct_amazonia"), ("Cerrado", "pct_cerrado")]:
        sub_b = mb_df[mb_df[col] >= 90.0]
        for jan, c0, c1 in [("2000-2024", "veg_2000", "veg_2024"), ("2017-2024", "veg_2017", "veg_2024")]:
            dveg = 100.0 * (sub_b[c1].sum() - sub_b[c0].sum()) / sub_b[c0].sum()
            rows.append(
                {
                    "teste": "bioma_puro_90pct",
                    "grupo": b_lbl,
                    "janela": jan,
                    "n_mun": int(len(sub_b)),
                    "dF_pct": dveg,
                    "ds_pp": np.nan,
                    "CF_pp": np.nan,
                    "CG_pp": np.nan,
                    "CG_share_pct": np.nan,
                }
            )

    out_sens = pd.DataFrame(rows)
    out_sens.to_csv(TABLES_DIR / "extra_sensitivities_paper.csv", index=False)
    return out_sens


def main() -> None:
    meta, panel = load_pam_746()
    mb = extract_mapbiomas_extra(meta)

    pd.set_option("display.max_columns", 20)
    pd.set_option("display.width", 140)
    pd.set_option("display.float_format", lambda x: f"{x:.2f}")

    print("\n=== UPGRADE 1: SUBPERIODS 2000-2008 / 2008-2017 / 2017-2024 ===")
    print(run_subperiods(panel, mb).to_string(index=False))

    sh_soy, ols_df = run_soy_producers(panel)
    print("\n=== UPGRADE 2A: SHAPLEY RESTRICTED TO SOY PRODUCERS ===")
    print(sh_soy.to_string(index=False))
    print("\n=== UPGRADE 2B: DESCRIPTIVE OLS Delta F_m ON Delta G_m ===")
    print(ols_df.to_string(index=False))

    print("\n=== UPGRADE 3: PAM SOY VS MAPBIOMAS SOY / OTHER TEMP / MOSAIC ===")
    print(run_pam_mb_gap(panel, mb).to_string(index=False))

    print("\n=== UPGRADE 4: TRIENNIAL ENDPOINT AVERAGES (EL NINO CHECK) ===")
    print(run_triennial_means(panel).to_string(index=False))

    print("\n=== UPGRADE 5: PAPER SENSITIVITIES (ACAI, NO LAGOA, N=770) ===")
    print(run_paper_sensitivities(panel).to_string(index=False))


if __name__ == "__main__":
    main()
