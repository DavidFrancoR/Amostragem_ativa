"""
Passo 3 — Monta a população finita D e calcula o "ground truth" por
enumeração completa (equivalente ao Data.R do artigo, mas com situações
reais do NGSIM).

D = situações NGSIM (S) x grade (eoff, acc) (1.005)  ->  N = S x 1.005 cenários.

Uso:
    python passo3_populacao.py            # usa config.LOCAL
    python passo3_populacao.py --local i-80

Saídas em dados/processado/:
    populacao_<local>.parquet   uma linha por cenário (z, y, pesos)
    verdade_<local>.json        parâmetros populacionais (valores-alvo)

Colunas da população (mesma lógica do Data.R):
    sit_id, v_f, v_l, gap, thw, eoff, acc     -> variáveis auxiliares z
    p_cenario                                  -> peso do cenário (soma 1 em D)
    colisao0, v_impacto0, dv_impacto0          -> sem AEB
    colisao1, v_impacto1, dv_impacto1          -> com AEB
    reducao_v, reducao_dv                      -> reduções (só fazem sentido se colisao0 = 1)
    colisao_evitada                            -> colisao0 = 1 e colisao1 = 0
"""
import argparse
import json
import time

import numpy as np
import pandas as pd

import config as C
from simulador import simular


def carregar_grade():
    arq = C.DIR_PROC / "grade_datar.csv"
    if arq.exists():
        g = pd.read_csv(arq)
        print(f"Usando p(eoff, acc) do artigo ({arq.name}).")
    else:
        g = pd.MultiIndex.from_product([C.EOFF_GRADE, C.ACC_GRADE],
                                       names=["eoff", "acc"]).to_frame(index=False)
        g["p"] = 1.0 / len(g)
        print("AVISO: grade_datar.csv não encontrado; usando p(eoff, acc) uniforme. "
              "Rode exportar_grade_datar.py para usar a distribuição do artigo.")
    return g


def parametros_verdadeiros(pop):
    """Parâmetros do tipo razão (média de Hájek), como na Seção 6 do artigo."""
    w = pop["p_cenario"].to_numpy()
    c0 = pop["colisao0"].to_numpy()
    den = np.sum(w * c0)
    return {
        "N": int(len(pop)),
        "prop_colisao_base": float(den / w.sum()),
        "reducao_media_v_impacto_kmh": float(np.sum(w * c0 * pop["reducao_v"]) / den),
        "reducao_media_dv_impacto_kmh": float(np.sum(w * c0 * pop["reducao_dv"]) / den),
        "taxa_colisao_evitada": float(np.sum(w * pop["colisao_evitada"]) / den),
        "v_impacto_medio_base_kmh": float(np.sum(w * c0 * pop["v_impacto0"]) / den),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", default=C.LOCAL)
    a = ap.parse_args()

    sit = pd.read_csv(C.DIR_PROC / f"situacoes_{a.local}.csv")
    grade = carregar_grade()
    S = len(sit)
    pop = sit[["sit_id", "v_f", "v_l", "gap", "thw"]].merge(grade, how="cross")
    pop["p_cenario"] = pop["p"] / S          # situações equiprováveis
    pop = pop.drop(columns="p")
    print(f"População: {S} situações x {len(grade)} combinações = {len(pop):,} cenários")

    t0 = time.time()
    res = {k: [] for k in ["colisao0", "v_impacto0", "dv_impacto0",
                           "colisao1", "v_impacto1", "dv_impacto1"]}
    for ini in range(0, len(pop), C.TAMANHO_LOTE_SIM):
        b = pop.iloc[ini:ini + C.TAMANHO_LOTE_SIM]
        args = (b["v_f"].to_numpy(), b["v_l"].to_numpy(), b["gap"].to_numpy(),
                b["eoff"].to_numpy(), b["acc"].to_numpy())
        r0 = simular(*args, com_aeb=False)
        r1 = simular(*args, com_aeb=True)
        res["colisao0"].append(r0["colisao"]); res["v_impacto0"].append(r0["v_impacto_kmh"])
        res["dv_impacto0"].append(r0["dv_impacto_kmh"])
        res["colisao1"].append(r1["colisao"]); res["v_impacto1"].append(r1["v_impacto_kmh"])
        res["dv_impacto1"].append(r1["dv_impacto_kmh"])
        print(f"  simulados {min(ini + C.TAMANHO_LOTE_SIM, len(pop)):,} cenários "
              f"({time.time() - t0:.0f} s)")
    for k, v in res.items():
        pop[k] = np.concatenate(v)

    pop["reducao_v"] = np.where(pop["colisao0"] == 1, pop["v_impacto0"] - pop["v_impacto1"], 0.0)
    pop["reducao_dv"] = np.where(pop["colisao0"] == 1, pop["dv_impacto0"] - pop["dv_impacto1"], 0.0)
    pop["colisao_evitada"] = ((pop["colisao0"] == 1) & (pop["colisao1"] == 0)).astype(np.int8)

    pop.to_parquet(C.DIR_PROC / f"populacao_{a.local}.parquet", index=False)
    verdade = parametros_verdadeiros(pop)
    verdade["parametros_simulador"] = {k: getattr(C, k) for k in
                                       ["A_LIDER", "T_REACAO", "TTC_AEB", "A_AEB", "ATRASO_AEB", "DT"]}
    (C.DIR_PROC / f"verdade_{a.local}.json").write_text(
        json.dumps(verdade, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nParâmetros populacionais (ground truth):")
    print(json.dumps(verdade, indent=2, ensure_ascii=False))
