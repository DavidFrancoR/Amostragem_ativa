# NGSIM → população de cenários de colisão traseira (TCC II)

Constrói uma população finita D de cenários de colisão traseira a partir de
situações **reais** de seguimento do NGSIM (FHWA / U.S. DOT), no mesmo formato
do `Data.R` de Imberg et al. (2025). Com ela, o active sampling pode ser avaliado
num problema novo, de dimensão maior (z = v_f, v_l, gap, eoff, acc).

## Instalação

```bash
cd ngsim
pip install -r requirements.txt
```

## Ordem de execução

| Passo | Comando | O que faz | Saída |
|---|---|---|---|
| 0 (opcional) | `python gerar_dados_teste.py` e depois os passos 2–4 com `--local teste` | Testa tudo com dados artificiais, sem baixar nada | `dados/…/teste` |
| 1 | `python passo1_baixar.py` | Baixa a US-101 pela API (paginado, retomável) | `dados/bruto/us-101/*.parquet` |
| — | `python exportar_grade_datar.py` | Exporta p(eoff, acc) do `Data.R` do artigo (espera `../ActiveSampling-main/` ao lado desta pasta) | `dados/processado/grade_datar.csv` |
| 2 | `python passo2_processar.py` | Limpa, suaviza, monta pares líder–seguidor e amostra 500 situações | `situacoes_us-101.csv`, `resumo_processamento_us-101.txt` |
| 3 | `python passo3_populacao.py` | Cruza situações × grade (1.005) e simula sem/com AEB | `populacao_us-101.parquet`, `verdade_us-101.json` |
| 4 | `python passo4_explorar.py` | Histogramas das situações e superfícies de resposta (como a Fig. 1A) | `figuras/*.png` |

Com 500 situações, N = 502.500 cenários. A simulação leva cerca de 20 s.

## Experimento de amostragem ativa

| Passo | Comando | O que faz | Saída |
|---|---|---|---|
| 5 | `python passo5_experimento.py --reps 100 --jobs -1` | Subamostragem repetida na população fixa: AAS, importância por densidade, ativa (multinomial), ativa ingênua e ativa com Poisson | `dados/processado/experimento_us-101_reducao_v.parquet` |
| 6 | `python passo6_resultados.py` | Viés, eRMSE (por seleções e por simulações distintas) e cobertura do IC 95% | `resumo_*.csv`, `figuras/ermse_*.png`, `figuras/cobertura_*.png` |

O algoritmo está em `amostragem_ativa.py` e segue o Algoritmo 1 e o código R dos autores
(`calculate_sampling_scheme.R`): pi_i ∝ p_i·sqrt(q_i·((ŷ_i − θ̂)² + σ̂²)), com σ̂² = EQM de
validação cruzada (não a variância entre árvores). Sem modelo válido, usa pi ∝ 1 (linha 6 do algoritmo).

### Rodada recomendada

```bash
python passo3_populacao.py                                  # refazer: AEB padrão mudou
python passo5_experimento.py --reps 500 --jobs -1           # artigo (5 métodos)
python passo5_experimento.py --reps 500 --jobs -1 --metodos ativa ativa_ingenua ativa_poisson --descartar-piloto
python passo6_resultados.py --arquivos experimento_us-101_reducao_v experimento_us-101_reducao_v_sempiloto --nome comparacao
```

`--descartar-piloto` (proposta deste TCC): os lotes sorteados antes de haver modelo
(pi ∝ 1) só treinam o modelo e têm peso zero na estimação. A decisão é tomada antes de
cada sorteio, então o estimador continua sendo não viesado (estrutura de martingal).

Resultado preliminar (DESATUALIZADO: parâmetros antigos do simulador; 10–20 réplicas, m = 500, RMSE pela variância exata do desenho,
redução média da velocidade de impacto, θ = 9,43 km/h):

| Método | RMSE |
|---|---|
| AAS | 13,35 |
| Ativa, como no artigo | 3,97 |
| Importância por densidade | 3,34 |
| Ativa ingênua, sem piloto | 2,92 |
| **Ativa, sem piloto** | **2,76** |
| Ativa (Poisson) | 3,98 (igual à multinomial: quase não há repetições) |

O primeiro lote uniforme tem desvio por lote ~4× maior que os seguintes e, com os pesos
n_j/m do artigo, domina a variância final.

Opções úteis: `--nk` (seleções por lote, padrão 25), `--K` (iterações, padrão 20),
`--eps 0.1` (mistura defensiva), `--resposta reducao_dv`, `--metodos ativa ativa_poisson`.
Cada réplica de um método ativo leva ~10 s; com 100 réplicas e 3 métodos ativos, use todos os núcleos.

## Rodar tudo de uma vez (recomendado, ex.: Windows durante a noite)

`rodar_tudo.py` (ou dois cliques em `rodar_tudo.bat` no Windows) roda as três configurações
do experimento com 500 réplicas e depois o passo 6. É retomável: se parar no meio, rode de novo.

| Config. | Arquivo | Métodos |
|---|---|---|
| A | `experimento_us-101_reducao_v` | AAS, densidade, ativa, ativa ingênua, ativa Poisson (início uniforme) |
| B | `..._ini-densidade` | ativa, ingênua, Poisson com início por densidade (como o código R dos autores) |
| C | `..._sempiloto` | ativa e Poisson descartando os lotes sem modelo |

Saídas: `dados/processado/resumo_comparacao.csv`, `figuras/ermse_*_comparacao.png`,
`figuras/cobertura_comparacao.png` e o log `dados/processado/log_rodar_tudo.txt`.
Custo: ~25 núcleo-horas (≈3–4 h com 8 núcleos). Teste antes com `--reps 3`.

## Antes de usar nos resultados do TCC

1. **Parâmetros do simulador** (`config.py`, definidos em 17/11/2026):
   líder a −6 m/s² (Euro NCAP CCRb, caso forte), reação de 1,0 s (Green, 2000) e AEB
   genérico (TTC 1,5 s; −8 m/s²; atraso 0,2 s), calibrado para a taxa de colisões evitadas
   (0,818) ficar próxima da população do artigo (0,845, calculada do `Data.R`).
   Grade completa de sensibilidade (45 combinações) em
   `dados/processado/grade_sensibilidade_simulador.csv`. Verdade atual: θ = 18,82 km/h,
   taxa evitada 0,818, 18,6% dos cenários ponderados com colisão na base.
2. **Variável de impacto**: o script guarda a velocidade do veículo de trás
   (`v_impacto`) e a velocidade relativa (`dv_impacto`). Escolha uma e justifique.
3. **p(eoff, acc)**: a média das tabelas do `Data.R` põe cerca de 86% da massa
   em eoff = 0. Por isso só cerca de 1,4% dos cenários ponderados geram colisão
   na base. É o mesmo fenômeno das "regiões sem colisão" do artigo e é onde o
   active sampling deve ganhar.
4. Registre no texto as decisões de limpeza listadas no topo de `passo2_processar.py`.

## Dados

NGSIM Vehicle Trajectories and Supporting Data, U.S. DOT ITS JPO,
data.transportation.gov, id `8ect-6jqj`, licença CC BY-SA.
