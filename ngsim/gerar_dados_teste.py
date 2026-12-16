"""
Gera um conjunto PEQUENO e ARTIFICIAL no mesmo formato da API do NGSIM,
só para testar o pipeline sem baixar nada. NÃO use nos resultados do TCC.

Uso:
    python gerar_dados_teste.py
    python passo2_processar.py --local teste
    python passo3_populacao.py --local teste
    python passo4_explorar.py  --local teste
"""
import numpy as np
import pandas as pd

import config as C

if __name__ == "__main__":
    rng = np.random.default_rng(1)
    linhas = []
    t0 = 1_118_846_980_200          # ms, mesma ordem de grandeza da US-101
    vid = 0
    for faixa in range(1, 6):
        for pelotao in range(8):
            n_carros = 6
            v0 = rng.uniform(8, 25)                  # m/s
            y0 = rng.uniform(0, 50)
            gaps = rng.uniform(8, 40, n_carros)
            ys = y0 + np.cumsum(gaps)[::-1]          # o primeiro é o líder do pelotão
            ids = list(range(vid + 1, vid + 1 + n_carros))
            vid += n_carros
            inicio = t0 + pelotao * 60_000
            for k in range(200):                     # 20 s a 10 Hz
                tt = inicio + 100 * k
                v = v0 + 1.5 * np.sin(k / 40 + faixa)
                for j, i in enumerate(ids):
                    y = ys[j] + v * k * 0.1 + rng.normal(0, 0.05)
                    vv = v + rng.normal(0, 0.3)
                    prec = ids[j - 1] if j > 0 else 0
                    sh = (ys[j - 1] - ys[j]) if j > 0 else 0.0
                    linhas.append(dict(
                        vehicle_id=i, frame_id=k, global_time=tt, local_x=6 + 12 * faixa,
                        local_y=y / C.PE_PARA_M, v_length=15.0, v_width=6.0, v_class=2,
                        v_vel=vv / C.PE_PARA_M, v_acc=0.0, lane_id=faixa, preceding=prec,
                        following=ids[j + 1] if j + 1 < n_carros else 0,
                        space_headway=sh / C.PE_PARA_M,
                        time_headway=(sh / v) if j > 0 else 0.0, location="teste"))
    df = pd.DataFrame(linhas)
    # inclui duplicatas de propósito, como no dataset público
    df = pd.concat([df, df.sample(500, random_state=1)])
    destino = C.DIR_BRUTO / "teste"
    destino.mkdir(parents=True, exist_ok=True)
    df.to_parquet(destino / "pagina_00000.parquet", index=False)
    print(f"{len(df):,} linhas artificiais salvas em {destino}")
