"""Filiação com vigência: dados sintéticos, sem olhar resultados reais."""
import pandas as pd

from analises.comum import filiacao


def _mudancas():
    # deputado 1: PR -> PL (renomeação) e depois PSC; leg 56 e 57 repetem o PSC na posse
    return pd.DataFrame({
        "parlamentar_id": [1, 1, 1, 1, 2],
        "nome": ["A", "A", "A", "A", "B"],
        "sigla": ["PR", "PL", "PSC", "PSC", "União"],
        "valido_de": ["2019-02-26T17:28", "2019-05-22T17:05", "2022-04-19T17:43", "2023-02-01T00:00",
                      "2023-02-01T00:00"],
    })


def test_consolida_periodos_consecutivos_no_mesmo_partido():
    f = filiacao.consolidar(_mudancas(), "camara")
    a = f[f.parlamentar_id == "1"]
    assert a["sigla"].tolist() == ["PR", "PL", "PSC"]  # o PSC repetido na posse de 2023 não abre período
    assert a["valido_ate"].iloc[0] == pd.Timestamp("2019-05-22")
    assert pd.isna(a["valido_ate"].iloc[-1])
    assert f.loc[f.parlamentar_id == "2", "sigla"].item() == "UNIÃO"  # grafia padronizada


def test_linhagem_e_partido_na_data():
    f = filiacao.consolidar(_mudancas(), "camara")
    assert f.loc[f.sigla == "PR", "sigla_linhagem"].item() == "PL"
    assert filiacao.partido_na_data(f, "camara", 1, "2020-11-20") == "PL"
    assert filiacao.partido_na_data(f, "camara", 1, "2022-04-19") == "PSC"  # início inclusivo
    assert filiacao.partido_na_data(f, "camara", 1, "2018-01-01") is None
    assert filiacao.partido_na_data(f, "senado", 1, "2020-11-20") is None
