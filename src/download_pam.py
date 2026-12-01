"""Download IBGE PAM (SIDRA table 5457) data for the Legal Amazon (2000-2024)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd
import requests

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# 9 Legal Amazon states (UF codes)
LEGAL_AMAZON_UFS = [11, 12, 13, 14, 15, 16, 17, 21, 51]

# Core 12 categories: Total + 9 food crops (F) + 2 grain crops (G)
CORE_CROPS = {
    "0": "Total",
    "40102": "Arroz (em casca)",
    "40112": "Feijão (em grão)",
    "40119": "Mandioca",
    "40104": "Batata-doce",
    "40136": "Banana (cacho)",
    "40092": "Abacaxi",
    "40120": "Melancia",
    "40151": "Laranja",
    "40261": "Mamão",
    "40124": "Soja (em grão)",
    "40122": "Milho (em grão)",
}

BASE_URL = "https://servicodados.ibge.gov.br/api/v3/agregados/5457"


def fetch_json(url: str, retries: int = 4) -> list | dict:
    for attempt in range(retries):
        try:
            r = requests.get(url, timeout=120)
            r.raise_for_status()
            return r.json()
        except Exception as exc:
            if attempt == retries - 1:
                raise
            wait = 2 ** (attempt + 1)
            print(f"  Retry {attempt + 1} after error: {exc} (sleeping {wait}s)")
            time.sleep(wait)
    raise RuntimeError("Unreachable")


def load_legal_amazon_muns() -> set[str]:
    df = pd.read_excel(RAW_DIR / "Municipios_da_Amazonia_Legal_2022.ods", engine="odf")
    return set(df["CD_MUN"].astype(str).str.strip())


def parse_ibge_v3_series(data: list, valid_muns: set[str]) -> list[dict]:
    rows = []
    for var_block in data:
        var_id = str(var_block["id"])
        for res in var_block["resultados"]:
            cat_dict = res["classificacoes"][0]["categoria"]
            crop_id, crop_name = next(iter(cat_dict.items()))
            for serie in res["series"]:
                mun_id = str(serie["localidade"]["id"])
                if mun_id not in valid_muns:
                    continue
                mun_name = serie["localidade"]["nome"]
                for year, raw_val in serie["serie"].items():
                    rows.append(
                        {
                            "cd_mun": mun_id,
                            "nm_mun": mun_name,
                            "var_id": var_id,
                            "crop_id": str(crop_id),
                            "crop_name": crop_name,
                            "year": int(year),
                            "raw_val": raw_val,
                        }
                    )
    return rows


def download_core_panel(valid_muns: set[str]) -> pd.DataFrame:
    out_path = PROCESSED_DIR / "pam_core_2000_2024.parquet"
    csv_path = PROCESSED_DIR / "pam_core_2000_2024.csv"
    if csv_path.exists():
        print(f"Using cached {csv_path}")
        return pd.read_csv(csv_path, dtype={"cd_mun": str, "crop_id": str, "var_id": str})

    crop_list = ",".join(CORE_CROPS.keys())
    all_rows = []
    for uf in LEGAL_AMAZON_UFS:
        url = (
            f"{BASE_URL}/periodos/2000-2024/variaveis/8331"
            f"?localidades=N6[N3[{uf}]]&classificacao=782[{crop_list}]"
        )
        print(f"Fetching PAM core 2000-2024 for UF {uf}...")
        data = fetch_json(url)
        rows = parse_ibge_v3_series(data, valid_muns)
        print(f"  -> {len(rows)} rows")
        all_rows.extend(rows)

    df = pd.DataFrame(all_rows)
    df.to_csv(csv_path, index=False)
    print(f"Saved {len(df)} rows to {csv_path}")
    return df


def download_all_crops_key_years(valid_muns: set[str]) -> pd.DataFrame:
    csv_path = PROCESSED_DIR / "pam_all_crops_2000_2017_2024.csv"
    if csv_path.exists():
        print(f"Using cached {csv_path}")
        return pd.read_csv(csv_path, dtype={"cd_mun": str, "crop_id": str, "var_id": str})

    all_rows = []
    for uf in LEGAL_AMAZON_UFS:
        url = (
            f"{BASE_URL}/periodos/2000|2017|2024/variaveis/8331"
            f"?localidades=N6[N3[{uf}]]&classificacao=782[all]"
        )
        print(f"Fetching PAM all crops (2000, 2017, 2024) for UF {uf}...")
        data = fetch_json(url)
        rows = parse_ibge_v3_series(data, valid_muns)
        print(f"  -> {len(rows)} rows")
        all_rows.extend(rows)

    df = pd.DataFrame(all_rows)
    df.to_csv(csv_path, index=False)
    print(f"Saved {len(df)} rows to {csv_path}")
    return df


def download_conab_municipalities_pam() -> pd.DataFrame:
    """Download PAM 2024 variables (8331, 216, 214, 112, 215) for Santa Luzia-MA and Balsas-MA."""
    csv_path = PROCESSED_DIR / "pam_2024_conab_muns.csv"
    # Find codes for Santa Luzia (MA) and Balsas (MA)
    amz = pd.read_excel(RAW_DIR / "Municipios_da_Amazonia_Legal_2022.ods", engine="odf")
    ma = amz[amz["SIGLA_UF"] == "MA"]
    targets = ma[ma["NM_MUN"].isin(["Santa Luzia", "Balsas"])]
    print("Target MA municipalities for Conab comparison:")
    print(targets[["CD_MUN", "NM_MUN", "SIGLA_UF"]])

    mun_codes = ",".join(targets["CD_MUN"].astype(str).tolist())
    valid_muns = set(targets["CD_MUN"].astype(str).tolist())
    url = (
        f"{BASE_URL}/periodos/2024/variaveis/8331|216|214|112|215"
        f"?localidades=N6[{mun_codes}]&classificacao=782[40119,40124]"
    )
    print(f"Fetching PAM 2024 for Santa Luzia-MA & Balsas-MA...")
    data = fetch_json(url)
    rows = parse_ibge_v3_series(data, valid_muns)
    df = pd.DataFrame(rows)
    df.to_csv(csv_path, index=False)
    print(f"Saved {len(df)} rows to {csv_path}")
    return df


if __name__ == "__main__":
    valid_muns = load_legal_amazon_muns()
    print(f"Loaded {len(valid_muns)} Legal Amazon municipalities.")
    download_core_panel(valid_muns)
    download_all_crops_key_years(valid_muns)
    download_conab_municipalities_pam()
