"""
Passo 6 — Resume o experimento: eRMSE, viés, cobertura e custo.

Uso:
    python passo6_resultados.py                       # usa experimento_us-101_reducao_v
    python passo6_resultados.py --arquivos experimento_us-101_reducao_v experimento_us-101_reducao_v_sempiloto

Duas medidas de erro:
    ermse         RMSE de Monte Carlo (como no artigo). Com pesos de cauda pesada,
                  precisa de MUITAS réplicas (>= 500) para estabilizar.
    rmse_desenho  raiz da média de sum_j w_j^2 Var(t̂_j | passado), calculada com a
                  população conhecida. Pela propriedade de martingal, sua esperança é o
                  EQM do estimador linearizado; tem muito menos ruído que o eRMSE.

Saídas:
    dados/processado/resumo_<arquivo>.csv
    figuras/ermse_<arquivo>.png        eRMSE x nº de seleções e x nº de simulações distintas
    figuras/cobertura_<arquivo>.png    cobertura do IC 95% (variância martingal)
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config as C

ROTULO = {"aas": "AAS", "densidade": "Importância (densidade)", "ativa": "Ativa (multinomial)",
          "ativa_ingenua": "Ativa ingênua", "ativa_poisson": "Ativa (Poisson)"}
COR = {"aas": "#7f7f7f", "densidade": "#bcbd22", "ativa": "#1f77b4",
       "ativa_ingenua": "#d62728", "ativa_poisson": "#2ca02c"}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arquivos", nargs="+", default=[f"experimento_{C.LOCAL}_reducao_v"],
                    help="um ou mais experimentos; variantes recebem o sufixo do arquivo")
    ap.add_argument("--nome", default=None, help="nome das saídas (padrão: 1º arquivo)")
    a = ap.parse_args()
    base = a.arquivos[0]
    partes = []
    for arq in a.arquivos:
        d = pd.read_parquet(C.DIR_PROC / f"{arq}.parquet")
        suf = arq.replace(base, "").strip("_")
        if suf:
            d["metodo"] = d["metodo"] + " [" + suf + "]"
        partes.append(d)
    ex = pd.concat(partes, ignore_index=True)
    a.arquivo = a.nome or base
    C.DIR_FIG.mkdir(parents=True, exist_ok=True)

    linhas = []
    for alvo, nome in [("red", "Redução média da velocidade de impacto"),
                       ("ev", "Taxa de colisões evitadas")]:
        th, est, se = f"theta_{alvo}", f"th_{alvo}", f"se_{alvo}"
        ex[f"erro_{alvo}"] = ex[est] - ex[th]
        ex[f"cobre_{alvo}"] = (ex[est] - 1.96 * ex[se] <= ex[th]) & (ex[th] <= ex[est] + 1.96 * ex[se])
        g = ex.groupby(["metodo", "k"])
        r = pd.DataFrame({
            "m": g["m"].first(),
            "distintos_medio": g["distintos"].mean(),
            "vies_rel_%": 100 * g[f"erro_{alvo}"].mean() / ex[th].iloc[0],
            "ermse": np.sqrt(g[f"erro_{alvo}"].apply(lambda e: np.nanmean(e ** 2))),
            # raiz da variância condicional exata média: estimativa de baixo ruído do RMSE
            "rmse_desenho": np.sqrt(g[f"vcond_{alvo}"].mean()),
            "cobertura_95": g[f"cobre_{alvo}"].mean(),
            "falhas_%": 100 * g[est].apply(lambda v: v.isna().mean()),
        }).reset_index()
        r["alvo"] = alvo
        linhas.append(r)

        fig, ax = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
        for met, d in r.groupby("metodo"):
            raiz = met.split(" [")[0]
            ls = "--" if "[" in met else "-"
            rot = ROTULO.get(raiz, raiz) + (" [" + met.split(" [")[1] if "[" in met else "")
            ax[0].plot(d["m"], d["rmse_desenho"], ls, color=COR.get(raiz), label=rot)
            ax[0].plot(d["m"], d["ermse"], ":", color=COR.get(raiz), alpha=0.6)
            ax[1].plot(d["distintos_medio"], d["rmse_desenho"], ls, color=COR.get(raiz))
        ax[0].set_xlabel("Nº de seleções (m)")
        ax[1].set_xlabel("Nº médio de simulações distintas (custo)")
        ax[0].set_ylabel("RMSE (linha: variância exata do desenho; pontilhado: Monte Carlo)")
        for e in ax:
            e.set_yscale("log"); e.grid(alpha=0.3)
        ax[0].legend(fontsize=8)
        fig.suptitle(f"{nome} — {a.arquivo}")
        fig.tight_layout()
        fig.savefig(C.DIR_FIG / f"ermse_{alvo}_{a.arquivo}.png", dpi=150)
        plt.close(fig)

    res = pd.concat(linhas)
    res.to_csv(C.DIR_PROC / f"resumo_{a.arquivo}.csv", index=False)

    fig, ax = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for e, alvo in zip(ax, ["red", "ev"]):
        for met, d in res[res["alvo"] == alvo].groupby("metodo"):
            raiz = met.split(" [")[0]
            e.plot(d["m"], d["cobertura_95"], "--" if "[" in met else "-", color=COR.get(raiz), label=met)
        e.axhline(0.95, ls="--", color="k", lw=1)
        e.set_xlabel("Nº de seleções (m)"); e.set_title(alvo); e.grid(alpha=0.3)
    ax[0].set_ylabel("Cobertura do IC 95% (martingal)")
    ax[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(C.DIR_FIG / f"cobertura_{a.arquivo}.png", dpi=150)
    plt.close(fig)

    ultimo = res[res["k"] == res["k"].max()].round(4)
    print("Última iteração:\n", ultimo.to_string(index=False))
