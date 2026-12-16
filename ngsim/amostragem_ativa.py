"""
Amostragem ativa (Algoritmo 1 de Imberg et al., 2025) para a população
NGSIM, com parâmetros do tipo razão (média de Hájek), como na Seção 6 do artigo.

Parâmetros-alvo (p_i = peso do cenário, c0_i = colisão sem AEB):
    theta_red = sum p_i c0_i red_i  / sum p_i c0_i   (redução média da velocidade de impacto)
    theta_ev  = sum p_i c0_i ev_i   / sum p_i c0_i   (taxa de colisões evitadas)
Vetor de totais: t = (t_red, t_ev, t_c0), com Y_i = p_i c0_i (red_i, ev_i, 1).

Métodos implementados (todos com o mesmo número nominal de seleções por lote):
    "aas"            amostragem aleatória simples com reposição (pi_i = 1/N)
    "densidade"      importância proporcional a p_i (benchmark do artigo)
    "ativa"          amostragem ativa, desenho multinomial (o do artigo)
    "ativa_ingenua"  ativa ignorando a incerteza preditiva (sigma = 0)
    "ativa_poisson"  ativa com desenho de Poisson em cada lote (sem repetição
                     dentro do lote) — CONTRIBUIÇÃO ORIGINAL (proposta A)

Esquema ótimo (Prop. 2 para a razão; igual a calculate_sampling_scheme.R):
    pi_i ∝ p_i * sqrt( q_i * ((yhat_i - theta_hat)^2 + sigma^2) )
    q_i = P̂(c0_i = 1), yhat_i = redução prevista dado c0 = 1,
    sigma^2 = EQM de validação cruzada do modelo de redução.

Estimação por lote (Hansen–Hurwitz no multinomial; Horvitz–Thompson no Poisson),
combinação t̂ = sum_j (n_j/m_k) t̂_j, delta method para a razão e variância
martingal (Seção 4.2.2).
"""
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_predict

COLS_Z = ["v_f", "v_l", "gap", "thw", "eoff", "acc"]


class Populacao:
    """Guarda a população em arrays numpy (rápido dentro do laço)."""

    def __init__(self, df, resposta="reducao_v"):
        self.Z = df[COLS_Z].to_numpy(float)
        self.p = df["p_cenario"].to_numpy(float)
        self.c0 = df["colisao0"].to_numpy(float)
        self.red = df[resposta].to_numpy(float)
        self.ev = df["colisao_evitada"].to_numpy(float)
        self.N = len(df)
        # Y_i (N x 3): só é "observado" quando o cenário é simulado
        self.Y = np.column_stack([self.p * self.c0 * self.red,
                                  self.p * self.c0 * self.ev,
                                  self.p * self.c0])
        t = self.Y.sum(0)
        self.theta = np.array([t[0] / t[2], t[1] / t[2]])
        # Variáveis linearizadas das razões no valor verdadeiro (só para AVALIAÇÃO,
        # nunca usadas pelo algoritmo): u_i = (Y_i1 - theta Y_i3) / t3
        self.U = np.column_stack([(self.Y[:, 0] - self.theta[0] * self.Y[:, 2]) / t[2],
                                  (self.Y[:, 1] - self.theta[1] * self.Y[:, 2]) / t[2]])


def var_lote(pop, pi, n, poisson=False):
    """Variância condicional EXATA do lote para cada razão (linearizada), dado pi.

    Multinomial (Hansen–Hurwitz): (sum u^2/pi - (sum u)^2) / n
    Poisson (Horvitz–Thompson):   sum u^2 (1 - pi) / pi,  pi = prob. de inclusão
    Unidade com pi = 0 e u != 0 => variância infinita (o estimador ficaria viesado).
    """
    U = pop.U
    with np.errstate(divide="ignore", invalid="ignore"):
        if poisson:
            termo = np.where(U != 0, U ** 2 * (1 - pi[:, None]) / pi[:, None], 0.0)
            return termo.sum(0)
        termo = np.where(U != 0, U ** 2 / pi[:, None], 0.0)
        return (termo.sum(0) - U.sum(0) ** 2) / n


def _grad(t):
    """Matriz 3x2 de derivadas de (t0/t2, t1/t2) — delta method."""
    return np.array([[1 / t[2], 0.0],
                     [0.0, 1 / t[2]],
                     [-t[0] / t[2] ** 2, -t[1] / t[2] ** 2]])


def _ajustar_modelos(pop, rot, seed):
    """Etapa de aprendizado. Retorna (q, yhat, sigma2, ok_clf, ok_reg)."""
    idx = np.fromiter(rot, int)
    Z, c0 = pop.Z[idx], pop.c0[idx]
    q = np.full(pop.N, c0.mean() if len(c0) else 1.0)
    yhat = np.zeros(pop.N)
    sigma2, ok_clf, ok_reg = 0.0, False, False
    kf = KFold(3, shuffle=True, random_state=seed)

    if len(idx) >= 20 and min(c0.sum(), len(c0) - c0.sum()) >= 3:
        clf = HistGradientBoostingClassifier(max_iter=100, learning_rate=0.1,
                                             random_state=seed)
        skf = StratifiedKFold(3, shuffle=True, random_state=seed)
        try:
            pr = cross_val_predict(clf, Z, c0, cv=skf, method="predict_proba")[:, 1]
            # aceita o classificador se ele bate o palpite constante (Brier score)
            ok_clf = np.mean((pr - c0) ** 2) < np.mean((c0.mean() - c0) ** 2)
            if ok_clf:
                q = clf.fit(Z, c0).predict_proba(pop.Z)[:, 1]
        except ValueError:
            ok_clf = False

    m = c0 == 1
    if m.sum() >= 20:
        Zr, yr = Z[m], pop.red[idx][m]
        reg = HistGradientBoostingRegressor(max_iter=100, learning_rate=0.1,
                                            random_state=seed)
        pr = cross_val_predict(reg, Zr, yr, cv=kf)
        mse = np.mean((pr - yr) ** 2)
        r2 = 1 - mse / max(np.var(yr), 1e-12)
        ok_reg = r2 > 0
        if ok_reg:
            yhat = reg.fit(Zr, yr).predict(pop.Z)
            sigma2 = mse
    return q, yhat, sigma2, ok_clf, ok_reg


def _esquema(pop, metodo, modelos, theta_hat, q_min, eps, inicio="uniforme"):
    """Probabilidades de seleção (somam 1)."""
    if metodo == "aas":
        return np.full(pop.N, 1.0 / pop.N)
    dens = pop.p / pop.p.sum()
    if metodo == "densidade":
        return dens
    if modelos is None:           # Algoritmo 1, linha 6 (fallback): pi ∝ 1
        return dens if inicio == "densidade" else np.full(pop.N, 1.0 / pop.N)
    q, yhat, sigma2, ok_clf, ok_reg = modelos
    q = np.clip(q, q_min, 1.0) if ok_clf else np.ones(pop.N)
    if ok_reg:
        dev2 = (yhat - theta_hat) ** 2
    else:                         # regra do artigo: sem modelo -> mu = 0, pred = 1, sigma = 0
        dev2, sigma2 = np.ones(pop.N), 0.0
    if metodo == "ativa_ingenua":
        tam = pop.p * np.sqrt(q ** 2 * dev2)
    else:
        tam = pop.p * np.sqrt(q * (dev2 + sigma2))
    if not np.all(np.isfinite(tam)) or tam.sum() <= 0:
        return np.full(pop.N, 1.0 / pop.N)
    pi = tam / tam.sum()
    if eps > 0:                   # mistura defensiva (opcional)
        pi = (1 - eps) * pi + eps * dens
    return pi


def _poisson_incl(pi, n, it=20):
    """Probabilidades de inclusão de Poisson com soma ~ n e teto 1."""
    a = n * pi
    for _ in range(it):
        cap = a >= 1
        if not cap.any():
            break
        livre = ~cap
        resto = n - cap.sum()
        a = np.where(cap, 1.0, a * resto / a[livre].sum())
    return np.minimum(a, 1.0)


def executar(pop, metodo, n_lote=25, K=20, seed=0, q_min=1e-4, eps=0.0, inicio="uniforme",
             descartar_piloto=False,
             reajuste=(1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 25, 30, 40, 50)):
    """Uma execução do algoritmo. Retorna lista de dicts, um por iteração.

    descartar_piloto=True (proposta deste TCC): os lotes sorteados SEM modelo
    (fallback pi ∝ 1) servem só para treinar o modelo e recebem peso zero na
    estimação. A decisão é tomada antes de sortear cada lote (é "previsível"),
    então o estimador combinado continua sendo uma soma de diferenças de
    martingal e permanece não viesado para os totais.
    """
    rng = np.random.default_rng(seed)
    rot = set()
    t_lotes, n_lotes, v_lotes, a_lotes, saida = [], [], [], [], []
    t_hat = np.zeros(3)          # estimativa reportada
    t_des = np.zeros(3)          # estimativa usada no desenho (todos os lotes)
    modelos = None
    m = 0
    for k in range(1, K + 1):
        ativo = metodo.startswith("ativa")
        theta_hat = t_des[0] / t_des[2] if t_des[2] > 0 else 0.0
        if ativo and k > 1 and (k - 1) in reajuste:
            modelos = _ajustar_modelos(pop, rot, seed + k)
        mod_k = modelos if (ativo and k > 1) else None
        pi = _esquema(pop, metodo, mod_k, theta_hat, q_min, eps, inicio)
        piloto = ativo and mod_k is None
        a_lotes.append(0.0 if (descartar_piloto and piloto) else 1.0)

        if metodo == "ativa_poisson":
            incl = _poisson_incl(pi, n_lote)
            sel = np.flatnonzero(rng.random(pop.N) < incl)
            tk = (pop.Y[sel] / incl[sel, None]).sum(0)
            v_lotes.append(var_lote(pop, incl, n_lote, poisson=True))
            peso_max = float((1 / incl).max())
        else:
            s = rng.multinomial(n_lote, pi)
            sel = np.flatnonzero(s)
            tk = (s[sel, None] * pop.Y[sel] / (n_lote * pi[sel, None])).sum(0)
            v_lotes.append(var_lote(pop, pi, n_lote))
            peso_max = float((1 / (n_lote * pi)).max())

        rot.update(sel.tolist())
        t_lotes.append(tk)
        n_lotes.append(n_lote)
        m += n_lote
        T = np.array(t_lotes)
        nl = np.array(n_lotes, float)
        t_des = (nl[:, None] * T).sum(0) / nl.sum()
        pesos = nl * np.array(a_lotes)
        if pesos.sum() == 0:                       # só lotes-piloto até agora
            pesos = nl.copy()
        w = pesos / pesos.sum()
        # variância condicional exata acumulada: sum_j w_j^2 V_j (avaliação)
        vcond = ((w ** 2)[:, None] * np.array(v_lotes)).sum(0)
        t_hat = (w[:, None] * T).sum(0)

        th = np.array([t_hat[0] / t_hat[2], t_hat[1] / t_hat[2]]) if t_hat[2] > 0 \
            else np.array([np.nan, np.nan])
        if (w > 0).sum() >= 2 and t_hat[2] > 0:
            X = (T - t_hat)[w > 0]
            ww = w[w > 0]
            cov = (X * (ww ** 2)[:, None]).T @ X          # martingal
            G = _grad(t_hat)
            se = np.sqrt(np.clip(np.diag(G.T @ cov @ G), 0, None))
        else:
            se = np.array([np.nan, np.nan])
        saida.append(dict(metodo=metodo, k=k, m=m, distintos=len(rot),
                          th_red=th[0], th_ev=th[1], se_red=se[0], se_ev=se[1],
                          vcond_red=vcond[0], vcond_ev=vcond[1],
                          vlote_red=v_lotes[-1][0], vlote_ev=v_lotes[-1][1],
                          piloto=int(piloto), peso_max=peso_max))
    return saida
