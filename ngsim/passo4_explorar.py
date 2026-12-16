"""
Passo 4 — Figuras exploratórias da população (para o Cap. 5 do TCC).

Uso:
    python passo4_explorar.py            # usa config.LOCAL

Gera em figuras/:
    situacoes_<local>.png      distribuições de v_f, v_l, gap e time headway
    superficie_<local>.png     redução da velocidade de impacto (eoff x acc)
                               para 6 situações — análoga à Figura 1A do artigo
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config as C

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", default=C.LOCAL)
    a = ap.parse_args()
    C.DIR_FIG.mkdir(parents=True, exist_ok=True)

    sit = pd.read_csv(C.DIR_PROC / f"situacoes_{a.local}.csv")
    fig, ax = plt.subplots(1, 4, figsize=(13, 3.2))
    for eixo, col, rot in zip(ax, ["v_f", "v_l", "gap", "thw"],
                              ["Velocidade do seguidor (m/s)", "Velocidade do líder (m/s)",
                               "Distância ao líder (m)", "Time headway (s)"]):
        eixo.hist(sit[col], bins=30, color="#4C72B0", edgecolor="white")
        eixo.set_xlabel(rot)
    ax[0].set_ylabel("Situações")
    fig.suptitle(f"Situações iniciais reais de seguimento — NGSIM {a.local.upper()} (n = {len(sit)})")
    fig.tight_layout()
    fig.savefig(C.DIR_FIG / f"situacoes_{a.local}.png", dpi=150)
    plt.close(fig)

    pop = pd.read_parquet(C.DIR_PROC / f"populacao_{a.local}.parquet")
    escolhidas = pop.groupby("sit_id")["colisao0"].mean().sort_values()
    ids = escolhidas.iloc[np.linspace(len(escolhidas) * 0.2, len(escolhidas) - 1, 6).astype(int)].index
    fig, ax = plt.subplots(2, 3, figsize=(12, 6.5), sharex=True, sharey=True)
    vmax = pop["reducao_v"].quantile(0.99)
    for eixo, s in zip(ax.ravel(), ids):
        d = pop[pop["sit_id"] == s]
        m = d.pivot(index="acc", columns="eoff", values="reducao_v")
        m = m.where(d.pivot(index="acc", columns="eoff", values="colisao0") == 1)
        im = eixo.imshow(m.values, aspect="auto", origin="lower", vmin=0, vmax=vmax,
                         extent=[m.columns.min(), m.columns.max(), -m.index.max(), -m.index.min()],
                         cmap="viridis")
        r = d.iloc[0]
        eixo.set_title(f"sit {s}: v={r.v_f:.0f} m/s, gap={r.gap:.0f} m", fontsize=9)
    for e in ax[1]:
        e.set_xlabel("Olhar fora da via, eoff (s)")
    for e in ax[:, 0]:
        e.set_ylabel("Desaceleração máx. (m/s²)")
    fig.colorbar(im, ax=ax, label="Redução da velocidade de impacto com AEB (km/h)\n(branco = sem colisão na base)")
    fig.suptitle("Superfície de resposta por situação (análoga à Figura 1A de Imberg et al., 2025)")
    fig.savefig(C.DIR_FIG / f"superficie_{a.local}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Figuras salvas em {C.DIR_FIG}")
