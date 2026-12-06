"""Step 6: Conab production costs (March 2024, 2024/25 harvest) and PAM 2024 implicit prices
for cassava in Santa Luzia (MA) and soy in Balsas (MA)."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import xlrd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
TABLES_DIR = Path("outputs/tables")
TABLES_DIR.mkdir(parents=True, exist_ok=True)


def parse_conab_sheet(xls_path: Path, sheet_name: str) -> dict:
    wb = xlrd.open_workbook(xls_path)
    sh = wb.sheet_by_name(sheet_name)

    info = {
        "arquivo": xls_path.name,
        "aba": sheet_name,
        "sistema": str(sh.cell_value(1, 0)).strip(),
        "safra_local": str(sh.cell_value(2, 0)).strip(),
        "mes_ano": str(sh.cell_value(4, 0)).strip(),
    }

    # Parse produtividade média from row 5
    prod_str = str(sh.cell_value(5, 0))
    m = re.search(r"([\d\.,]+)\s*kg/ha", prod_str, re.I)
    if not m:
        raise ValueError(f"Could not parse productivity from: {prod_str}")
    prod_kg_ha = float(m.group(1).replace(".", "").replace(",", "."))
    info["prod_conab_kg_ha"] = prod_kg_ha
    info["prod_conab_t_ha"] = prod_kg_ha / 1000.0

    # Extract key cost lines (col 1 = CUSTO POR HA)
    targets = {
        "custo_variavel_ha": "CUSTO VARIÁVEL",
        "custo_fixo_ha": "CUSTO FIXO",
        "custo_operacional_ha": "CUSTO OPERACIONAL",
        "arrendamento_ha": "31 - Arrendamento",
        "terra_propria_ha": "33 - Terra Própria",
        "mao_de_obra_ha": "6 - Mão de obra",
        "custo_total_ha": "CUSTO TOTAL",
    }
    for r in range(sh.nrows):
        label = str(sh.cell_value(r, 0)).strip()
        for key, prefix in targets.items():
            if label.startswith(prefix):
                info[key] = float(sh.cell_value(r, 1))

    info["remuneracao_terra_ha"] = info["terra_propria_ha"] + info["arrendamento_ha"]
    info["c_i_ha"] = info["custo_total_ha"] - info["remuneracao_terra_ha"]
    return info


def main() -> None:
    pam = pd.read_csv(
        PROCESSED_DIR / "pam_2024_conab_muns.csv",
        dtype={"cd_mun": str, "var_id": str, "crop_id": str},
    )
    pam["val"] = pd.to_numeric(pam["raw_val"], errors="coerce")

    cases = [
        {
            "cultura": "Mandioca",
            "municipio": "Santa Luzia (MA)",
            "cd_mun": "2110005",
            "crop_id": "40119",
            "xls": RAW_DIR / "conab_mandioca.xls",
            "sheet": "Santa Luzia-MA-2024",
        },
        {
            "cultura": "Soja (em grão)",
            "municipio": "Balsas (MA)",
            "cd_mun": "2101400",
            "crop_id": "40124",
            "xls": RAW_DIR / "conab_soja.xls",
            "sheet": "Balsas-MA-2024",
        },
    ]

    rows = []
    for c in cases:
        conab = parse_conab_sheet(c["xls"], c["sheet"])
        sub = pam[(pam["cd_mun"] == c["cd_mun"]) & (pam["crop_id"] == c["crop_id"])]
        by_var = dict(zip(sub["var_id"], sub["val"]))

        area_plantada = by_var["8331"]  # ha
        area_colhida = by_var["216"]    # ha
        qtd_t = by_var["214"]           # toneladas
        rend_pam_kg_ha = by_var["112"]  # kg/ha (IBGE rounded integer)
        valor_mil_rs = by_var["215"]    # R$ mil

        valor_rs = valor_mil_rs * 1000.0
        preco_implicito_rs_t = valor_rs / qtd_t
        preco_implicito_rs_kg = preco_implicito_rs_t / 1000.0

        # Exact PAM yield (t/ha) = qtd_t / area_colhida (note area_plantada == area_colhida in both cases)
        prod_pam_t_ha = qtd_t / area_colhida
        prod_pam_kg_ha = prod_pam_t_ha * 1000.0

        receita_pam_ha = prod_pam_t_ha * preco_implicito_rs_t
        receita_conab_ha = conab["prod_conab_t_ha"] * preco_implicito_rs_t

        c_i = conab["c_i_ha"]
        margem_pam_ha = receita_pam_ha - c_i
        margem_conab_ha = receita_conab_ha - c_i

        # Break-even yield where revenue equals c_i
        y_breakeven_t_ha = c_i / preco_implicito_rs_t
        y_breakeven_kg_ha = y_breakeven_t_ha * 1000.0

        rows.append(
            {
                "cultura": c["cultura"],
                "municipio": c["municipio"],
                "sistema_conab": conab["sistema"],
                "area_pam_ha": area_plantada,
                "qtd_pam_t": qtd_t,
                "valor_pam_mil_rs": valor_mil_rs,
                "preco_implicito_rs_t": preco_implicito_rs_t,
                "preco_implicito_rs_kg": preco_implicito_rs_kg,
                "custo_total_conab_ha": conab["custo_total_ha"],
                "terra_propria_ha": conab["terra_propria_ha"],
                "arrendamento_ha": conab["arrendamento_ha"],
                "remuneracao_terra_ha": conab["remuneracao_terra_ha"],
                "c_i_ha": c_i,
                "mao_de_obra_ha": conab["mao_de_obra_ha"],
                "prod_pam_kg_ha": prod_pam_kg_ha,
                "prod_pam_ibge_112_kg_ha": rend_pam_kg_ha,
                "prod_conab_kg_ha": conab["prod_conab_kg_ha"],
                "receita_prod_pam_ha": receita_pam_ha,
                "receita_prod_conab_ha": receita_conab_ha,
                "renda_R_prod_pam_ha": margem_pam_ha,
                "renda_R_prod_conab_ha": margem_conab_ha,
                "prod_equilibrio_kg_ha": y_breakeven_kg_ha,
                "prod_equilibrio_t_ha": y_breakeven_t_ha,
                "ratio_eq_vs_pam_pct": (y_breakeven_kg_ha / prod_pam_kg_ha) * 100.0,
                "ratio_eq_vs_conab_pct": (y_breakeven_kg_ha / conab["prod_conab_kg_ha"]) * 100.0,
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(TABLES_DIR / "tabela4_custos_conab_receitas_pam2024.csv", index=False)

    print("=== TABELA 4: CUSTOS CONAB (MAR/2024, SAFRA 2024/25) E RECEITAS PAM 2024 ===")
    for _, r in df.iterrows():
        print(f"\n--- {r['cultura']} | {r['municipio']} ---")
        print(f"  Sistema Conab:           {r['sistema_conab']}")
        print(f"  PAM 2024 área / prod.:   {r['area_pam_ha']:,.0f} ha | {r['qtd_pam_t']:,.0f} t | R$ {r['valor_pam_mil_rs']:,.0f} mil")
        print(f"  Preço implícito (p-td):  R$ {r['preco_implicito_rs_t']:,.2f}/t  (R$ {r['preco_implicito_rs_kg']:.4f}/kg)")
        print(f"  Custo Total Conab:       R$ {r['custo_total_conab_ha']:,.2f}/ha")
        print(f"  (-) Terra + Arrend.:     R$ {r['remuneracao_terra_ha']:,.2f}/ha (Terra: {r['terra_propria_ha']:,.2f} + Arrend.: {r['arrendamento_ha']:,.2f})")
        print(f"  (=) c_i (não fundiário): R$ {r['c_i_ha']:,.2f}/ha  [Mão de obra: R$ {r['mao_de_obra_ha']:,.2f}/ha]")
        print(f"  Produtividade PAM:       {r['prod_pam_kg_ha']:,.2f} kg/ha  -> Receita: R$ {r['receita_prod_pam_ha']:,.2f}/ha | R_i: R$ {r['renda_R_prod_pam_ha']:+,.2f}/ha")
        print(f"  Produtividade Conab:     {r['prod_conab_kg_ha']:,.2f} kg/ha  -> Receita: R$ {r['receita_prod_conab_ha']:,.2f}/ha | R_i: R$ {r['renda_R_prod_conab_ha']:+,.2f}/ha")
        print(f"  Produtividade equilíbrio (Receita = c_i): {r['prod_equilibrio_kg_ha']:,.2f} kg/ha ({r['prod_equilibrio_t_ha']:.3f} t/ha)")
        print(f"    -> {r['ratio_eq_vs_pam_pct']:.1f}% da prod. PAM | {r['ratio_eq_vs_conab_pct']:.1f}% da prod. Conab")


if __name__ == "__main__":
    main()
