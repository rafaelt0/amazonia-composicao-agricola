"""Build the 772-municipality Legal Amazon universe with metropolitan classification
(Instituto Escolhas, 2026) and verify the 746 and 754 PAM samples from entrega_parcial.pdf."""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

# Exact list of 138 metropolitan municipalities from Tabela 2 (pp. 9-11) of
# Instituto Escolhas (2026) "Muita soja e pouca mandioca".
METRO_BY_UF: dict[str, dict[str, list[str]]] = {
    "AC": {
        "Região Imediata de Rio Branco": [
            "Rio Branco",
            "Acrelândia",
            "Bujari",
            "Capixaba",
            "Plácido de Castro",
            "Senador Guiomard",
            "Porto Acre",
        ],
    },
    "AP": {
        "RM de Macapá": [
            "Macapá",
            "Santana",
            "Mazagão",
        ],
    },
    "AM": {
        "RM de Manaus": [
            "Manaus",
            "Rio Preto da Eva",
            "Manacapuru",
            "Novo Airão",
            "Iranduba",
            "Careiro da Várzea",
            "Autazes",
            "Itacoatiara",
            "Manaquiri",
            "Presidente Figueiredo",
            "Silves",
            "Careiro",
            "Itapiranga",
        ],
    },
    "MA": {
        "RM da Grande São Luís": [
            "São Luís",
            "Alcântara",
            "Axixá",
            "Bacabeira",
            "Cachoeira Grande",
            "Icatu",
            "Morros",
            "Paço do Lumiar",
            "Presidente Juscelino",
            "Raposa",
            "Rosário",
            "Santa Rita",
            "São José de Ribamar",  # Escolhas writes "São José do Ribamar"
        ],
        "RM do Sudoeste Maranhense": [
            "Açailândia",
            "Amarante do Maranhão",
            "Buritirana",
            "Campestre do Maranhão",
            "Carolina",
            "Cidelândia",
            "Davinópolis",
            "Estreito",
            "Governador Edison Lobão",
            "Imperatriz",
            "Itinga do Maranhão",
            "João Lisboa",
            "Lajeado Novo",
            "Montes Altos",
            "Porto Franco",
            "Ribamar Fiquene",
            "São Francisco do Brejão",
            "São João do Paraíso",
            "São Pedro da Água Branca",
            "Senador La Rocque",
            "Sítio Novo",
            "Vila Nova dos Martírios",
        ],
        "RM de Grande Pedreiras": [
            "Pedreiras",
            "Joselândia",
            "Lima Campos",
            "Trizidela do Vale",
            "Bernardo do Mearim",
            "Igarapé Grande",
            "Lago dos Rodrigues",
            "Poção de Pedras",
        ],
    },
    "MT": {
        "RM do Vale do Rio Cuiabá": [
            "Cuiabá",
            "Acorizal",
            "Chapada dos Guimarães",
            "Santo Antônio do Leverger",
            "Várzea Grande",
            "Campo Verde",
            "Nossa Senhora do Livramento",
            # Entorno
            "Barão de Melgaço",
            "Jangada",
            "Nobres",
            "Nova Brasilândia",
            "Planalto da Serra",
            "Poconé",
            "Rosário Oeste",
        ],
    },
    "PA": {
        "RM de Belém": [
            "Belém",
            "Castanhal",
            "Barcarena",
            "Ananindeua",
            "Benevides",
            "Marituba",
            "Santa Izabel do Pará",
            "Santa Bárbara do Pará",
        ],
        "RM de Santarém": [
            "Santarém",
            "Belterra",
            "Mojuí dos Campos",
        ],
    },
    "RO": {
        "RM de Porto Velho": [
            "Porto Velho",
            "Candeias do Jamari",
        ],
    },
    "RR": {
        "RM da Capital": [
            "Boa Vista",
            "Alto Alegre",
            "Bonfim",
            "Mucajaí",
            "Cantá",
        ],
        "RM da Central": [
            "Caracaraí",
            "Iracema",
        ],
        "RM do Sul do Estado": [
            "Rorainópolis",
            "São Luiz",  # Escolhas writes "São Luiz (do Anauá)"
            "Caroebe",
            "São João da Baliza",
        ],
    },
    "TO": {
        "RM de Palmas": [
            "Palmas",
            "Fátima",
            "Tocantínia",
            "Brejinho de Nazaré",
            "Barrolândia",
            "Aparecida do Rio Negro",
            "Silvanópolis",
            "Oliveira de Fátima",
            "Ipueiras",
            "Miranorte",
            "Pugmil",
            "Porto Nacional",
            "Paraíso do Tocantins",
            "Miracema do Tocantins",
            "Lajeado",
            "Monte do Carmo",
        ],
        "RM de Gurupi": [
            "Gurupi",
            "Sucupira",
            "Lagoa da Confusão",
            "Jaú do Tocantins",
            "Peixe",
            "Palmeirópolis",
            "Sandolândia",
            "São Salvador do Tocantins",
            "São Valério",
            "Talismã",
            "Aliança do Tocantins",
            "Alvorada",
            "Araguaçu",
            "Cariri do Tocantins",
            "Dueré",
            "Figueirópolis",
            "Formoso do Araguaia",
            "Crixás do Tocantins",
        ],
    },
}


def norm(text: str) -> str:
    s = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("ascii")
    return " ".join(s.lower().strip().split())


def main() -> None:
    amz = pd.read_excel(RAW_DIR / "Municipios_da_Amazonia_Legal_2022.ods", engine="odf")
    amz["cd_mun"] = amz["CD_MUN"].astype(str).str.strip()
    amz["uf"] = amz["SIGLA_UF"].astype(str).str.strip()
    amz["nm_mun"] = amz["NM_MUN"].astype(str).str.strip()
    amz["key"] = amz["uf"] + "|" + amz["nm_mun"].map(norm)

    # Map metro list
    metro_lookup: dict[str, str] = {}
    for uf, regions in METRO_BY_UF.items():
        for rm_name, muns in regions.items():
            for m in muns:
                k = uf + "|" + norm(m)
                if k in metro_lookup:
                    raise ValueError(f"Duplicate metro municipality: {k}")
                metro_lookup[k] = rm_name

    print(f"Metro list entries: {len(metro_lookup)}")
    missing_keys = set(metro_lookup.keys()) - set(amz["key"])
    if missing_keys:
        print("UNMATCHED METRO KEYS:", missing_keys)
        for k in sorted(missing_keys):
            uf, nm = k.split("|")
            cands = amz[amz["uf"] == uf]["nm_mun"].tolist()
            close = [c for c in cands if nm[:5] in norm(c) or norm(c)[:5] in nm]
            print(f"  {k} -> candidates: {close}")
        raise SystemExit(1)

    amz["is_metro"] = amz["key"].isin(metro_lookup)
    amz["rm_name"] = amz["key"].map(metro_lookup)
    print(f"Universe: {len(amz)} total | {amz['is_metro'].sum()} metro | {(~amz['is_metro']).sum()} non-metro")

    # Now verify against PAM core 2000-2024
    pam = pd.read_csv(
        PROCESSED_DIR / "pam_core_2000_2024.csv",
        dtype={"cd_mun": str, "crop_id": str, "var_id": str},
    )
    print("PAM raw_val special symbols:", sorted(set(v for v in pam["raw_val"].dropna().astype(str) if not v.replace(".", "").isdigit())))

    # In IBGE SIDRA:
    # '-' means zero (numeric 0)
    # '..' means not applicable, '...' means unavailable, 'X' means suppressed
    # Notice: let's check what values appear!
    pam["is_missing"] = pam["raw_val"].isna() | pam["raw_val"].astype(str).isin(["...", "..", "X", ""])
    pam["val_num"] = pd.to_numeric(pam["raw_val"].replace({"-": "0"}), errors="coerce")

    # Build full grid of 772 x 25 = 19,300 municipality-years
    years = list(range(2000, 2025))
    grid = pd.MultiIndex.from_product([amz["cd_mun"].tolist(), years], names=["cd_mun", "year"]).to_frame(index=False)

    # For each (cd_mun, year), check if ALL 11 categories (Total + 9 food crops + Soja) are missing
    pam_core = pam[pam["crop_id"] != "40122"]
    obs_any = pam_core.groupby(["cd_mun", "year"])["is_missing"].apply(lambda s: (~s).any()).reset_index(name="has_any_obs")
    obs_total = pam_core[pam_core["crop_id"] == "0"].groupby(["cd_mun", "year"])["is_missing"].apply(lambda s: (~s).any()).reset_index(name="has_total_obs")

    grid = grid.merge(obs_any, on=["cd_mun", "year"], how="left")
    grid = grid.merge(obs_total, on=["cd_mun", "year"], how="left")
    grid["has_any_obs"] = grid["has_any_obs"].fillna(False).astype(bool)
    grid["has_total_obs"] = grid["has_total_obs"].fillna(False).astype(bool)

    n_unavail = (~grid["has_any_obs"]).sum()
    n_unavail_total = (~grid["has_total_obs"]).sum()
    print(f"Mun-years unavailable (all 11): {n_unavail} / {len(grid)} (paper: 128 / 19,300)")
    print(f"Mun-years unavailable (Total):  {n_unavail_total} / {len(grid)}")

    # Check municipality-level completeness
    mun_years_ok = grid.groupby("cd_mun")["has_any_obs"].sum().reset_index(name="n_years_obs")
    mun_key_ok = (
        grid[grid["year"].isin([2000, 2017, 2024])]
        .groupby("cd_mun")["has_any_obs"]
        .all()
        .reset_index(name="obs_key_years")
    )

    amz = amz.merge(mun_years_ok, on="cd_mun", how="left").merge(mun_key_ok, on="cd_mun", how="left")
    amz["in_sample_746"] = amz["n_years_obs"] == 25
    amz["in_sample_754"] = amz["obs_key_years"]

    print("\n--- SAMPLE VERIFICATION ---")
    for col, label in [("in_sample_746", "Main sample (25 years)"), ("in_sample_754", "Robustness sample (2000, 2017, 2024)")]:
        sub = amz[amz[col]]
        print(f"{label}: total={len(sub)}, metro={sub['is_metro'].sum()}, non_metro={(~sub['is_metro']).sum()}")

    excluded = amz[~amz["in_sample_746"]][["cd_mun", "uf", "nm_mun", "is_metro", "n_years_obs", "in_sample_754"]]
    print(f"\nExcluded from main sample ({len(excluded)}, metro={excluded['is_metro'].sum()}):")
    print(excluded.to_string(index=False))

    out_path = PROCESSED_DIR / "municipalities_universe.csv"
    amz[["cd_mun", "uf", "nm_mun", "is_metro", "rm_name", "n_years_obs", "in_sample_746", "in_sample_754"]].to_csv(
        out_path, index=False
    )
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
