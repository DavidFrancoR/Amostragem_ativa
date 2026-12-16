"""
Roda TODO o experimento do TCC II (passos 5 e 6) de uma vez, com retomada.

Uso (na pasta ngsim):
    python rodar_tudo.py                 # 500 réplicas (padrão), todos os núcleos
    python rodar_tudo.py --reps 10       # teste rápido (~10-20 min)
    python rodar_tudo.py --jobs 6        # limita o número de núcleos

Retomada: cada configuração grava seu próprio .parquet em dados/processado/.
Se o arquivo já existe (com o mesmo número de réplicas), a configuração é pulada.
Se o computador desligar no meio, basta rodar de novo.

Configurações:
  A  base          aas, densidade, ativa, ativa_ingenua, ativa_poisson  (início uniforme)
  B  ini-densidade ativa, ativa_ingenua, ativa_poisson  (início por densidade = código R dos autores)
  C  sempiloto     ativa, ativa_poisson  (lotes sem modelo têm peso zero; proposta do TCC)

No fim roda o passo 6 comparando A, B e C:
  dados/processado/resumo_comparacao.csv, figuras/ermse_*_comparacao.png, figuras/cobertura_comparacao.png
Log completo em dados/processado/log_rodar_tudo.txt
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

import config as C

BASE = f"experimento_{C.LOCAL}_reducao_v"
CONFIGS = [
    ("A", BASE, ["--metodos", "aas", "densidade", "ativa", "ativa_ingenua", "ativa_poisson"]),
    ("B", BASE + "_ini-densidade", ["--metodos", "ativa", "ativa_ingenua", "ativa_poisson",
                                    "--inicio", "densidade"]),
    ("C", BASE + "_sempiloto", ["--metodos", "ativa", "ativa_poisson", "--descartar-piloto"]),
]


def log(msg, arq):
    linha = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(linha, flush=True)
    with open(arq, "a", encoding="utf-8") as f:
        f.write(linha + "\n")


def ja_feito(nome, reps):
    p = C.DIR_PROC / f"{nome}.parquet"
    if not p.exists():
        return False
    try:
        return pd.read_parquet(p, columns=["rep"])["rep"].nunique() >= reps
    except Exception:
        return False


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=500)
    ap.add_argument("--jobs", type=int, default=-1)
    a = ap.parse_args()

    os.chdir(Path(__file__).resolve().parent)
    arq_log = C.DIR_PROC / "log_rodar_tudo.txt"
    # Cada réplica roda em um núcleo; evita que o gradient boosting abra várias threads
    # dentro de cada processo (isso deixaria tudo mais lento).
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")

    if not (C.DIR_PROC / f"populacao_{C.LOCAL}.parquet").exists():
        sys.exit("População não encontrada. Rode antes: python passo3_populacao.py")

    t_total = time.time()
    log(f"Início: {a.reps} réplicas, jobs = {a.jobs}, núcleos = {os.cpu_count()}", arq_log)
    for rotulo, nome, extra in CONFIGS:
        if ja_feito(nome, a.reps):
            log(f"{rotulo} ({nome}) já existe com {a.reps} réplicas: pulando", arq_log)
            continue
        log(f"{rotulo} ({nome}) começando", arq_log)
        t0 = time.time()
        cmd = [sys.executable, "passo5_experimento.py", "--reps", str(a.reps),
               "--jobs", str(a.jobs)] + extra
        r = subprocess.run(cmd, env=env)
        if r.returncode != 0:
            log(f"ERRO em {rotulo} (código {r.returncode}). Rode de novo para retomar.", arq_log)
            sys.exit(r.returncode)
        log(f"{rotulo} terminou em {(time.time() - t0) / 60:.1f} min", arq_log)

    log("Passo 6: resumo e figuras", arq_log)
    r = subprocess.run([sys.executable, "passo6_resultados.py", "--arquivos"] +
                       [n for _, n, _ in CONFIGS] + ["--nome", "comparacao"], env=env)
    if r.returncode != 0:
        log("ERRO no passo 6", arq_log)
        sys.exit(r.returncode)
    log(f"Tudo pronto em {(time.time() - t_total) / 3600:.2f} h", arq_log)
