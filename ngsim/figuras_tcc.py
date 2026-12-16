"""
Figuras do Capítulo 6 do TCC a partir de dados/processado/resumo_comparacao.csv.

Uso:
    python figuras_tcc.py                       # lê dados/processado/resumo_comparacao.csv
    python figuras_tcc.py --resumo outro.csv --saida ../texto/figuras

Gera:
    tcc_rmse.png        DP do desenho x nº de seleções (redução média e taxa evitada),
                        com a curva do oráculo (dados/processado/oraculo.json, se existir)
    tcc_cobertura.png   cobertura do IC 95% corrigido (t_{k'-1} e k'/(k'-1)) x nº de seleções
Rode antes complementos_revisao.py. Na configuração C não existe estimador em m = 25
(só o piloto, de peso zero) nem erro-padrão em m = 50 (um único lote com peso): essas
iterações são omitidas.
Mostra 6 curvas (as variantes Poisson ficam na tabela: são quase idênticas às multinomiais).
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

VIRG = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))  # vírgula decimal


def virgula(ax, eixos="xy"):
    """Vírgula decimal nos eixos lineares (padrão brasileiro)."""
    if "x" in eixos and ax.get_xscale() == "linear":
        ax.xaxis.set_major_formatter(VIRG)
    if "y" in eixos and ax.get_yscale() == "linear":
        ax.yaxis.set_major_formatter(VIRG)

# (método no resumo, rótulo, cor, estilo). Paleta validada para daltonismo; o estilo da
# linha e o rótulo direto garantem que a cor não é a única pista.
SERIES = [
    ("aas", "AAS", "#8a8a85", (0, (1, 1.5))),
    ("densidade", "Importância (densidade)", "#eb6834", "-"),
    ("ativa_ingenua [ini-densidade]", "Ativa ingênua (B)", "#eda100", (0, (5, 2))),
    ("ativa", "Ativa, início uniforme (A)", "#1baf7a", (0, (3, 1.5, 1, 1.5))),
    ("ativa [ini-densidade]", "Ativa, início densidade (B)", "#2a78d6", "-"),
    ("ativa [sempiloto]", "Ativa, sem piloto (C)", "#6250d6", "-"),
]
ALVOS = [("red", "Redução média da velocidade de impacto", "DP do desenho (km/h, escala log)"),
         ("ev", "Taxa de colisões evitadas", "DP do desenho (escala log)")]
M_MIN = {"ativa [sempiloto]": 50, "ativa_poisson [sempiloto]": 50}   # 1º m com estimador

plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#555555",
                     "xtick.color": "#333333", "ytick.color": "#333333"})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--resumo", default="dados/processado/resumo_comparacao.csv")
    ap.add_argument("--saida", default="figuras")
    a = ap.parse_args()
    res = pd.read_csv(a.resumo)
    po = Path(a.resumo).with_name("oraculo.json")
    orac = json.loads(po.read_text(encoding="utf-8")) if po.exists() else None
    out = Path(a.saida)
    out.mkdir(parents=True, exist_ok=True)

    # RMSE do desenho
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.7))
    for ax, (alvo, titulo, ylab) in zip(axs, ALVOS):
        r = res[res["alvo"] == alvo]
        for met, rot, cor, ls in SERIES:
            d = r[(r["metodo"] == met) & (r["m"] >= M_MIN.get(met, 0))].sort_values("m")
            ax.plot(d["m"], d["rmse_desenho"], color=cor, ls=ls, lw=1.6, label=rot)
        if orac is not None:
            mm = sorted(r["m"].unique())
            o = orac[alvo]["dp_oraculo"] * (orac["n"] / pd.Series(mm, dtype=float)) ** 0.5
            ax.plot(mm, o, color="#222222", ls=(0, (2, 2)), lw=1.0, label="Oráculo (Prop. 3.2)")
        ax.set_yscale("log")
        ax.set_xlim(0, 500)
        ax.set_title(titulo, fontsize=9)
        ax.set_xlabel("Nº de seleções (m)")
        ax.set_ylabel(ylab)
        ax.grid(axis="y", color="#e5e5e2", lw=0.6, which="both")
        virgula(ax)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=7.5, handlelength=3)
    fig.tight_layout(rect=(0, 0.17, 1, 1))
    fig.savefig(out / "tcc_rmse.png", dpi=300)
    plt.close(fig)

    # Cobertura
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.2), sharey=True)
    for ax, (alvo, titulo, _) in zip(axs, ALVOS):
        r = res[res["alvo"] == alvo]
        for met, rot, cor, ls in SERIES:
            d = r[(r["metodo"] == met) & (r["m"] >= M_MIN.get(met, 25) + 25)].sort_values("m")
            col = "cobertura_95_corr" if "cobertura_95_corr" in r else "cobertura_95"
            ax.plot(d["m"], d[col], color=cor, ls=ls, lw=1.4, label=rot)
        ax.axhline(0.95, color="#333333", lw=0.8, ls="--")
        ax.text(505, 0.95, "95%", va="center", fontsize=7.5, color="#333333")
        ax.set_ylim(0.3, 1.0)
        ax.set_xlim(0, 500)
        ax.set_title(titulo, fontsize=9)
        ax.set_xlabel("Nº de seleções (m)")
        ax.grid(axis="y", color="#e5e5e2", lw=0.6)
        virgula(ax)
    axs[0].set_ylabel("Cobertura do IC 95% corrigido")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=7.5, handlelength=3)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    fig.savefig(out / "tcc_cobertura.png", dpi=300)
    plt.close(fig)
    print(f"Figuras salvas em {out}")
