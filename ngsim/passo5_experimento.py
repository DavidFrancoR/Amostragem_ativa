"""
Passo 5 — Experimento de subamostragem repetida na população NGSIM.

A população é FIXA (inferência pelo desenho): só a amostragem se repete.

Uso:
    python passo5_experimento.py                         # padrão: 100 réplicas, todos os métodos
    python passo5_experimento.py --reps 20 --jobs 4      # teste rápido
    python passo5_experimento.py --metodos ativa ativa_poisson --reps 200
    python passo5_experimento.py --resposta reducao_dv   # usa a redução da velocidade relativa

Saída: dados/processado/experimento_<local>_<resposta>.parquet
       (uma linha por método x réplica x iteração)

Tempo: os métodos "ativa*" ajustam dois modelos de gradient boosting e
predizem para toda a população a cada reajuste. Com N = 502.500, conte
~10–30 s por réplica por método ativo, num computador comum. Use --jobs
para paralelizar (uma réplica por núcleo).
"""
import argparse
import json
import time

import pandas as pd
from joblib import Parallel, delayed

import config as C
from amostragem_ativa import Populacao, executar

METODOS = ["aas", "densidade", "ativa", "ativa_ingenua", "ativa_poisson"]


def uma(pop, metodo, rep, a):
    out = executar(pop, metodo, n_lote=a.nk, K=a.K, seed=10_000 * rep + 7,
                   q_min=a.qmin, eps=a.eps, inicio=a.inicio,
                   descartar_piloto=a.descartar_piloto)
    for r in out:
        r["rep"] = rep
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", default=C.LOCAL)
    ap.add_argument("--resposta", default="reducao_v", choices=["reducao_v", "reducao_dv"])
    ap.add_argument("--metodos", nargs="+", default=METODOS)
    ap.add_argument("--reps", type=int, default=100)
    ap.add_argument("--nk", type=int, default=25, help="seleções por lote")
    ap.add_argument("--K", type=int, default=20, help="número de iterações")
    ap.add_argument("--qmin", type=float, default=1e-4, help="piso de P(colisão) prevista (0,01 inflava a variância 2,6x)")
    ap.add_argument("--eps", type=float, default=0.0, help="mistura defensiva com a densidade")
    ap.add_argument("--inicio", default="uniforme", choices=["uniforme", "densidade"],
                    help="desenho antes de haver modelo: uniforme (artigo) ou densidade")
    ap.add_argument("--descartar-piloto", action="store_true",
                    help="lotes sem modelo só treinam o modelo (peso zero na estimação)")
    ap.add_argument("--jobs", type=int, default=-1)
    a = ap.parse_args()

    df = pd.read_parquet(C.DIR_PROC / f"populacao_{a.local}.parquet")
    pop = Populacao(df, resposta=a.resposta)
    print(f"N = {pop.N:,}; valores verdadeiros: redução = {pop.theta[0]:.3f} km/h, "
          f"taxa evitada = {pop.theta[1]:.4f}")

    linhas = []
    for metodo in a.metodos:
        t0 = time.time()
        res = Parallel(n_jobs=a.jobs)(delayed(uma)(pop, metodo, r, a) for r in range(a.reps))
        for r in res:
            linhas.extend(r)
        print(f"{metodo:15s}: {a.reps} réplicas em {time.time() - t0:.0f} s")

    out = pd.DataFrame(linhas)
    out["theta_red"], out["theta_ev"] = pop.theta
    out["nk"], out["eps"], out["qmin"], out["inicio"] = a.nk, a.eps, a.qmin, a.inicio
    out["descartar_piloto"] = a.descartar_piloto
    sufixo = f"{a.local}_{a.resposta}" + (f"_eps{a.eps}" if a.eps > 0 else "") + \
        (f"_ini-{a.inicio}" if a.inicio != "uniforme" else "") + \
        ("_sempiloto" if a.descartar_piloto else "")
    arq = C.DIR_PROC / f"experimento_{sufixo}.parquet"
    out.to_parquet(arq, index=False)
    (C.DIR_PROC / f"experimento_{sufixo}.json").write_text(json.dumps(vars(a), indent=2))
    print(f"Resultados salvos em {arq}")
