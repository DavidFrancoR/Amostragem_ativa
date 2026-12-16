# Amostragem ativa assistida por aprendizado de máquina em populações finitas

Código, dados processados e texto do Trabalho de Conclusão de Curso II de **David Franco Regalado** (Bacharelado em Estatística, Universidade Federal da Bahia, 2026).

- **Orientador:** Prof. Dr. Raydonal Ospina Martínez (DEST/UFBA)
- **Coorientador:** Prof. Dr. Cristiano Ferraz (DEST/UFPE)

Repositório: <https://github.com/DavidFrancoR/Amostragem_ativa>

O trabalho estuda, replica e aplica o método de amostragem ativa de Imberg, Yang, Flannagan e Bärgman (2025). O método escolhe em lotes quais casos simular. As probabilidades de seleção são calculadas a partir de previsões de aprendizado de máquina e da incerteza dessas previsões. A estimativa é feita por ponderação pelo inverso da probabilidade, o que a mantém sem viés.

## Resumo dos resultados

| Resultado | Valor |
|---|---|
| Replicação do artigo | Figuras 2, 3, 4 e 5, Figura 1 da aplicação e Figuras S1–S6 do suplemento, rodadas com o código dos autores |
| Figura 3 com 500 repetições (usada no texto) | com b = 1 e R² = 0,90, eRMSE da ativa + GAM 60% menor que a da AAS |
| População nova (NGSIM, US-101) | 502.500 cenários de colisão traseira, simulados sem e com AEB |
| Seleções para a mesma precisão da importância por densidade | 26% menos (configuração B) e 38% menos (configuração C) |
| Peso do 1º lote uniforme na variância final (configuração A) | ≈ 82% |
| Ganho capturado em relação ao esquema ótimo com valores verdadeiros (oráculo) | 55% (configuração C) |
| Cobertura do IC 95% com a correção da Proposição 4.2 | 94–95% (antes: 92–93%) |

São três as contribuições próprias:

1. Mostrar que o 1º lote uniforme domina a variância e propor descartá-lo (configuração C), sem perder o não viés.
2. Calcular o oráculo, que mede quanto do ganho possível o método captura.
3. Demonstrar o viés exato do estimador de variância martingal, E(V̂₂) = (1 − 1/k′)𝒱 com pesos iguais, e corrigi-lo.

## Estrutura

```
.
├── texto/                  TCC em LaTeX (modelo colest-ufba-abntex2) e PDF final
├── ngsim/                  População NGSIM, simulador e experimento (Python)
│   └── dados/processado/   Resultados prontos (população, réplicas, resumos)
├── replicacao_artigo/      Saídas da replicação completa do artigo (TCC I) e ajustes no código dos autores
├── replicacao_figura3/     Figura 3 com 500 repetições, em português, usada no texto (R)
└── apresentacao/           Apresentação da defesa (HTML com simulações interativas, .pptx)
```

## Requisitos

- **Python 3.10 ou mais recente:** `numpy`, `pandas`, `pyarrow`, `scikit-learn`, `joblib`, `matplotlib` e `scipy` (veja `ngsim/requirements.txt`).
- **R 4.3 ou mais recente**, para a replicação: o código de [imbhe/ActiveSampling](https://github.com/imbhe/ActiveSampling) e os pacotes que ele usa.
- **LaTeX** com abnTeX2, para compilar o texto.

```bash
cd ngsim
pip install -r requirements.txt
```

## Como reproduzir

### 1. População NGSIM

| Passo | Comando | Saída |
|---|---|---|
| 1 | `python passo1_baixar.py` | `dados/bruto/us-101/*.parquet` (baixa a US-101 do NGSIM, cerca de 150 MB) |
| 2 | `python exportar_grade_datar.py` | `dados/processado/grade_datar.csv` (distribuição de olhar e desaceleração do `Data.R` dos autores; espera `../ActiveSampling-main/`) |
| 3 | `python passo2_processar.py` | `situacoes_us-101.csv`: 500 situações de seguimento, semente 2026 |
| 4 | `python passo3_populacao.py` | `populacao_us-101.parquet` e `verdade_us-101.json` (N = 502.500) |
| 5 | `python figuras_populacao_tcc.py` | Figuras 1 e 2 do TCC |

Os passos 1 a 3 podem ser pulados: `dados/processado/` já traz a população pronta. O arquivo intermediário `pares_us-101.parquet` (152 MB) não está no repositório; ele é gerado de novo pelo passo 3.

### 2. Experimento de amostragem ativa

```bash
python rodar_tudo.py              # 500 réplicas, configurações A, B e C, com retomada
python rodar_tudo.py --reps 10    # teste rápido
```

No Windows, basta dar dois cliques em `rodar_tudo.bat`. Com 500 réplicas, o experimento levou cerca de 9,5 h num computador com 20 núcleos. Os resultados já estão em `dados/processado/experimento_*.parquet`.

| Configuração | 1º lote | Métodos |
|---|---|---|
| A | uniforme, contado (texto do artigo) | AAS, densidade, ativa, ativa ingênua, ativa com Poisson |
| B | por densidade (código dos autores) | ativa, ativa ingênua, ativa com Poisson |
| C | uniforme, com peso zero (proposta) | ativa, ativa com Poisson |

### 3. Resumos, oráculo e cobertura corrigida

```bash
python passo6_resultados.py --arquivos experimento_us-101_reducao_v experimento_us-101_reducao_v_ini-densidade experimento_us-101_reducao_v_sempiloto --nome comparacao
python complementos_revisao.py    # cobertura corrigida (k′/(k′−1) e quantil t) e oráculo; não roda o experimento de novo
python figuras_tcc.py             # Figuras 4 e 5 do TCC
```

As tabelas do Capítulo 6 saem de `texto/gerar_tabelas_latex.py`.

### 4. Replicação da Figura 3

Coloque o código dos autores em `ActiveSampling-main/` e rode `replicacao_figura3/fig3_tcc.R` (500 repetições, cerca de 36 min). Depois rode `plot_fig3_pt.R` para gerar a versão da figura em português. O `LEIA-ME.txt` da pasta descreve as duas adaptações feitas, sem efeito sobre os métodos comparados.

### 5. Replicação completa do artigo

A pasta `replicacao_artigo/` traz as figuras e os resultados gerados ao rodar o código dos autores: experimentos simulados (Figuras 2, 3 e S1–S6), resultados principais (Figuras 3, 4 e 5) e aplicação (Figura 1, processo gaussiano e hipercubo latino). O `LEIA-ME.md` da pasta separa o que foi rodado nesta replicação do que veio pronto dos autores. O script `aplicar_ajustes.R` aplica as três pequenas correções necessárias para rodar o código no Linux.

### 6. Apresentação da defesa

Abra `apresentacao/apresentacao_tcc2.html` num navegador (Chrome ou Firefox). Use as setas para navegar, `F` para tela cheia e `N` para abrir as notas com cronômetro. As quatro simulações rodam no próprio navegador, sem internet. A versão editável está em `apresentacao_tcc2_editavel.pptx`, e o roteiro com os tempos em `roteiro_defesa_tcc2.docx`. Os fontes ficam em `apresentacao/fonte/`; para gerar o HTML de novo, rode `node build.js` (precisa de `katex`).

### 7. Texto

```bash
cd texto
latexmk -pdf documento_TCC2.tex
```

## Arquivos principais

| Arquivo | Conteúdo |
|---|---|
| `ngsim/config.py` | Parâmetros do simulador: líder a −6 m/s² (cenário CCRb do Euro NCAP v4.2), reação de 1,0 s e AEB (TTC 1,5 s, −8 m/s², atraso de 0,2 s) |
| `ngsim/simulador.py` | Simulador cinemático de colisão traseira, sem e com AEB |
| `ngsim/amostragem_ativa.py` | Algoritmo 1: esquema πᵢ ∝ pᵢ √(q̂ᵢ[(r̂ᵢ − θ̂)² + σ̂²]), estimador combinado e variância martingal |
| `ngsim/passo5_experimento.py` | Réplicas de cada método na população fixa |
| `ngsim/complementos_revisao.py` | Oráculo (Proposição 3.2) e cobertura corrigida (Proposição 4.2) |
| `texto/documento_TCC2.pdf` | Versão final do TCC |

## Dados

As situações de tráfego vêm do conjunto *Next Generation Simulation* (NGSIM), rodovia US-101, disponibilizado pelo U.S. Department of Transportation, Federal Highway Administration, em data.transportation.gov. A distribuição conjunta de olhar e desaceleração é a média das 44 distribuições publicadas por Imberg et al. (2025) em [imbhe/ActiveSampling](https://github.com/imbhe/ActiveSampling).

## Referências

- IMBERG, H.; YANG, X.; FLANNAGAN, C.; BÄRGMAN, J. Active sampling: a machine-learning-assisted framework for finite population inference with optimal subsamples. *Technometrics*, v. 67, n. 1, p. 46–57, 2025. DOI: [10.1080/00401706.2024.2374554](https://doi.org/10.1080/00401706.2024.2374554).
- EUROPEAN NEW CAR ASSESSMENT PROGRAMME. *Test Protocol – AEB Car-to-Car Systems*. Version 4.2. Leuven: Euro NCAP, 2023.
- U.S. DEPARTMENT OF TRANSPORTATION, FEDERAL HIGHWAY ADMINISTRATION. *Next Generation Simulation (NGSIM) Vehicle Trajectories and Supporting Data*. 2016.

## Como citar

> REGALADO, David Franco. *Amostragem ativa assistida por aprendizado de máquina em populações finitas: replicação e aplicação a cenários de colisão traseira construídos com dados do NGSIM*. 2026. Trabalho de Conclusão de Curso (Bacharelado em Estatística) – Instituto de Matemática e Estatística, Universidade Federal da Bahia, Salvador, 2026.
