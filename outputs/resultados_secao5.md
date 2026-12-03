# Resultados — Implementação da Seção 5 (*Próximas etapas*)

**Projeto:** Mudança na composição agrícola e cobertura da terra na Amazônia Legal (2000–2024)  
**Disciplina:** EAE1317 — Economia do Meio Ambiente, FEA/USP (Prof. Danilo Igliori)

---

## 1. Validação do universo e das amostras

Todos os critérios da Seção 3 da entrega parcial foram reproduzidos exatamente a partir das bases oficiais:

- **Universo:** 772 municípios da lista oficial da Amazônia Legal de 2022 (IBGE), classificados conforme o relatório do Instituto Escolhas (2026) em **138 municípios metropolitanos** (15 recortes, incluindo a Região Geográfica Imediata de Rio Branco) e **634 demais municípios**.
- **Lacunas na PAM (SIDRA 5457, 2000–2024):** exatamente **128 de 19.300 municípios-ano** apresentam indisponibilidade tanto na área total quanto nas 10 culturas selecionadas (9 de $F$ + soja).
- **Amostra principal (25 anos completos):** **746 municípios** (**133 metropolitanos** e **613 demais**; exclui 26 municípios, sendo 5 metropolitanos).
- **Amostra de robustez (observados em 2000, 2017 e 2024):** **754 municípios** (**136 metropolitanos** e **618 demais**; recupera 8 dos 26 excluídos: Ananindeua, Belém e Benevides nos metropolitanos; Santo Antônio do Içá, Afuá, Chaves, São Félix do Tocantins e Gaúcha do Norte nos demais).
- **MapBiomas (Coleção 10.1):** **746 de 746** municípios da amostra principal pareados integralmente, somando todos os biomas por município (territórios municipais inteiros).

---

## 2. Evolução de $F$, $G$, $s$ e culturas alimentares excluídas

Tabela completa: [`outputs/tables/tabela1_areas_F_G_s.csv`](tables/tabela1_areas_F_G_s.csv) e detalhamento por cultura: [`outputs/tables/tabela1b_culturas_detalhado.csv`](tables/tabela1b_culturas_detalhado.csv).

### Amostra principal ($n = 746$)

| Grupo | Ano | $F$ (ha) | $G$ (ha) | Total PAM (ha) | $s = F/(F+G)$ | $F/\text{Total PAM}$ | Excluídas (série 2000, ha) | % de $F$ | Açaí (ha) | % de $F$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Metropolitanos** ($n=133$) | 2000 | 305.919 | 128.662 | 637.982 | 70,39% | 47,95% | 7.456 | 2,44% | — | — |
| **Metropolitanos** ($n=133$) | 2017 | 299.956 | 942.980 | 1.714.419 | 24,13% | 17,50% | 9.284 | 3,10% | 13.722 | 4,57% |
| **Metropolitanos** ($n=133$) | 2024 | 275.177 | 1.590.908 | 2.581.033 | 14,75% | 10,66% | 6.620 | 2,41% | 21.650 | 7,87% |
| **Demais municípios** ($n=613$) | 2000 | 2.481.329 | 3.020.745 | 7.833.890 | 45,10% | 31,67% | 41.565 | 1,68% | — | — |
| **Demais municípios** ($n=613$) | 2017 | 1.364.887 | 9.774.072 | 18.010.984 | 12,25% | 7,58% | 37.392 | 2,74% | 179.976 | 13,19% |
| **Demais municípios** ($n=613$) | 2024 | 1.044.645 | 14.119.955 | 25.365.557 | 6,89% | 4,12% | 32.428 | 3,10% | 241.129 | 23,08% |
| **Amazônia Legal** ($n=746$) | 2000 | 2.787.248 | 3.149.407 | 8.471.872 | 46,95% | 32,90% | 49.021 | 1,76% | — | — |
| **Amazônia Legal** ($n=746$) | 2017 | 1.664.843 | 10.717.052 | 19.725.403 | 13,45% | 8,44% | 46.676 | 2,80% | 193.698 | 11,63% |
| **Amazônia Legal** ($n=746$) | 2024 | 1.319.822 | 15.710.863 | 27.946.590 | 7,75% | 4,72% | 39.048 | 2,96% | 262.779 | 19,91% |

- **Composição de $F$ em 2024:** mandioca e arroz concentram **69,4%** de $F$ nos municípios metropolitanos (191.057 ha) e **65,1%** nos demais municípios (679.898 ha).
- **Culturas alimentares excluídas com série desde 2000** (coco-da-baía, limão, maracujá, castanha de caju, amendoim, tomate, goiaba, palmito, manga, fava, tangerina, melão, abacate, uva, cebola, batata-inglesa, maçã e figo): permanecem pequenas em relação a $F$ (2,4% a 3,1% nos metropolitanos; 1,7% a 3,1% nos demais) e **recuaram** em área agregada nas duas janelas. Em particular, as excluídas que cresceram nos metropolitanos em 2017–2024 (limão, tomate, melão e uva) somam apenas 2.118 ha em 2024 (**0,77%** de $F$), confirmando que sua exclusão altera muito pouco $s$.
- **Açaí (sem série na PAM em 2000):** representa a principal exceção na janela curta — cresceu +57,8% nos metropolitanos (13.722 para 21.650 ha, ou 7,9% de $F$ em 2024) e +34,0% nos demais municípios (179.976 para 241.129 ha, equivalendo a **23,1%** de $F$ em 2024).

---

## 3. Decomposição de Shapley e testes de robustez

Tabela completa: [`outputs/tables/tabela2_shapley_decomposicoes.csv`](tables/tabela2_shapley_decomposicoes.csv).  
Gráfico: [`outputs/figures/fig1_shapley_decomposicao.png`](figures/fig1_shapley_decomposicao.png).

### Especificação principal ($n = 746$, denominador $F + G$, com $G =$ soja)

| Grupo | Janela | $s_0$ (%) | $s_1$ (%) | $\Delta s$ (p.p.) | $C_F$ (p.p.) | Faixa $C_F$ (p.p.) | $C_G$ (p.p.) | Faixa $C_G$ (p.p.) | $C_G / \Delta s$ (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Metropolitanos** ($n=133$) | 2000–2024 | 70,39 | 14,75 | **-55,65** | **-1,82** | [-2,25 ; -1,38] | **-53,83** | [-54,27 ; -53,39] | **96,7%** |
| **Metropolitanos** ($n=133$) | 2017–2024 | 24,13 | 14,75 | **-9,39** | **-1,33** | [-1,54 ; -1,12] | **-8,06** | [-8,27 ; -7,84] | **85,8%** |
| **Demais municípios** ($n=613$) | 2000–2024 | 45,10 | 6,89 | **-38,21** | **-13,73** | [-19,40 ; -8,06] | **-24,48** | [-30,15 ; -18,81] | **64,1%** |
| **Demais municípios** ($n=613$) | 2017–2024 | 12,25 | 6,89 | **-5,36** | **-2,26** | [-2,60 ; -1,93] | **-3,10** | [-3,44 ; -2,77] | **57,8%** |

### Testes de robustez

| Teste | Grupo | Janela | $\Delta s$ (p.p.) | $C_F$ (p.p.) | $C_G$ ou $C_O$ (p.p.) | Parcela $C_G/\Delta s$ ou $C_O/\Delta s$ |
|---|---|---|---:|---:|---:|---:|
| **Amostra 754** ($F + G$) | Metropolitanos ($n=136$) | 2000–2024 | -55,67 | -1,84 | -53,84 | **96,7%** |
| **Amostra 754** ($F + G$) | Metropolitanos ($n=136$) | 2017–2024 | -9,40 | -1,34 | -8,06 | **85,8%** |
| **Amostra 754** ($F + G$) | Demais ($n=618$) | 2000–2024 | -38,31 | -13,73 | -24,58 | **64,2%** |
| **Amostra 754** ($F + G$) | Demais ($n=618$) | 2017–2024 | -5,29 | -2,26 | -3,03 | **57,3%** |
| **Denominador $O = \text{Total PAM} - F$** ($n=746$) | Metropolitanos ($n=133$) | 2000–2024 | -37,29 | -1,84 | -35,45 | **95,1%** |
| **Denominador $O = \text{Total PAM} - F$** ($n=746$) | Metropolitanos ($n=133$) | 2017–2024 | -6,83 | -1,03 | -5,80 | **84,9%** |
| **Denominador $O = \text{Total PAM} - F$** ($n=746$) | Demais ($n=613$) | 2000–2024 | -27,56 | -10,24 | -17,31 | **62,8%** |
| **Denominador $O = \text{Total PAM} - F$** ($n=746$) | Demais ($n=613$) | 2017–2024 | -3,46 | -1,43 | -2,03 | **58,5%** |

**Leitura principal:**
- Nos **municípios metropolitanos**, a queda da participação alimentar é dominada quase inteiramente pelo **efeito denominador** ($C_G$ responde por **96,7%** em 2000–2024 e **85,8%** em 2017–2024). A área absoluta de $F$ recuou relativamente pouco (-10,0% em 2000–2024 e -8,3% em 2017–2024), enquanto $G$ (soja) saltou +1.136,5% (2000–2024) e +68,7% (2017–2024).
- Nos **demais municípios**, ambos os mecanismos têm peso relevante: embora $C_G$ siga majoritário (**64,1%** em 2000–2024 e **57,8%** em 2017–2024), há forte **retração absoluta** de $F$ (-57,9% em 2000–2024, impulsionada pela queda do arroz de 1,53 milhão para 290 mil ha; e -23,5% em 2017–2024), fazendo $C_F$ responder por **35,9%** a **42,2%** da queda de $s$.
- Ambos os testes de robustez (amostra de 754 municípios e denominador amplo $O$) preservam integralmente os sinais, as ordens de grandeza e as parcelas relativas. Restringir $G$ à soja evita a dupla contagem do milho de segunda safra na especificação principal; já no teste com $O = \text{Total PAM} - F$, parte de $C_O$ continua sujeita à dupla contagem de cultivos sucessivos (como o milho safrinha).

---

## 4. Distribuição municipal de $\Delta F_m$ e cobertura da terra (MapBiomas Col. 10.1)

Tabelas completas: [`outputs/tables/tabela3a_distribuicao_perdas_ganhos.csv`](tables/tabela3a_distribuicao_perdas_ganhos.csv) e [`outputs/tables/tabela3b_mapbiomas_por_classe_dF.csv`](tables/tabela3b_mapbiomas_por_classe_dF.csv).  
Gráfico: [`outputs/figures/fig2_mapbiomas_por_classe_dF.png`](figures/fig2_mapbiomas_por_classe_dF.png).

### Perdas e ganhos municipais de $F$ ($n = 746$)

| Grupo | Janela | Retração ($\Delta F_m < 0$) | Expansão ($\Delta F_m > 0$) | Estável ($\Delta F_m = 0$) | Perdas somadas (ha) | Ganhos somados (ha) | Saldo líquido (ha) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Metropolitanos** | 2000–2024 | 105 | 28 | 0 | -155.506 | +124.764 | -30.742 |
| **Demais municípios** | 2000–2024 | 501 | 112 | 0 | -1.652.261 | +215.577 | -1.436.684 |
| **Metropolitanos** | 2017–2024 | 83 | 50 | 0 | -81.898 | +57.119 | -24.779 |
| **Demais municípios** | 2017–2024 | 393 | 205 | 15 | -496.445 | +176.203 | -320.242 |

O saldo líquido metropolitano relativamente modesto (-30,7 mil ha em 2000–2024; -24,8 mil ha em 2017–2024) oculta expressiva heterogeneidade municipal: nos dois períodos, as perdas brutas dos municípios em retração são parcialmente compensadas por ganhos substanciais de uma minoria em expansão.

### Variações proporcionais nos estoques agregados do MapBiomas Col. 10.1

| Grupo | Janela | Classe $\Delta F_m$ | $n$ | $\Delta$ Veg. Nativa (%) | $\Delta$ Pastagem (%) | $\Delta$ Soja mapeada (%) | $\Delta$ Soja mapeada (ha) |
|---|---|---|---:|---:|---:|---:|---:|
| **Metropolitanos** | 2000–2024 | Retração ($\Delta F < 0$) | 105 | -8,5% | +34,3% | +390,1% | +824.207 |
| **Metropolitanos** | 2000–2024 | Expansão ($\Delta F > 0$) | 28 | -10,0% | +132,4% | +1.807,7% | +139.373 |
| **Demais municípios** | 2000–2024 | Retração ($\Delta F < 0$) | 501 | -9,6% | +53,1% | +189,6% | +6.040.119 |
| **Demais municípios** | 2000–2024 | Expansão ($\Delta F > 0$) | 112 | -7,1% | +93,0% | +796,1% | +2.014.119 |
| **Metropolitanos** | 2017–2024 | Retração ($\Delta F < 0$) | 83 | -2,4% | +11,2% | +24,1% | +139.586 |
| **Metropolitanos** | 2017–2024 | Expansão ($\Delta F > 0$) | 50 | -3,6% | +4,0% | +31,9% | +112.340 |
| **Demais municípios** | 2017–2024 | Retração ($\Delta F < 0$) | 393 | -3,1% | +10,7% | +17,4% | +1.229.544 |
| **Demais municípios** | 2017–2024 | Expansão ($\Delta F > 0$) | 205 | -2,7% | +17,1% | +19,7% | +509.665 |
| **Demais municípios** | 2017–2024 | Estável ($\Delta F = 0$) | 15 | -5,2% | +9,9% | +89,6% | +45.036 |

**Coexistência territorial (sem atribuição causal):**
- Tanto os municípios com retração quanto aqueles com expansão de $F$ perderam vegetação nativa e expandiram pastagem e soja mapeada nas duas janelas.
- Em termos absolutos, os municípios em retração concentram a maior parte do avanço da soja mapeada (ex.: +6,04 milhões ha nos demais municípios em 2000–2024). Contudo, em termos proporcionais, os municípios em **expansão** de $F$ também apresentam intensa dinâmica de conversão: nos metropolitanos, perderam proporção maior de vegetação nativa (-10,0% vs. -8,5% em 2000–2024; -3,6% vs. -2,4% em 2017–2024) e registraram forte avanço relativo de pastagem e soja sobre bases iniciais menores. Isso reforça que a perda de vegetação nativa e a expansão agropecuária coexistem com trajetórias distintas da área alimentar.

---

## 5. Custos de produção (Conab) e receitas implícitas (PAM 2024)

Tabela completa: [`outputs/tables/tabela4_custos_conab_receitas_pam2024.csv`](tables/tabela4_custos_conab_receitas_pam2024.csv).  
Gráfico: [`outputs/figures/fig3_custos_receitas_conab_pam.png`](figures/fig3_custos_receitas_conab_pam.png).

| Indicador | Mandioca — Santa Luzia (MA) | Soja — Balsas (MA) |
|---|---:|---:|
| **Sistema Conab (mar/2024, safra 2024/25)** | Familiar, plantio conv., baixa tec. | Empresarial, plantio direto, alta tec. |
| **Área / Produção PAM 2024** | 134 ha / 1.072 t | 203.577 ha / 611.052 t |
| **Preço implícito PAM 2024 ($p_i - t_i d_i$)** | **R$ 1.111,94 / t** (R$ 1,1119 / kg) | **R$ 2.100,00 / t** (R$ 126,00 / sc 60 kg) |
| **Custo Total Conab** | R$ 11.549,35 / ha | R$ 5.357,63 / ha |
| **(-) Remuneração da terra (terra própria + arrend.)** | R$ 497,45 / ha (497,45 + 0,00) | R$ 705,29 / ha (492,10 + 213,19) |
| **(=) Custo não fundiário $c_i$** | **R$ 11.051,90 / ha** *(mão de obra: R$ 6.006,00)* | **R$ 4.652,34 / ha** *(mão de obra: R$ 3,59)* |
| **Produtividade PAM 2024** | 8.000,0 kg/ha (8,00 t/ha) | 3.001,6 kg/ha (3,00 t/ha) |
| **Receita/ha (produtividade PAM)** | **R$ 8.895,52 / ha** ($R_i = -\text{R\$ } 2.156{,}38$) | **R$ 6.303,31 / ha** ($R_i = +\text{R\$ } 1.650{,}97$) |
| **Produtividade do orçamento Conab** | 14.850,0 kg/ha (14,85 t/ha) | 3.120,0 kg/ha (3,12 t/ha) |
| **Receita/ha (produtividade Conab)** | **R$ 16.512,31 / ha** ($R_i = +\text{R\$ } 5.460{,}41$) | **R$ 6.552,00 / ha** ($R_i = +\text{R\$ } 1.899{,}66$) |
| **Produtividade de equilíbrio ($y_i^*$: Receita $= c_i$)** | **9.939,3 kg/ha** (9,939 t/ha) | **2.215,4 kg/ha** (2,215 t/ha; 36,9 sc/ha) |
| **Razão $y_i^*$ / Produtividade PAM** | **124,2%** *(acima da prod. PAM)* | **73,8%** *(abaixo da prod. PAM)* |
| **Razão $y_i^*$ / Produtividade Conab** | **66,9%** | **71,0%** |

---

## 6. Síntese à luz da Fundamentação Econômica (Seção 2)

1. **Renda da terra (von Thünen) e assimetria de custos/escala:** Os resultados são coerentes com um quadro em que a soja oferece renda líquida positiva e estável sob sistemas mecanizados de alta escala (em Balsas, $R_i$ permanece entre +R$ 1.651 e +R$ 1.900/ha sob ambas as produtividades, com margem de 26%–29% acima da produtividade de equilíbrio). Já na mandioca familiar de baixa tecnologia em Santa Luzia, o custo não fundiário imputado ($c_i = \text{R\$ } 11.052/\text{ha}$, fortemente intensivo em mão de obra) exige 9.939 kg/ha para empatar — acima da produtividade observada na PAM (8.000 kg/ha), resultando em renda implícita negativa (-R$ 2.156/ha), embora altamente positiva sob o rendimento técnico do orçamento Conab (14.850 kg/ha). Como os sistemas diferem em escala e tecnologia, a comparação ilustra ordens de grandeza e não isola o efeito puro da cultura.
2. **Aglomeração e contraste metropolitano vs. demais municípios:** A análise separada revela dois padrões distintos. Nos municípios metropolitanos, a perda de participação alimentar decorre quase integralmente da expansão acelerada de $G$ (86%–97% em Shapley), enquanto a área de $F$ recua modestamente em termos líquidos — compatível com a preservação parcial de culturas voltadas ao abastecimento urbano próximo, ainda que com intensa realocação entre municípios. Nos demais municípios, a queda relativa combina expansão da soja (58%–64%) com forte retração absoluta de $F$ (36%–42%, liderada pelo arroz).
3. **Externalidades e cobertura da terra:** A perda contínua de vegetação nativa (ainda que em ritmo proporcional menor em 2017–2024 do que em 2000–2024, contexto posterior à Moratória da Soja, à Resolução CMN 3.545/2008 e ao Código Florestal de 2012) ocorre tanto em municípios com retração quanto com expansão alimentar, acompanhada por aumento de pastagem e soja mapeada. Os dados descrevem coexistência territorial sem permitir atribuir causalmente o desmatamento a uma cultura específica ou quantificar $\Delta D$.
