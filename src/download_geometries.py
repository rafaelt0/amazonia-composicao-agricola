"""Download IBGE Malhas GeoJSON for Legal Amazon municipalities and states (cached locally)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import requests

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

LEGAL_AMAZON_UFS = [11, 12, 13, 14, 15, 16, 17, 21, 51]
MALHAS_BASE = "https://servicodados.ibge.gov.br/api/v3/malhas/estados"


def load_legal_amazon_muns() -> set[str]:
    df = pd.read_excel(RAW_DIR / "Municipios_da_Amazonia_Legal_2022.ods", engine="odf")
    return set(df["CD_MUN"].astype(str).str.strip())


def download_geometries() -> None:
    mun_path = RAW_DIR / "malha_municipios_amazonia_legal.geojson"
    uf_path = RAW_DIR / "malha_estados_amazonia_legal.geojson"

    if not mun_path.exists():
        valid_muns = load_legal_amazon_muns()
        features = []
        for uf in LEGAL_AMAZON_UFS:
            url = (
                f"{MALHAS_BASE}/{uf}"
                "?formato=application/vnd.geo+json&intrarregiao=municipio&qualidade=minima"
            )
            print(f"Fetching municipal geometries for UF {uf}...")
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            gj = r.json()
            for feat in gj.get("features", []):
                cod = str(feat.get("properties", {}).get("codarea", "")).strip()
                if cod in valid_muns:
                    features.append(feat)
        fc = {"type": "FeatureCollection", "features": features}
        mun_path.write_text(json.dumps(fc, separators=(",", ":")), encoding="utf-8")
        print(f"Saved {len(features)} municipal polygons to {mun_path}")
    else:
        print(f"Using cached {mun_path}")

    if not uf_path.exists():
        features = []
        for uf in LEGAL_AMAZON_UFS:
            url = f"{MALHAS_BASE}/{uf}?formato=application/vnd.geo+json&qualidade=minima"
            print(f"Fetching state geometry for UF {uf}...")
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            gj = r.json()
            features.extend(gj.get("features", []))
        fc = {"type": "FeatureCollection", "features": features}
        uf_path.write_text(json.dumps(fc, separators=(",", ":")), encoding="utf-8")
        print(f"Saved {len(features)} state polygons to {uf_path}")
    else:
        print(f"Using cached {uf_path}")


if __name__ == "__main__":
    download_geometries()
