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
├── src/                           # Pipeline empírico em Python
│   ├── download_pam.py            # Extração da PAM/IBGE (SIDRA tabela 5457)
│   ├── build_universe.py          # Construção do universo (772 mun.) e amostras (746 e 754)
│   ├── analysis_shapley.py        # Decomposição de Shapley e testes de robustez
│   ├── analysis_municipal_mapbiomas.py  # Distribuição municipal de ΔF_m e MapBiomas Col. 10.1
│   ├── analysis_costs.py          # Custos de produção (Conab) e receitas implícitas (PAM 2024)
│   ├── generate_figures.py        # Geração das Figuras 1, 2 e 3
│   └── run_all.py                 # Orquestrador ponta a ponta do pipeline
├── data/
│   ├── raw/                       # Bases oficiais brutas (IBGE, Instituto Escolhas, MapBiomas, Conab)
│   └── processed/                 # Bases tratadas e painéis municipais (CSV)
└── outputs/
    ├── tables/                    # Tabelas geradas em CSV (Tabelas 1 a 4)
    ├── figures/                   # Figuras em PNG (Figuras 1 a 3)
    └── resultados_secao5.md       # Síntese numérica dos resultados da Seção 5
```

## Como reproduzir

### 1. Ambiente Python

O projeto utiliza [uv](https://docs.astral.sh/uv/) com Python 3.12 e dependências travadas em `uv.lock`.

```bash
uv sync --frozen
```

### 2. Execução do pipeline empírico

Para reproduzir todo o pipeline a partir das bases brutas (incluindo nova consulta à API do SIDRA/IBGE):

```bash
uv run python src/run_all.py
```

Caso deseje reproduzir todas as tabelas e figuras offline a partir dos dados já presentes em `data/raw/` e `data/processed/` (pulando a etapa de download do SIDRA):

```bash
uv run python src/build_universe.py
uv run python src/analysis_shapley.py
uv run python src/analysis_municipal_mapbiomas.py
uv run python src/analysis_costs.py
uv run python src/generate_figures.py
```

### 3. Compilação do artigo em LaTeX

Com uma distribuição LaTeX (`pdflatex`) contendo os pacotes padrão (`mathpazo`, `booktabs`, `microtype`, `babel`, `graphicx`, `hyperref`, `geometry`, `setspace`, `titlesec`, `adjustbox`):

```bash
pdflatex entrega_final.tex
pdflatex entrega_final.tex
```

## Fontes de dados incluídas em `data/raw/`

- **IBGE (2022):** `Municipios_da_Amazonia_Legal_2022.ods` — lista territorial oficial (772 municípios).
- **Instituto Escolhas (2026):** `escolhas_relatorio_tecnico.pdf` — relação dos municípios das regiões metropolitanas da Amazônia Legal.
- **Projeto MapBiomas (2026):** `MAPBIOMAS_COL10.1_MUNICIPALITIES.xlsx` — Coleção 10.1 de cobertura e uso da terra por município (1985–2024).
- **Conab (2024):** `conab_mandioca.xls` (aba `Santa Luzia-MA-2024`) e `conab_soja.xls` (aba `Balsas-MA-2024`) — planilhas de custos de produção a preços de março de 2024 (safra 2024/25).
- **IBGE/SIDRA (2026):** dados da PAM (tabela 5457) extraídos via API por `src/download_pam.py` e armazenados em `data/processed/pam_*.csv`.
