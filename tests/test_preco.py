"""Testes do cálculo de preço (valores conferidos com a planilha antiga)."""

import pytest

from orcamentos.regras.preco import calcular_item, fator_icms, margem_com_folga


@pytest.mark.parametrize("icms,fator", [(0, 1.0), (4, 0.8712), (12, 0.7986), (18, 0.7442)])
def test_fator_icms_confere_com_a_tabela_antiga(icms, fator):
    assert fator_icms(icms) == pytest.approx(fator, abs=1e-4)


def test_aliquotas_que_a_planilha_antiga_nao_cobria():
    assert fator_icms(7) == pytest.approx(0.93 * 0.9075)
    assert fator_icms(20) == pytest.approx(0.80 * 0.9075)


def test_folga_e_10_por_cento_da_margem():
    assert margem_com_folga(0.30) == pytest.approx(0.33)
    assert margem_com_folga(-0.20) == pytest.approx(-0.18)


def test_exemplo_mg_8537_mercadaco():
    r = calcular_item(1.00, 0, 0.2865452031472219)
    assert r.custo == pytest.approx(1.0)
    assert r.piso == pytest.approx(1.2865, abs=1e-4)
    assert r.inicial == pytest.approx(1.3152, abs=1e-4)


def test_custo_com_icms_12():
    assert calcular_item(5.0, 12, 0.2).custo == pytest.approx(5.0 * 0.7986, abs=1e-3)


def test_negociado_abaixo_do_piso_avisa_mas_calcula():
    r = calcular_item(1.00, 0, 0.30, negociado=1.25)
    assert r.abaixo_do_piso and r.margem_real == pytest.approx(0.25)


def test_negociado_no_piso_ou_acima_nao_avisa():
    assert not calcular_item(1.00, 0, 0.30, negociado=1.30).abaixo_do_piso
    assert not calcular_item(1.00, 0, 0.30, negociado=1.40).abaixo_do_piso


def test_sem_negociado_nao_tem_margem_real():
    r = calcular_item(1.00, 0, 0.30)
    assert r.margem_real is None and not r.abaixo_do_piso
