"""
Passo 1 — Baixa as trajetórias NGSIM de uma rodovia pela API do U.S. DOT.

Uso:
    python passo1_baixar.py                 # baixa config.LOCAL (us-101)
    python passo1_baixar.py --local i-80
    python passo1_baixar.py --csv caminho/arquivo.csv   # se você já tem o CSV completo

O download é paginado e retomável: cada página vira um arquivo parquet em
dados/bruto/<local>/. Se a conexão cair, rode de novo; páginas já baixadas
são puladas. A US-101 tem alguns milhões de linhas (algumas dezenas de
minutos, dependendo da conexão).
"""
import argparse
import io
import os
import sys
import time

import pandas as pd
import requests

import config as C


def baixar_pagina(sessao, local, offset, limite, tentativas=6):
    params = {
        "$select": ",".join(C.COLUNAS_API),
        "$where": f"location='{local}'",
        "$order": ":id",           # ordem estável para paginar sem repetir linhas
        "$limit": limite,
        "$offset": offset,
    }
    for t in range(tentativas):
        try:
            r = sessao.get(C.API_URL, params=params, timeout=180)
            if r.status_code == 200:
                return pd.read_csv(io.StringIO(r.text))
            print(f"  HTTP {r.status_code}: {r.text[:200]}")
        except requests.RequestException as e:
            print(f"  erro de conexão: {e}")
        espera = 2 ** t
        print(f"  nova tentativa em {espera}s...")
        time.sleep(espera)
    raise RuntimeError(f"Falha ao baixar offset={offset} após {tentativas} tentativas.")


def via_api(local):
    destino = C.DIR_BRUTO / local
    destino.mkdir(parents=True, exist_ok=True)
    sessao = requests.Session()
    token = os.environ.get("SOCRATA_APP_TOKEN")
    if token:
        sessao.headers["X-App-Token"] = token

    pagina = 0
    total = 0
    while True:
        arq = destino / f"pagina_{pagina:05d}.parquet"
        if arq.exists():
            n = len(pd.read_parquet(arq, columns=["vehicle_id"]))
        else:
            df = baixar_pagina(sessao, local, pagina * C.TAMANHO_PAGINA, C.TAMANHO_PAGINA)
            n = len(df)
            if n == 0:
                break
            df.to_parquet(arq, index=False)
        total += n
        print(f"página {pagina:5d}: {n:6d} linhas (acumulado {total:,})")
        if n < C.TAMANHO_PAGINA:
            break
        pagina += 1
    print(f"\nConcluído: {total:,} linhas de '{local}' em {destino}")


def via_csv(caminho, local):
    """Filtra um CSV completo baixado manualmente do portal (rows.csv)."""
    destino = C.DIR_BRUTO / local
    destino.mkdir(parents=True, exist_ok=True)
    total = 0
    for i, bloco in enumerate(pd.read_csv(caminho, chunksize=1_000_000, low_memory=False)):
        bloco.columns = [c.strip().lower() for c in bloco.columns]
        bloco = bloco[bloco["location"].str.lower() == local]
        bloco = bloco[[c for c in C.COLUNAS_API if c in bloco.columns]]
        if len(bloco):
            bloco.to_parquet(destino / f"pagina_{i:05d}.parquet", index=False)
            total += len(bloco)
        print(f"bloco {i}: {len(bloco):,} linhas de '{local}' (acumulado {total:,})")
    print(f"\nConcluído: {total:,} linhas em {destino}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", default=C.LOCAL)
    ap.add_argument("--csv", default=None, help="CSV completo já baixado (opcional)")
    a = ap.parse_args()
    if a.csv:
        via_csv(a.csv, a.local)
    else:
        via_api(a.local)
    sys.exit(0)
