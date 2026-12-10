"""Caminhos, períodos e choques institucionais usados por todos os desenhos.

Regra: toda data ou limiar que afete resultados mora aqui (ou no topo do script do desenho),
com fonte. Choques com ``verificar=True`` ainda não foram conferidos em fonte primária e não
podem entrar na especificação principal de nenhum PREREG até serem confirmados.
"""
from dataclasses import dataclass
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "dados"
ANALISES = RAIZ / "analises"
EMENDAS = DADOS / "emendas"
GABINETES = DADOS / "gabinetes"
TSE = DADOS / "tse"
EXECUTIVO = DADOS / "executivo"

SEMENTE = 20231

# legislaturas com dados de votação no repositório
LEGISLATURAS = {
    53: (date(2007, 2, 1), date(2011, 1, 31)),
    54: (date(2011, 2, 1), date(2015, 1, 31)),
    55: (date(2015, 2, 1), date(2019, 1, 31)),
    56: (date(2019, 2, 1), date(2023, 1, 31)),
    57: (date(2023, 2, 1), date(2027, 1, 31)),
}

# governos (para separar choques de trocas de presidente). Fonte: datas de posse/afastamento.
GOVERNOS = [
    ("Lula 2", date(2007, 1, 1), date(2010, 12, 31)),
    ("Dilma 1", date(2011, 1, 1), date(2014, 12, 31)),
    ("Dilma 2", date(2015, 1, 1), date(2016, 5, 11)),   # afastamento em 12/05/2016
    ("Temer", date(2016, 5, 12), date(2018, 12, 31)),
    ("Bolsonaro", date(2019, 1, 1), date(2022, 12, 31)),
    ("Lula 3", date(2023, 1, 1), date(2026, 12, 31)),
]

# oposição declarada por governo: nunca usada como grupo de "base" nos controles
OPOSICAO_DECLARADA = {"Lula 3": {"PL", "NOVO"}}

# ----------------------------------------------------------------------------- medidas
VOTOS_VALIDOS = ("Sim", "Não", "Obstrução", "Abstenção")
DIRECIONAL = {"Sim": 1.0, "Não": 0.0, "Obstrução": 0.0}   # Abstenção fica fora da medida direcional
MARGEM_APERTADA = 0.10        # votação-chave: margem < 10% do quórum (6-c.1)
LIMIAR_COALIZAO_LEGISLATIVA = 0.70   # partido na coalizão legislativa do mês (6-c.3)
MIN_VOTACOES_DIVERGENTES_MES = 3     # mínimo para calcular a taxa mensal de um partido

# Sílvio Costa Filho (Portos e Aeroportos, set./2023): o CSV o marca "ind" e o Ipea não conta o
# Republicanos no gabinete. Principal = convenção do Ipea; robustez = REPUBLICANOS.
SILVIO_COSTA_FILHO_COMO = "np"


@dataclass(frozen=True)
class Choque:
    data: date
    descricao: str
    fonte: str
    verificar: bool = False
    desenhos: tuple = ()


CHOQUES = {
    "ec86": Choque(date(2015, 3, 17), "EC 86/2015: emendas individuais impositivas",
                   "Promulgação da EC 86 (DOU 18/03/2015)", False, ("4c1", "3c5")),
    "ec100": Choque(date(2019, 6, 26), "EC 100/2019: emendas de bancada impositivas (efeito no orçamento de 2020)",
                    "Promulgação da EC 100", False, ("4c1", "6c2b", "7c3", "3c5")),
    "ec105": Choque(date(2019, 12, 12), "EC 105/2019: transferências especiais",
                    "Promulgação da EC 105", False, ("6c2b", "7c2")),
    "stf_rp9": Choque(date(2022, 12, 19), "STF julga o RP9 inconstitucional (ADPFs 850, 851, 854)",
                      "Julgamento no plenário do STF", False, ("6c2b",)),
    "ec126": Choque(date(2022, 12, 21), "EC 126/2022: redistribui os recursos do RP9",
                    "Promulgação da EC 126", False, ("6c2b",)),
    "entrada_pp_rep": Choque(date(2023, 9, 13), "Posse de Fufuca (PP) e Sílvio Costa Filho (Republicanos)",
                             "dados/gabinetes/ministros.parquet", False, ("6c2a",)),
    "stf_suspende_emendas": Choque(date(2024, 8, 14), "STF (min. Flávio Dino, ADI 7697) suspende a execução de emendas impositivas até haver regras de transparência",
                                   "a conferir: decisão monocrática e referendo do plenário em ago./2024", True, ("4c1", "6c1", "6c2b")),
    "lc_emendas": Choque(date(2024, 11, 25), "Lei complementar sobre emendas (LC 210/2024) sancionada",
                         "a conferir: data de sanção e de liberação dos pagamentos pelo STF", True, ("4c1", "6c1", "6c2b")),
    "posse_prefeitos_2025": Choque(date(2025, 1, 1), "Posse dos prefeitos eleitos em 2024",
                                   "CF art. 29, III", False, ("7c2",)),
    "mesa_2025": Choque(date(2025, 2, 1), "Hugo Motta assume a Presidência da Câmara",
                        "dados/leg57/mesa.parquet", False, ("7c2", "6c3", "3c2")),
    "anuncio_entrada_pp_rep": Choque(date(2023, 8, 4), "Padilha confirma que Fufuca e Sílvio Costa Filho serão ministros",
                                     "Jovem Pan, 04/08/2023; negociação pública desde jul./2023", False, ("6c2a",)),
    "desembarque_uniao_pp": Choque(date(2025, 9, 2), "Federação União Progressista anuncia a saída de União e PP da base (30 dias para os ministros saírem); ministros ficam",
                                   "Congresso em Foco e Estadão, 02/09/2025; executiva do União oficializa em 03/09", False, ("6c2a",)),
    "ultimato_uniao": Choque(date(2025, 9, 18), "Executiva do União (Resolução CEN 19/2025) dá 24 h para filiados deixarem cargos",
                             "Agência Brasil e Congresso em Foco, 18/09/2025", False, ("6c2a",)),
    "federacao_up_tse": Choque(date(2026, 3, 26), "TSE registra a federação União Progressista (União + PP)",
                               "TSE, RFP 0601165-53.2025.6.00.0000", False, ("6c2a",)),
    "volta_uniao": Choque(date(2025, 12, 19), "União volta com Gustavo Feliciano no Turismo",
                          "DOU 19/12/2025 (nomeação); posse 23/12/2025", False, ("6c2a",)),
}

# posses de prefeitos no meio de legislatura (réplicas de 7-c.2)
POSSES_PREFEITOS = {2009: 2008, 2013: 2012, 2017: 2016, 2021: 2020, 2025: 2024}   # ano da posse: ano da eleição


# ── Cota de emendas individuais (RP-6) por parlamentar, por ano da LOA ─────────────────────────
# Fatos institucionais com fonte primária (conferidos em 10/12/2026). Servem para VALIDAR o
# autorizado do SIGA no lake de emendas, nunca o contrário. Valores nominais em R$.
# Regras: 2015–2017, 1,2% da RCL prevista no PLOA, dividido igualmente pelos 594 parlamentares
# (LDO 2015, art. 55; EC 86/2015, CF art. 166, § 9º); 2018–2022, valor anterior corrigido pelo IPCA
# (EC 95/2016; em 2022 a EC 113/2021 mudou o período do IPCA e o Relatório Geral ampliou a cota);
# 2023–2025, 2% da RCL realizada no ano anterior ao envio do PLOA, 1,55% para a Câmara (÷ 513) e
# 0,45% para o Senado (÷ 81) (EC 126/2022, CF art. 166, §§ 9º e 9º-A); 2026, a mesma regra limitada
# ao valor de 2025 corrigido pelo limite de despesa da LC 200/2023 (+8,0%) (LC 210/2024, art. 11,
# § 4º, I). Metade da cota vai obrigatoriamente para ações e serviços públicos de saúde.
PARLAMENTARES = {"camara": 513, "senado": 81}

# RCL realizada da União (R$), RREO do 6º bimestre, Anexo 03, "TOTAL (ÚLTIMOS 12 MESES)";
# API SICONFI do Tesouro (apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo), consulta de 10/12/2026.
RCL_UNIAO = {
    2015: 674_522_742_049.70,
    2016: 722_474_299_181.58,
    2021: 1_062_519_047_775.47,
    2022: 1_253_427_306_532.63,
    2023: 1_233_714_884_820.18,
    2024: 1_430_035_654_401.57,
}

_MANUAL = "Congresso Nacional, Manual de Emendas ao Orçamento da União para {a} (limite financeiro por congressista)"


@dataclass(frozen=True)
class CotaIndividual:
    regra: str
    por_deputado: float
    por_senador: float
    total: float                      # montante de RP-6 (Câmara + Senado)
    fonte: str
    rcl_ano_base: int | None = None   # exercício da RCL que define o montante (chave de RCL_UNIAO)
    limite_projeto: float | None = None   # limite por parlamentar na fase de emendas ao PLOA, quando a LOA mudou
    verificar: bool = False


def _igual(v, regra, fonte, **kw):
    return CotaIndividual(regra, v, v, round(v * 594, 2), fonte, **kw)


COTA_INDIVIDUAL = {
    2015: _igual(16_324_600, "1,2% da RCL prevista no PLOA (LDO 2015, art. 55; EC 86/2015)",
                 _MANUAL.format(a=2015) + "; item 10 do Parecer Preliminar de 10/12/2014"),
    2016: _igual(15_342_437, "1,2% da RCL prevista no PLOA (EC 86/2015)", _MANUAL.format(a=2016)),
    2017: _igual(15_319_536, "1,2% da RCL prevista no PLOA (EC 86/2015)", _MANUAL.format(a=2017)),
    2018: _igual(14_772_271, "1,2% da RCL de 2016 corrigida pelo IPCA jul/2016–jun/2017 (3,00%) (EC 95/2016)",
                 _MANUAL.format(a=2018)),
    2019: _igual(15_420_774, "execução obrigatória de 2018 corrigida pelo IPCA jul/2017–jun/2018 (4,39%) (EC 95/2016)",
                 _MANUAL.format(a=2019)),
    2020: _igual(15_940_454, "execução obrigatória de 2019 corrigida pelo IPCA jul/2018–jun/2019 (3,37%) (EC 95/2016)",
                 _MANUAL.format(a=2020)),
    2021: _igual(16_279_986, "execução obrigatória de 2020 corrigida pelo IPCA jul/2019–jun/2020 (2,13%) (EC 95/2016)",
                 _MANUAL.format(a=2021)),
    # PLOA: 17.639.365 (IPCA jul/2020–jun/2021, 8,35%). A EC 113/2021 trocou o período do IPCA e o
    # relator-geral ampliou as RP-6: LOA = R$ 9.439.942.347 aos deputados (÷ 513) e R$ 1.490.519.190 aos
    # senadores (÷ 81), Relatório Geral do PLOA 2022, Tabela 7.
    2022: CotaIndividual("execução obrigatória de 2021 corrigida pelo IPCA; acréscimo da EC 113/2021 na LOA",
                         18_401_447, 18_401_471, 10_930_461_537,
                         "CMO, Relatório Geral sobre o PLOA 2022 (Tabela 7); " + _MANUAL.format(a=2022),
                         limite_projeto=17_639_365),
    # PLOA: 19.704.897 (regra do IPCA). A EC 126/2022 (21/12/2022) aplicou 2% da RCL de 2021 já na LOA.
    # Valores calculados pela regra com a RCL de 2021; a Agência Câmara (parecer final, dez/2022) dá
    # R$ 32,1 mi e R$ 59,0 mi. Falta o valor exato publicado pela CMO.
    2023: CotaIndividual("2% da RCL de 2021 (EC 126/2022)", 32_103_402, 59_028_836, 21_250_380_955.51,
                         "regra da EC 126/2022 com RCL_UNIAO[2021]; Agência Câmara 21/12/2022 (R$ 32,1 mi e R$ 59,0 mi); "
                         + _MANUAL.format(a=2023), rcl_ano_base=2021, limite_projeto=19_704_897, verificar=True),
    2024: CotaIndividual("2% da RCL de 2022 (EC 126/2022)", 37_871_585, 69_634_850, 25_068_546_130.65,
                         "Consultorias de Orçamento CD/SF, Nota Técnica Conjunta PLOA 2024; CMO, relatório de admissibilidade",
                         rcl_ano_base=2022),
    2025: CotaIndividual("2% da RCL de 2023 (EC 126/2022)", 37_275_985, 68_539_715, 24_674_297_696,
                         "CMO, Instrução Normativa nº 1/2024; IFI, Nota Técnica nº 57 (nov/2024)", rcl_ano_base=2023),
    2026: CotaIndividual("2% da RCL de 2024 (R$ 28,6 bi) limitado ao valor de 2025 + 8,0% (LC 210/2024, art. 11, § 4º, I)",
                         40_252_007, 74_011_755, 26_644_231_746,
                         "Consultorias de Orçamento CD/SF, Nota Técnica Conjunta PLOA 2026 (seção 8.9); CMO, Parecer sobre o PLOA 2026",
                         rcl_ano_base=2024),
}


def cota_individual(ano, casa, permitir_nao_verificado=False):
    """Cota de RP-6 por parlamentar (R$ nominais) na LOA do ano. ``casa``: 'camara' ou 'senado'."""
    c = COTA_INDIVIDUAL[ano]
    if c.verificar and not permitir_nao_verificado:
        raise ValueError(f"Cota individual de {ano} ainda não conferida em fonte primária: {c.fonte}. "
                         "Confirme e marque verificar=False em analises/comum/config.py.")
    return {"camara": c.por_deputado, "senado": c.por_senador}[casa]


def percentual_rcl_individual(ano):
    """Montante de RP-6 ÷ RCL do exercício-base (só de 2023 em diante, quando a regra volta à RCL)."""
    c = COTA_INDIVIDUAL[ano]
    return None if c.rcl_ano_base is None else c.total / RCL_UNIAO[c.rcl_ano_base]

def choque(chave, permitir_nao_verificado=False):
    """Data de um choque. Recusa choques não conferidos, salvo pedido explícito (robustez)."""
    c = CHOQUES[chave]
    if c.verificar and not permitir_nao_verificado:
        raise ValueError(f"Choque '{chave}' ({c.data}) ainda não foi conferido em fonte primária: "
                         f"{c.fonte}. Confirme e marque verificar=False em analises/comum/config.py.")
    return c.data


def governo_na_data(d):
    for nome, ini, fim in GOVERNOS:
        if ini <= d <= fim:
            return nome
    return None


def legislatura_na_data(d):
    for leg, (ini, fim) in LEGISLATURAS.items():
        if ini <= d <= fim:
            return leg
    return None
