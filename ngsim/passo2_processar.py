"""
Passo 2 — Processa as trajetórias e extrai situações reais de seguimento
(líder–seguidor) que serão as condições iniciais dos cenários.

Uso:
    python passo2_processar.py            # usa config.LOCAL
    python passo2_processar.py --local i-80
    python passo2_processar.py --n 1000 --semente 1 --tag _S1000_s1   # outra população
    (depois: python passo3_populacao.py --local us-101_S1000_s1, idem passo5)

Saídas em dados/processado/:
    pares_<local>.parquet      todos os quadros válidos de seguimento
    situacoes_<local>.csv      N_SITUACOES situações amostradas (uma por par)
    resumo_processamento_<local>.txt

Decisões de limpeza (documente no TCC, Cap. 5):
  1. Remove linhas duplicadas (vehicle_id, global_time) — o dataset público
     contém duplicatas.
  2. Os IDs de veículo se repetem entre os períodos de coleta; por isso cada
     trajetória é identificada por (vehicle_id, segmento contínuo no tempo).
  3. Converte pés -> metros.
  4. Suaviza a velocidade com média móvel centrada de ~1 s (o NGSIM tem ruído
     conhecido em velocidade e aceleração).
  5. Associa o líder pelo campo 'preceding' no MESMO instante (global_time).
  6. gap = (local_y do líder - local_y do seguidor) - comprimento do líder
     (local_y é o centro da frente do veículo). Confere com space_headway.
  7. Mantém só automóveis, faixas principais, seguimento estável >= 3 s.
  8. Amostra UM instante por par líder-seguidor (reduz dependência temporal)
     e depois N_SITUACOES pares ao acaso.
"""
import argparse

import numpy as np
import pandas as pd

import config as C


def carregar(local):
    pasta = C.DIR_BRUTO / local
    arqs = sorted(pasta.glob("*.parquet"))
    if not arqs:
        raise SystemExit(f"Nada em {pasta}. Rode antes: python passo1_baixar.py --local {local}")
    df = pd.concat((pd.read_parquet(a) for a in arqs), ignore_index=True)
    df.columns = [c.lower() for c in df.columns]
    return df


def limpar(df, log):
    n0 = len(df)
    df = df.drop_duplicates(subset=["vehicle_id", "global_time"]).copy()
    log.append(f"linhas brutas: {n0:,}; após remover duplicatas: {len(df):,}")

    for c in ["local_y", "local_x", "v_length", "v_width", "v_vel", "v_acc", "space_headway"]:
        df[c] = df[c].astype(float) * C.PE_PARA_M
    for c in ["vehicle_id", "v_class", "lane_id", "preceding", "following"]:
        df[c] = df[c].astype(np.int64)
    df["global_time"] = df["global_time"].astype(np.int64)

    # Trajetória = segmento contínuo do mesmo vehicle_id (salto > 1 s => novo segmento)
    df = df.sort_values(["vehicle_id", "global_time"])
    salto = df.groupby("vehicle_id")["global_time"].diff().fillna(0) > 1000
    df["seg"] = salto.groupby(df["vehicle_id"]).cumsum().astype(np.int64)
    df["traj_id"] = df["vehicle_id"].astype(str) + "_" + df["seg"].astype(str)

    # Velocidade suavizada (m/s)
    df["v_s"] = (df.groupby("traj_id")["v_vel"]
                   .transform(lambda s: s.rolling(C.JANELA_SUAVIZACAO, center=True,
                                                  min_periods=1).mean()))
    log.append(f"trajetórias distintas: {df['traj_id'].nunique():,}")
    return df


def montar_pares(df, log):
    seg = df[(df["preceding"] > 0)
             & (df["v_class"] == C.CLASSE_AUTOMOVEL)
             & (df["lane_id"].isin(C.FAIXAS_PRINCIPAIS))].copy()

    lider = df[["vehicle_id", "global_time", "local_y", "v_s", "v_length",
                "v_class", "lane_id"]].rename(columns={
        "vehicle_id": "preceding", "local_y": "y_l", "v_s": "v_l",
        "v_length": "comp_l", "v_class": "classe_l", "lane_id": "faixa_l"})
    pares = seg.merge(lider, on=["preceding", "global_time"], how="inner")
    log.append(f"quadros com líder identificado: {len(pares):,}")

    pares = pares.rename(columns={"v_s": "v_f", "local_y": "y_f"})
    pares["gap"] = pares["y_l"] - pares["y_f"] - pares["comp_l"]
    pares["gap_sh"] = pares["space_headway"] - pares["comp_l"]
    pares["thw"] = pares["gap"] / pares["v_f"].clip(lower=0.1)

    ok = ((pares["classe_l"] == C.CLASSE_AUTOMOVEL)
          & (pares["faixa_l"] == pares["lane_id"])
          & (pares["v_f"] >= C.VEL_MIN_MS) & (pares["v_l"] >= 0)
          & pares["gap"].between(C.GAP_MIN_M, C.GAP_MAX_M)
          & (pares["thw"] <= C.THW_MAX_S)
          & ((pares["gap"] - pares["gap_sh"]).abs() <= C.TOL_GAP_M))
    pares = pares[ok].copy()
    log.append(f"quadros após filtros físicos: {len(pares):,}")

    # Seguimento estável: mesmo líder por quadros consecutivos
    pares = pares.sort_values(["traj_id", "global_time"])
    novo = ((pares.groupby("traj_id")["preceding"].diff() != 0)
            | (pares.groupby("traj_id")["global_time"].diff() > 150))
    pares["run"] = novo.groupby(pares["traj_id"]).cumsum()
    pares["par_id"] = pares["traj_id"] + "_" + pares["run"].astype(str)
    pares["t_run"] = (pares["global_time"]
                      - pares.groupby("par_id")["global_time"].transform("min")) / 1000
    pares = pares[pares["t_run"] >= C.SEGUIMENTO_MIN_S]
    log.append(f"quadros em seguimento estável (>= {C.SEGUIMENTO_MIN_S} s): {len(pares):,}; "
               f"pares distintos: {pares['par_id'].nunique():,}")
    return pares


def amostrar(pares, n, semente, log):
    rng = np.random.default_rng(semente)
    # um instante por par, escolhido ao acaso
    idx = pares.groupby("par_id").apply(
        lambda g: g.index[rng.integers(len(g))], include_groups=False)
    um_por_par = pares.loc[idx.values]
    n = min(n, len(um_por_par))
    sit = um_por_par.sample(n=n, random_state=semente).reset_index(drop=True)
    sit.insert(0, "sit_id", np.arange(1, n + 1))
    cols = ["sit_id", "location", "vehicle_id", "preceding", "global_time", "lane_id",
            "v_f", "v_l", "gap", "thw"]
    log.append(f"situações amostradas: {n} (semente {semente})")
    return sit[cols]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", default=C.LOCAL)
    ap.add_argument("--n", type=int, default=C.N_SITUACOES)
    ap.add_argument("--semente", type=int, default=C.SEMENTE)
    ap.add_argument("--tag", default="", help="sufixo dos arquivos, ex.: _S1000_s1 (para várias populações)")
    a = ap.parse_args()
    nome = f"{a.local}{a.tag}"

    C.DIR_PROC.mkdir(parents=True, exist_ok=True)
    log = [f"local: {a.local}"]
    arq_pares = C.DIR_PROC / f"pares_{a.local}.parquet"
    if a.tag and arq_pares.exists():          # reaproveita a limpeza já feita
        pares = pd.read_parquet(arq_pares)
        log.append(f"pares reaproveitados de {arq_pares.name}: {pares['par_id'].nunique():,} pares")
    else:
        df = limpar(carregar(a.local), log)
        pares = montar_pares(df, log)
    if not a.tag:
        pares.to_parquet(C.DIR_PROC / f"pares_{a.local}.parquet", index=False)
    sit = amostrar(pares, a.n, a.semente, log)
    sit.to_csv(C.DIR_PROC / f"situacoes_{nome}.csv", index=False)

    desc = sit[["v_f", "v_l", "gap", "thw"]].describe().round(2)
    log.append("\nResumo das situações (m/s, m, s):\n" + desc.to_string())
    texto = "\n".join(log)
    (C.DIR_PROC / f"resumo_processamento_{nome}.txt").write_text(texto, encoding="utf-8")
    print(texto)
