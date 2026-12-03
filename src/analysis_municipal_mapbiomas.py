"""Step 5: Municipal distribution of Delta F_m (losses vs gains) and MapBiomas Col 10.1
proportional changes in native vegetation, pasture (class 15), and mapped soy (class 39)."""

from __future__ import annotations

import unicodedata
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
TABLES_DIR = Path("outputs/tables")
TABLES_DIR.mkdir(parents=True, exist_ok=True)

# MapBiomas Collection 10.1 classes:
# Native vegetation = Forest formations (3, 4, 5, 6, 49) + vegetated Non-Forest Natural formations (11, 12, 13, 32, 50)
# (Excluding 29 Rocky Outcrop, which is non-vegetated; we also store class 29 separately for sensitivity checks)
NATIVE_VEG_CLASSES = {3, 4, 5, 6, 49, 11, 12, 13, 32, 50}
PASTURE_CLASS = 15
SOY_CLASS = 39


def norm(text: str) -> str:
    s = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("ascii")
    s = s.lower().strip().replace("'", "").replace("-", " ")
    return " ".join(s.split())


def extract_mapbiomas_746(u746: pd.DataFrame) -> pd.DataFrame:
    cache_path = PROCESSED_DIR / "mapbiomas_746_2000_2017_2024.csv"
    if cache_path.exists():
        cached = pd.read_csv(cache_path, dtype={"cd_mun": str})
        if "bioma_predom" in cached.columns:
            print(f"Using cached {cache_path}")
            return cached
        print(f"Regenerating {cache_path} to include biome classification...")

    u746 = u746.copy()
    u746["key"] = u746["uf"] + "|" + u746["nm_mun"].map(norm)
    key_to_cd = dict(zip(u746["key"], u746["cd_mun"]))
    target_ufs = set(u746["uf"].unique())

    # Known orthographic variants between IBGE 2022 and MapBiomas if any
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

    print("Reading MapBiomas Collection 10.1 COVERAGE_10.1 sheet...")
    wb = openpyxl.load_workbook(RAW_DIR / "MAPBIOMAS_COL10.1_MUNICIPALITIES.xlsx", read_only=True)
    ws = wb["COVERAGE_10.1"]
    it = ws.iter_rows(values_only=True)
    hdr = list(next(it))

    idx_biome = hdr.index("biome")
    idx_st = hdr.index("state_acronym")
    idx_mun = hdr.index("municipality")
    idx_cid = hdr.index("class_id")
    idx_2000 = hdr.index(2000)
    idx_2017 = hdr.index(2017)
    idx_2024 = hdr.index(2024)

    # Accumulate by cd_mun across all biomes (full municipal territory)
    # and track area by biome to assign predominant biome per municipality
    acc: dict[str, dict[str, float]] = {}
    biome_area: dict[str, dict[str, float]] = {}
    unmatched = set()

    for row in it:
        st = row[idx_st]
        if st not in target_ufs:
            continue
        k = f"{st}|{norm(row[idx_mun])}"
        cd = key_to_cd.get(k) or key_to_cd.get(aliases.get(k, ""))
        if cd is None:
            unmatched.add((st, row[idx_mun]))
            continue

        biome = str(row[idx_biome]).strip()
        cid = row[idx_cid]
        v00 = float(row[idx_2000] or 0.0)
        v17 = float(row[idx_2017] or 0.0)
        v24 = float(row[idx_2024] or 0.0)

        ba = biome_area.setdefault(cd, {})
        ba[biome] = ba.get(biome, 0.0) + v24

        d = acc.setdefault(
            cd,
            {
                "veg_2000": 0.0,
                "veg_2017": 0.0,
                "veg_2024": 0.0,
                "past_2000": 0.0,
                "past_2017": 0.0,
                "past_2024": 0.0,
                "soja_2000": 0.0,
                "soja_2017": 0.0,
                "soja_2024": 0.0,
                "tot_2000": 0.0,
                "tot_2017": 0.0,
                "tot_2024": 0.0,
            },
        )
        d["tot_2000"] += v00
        d["tot_2017"] += v17
        d["tot_2024"] += v24

        if cid in NATIVE_VEG_CLASSES:
            d["veg_2000"] += v00
            d["veg_2017"] += v17
            d["veg_2024"] += v24
        elif cid == PASTURE_CLASS:
            d["past_2000"] += v00
            d["past_2017"] += v17
            d["past_2024"] += v24
        elif cid == SOY_CLASS:
            d["soja_2000"] += v00
            d["soja_2017"] += v17
            d["soja_2024"] += v24

    missing_cds = set(u746["cd_mun"]) - set(acc.keys())
    if missing_cds:
        print(f"WARNING: {len(missing_cds)} municipalities in 746 sample not matched in MapBiomas:")
        miss_df = u746[u746["cd_mun"].isin(missing_cds)][["cd_mun", "uf", "nm_mun", "key"]]
        print(miss_df.to_string(index=False))
        for _, r in miss_df.iterrows():
            cands = [m for (s, m) in unmatched if s == r["uf"] and (norm(m)[:4] in norm(r["nm_mun"]) or norm(r["nm_mun"])[:4] in norm(m))]
            print(f"  Candidates for {r['uf']}|{r['nm_mun']}: {cands}")
        raise SystemExit(1)

    print(f"Matched all {len(acc)} / {len(u746)} municipalities in MapBiomas 10.1!")
    df_mb = pd.DataFrame.from_dict(acc, orient="index").reset_index().rename(columns={"index": "cd_mun"})

    # Attach predominant biome and share of Amazonia/Cerrado/Pantanal
    b_rows = []
    for cd, ba in biome_area.items():
        tot_b = sum(ba.values())
        predom = max(ba.items(), key=lambda x: x[1])[0]
        b_rows.append(
            {
                "cd_mun": cd,
                "bioma_predom": predom,
                "pct_amazonia": ba.get("Amazônia", 0.0) / tot_b * 100.0 if tot_b > 0 else 0.0,
                "pct_cerrado": ba.get("Cerrado", 0.0) / tot_b * 100.0 if tot_b > 0 else 0.0,
                "pct_pantanal": ba.get("Pantanal", 0.0) / tot_b * 100.0 if tot_b > 0 else 0.0,
            }
        )
    df_mb = df_mb.merge(pd.DataFrame(b_rows), on="cd_mun", how="left")
    df_mb.to_csv(cache_path, index=False)
    print(f"Saved {cache_path}")
    return df_mb


def pct_change(v0: float, v1: float) -> float:
    if v0 <= 0:
        return np.nan
    return (v1 - v0) / v0 * 100.0


def main() -> None:
    u = pd.read_csv(PROCESSED_DIR / "municipalities_universe.csv", dtype={"cd_mun": str})
    u746 = u[u["in_sample_746"]].copy()
    mb = extract_mapbiomas_746(u746)

    panel = pd.read_csv(PROCESSED_DIR / "mun_panel_principal_746.csv", dtype={"cd_mun": str})
    f_wide = panel.pivot(index=["cd_mun", "is_metro"], columns="year", values="F").reset_index()
    f_wide.columns = ["cd_mun", "is_metro", "F_2000", "F_2017", "F_2024"]

    df = f_wide.merge(mb, on="cd_mun", how="inner")
    assert len(df) == 746, f"Expected 746 rows, got {len(df)}"

    # Save municipality-level merged table for traceability
    df.to_csv(PROCESSED_DIR / "mun_746_F_and_mapbiomas.csv", index=False)

    # Distribution & MapBiomas comparison by group and window
    dist_rows = []
    summary_loss_gain_rows = []

    for y0, y1 in [(2000, 2024), (2017, 2024)]:
        df["dF"] = df[f"F_{y1}"] - df[f"F_{y0}"]
        df["status"] = np.where(df["dF"] < 0, "Retração (ΔF < 0)", np.where(df["dF"] > 0, "Expansão (ΔF > 0)", "Estável (ΔF = 0)"))

        groups = [
            ("Metropolitanos", df[df["is_metro"]]),
            ("Demais municípios", df[~df["is_metro"]]),
            ("Amazônia Legal (total)", df),
        ]

        for g_label, gdf in groups:
            n_tot = len(gdf)
            perdas = gdf.loc[gdf["dF"] < 0, "dF"].sum()
            ganhos = gdf.loc[gdf["dF"] > 0, "dF"].sum()
            saldo = gdf["dF"].sum()
            n_ret = (gdf["dF"] < 0).sum()
            n_exp = (gdf["dF"] > 0).sum()
            n_est = (gdf["dF"] == 0).sum()

            summary_loss_gain_rows.append(
                {
                    "grupo": g_label,
                    "janela": f"{y0}-{y1}",
                    "n_total": n_tot,
                    "n_retracao": n_ret,
                    "n_expansao": n_exp,
                    "n_estavel": n_est,
                    "perdas_ha": perdas,
                    "ganhos_ha": ganhos,
                    "saldo_liquido_ha": saldo,
                }
            )

            for st_label in ["Retração (ΔF < 0)", "Expansão (ΔF > 0)", "Estável (ΔF = 0)", "Todos"]:
                sub = gdf if st_label == "Todos" else gdf[gdf["status"] == st_label]
                n_s = len(sub)
                veg0, veg1 = sub[f"veg_{y0}"].sum(), sub[f"veg_{y1}"].sum()
                past0, past1 = sub[f"past_{y0}"].sum(), sub[f"past_{y1}"].sum()
                soja0, soja1 = sub[f"soja_{y0}"].sum(), sub[f"soja_{y1}"].sum()
                f0, f1 = sub[f"F_{y0}"].sum(), sub[f"F_{y1}"].sum()

                dist_rows.append(
                    {
                        "grupo": g_label,
                        "janela": f"{y0}-{y1}",
                        "classe_dF": st_label,
                        "n_municipios": n_s,
                        "F0_ha": f0,
                        "F1_ha": f1,
                        "dF_ha": f1 - f0,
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

    df_lg = pd.DataFrame(summary_loss_gain_rows)
    df_dist = pd.DataFrame(dist_rows)
    df_lg.to_csv(TABLES_DIR / "tabela3a_distribuicao_perdas_ganhos.csv", index=False)
    df_dist.to_csv(TABLES_DIR / "tabela3b_mapbiomas_por_classe_dF.csv", index=False)

    pd.set_option("display.max_columns", 30)
    pd.set_option("display.width", 180)
    print("\n=== TABELA 3A: DISTRIBUIÇÃO MUNICIPAL DE PERDAS E GANHOS DE ÁREA ALIMENTAR (F) ===")
    print(df_lg.to_string(index=False))

    print("\n=== TABELA 3B: VARIAÇÕES PROPORCIONAIS MAPBIOMAS (VEGETAÇÃO NATIVA, PASTAGEM, SOJA) ===")
    cols = ["grupo", "janela", "classe_dF", "n_municipios", "dF_ha", "d_veg_pct", "d_past_pct", "d_soja_pct", "d_soja_ha"]
    print(df_dist[df_dist["classe_dF"] != "Todos"][cols].to_string(index=False))


if __name__ == "__main__":
    main()
