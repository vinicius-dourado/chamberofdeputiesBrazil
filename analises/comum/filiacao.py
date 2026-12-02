"""Filiação partidária com vigência (SCD2) de deputados e senadores.

Deputados: consolida ``dados/legNN/deputados_partidos`` (gerado por ``baixar_legislatura.py`` a
partir de ``/deputados/{id}/historico`` da API da Câmara) em uma linha por período contínuo no
mesmo partido, atravessando legislaturas. Senadores: ``dados/senado/senadores_filiacoes``
(gerado por ``baixar_senado.py`` a partir de ``/senador/{codigo}/filiacoes`` do Senado).

Convenções:
- ``valido_de`` inclusivo, ``valido_ate`` exclusivo (início do período seguinte); o último
  período fica aberto (``NaT``).
- Entre dois mandatos, o parlamentar fica com o último partido conhecido até a próxima mudança
  registrada. A Câmara só registra trocas durante o exercício, então uma troca feita fora do
  mandato aparece na data da posse seguinte.
- ``sigla`` vem com a grafia padronizada (``siglas.normalizar``) e ``sigla_linhagem`` com o nome
  atual do partido (``siglas.linhagem``). Fusões não são linhagem (ver siglas.py).
"""
from pathlib import Path

import pandas as pd

from . import siglas

COLUNAS = ["casa", "parlamentar_id", "nome", "sigla", "sigla_linhagem", "valido_de", "valido_ate"]


def consolidar(df: pd.DataFrame, casa: str) -> pd.DataFrame:
    """``df``: parlamentar_id, nome, sigla, valido_de (uma linha por mudança ou período).

    Junta períodos consecutivos no mesmo partido e recalcula ``valido_ate`` como o início do
    período seguinte do mesmo parlamentar.
    """
    d = df.copy()
    d["parlamentar_id"] = d["parlamentar_id"].astype(str)
    d["valido_de"] = pd.to_datetime(d["valido_de"], errors="coerce").dt.normalize()
    d["sigla"] = d["sigla"].map(siglas.normalizar)
    d = d.dropna(subset=["valido_de"]).sort_values(["parlamentar_id", "valido_de"], kind="stable")
    d = d.drop_duplicates(["parlamentar_id", "valido_de"], keep="last")
    mudou = d["sigla"].ne(d.groupby("parlamentar_id")["sigla"].shift())
    d = d[mudou].copy()
    d["valido_ate"] = d.groupby("parlamentar_id")["valido_de"].shift(-1)
    d["sigla_linhagem"] = [siglas.linhagem(s, v.year) for s, v in zip(d["sigla"], d["valido_de"])]
    d["casa"] = casa
    return d[COLUNAS].reset_index(drop=True)


def deputados(dados: Path) -> pd.DataFrame:
    partes = []
    for f in sorted(Path(dados).glob("leg*/deputados_partidos.parquet")):
        p = pd.read_parquet(f, columns=["id", "nome", "siglaPartido", "dataInicio"])
        partes.append(p.rename(columns={"id": "parlamentar_id", "siglaPartido": "sigla",
                                        "dataInicio": "valido_de"}))
    if not partes:
        raise FileNotFoundError(f"nenhum deputados_partidos em {dados}/leg*/")
    return consolidar(pd.concat(partes, ignore_index=True), "camara")


def senadores(dados: Path) -> pd.DataFrame:
    f = Path(dados) / "senado" / "senadores_filiacoes.parquet"
    p = pd.read_parquet(f, columns=["codigo", "nome", "sigla", "data_filiacao", "data_desfiliacao"])
    # desfiliação sem nova filiação na mesma data = sem partido até a próxima filiação; as linhas
    # de sem partido vêm antes, para que uma filiação no mesmo dia prevaleça (keep="last")
    # (a data de desfiliação é o último dia no partido: o sem partido começa no dia seguinte)
    sem = p[p["data_desfiliacao"].notna()].copy()
    sem["sigla"] = "S.PART."
    sem["data_filiacao"] = pd.to_datetime(sem["data_desfiliacao"], errors="coerce") + pd.Timedelta(days=1)
    p = pd.concat([sem, p], ignore_index=True)[["codigo", "nome", "sigla", "data_filiacao"]]
    p = p.rename(columns={"codigo": "parlamentar_id", "data_filiacao": "valido_de"})
    return consolidar(p, "senado")


def partido_na_data(filiacao: pd.DataFrame, casa: str, parlamentar_id, data) -> str | None:
    """Sigla vigente na data, ou None se a data é anterior à primeira filiação registrada."""
    data = pd.Timestamp(data)
    f = filiacao[(filiacao["casa"] == casa) & (filiacao["parlamentar_id"] == str(parlamentar_id))
                 & (filiacao["valido_de"] <= data)
                 & (filiacao["valido_ate"].isna() | (filiacao["valido_ate"] > data))]
    return None if f.empty else f.iloc[-1]["sigla"]
