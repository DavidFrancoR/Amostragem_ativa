# Replicação completa de Imberg et al. (2025)

Esta pasta guarda as **saídas** da replicação do artigo, feita entre setembro e outubro de 2025 (TCC I) com o código público dos autores em [imbhe/ActiveSampling](https://github.com/imbhe/ActiveSampling).

O código dos autores não é copiado para cá, porque o repositório original não traz licença. Para rodar de novo, baixe-o e aplique os ajustes com `aplicar_ajustes.R`.

## O que foi rodado por mim e o que veio dos autores

| Parte do artigo | Script dos autores | Rodado por mim? | Saída nesta pasta |
|---|---|---|---|
| Seção 5: dados simulados (48 conjuntos) | `Simulation experiments/Rscript/simulate_datasets.R` | sim | `experimentos_simulacao/dados/` (`.RData` e `.png` de cada conjunto) |
| Figura 2 (exemplos de dados simulados) | `Figure 2.R` | sim | `experimentos_simulacao/figuras/figura2.png` |
| Figura 3 (eRMSE, experimentos simulados) | `Figure 3.R` | sim | `experimentos_simulacao/figuras/figura3.png` |
| Figuras S1–S6 (experimentos suplementares, 624 combinações) | `supplemental_experiments.R` e `supplemental_figures.R` | sim (30 a 60 h segundo os autores) | `experimentos_simulacao/figuras/figuraS1.png` a `figuraS6.png` |
| Figura 3, script de replicação | `Replication of main results/Replication of Figure 3.R` | sim (cerca de 1 h) | `resultados_principais/figura3.png` |
| Figura 4 (cobertura dos IC na aplicação) | `Replication of main results/Replication of Figure 4.R` | sim (cerca de 1 dia) | `resultados_principais/figura4.png` |
| Figura 5 (eRMSE na aplicação, 8 métodos) | `Replication of main results/Replication of Figure 5.R` | sim (cerca de 3 dias) | `resultados_principais/figura5.png` |
| Figura 1 (ilustração da aplicação) | `Application/Rscript/Figure 1.R` | sim | `aplicacao/figuras/figura1.png` |
| Aprendizado ativo com processo gaussiano | `gaussian_process_active_learning.R` | sim | `aplicacao/resultados/result_500repetitions_eRMSE_GPR.RData` |
| Amostragem por hipercubo latino | `latin_hypercube_sampling.R` | sim | `aplicacao/resultados/result_500groups_eRMSE_LHS.RData` |
| Figuras 4 e S7 no formato da pasta `Application` | `Figure 4.R` e `Figure S7.R` | redesenhadas | `aplicacao/figuras/figura4.png` e `figuraS7.png` |

As figuras de `aplicacao/figuras/figura4.png` e `figuraS7.png` foram redesenhadas a partir dos arquivos de resultado grandes que os autores publicaram (`result_500repetitions_eRMSE.R`, `result_500repetitions_coverage.R`). Esses arquivos não foram gerados por mim e não estão aqui. A replicação independente da cobertura e do eRMSE na aplicação está em `resultados_principais/figura4.png` e `figura5.png`.

A replicação da Figura 3 usada no texto do TCC (500 repetições, rótulos em português) está na pasta [`../replicacao_figura3/`](../replicacao_figura3/).

## Ajustes no código dos autores

Os ajustes servem só para o código rodar. Nenhum muda os métodos.

1. `Application/Rscript/Figure 1.R`: o arquivo `data.R` passa a ser lido como `Data.R`. No Linux, o nome do arquivo diferencia maiúsculas de minúsculas.
2. `Application/Rscript/test_active_sampling.R`: a pasta `RScript` passa a ser `Rscript`, pelo mesmo motivo.
3. `Simulation experiments/Rscript/supplemental_experiments.R`: o pacote `ragg` foi acrescentado à lista de pacotes. Na cópia original da replicação também foi acrescentado o nome `crossing`, mas ele é uma função do `tidyr` (já carregado pelo `tidyverse`) e não precisa entrar.

Os demais arquivos diferem do original só pela quebra de linha no fim do arquivo.

## Como rodar de novo

```bash
git clone https://github.com/imbhe/ActiveSampling.git ActiveSampling-main
cd ActiveSampling-main
Rscript ../replicacao_artigo/aplicar_ajustes.R
```

Abra `Active-Sampling.Rproj` no RStudio, para que os caminhos relativos funcionem, e rode os scripts da tabela acima. Os tempos indicados são os dos autores.

## Resultados dos experimentos suplementares

Os 624 arquivos `.RData` gerados por `supplemental_experiments.R` (0,4 MB no total) ficam em `Simulation experiments/Results/` da cópia local. Para incluí-los, copie essa pasta para `experimentos_simulacao/resultados/`.
