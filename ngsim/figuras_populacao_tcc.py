"""
Figuras do Capítulo 5 do TCC (população NGSIM), com a notação do texto.

Uso:
    python figuras_populacao_tcc.py                       # lê dados/processado/
    python figuras_populacao_tcc.py --saida ../texto/figuras

Gera:
    tcc_situacoes.png   distribuição de v_f, v_l, distância e time headway das N_s situações
    tcc_superficie.png  redução da velocidade de impacto por (z_olhar, z_desac) em 6 situações

Correção em relação ao passo4_explorar.py: lá o eixo vertical da superfície ficava
invertido (a linha de desaceleração 10,3 m/s² era desenhada onde o eixo dizia 3,3 m/s²).
Aqui a matriz é ordenada pela desaceleração em valor absoluto, de baixo para cima.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

VIRG = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))  # vírgula decimal


def virgula(ax, eixos="xy"):
    """Vírgula decimal nos eixos lineares (padrão brasileiro)."""
    if "x" in eixos and ax.get_xscale() == "linear":
        ax.xaxis.set_major_formatter(VIRG)
    if "y" in eixos and ax.get_yscale() == "linear":
        ax.yaxis.set_major_formatter(VIRG)

plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False})

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dados", default="dados/processado")
    ap.add_argument("--local", default="us-101")
    ap.add_argument("--saida", default="figuras")
    a = ap.parse_args()
    dados, out = Path(a.dados), Path(a.saida)
    out.mkdir(parents=True, exist_ok=True)

    sit = pd.read_csv(dados / f"situacoes_{a.local}.csv")
    fig, ax = plt.subplots(1, 4, figsize=(7.2, 2.2))
    for e, col, rot in zip(ax, ["v_f", "v_l", "gap", "thw"],
                           [r"$v_f$ (m/s)", r"$v_l$ (m/s)", "dist (m)", "thw (s)"]):
        e.hist(sit[col], bins=25, color="#2A6FC4", edgecolor="white", linewidth=0.4)
        e.set_xlabel(rot)
        virgula(e)
    ax[0].set_ylabel("Nº de situações")
    fig.tight_layout()
    fig.savefig(out / "tcc_situacoes.png", dpi=300)
    plt.close(fig)

    pop = pd.read_parquet(dados / f"populacao_{a.local}.parquet")
    pop["desac"] = -pop["acc"]
    frac = pop.groupby("sit_id")["colisao0"].mean().sort_values()
    ids = frac.iloc[np.linspace(len(frac) * 0.2, len(frac) - 1, 6).astype(int)].index
    vmax = pop["reducao_v"].quantile(0.99)
    cmap = plt.get_cmap("viridis").copy()
    cmap.set_bad("#d4d4d0")                 # cinza claro: sem colisão no cenário de base
    fig, ax = plt.subplots(2, 3, figsize=(7.2, 4.6), sharex=True, sharey=True)
    for e, s in zip(ax.ravel(), ids):
        d = pop[pop["sit_id"] == s]
        red = d.pivot(index="desac", columns="eoff", values="reducao_v").sort_index()
        col = d.pivot(index="desac", columns="eoff", values="colisao0").sort_index()
        m = red.where(col == 1)
        dx, dy = 0.05, 0.25
        im = e.imshow(m.values, aspect="auto", origin="lower", vmin=0, vmax=vmax, cmap=cmap,
                      extent=[m.columns.min() - dx, m.columns.max() + dx,
                              m.index.min() - dy, m.index.max() + dy])
        r = d.iloc[0]
        e.set_title(f"$v_f$ = {r.v_f:.0f} m/s; dist = {r.gap:.0f} m", fontsize=8.5)
        virgula(e)
    for e in ax[1]:
        e.set_xlabel(r"$z_{\mathrm{olhar}}$ (s)")
    for e in ax[:, 0]:
        e.set_ylabel(r"$z_{\mathrm{desac}}$ (m/s²)")
    cb = fig.colorbar(im, ax=ax, shrink=0.9)
    cb.set_label("Redução da velocidade de impacto (km/h)")
    fig.savefig(out / "tcc_superficie.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Figuras salvas em {out}")
