"""
Exporta a distribuição conjunta p(eoff, acc) usada no artigo (Data.R do
repositório ActiveSampling) para dados/processado/grade_datar.csv.

No Data.R, cada uma das 44 colisões tem sua própria tabela p(eoff, acc) que
soma 1. Aqui usamos a MÉDIA entre os casos como distribuição única para os
cenários do NGSIM (decisão a registrar no TCC).

Uso:
    python exportar_grade_datar.py --datar ../ActiveSampling-main/Application/Data/Data.R

Requer: pip install pyreadr   (o arquivo Data.R é, na verdade, um .RData)
"""
import argparse

import pyreadr

import config as C

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--datar", default=str(C.RAIZ.parent / "ActiveSampling-main" /
                                           "Application" / "Data" / "Data.R"))
    a = ap.parse_args()

    df = pyreadr.read_r(a.datar)["df"]
    g = (df.groupby(["eoff", "acc"], as_index=False)["eoff_acc_prob"].mean()
           .rename(columns={"eoff_acc_prob": "p"}))
    g["eoff"] = g["eoff"].round(1)
    g["acc"] = g["acc"].round(1)
    g["p"] = g["p"] / g["p"].sum()
    C.DIR_PROC.mkdir(parents=True, exist_ok=True)
    g.to_csv(C.DIR_PROC / "grade_datar.csv", index=False)
    print(f"{len(g)} combinações (eoff, acc) salvas em {C.DIR_PROC / 'grade_datar.csv'}")
    print("Marginal de eoff (5 mais prováveis):")
    print(g.groupby("eoff")["p"].sum().nlargest(5).round(4).to_string())
    print("Marginal de acc:")
    print(g.groupby("acc")["p"].sum().round(4).to_string())
