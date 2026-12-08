"""Testes do cálculo de preço (valores conferidos com a planilha antiga)."""

import pytest

from orcamentos.regras.preco import (
    calcular_item,
    fator_icms,
    fator_prazo,
    frete_por_kg,
    margem_com_folga,
)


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
    assert r.inicial == pytest.approx(1.2865 * 1.02865, abs=1e-4)  # base × (1 + margem/10)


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


def test_confere_com_a_planilha_lunicorte():
    """Números da aba Critérios (cliente Lunicorte, margem 0,495662605…, sem frete, à vista)."""
    m = 0.495662605103296
    a = calcular_item(1.0, 0, m, negociado=1.4956121422102806)  # MG-8537, desconto 4,96%
    assert a.inicial == pytest.approx(1.569797007423404)
    assert a.negociado == pytest.approx(1.4956121422102806) and not a.abaixo_do_piso
    b = calcular_item(2.6, 0, m)  # MG-18475
    assert b.inicial == pytest.approx(4.081472219300851)
    assert b.piso == pytest.approx(2.6 * (1 + m))


def test_frete_e_prazo_entram_no_preco():
    r0 = calcular_item(1.0, 0, 0.30)
    r = calcular_item(1.0, 0, 0.30, frete=frete_por_kg("3 - Interior / Litoral"),
                      fator_pagamento=fator_prazo("60 dias"))
    assert r.inicial == pytest.approx((1.30 + 0.010) * 1.010 * 1.03)
    assert r.inicial > r0.inicial and r.piso > r0.piso
    assert frete_por_kg("") == 0.0 and fator_prazo("") == 1.0


def test_desconto_equivalente_e_limite_na_margem_de_negociacao():
    r = calcular_item(1.0, 0, 0.30, negociado=1.339 - 0.039)  # desconto de 0,039 = 3% da base
    assert r.desconto == pytest.approx(0.03) and r.desconto_maximo == pytest.approx(0.03)
    assert not r.abaixo_do_piso
    assert calcular_item(1.0, 0, 0.30, negociado=1.29).abaixo_do_piso  # desconto > margem de neg.
