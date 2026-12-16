"""
Simulador cinemático de colisão traseira (modelo "glance–deceleration").

Cenário, para cada combinação (situação real do NGSIM, eoff, acc):
  t = 0   : o líder começa a frear com desaceleração constante A_LIDER.
            O condutor do veículo de trás está olhando fora da via.
  t = eoff + T_REACAO : o condutor freia com desaceleração constante 'acc'.
  Com AEB : o sistema monitora o TTC = gap / (v_f - v_l); quando TTC <= TTC_AEB,
            após ATRASO_AEB aplica A_AEB (ou a frenagem do condutor, se maior).
  Colisão : gap <= 0. Registra-se a velocidade do veículo de trás no impacto.

Os dois veículos nunca dão ré (velocidade truncada em zero).
Integração explícita com passo DT, vetorizada em numpy.

Saídas por cenário:
  colisao (0/1), v_impacto_kmh (0 se não houve colisão),
  dv_impacto_kmh (velocidade relativa no impacto), t_impacto_s (nan se não houve).
"""
import numpy as np

import config as C


def simular(v_f, v_l, gap, eoff, acc, com_aeb,
            a_lider=C.A_LIDER, t_reacao=C.T_REACAO, ttc_aeb=C.TTC_AEB,
            a_aeb=C.A_AEB, atraso_aeb=C.ATRASO_AEB, dt=C.DT, t_max=C.T_MAX):
    vF = np.asarray(v_f, float).copy()
    vL = np.asarray(v_l, float).copy()
    d = np.asarray(gap, float).copy()
    acc = np.asarray(acc, float)
    t_freio = np.asarray(eoff, float) + t_reacao
    n = vF.size

    colisao = np.zeros(n, bool)
    feito = np.zeros(n, bool)
    v_imp = np.zeros(n)
    dv_imp = np.zeros(n)
    t_imp = np.full(n, np.nan)
    t_disparo = np.full(n, np.inf)

    t = 0.0
    while t < t_max and not feito.all():
        a = ~feito
        # aceleração do líder
        aL = np.where(vL[a] > 0, a_lider, 0.0)
        # aceleração do seguidor (condutor)
        aF = np.where(t >= t_freio[a], acc[a], 0.0)
        if com_aeb:
            fech = vF[a] - vL[a]
            ttc = np.where(fech > 0, d[a] / np.maximum(fech, 1e-9), np.inf)
            td = t_disparo[a]
            td = np.where(np.isinf(td) & (ttc <= ttc_aeb), t, td)
            t_disparo[a] = td
            aeb_ativo = t >= td + atraso_aeb
            aF = np.where(aeb_ativo, np.minimum(aF, a_aeb), aF)

        vF0, vL0 = vF[a], vL[a]
        vF1 = np.maximum(vF0 + aF * dt, 0.0)
        vL1 = np.maximum(vL0 + aL * dt, 0.0)
        d1 = d[a] + 0.5 * (vL0 + vL1) * dt - 0.5 * (vF0 + vF1) * dt

        idx = np.flatnonzero(a)
        bateu = d1 <= 0
        if bateu.any():
            i = idx[bateu]
            colisao[i] = True
            feito[i] = True
            v_imp[i] = vF1[bateu] * 3.6
            dv_imp[i] = (vF1[bateu] - vL1[bateu]) * 3.6
            t_imp[i] = t + dt
        parou = (~bateu) & (vF1 == 0)          # seguidor parado: não há mais colisão
        feito[idx[parou]] = True

        vF[a], vL[a], d[a] = vF1, vL1, d1
        t += dt

    return {"colisao": colisao.astype(np.int8), "v_impacto_kmh": v_imp,
            "dv_impacto_kmh": dv_imp, "t_impacto_s": t_imp}


if __name__ == "__main__":
    # Teste de sanidade: 30 m/s, líder a 30 m/s, gap 20 m.
    # Olhar de 0 s -> não deve colidir; olhar de 4 s -> deve colidir.
    r = simular([30, 30], [30, 30], [20, 20], [0.0, 4.0], [-8.0, -8.0], com_aeb=False)
    print("sem AEB:", r)
    r = simular([30, 30], [30, 30], [20, 20], [0.0, 4.0], [-8.0, -8.0], com_aeb=True)
    print("com AEB:", r)
