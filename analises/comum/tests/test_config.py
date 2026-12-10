import pytest

from analises.comum import config


def test_choque_nao_verificado_recusado():
    with pytest.raises(ValueError):
        config.choque("stf_suspende_emendas")
    assert config.choque("stf_suspende_emendas", permitir_nao_verificado=True).year == 2024
    assert config.choque("entrada_pp_rep").month == 9


def test_governo_e_legislatura():
    from datetime import date
    assert config.governo_na_data(date(2016, 6, 1)) == "Temer"
    assert config.legislatura_na_data(date(2025, 1, 1)) == 57


def test_cota_individual_bate_com_a_regra():
    # a cota fecha com a regra constitucional e a RCL do Tesouro (2024–2025: 2% da RCL; 1,55% ÷ 513 e 0,45% ÷ 81)
    for ano in (2024, 2025):
        c = config.COTA_INDIVIDUAL[ano]
        rcl = config.RCL_UNIAO[c.rcl_ano_base]
        assert abs(c.por_deputado - 0.0155 * rcl / 513) < 1_000
        assert abs(c.por_senador - 0.0045 * rcl / 81) < 1_000
        assert abs(c.total - (c.por_deputado * 513 + c.por_senador * 81)) < 1_000_000
    # 2026: o limite da LC 210/2024 deixa o montante abaixo de 2% da RCL de 2024
    assert 0.018 < config.percentual_rcl_individual(2026) < 0.02
    assert config.cota_individual(2026, "senado") == 74_011_755
    # antes de 2023 a cota era igual para deputado e senador
    assert all(config.COTA_INDIVIDUAL[a].por_deputado == config.COTA_INDIVIDUAL[a].por_senador for a in range(2015, 2022))
    with pytest.raises(ValueError):
        config.cota_individual(2023, "camara")
    assert round(config.cota_individual(2023, "camara", permitir_nao_verificado=True) / 1e6, 1) == 32.1
