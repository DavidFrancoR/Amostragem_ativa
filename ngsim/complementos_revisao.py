"""
Complementos da revisão (nov/2026), calculados SEM rodar o experimento de novo:

1. Cobertura corrigida: o IC usa o estimador martingal (Método 2), cuja esperança, com
   pesos iguais, é (1 - 1/k') vezes a variância verdadeira (k' = nº de lotes com peso > 0;
   k' = k - 1 na configuração C). A correção multiplica a variância por k'/(k'-1) e troca
   o quantil 1,96 por t_{0,975; k'-1}. Acrescenta a coluna 'cobertura_95_corr' ao resumo.
2. Oráculo da Proposição 3.2: esquema ótimo com os u_i verdadeiros (pi_i ∝ |u_i|), cuja
   variância para n sorteios multinomiais é (sum |u_i|)^2 / n. Também recalcula a variância
   teórica da AAS e da importância por densidade, que não dependem dos dados: elas devem
   coincidir com a coluna rmse_desenho (validação independente da Eq. 5.3).

Uso (na pasta ngsim):
    python complementos_revisao.py
Saídas:
    dados/processado/resumo_comparacao.csv   (com a coluna cobertura_95_corr)
    dados/processado/oraculo.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

PROC = Path("dados/processado")
BASE = "experimento_us-101_reducao_v"
ARQS = [("", ""), ("_ini-densidade", "ini-densidade"), ("_sempiloto", "sempiloto")]


def cobertura_corrigida():
    partes = []
    for suf, rot in ARQS:
        d = pd.read_parquet(PROC / f"{BASE}{suf}.parquet")
        if rot:
            d["metodo"] = d["metodo"] + f" [{rot}]"
        partes.append(d)
    ex = pd.concat(partes, ignore_index=True)
    keff = np.where(ex["descartar_piloto"].astype(bool), ex["k"] - 1, ex["k"]).astype(float)
    ok = keff >= 2
    kf = np.where(ok, keff, np.nan)
    q = stats.t.ppf(0.975, kf - 1)
    fat = np.sqrt(kf / (kf - 1))
    linhas = []
    for alvo in ["red", "ev"]:
        th, est, se = ex[f"theta_{alvo}"], ex[f"th_{alvo}"], ex[f"se_{alvo}"] * fat
        cobre = (est - q * se <= th) & (th <= est + q * se)
        r = (pd.DataFrame({"metodo": ex["metodo"], "k": ex["k"], "c": cobre})
             .groupby(["metodo", "k"])["c"].mean().rename("cobertura_95_corr").reset_index())
        r["alvo"] = alvo
        linhas.append(r)
    return pd.concat(linhas)


def oraculo(n=500):
    p = pd.read_parquet(PROC / "populacao_us-101.parquet")
    N = len(p)
    pi, c = p["p_cenario"].to_numpy(), p["colisao0"].to_numpy()
    t3 = (pi * c).sum()
    out = {"n": n}
    for alvo, z in [("red", p["reducao_v"].to_numpy()), ("ev", p["colisao_evitada"].to_numpy())]:
        th = (pi * c * z).sum() / t3
        u = pi * c * (z - th) / t3                      # variável linearizada da razão
        pos = pi > 0
        piO = np.abs(u) / np.abs(u).sum()
        out[alvo] = {
            "theta": th,
            "dp_aas": float(np.sqrt(N * (u ** 2).sum() / n)),
            "dp_densidade": float(np.sqrt((u[pos] ** 2 / pi[pos]).sum() / n)),
            "dp_oraculo": float(np.abs(u).sum() / np.sqrt(n)),
            "distintos_oraculo": float((1 - (1 - piO) ** n).sum()),
        }
    # concentração de p_i (explicação do desempenho da AAS)
    s = np.sort(pi)[::-1]
    out["populacao"] = {
        "frac_unidades_olhar0": float((p["eoff"] == 0).mean()),
        "massa_olhar0": float(pi[p["eoff"].to_numpy() == 0].sum()),
        "frac_unidades_colisao": float(c.mean()),
        "massa_colisao": float(pi[c == 1].sum()),
        "cv_p": float(pi.std() / pi.mean()),
        "massa_top1": float(s[: N // 100].sum()),
        "massa_top5": float(s[: N // 20].sum()),
    }
    return out


if __name__ == "__main__":
    res = pd.read_csv(PROC / "resumo_comparacao.csv").drop(columns="cobertura_95_corr", errors="ignore")
    res = res.merge(cobertura_corrigida(), on=["metodo", "k", "alvo"], how="left")
    res.to_csv(PROC / "resumo_comparacao.csv", index=False)
    o = oraculo()
    (PROC / "oraculo.json").write_text(json.dumps(o, indent=2), encoding="utf-8")
    print(json.dumps(o, indent=2))
    ult = res[res["k"] == res["k"].max()][["alvo", "metodo", "cobertura_95", "cobertura_95_corr"]]
    print(ult.round(3).to_string(index=False))
