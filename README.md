# Mudança na composição agrícola e cobertura da terra na Amazônia Legal (2000–2024)

Repositório de reprodutibilidade do trabalho final da disciplina **EAE1317 — Economia do Meio Ambiente** (FEA/USP, Prof. Danilo Igliori).

- **Autor:** Rafael Eiki Teruya (N.º USP 14604204)
- **Artigo compilado:** [`entrega_final.pdf`](entrega_final.pdf)
- **Código-fonte LaTeX:** [`entrega_final.tex`](entrega_final.tex)

## Estrutura do repositório

```text
.
├── entrega_final.tex              # Código-fonte LaTeX do artigo final
├── entrega_final.pdf              # Versão compilada em PDF
├── pyproject.toml                 # Dependências Python (gerenciadas via uv)
├── uv.lock                        # Lockfile exato das dependências
├── .python-version                # Versão do Python (3.12)
├── src/                           # Pipeline empírico em Python (PAM × MapBiomas)
│   ├── download_pam.py            # Extração da PAM/IBGE (SIDRA tabela 5457: área e produção)
│   ├── download_geometries.py     # Malha municipal e estadual da Amazônia Legal (IBGE)
│   ├── build_universe.py          # Construção do universo (772 mun.) e amostras (746 e 754)
│   ├── analysis_shapley.py        # Decomposição de Shapley e testes de robustez
│   ├── analysis_municipal_mapbiomas.py  # Distribuição municipal de ΔF_m, biomas e MapBiomas Col. 10.1
│   ├── analysis_extensions.py     # Desagregação por bioma, sensibilidade sem arroz, toneladas e geografia
│   ├── generate_figures.py        # Geração das Figuras 1, 2 (mapa) e 3 em PT-BR
│   └── run_all.py                 # Orquestrador ponta a ponta do pipeline
├── data/
│   ├── raw/                       # Bases oficiais brutas (IBGE, Instituto Escolhas, MapBiomas, malhas GeoJSON)
│   └── processed/                 # Bases tratadas e painéis municipais (CSV)
└── outputs/
    ├── tables/                    # Tabelas geradas em CSV
    └── figures/                   # Figuras em PNG (Figuras 1 a 3)
```

## Como reproduzir

### 1. Ambiente Python

O projeto utiliza [uv](https://docs.astral.sh/uv/) com Python 3.12 e dependências travadas em `uv.lock`.

```bash
uv sync --frozen
```

### 2. Execução do pipeline empírico

Para reproduzir todo o pipeline a partir das bases brutas:

```bash
uv run python src/run_all.py
```

Para execução estritamente *offline* a partir dos dados já presentes em `data/raw/` e `data/processed/`:

```bash
uv run python src/build_universe.py
uv run python src/analysis_shapley.py
uv run python src/analysis_municipal_mapbiomas.py
uv run python src/analysis_extensions.py
uv run python src/analysis_robustness_extra.py
uv run python src/generate_figures.py
```

### 3. Compilação do artigo em LaTeX

```bash
pdflatex entrega_final.tex
pdflatex entrega_final.tex
```

## Fontes de dados incluídas em `data/raw/`

- **IBGE (2022):** `Municipios_da_Amazonia_Legal_2022.ods` — lista territorial oficial (772 municípios).
- **IBGE (Malhas):** `malha_municipios_amazonia_legal.geojson` e `malha_estados_amazonia_legal.geojson` — geometrias municipais e estaduais da Amazônia Legal.
- **Instituto Escolhas (2026):** `escolhas_relatorio_tecnico.pdf` — relação dos municípios das regiões metropolitanas da Amazônia Legal.
- **Projeto MapBiomas (2026):** `MAPBIOMAS_COL10.1_MUNICIPALITIES.xlsx` — Coleção 10.1 de cobertura e uso da terra por município e bioma (1985–2024).
- **IBGE/SIDRA (2026):** dados da PAM (tabela 5457, variáveis 8331 e 214) extraídos via API por `src/download_pam.py` e armazenados em `data/processed/pam_*.csv`.
