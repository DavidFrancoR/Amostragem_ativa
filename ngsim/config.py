"""
Configuração central do pipeline NGSIM -> população de cenários (TCC II).

Todos os scripts leem os parâmetros daqui. Altere aqui, não nos scripts.

ATENÇÃO: os parâmetros marcados com  [DEFINIR COM LITERATURA]  são valores
provisórios, escolhidos só para o pipeline rodar. Antes de gerar resultados
para o TCC, fixe-os com base na literatura citada por Imberg et al. (2025)
(ex.: Bärgman et al., 2015; Lee et al., 2018) e documente a escolha no texto.
"""
from pathlib import Path

# ---------------------------------------------------------------------------
# Pastas
# ---------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parent
DIR_DADOS = RAIZ / "dados"
DIR_BRUTO = DIR_DADOS / "bruto"          # páginas baixadas da API (parquet)
DIR_PROC = DIR_DADOS / "processado"      # situações, grade, população
DIR_FIG = RAIZ / "figuras"

# ---------------------------------------------------------------------------
# Download (API Socrata do U.S. DOT)
# Dataset: "Next Generation Simulation (NGSIM) Vehicle Trajectories and
# Supporting Data", id 8ect-6jqj, licença CC BY-SA.
# ---------------------------------------------------------------------------
API_URL = "https://data.transportation.gov/resource/8ect-6jqj.csv"
LOCAL = "us-101"            # opções: "us-101", "i-80" (rodovias)
TAMANHO_PAGINA = 50_000     # linhas por requisição
COLUNAS_API = [
    "vehicle_id", "frame_id", "global_time", "local_x", "local_y",
    "v_length", "v_width", "v_class", "v_vel", "v_acc", "lane_id",
    "preceding", "following", "space_headway", "time_headway", "location",
]
# Opcional: crie um "app token" gratuito no portal e exporte a variável de
# ambiente SOCRATA_APP_TOKEN para evitar limitação de requisições.

# ---------------------------------------------------------------------------
# Processamento das trajetórias
# ---------------------------------------------------------------------------
PE_PARA_M = 0.3048
FAIXAS_PRINCIPAIS = [1, 2, 3, 4, 5]   # US-101 e I-80: 6 = auxiliar, 7/8 = rampas
CLASSE_AUTOMOVEL = 2                  # v_class: 1 moto, 2 automóvel, 3 caminhão
JANELA_SUAVIZACAO = 11                # quadros (0,1 s cada) -> ~1 s, média móvel centrada
SEGUIMENTO_MIN_S = 3.0                # par líder-seguidor estável há pelo menos 3 s
VEL_MIN_MS = 2.0                      # descarta trânsito quase parado
GAP_MIN_M, GAP_MAX_M = 2.0, 100.0     # distância para-choque a para-choque
THW_MAX_S = 4.0                       # time headway máximo (gap / v_seguidor)
TOL_GAP_M = 1.5                       # tolerância entre gap por local_y e por space_headway

# Amostragem das situações iniciais (unidades "reais" da população)
N_SITUACOES = 500
SEMENTE = 2026

# ---------------------------------------------------------------------------
# Grade de cenários (mesma do artigo: 67 x 15 = 1.005 combinações)
# ---------------------------------------------------------------------------
EOFF_GRADE = [round(0.1 * i, 1) for i in range(67)]            # 0,0 a 6,6 s
ACC_GRADE = [round(-3.3 - 0.5 * i, 1) for i in range(15)]       # -3,3 a -10,3 m/s²
# Se existir dados/processado/grade_datar.csv (gerado por exportar_grade_datar.py),
# a probabilidade conjunta p(eoff, acc) do artigo é usada. Caso contrário,
# usa-se grade uniforme (e o script avisa).

# ---------------------------------------------------------------------------
# Simulador cinemático
# ---------------------------------------------------------------------------
DT = 0.01                 # passo de integração (s)
T_MAX = 20.0              # horizonte máximo de simulação (s)
# Valores definidos em 17/11/2026 (ver tabela completa em dados/processado/grade_sensibilidade_simulador.csv):
A_LIDER = -6.0            # desaceleração do líder (m/s²). Euro NCAP AEB Car-to-Car Rear braking (CCRb)
                          # usa 2 e 6 m/s²; adotamos o caso de frenagem forte (6 m/s²).
T_REACAO = 1.0            # tempo de reação após o olhar voltar à via (s). Green (2000): ~0,75 s (evento
                          # esperado) a ~1,25 s (inesperado); adotamos 1,0 s, valor intermediário.
# AEB genérico: aciona quando TTC <= TTC_AEB e, após ATRASO_AEB, freia a A_AEB.
# Calibração: com (A_LIDER, T_REACAO) acima, esta combinação dá taxa ponderada de colisões
# evitadas = 0,818, próxima da população de referência de Imberg et al. (Data.R: 0,845).
# Sensibilidade (A_LIDER = -6, T_REACAO = 1,0), taxa evitada ponderada:
#   (TTC, A_AEB, atraso) = (0,8; -6; 0,3) -> 0,192
#                          (1,0; -6; 0,3) -> 0,261
#                          (1,0; -8; 0,2) -> 0,581
#                          (1,2; -8; 0,2) -> 0,709
#                          (1,5; -8; 0,2) -> 0,818   <- adotado
TTC_AEB = 1.5             # TTC de acionamento do AEB (s)
A_AEB = -8.0              # desaceleração do AEB (m/s²), ~0,8 g
ATRASO_AEB = 0.2          # atraso de atuação do freio (s)
TAMANHO_LOTE_SIM = 100_000  # cenários simulados por vez (memória)
