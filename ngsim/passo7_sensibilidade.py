"""
Passo 7 — Sensibilidade à escolha das situações (quantas e quais).

Compara populações construídas com números e sementes diferentes:
    python passo7_sensibilidade.py --locais us-101 us-101_S500_s1 us-101_S500_s2 us-101_S1000_s1 us-101_S2000_s1

Para cada população: N, θ (redução), taxa evitada, proporção ponderada de colisão e um
diagnóstico rápido de eficiência — desvio-padrão exato de UM lote de 25 seleções sob a
densidade e sob o desenho ativo com um modelo treinado em 300 cenários ao acaso.
"ganho_var" = variância(densidade) / variância(ativa). Não substitui o passo 5.

Saída: dados/processado/sensibilidade.csv
"""
import argparse

import numpy as np
import pandas as pd

import config as C
import amostragem_ativa as A

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--locais", nargs="+", required=True)
    ap.add_argument("--qmin", type=float, default=1e-4)
    a = ap.parse_args()
    linhas = []
    for loc in a.locais:
        P = A.Populacao(pd.read_parquet(C.DIR_PROC / f"populacao_{loc}.parquet"))
        rng = np.random.default_rng(3)
        mod = A._ajustar_modelos(P, set(rng.choice(P.N, 300, replace=False).tolist()), 1)
        sd = lambda pi: float(np.sqrt(A.var_lote(P, pi, 25)[0]))
        dens = sd(P.p / P.p.sum())
        ativa = sd(A._esquema(P, "ativa", mod, P.theta[0], a.qmin, 0.0))
        linhas.append(dict(populacao=loc, N=P.N, theta_red=P.theta[0], taxa_evitada=P.theta[1],
                           colisao_ponderada=float((P.p * P.c0).sum() / P.p.sum()),
                           sd_lote_densidade=dens, sd_lote_ativa=ativa, ganho_var=(dens / ativa) ** 2))
        print(linhas[-1])
    out = pd.DataFrame(linhas).round(4)
    out.to_csv(C.DIR_PROC / "sensibilidade.csv", index=False)
    print(out.to_string(index=False))
