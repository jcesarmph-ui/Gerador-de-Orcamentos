"""Testes das linhas do orçamento (estoque e clientes fictícios)."""

import pytest

from orcamentos.dados.estoque import LinhaEstoque
from orcamentos.regras.lotes import indexar_por_lote
from orcamentos.regras.numeros import dinheiro, ler_numero, numero, percentual
from orcamentos.regras.orcamento import (
    ESCOLHER,
    NAO_ENCONTRADO,
    OK,
    VAZIO,
    ItemPedido,
    calcular_linha,
    resumir,
)


def linha(lote, largura=100, disp=500, preco=2.0, icms=0):
    return LinhaEstoque(
        "LOT", None, lote, 1.0, largura, 0, disp, "", 0, "X", preco, icms, 0, "A", "F")


@pytest.fixture
def indice():
    return indexar_por_lote(
        [linha("MG-1"), linha("MG-2", 50), linha("MG-2", 80), linha("MG-3", icms=12)])


def test_linha_vazia(indice):
    assert calcular_linha(indice, ItemPedido(), 0.3).estado == VAZIO


def test_lote_inexistente(indice):
    assert calcular_linha(indice, ItemPedido("XX"), 0.3).estado == NAO_ENCONTRADO


def test_lote_repetido_pede_escolha(indice):
    r = calcular_linha(indice, ItemPedido("MG-2"), 0.3)
    assert r.estado == ESCOLHER and len(r.candidatas) == 2


def test_preco_antes_da_negociacao(indice):
    r = calcular_linha(indice, ItemPedido("mg-1", kg=100), 0.30)
    assert r.estado == OK
    assert r.preco.custo == pytest.approx(2.0)
    assert r.preco.piso == pytest.approx(2.6)
    assert r.preco.inicial == pytest.approx(2.0 * 1.30 * 1.03)
    assert r.total == pytest.approx(100 * 2.0 * 1.30 * 1.03) and not r.abaixo_do_piso


def test_negociado_abaixo_do_piso_e_total(indice):
    r = calcular_linha(indice, ItemPedido("MG-1", kg=100, negociado=2.5), 0.30)
    assert r.abaixo_do_piso and r.total == pytest.approx(250)


def test_sem_margem_ainda_mostra_o_custo(indice):
    r = calcular_linha(indice, ItemPedido("MG-3", kg=10), None)
    assert r.preco is None and r.custo == pytest.approx(2.0 * 0.88 * 0.9075)


def test_pedido_maior_que_o_estoque_avisa(indice):
    r = calcular_linha(indice, ItemPedido("MG-1", kg=900), 0.3)
    assert "no estoque" in r.mensagem
    assert not calcular_linha(indice, ItemPedido("MG-1", kg=500.4), 0.3).mensagem


def test_resumo(indice):
    itens = [ItemPedido("MG-1", kg=100, negociado=2.5), ItemPedido("MG-2", kg=10), ItemPedido("")]
    res = resumir([(i, calcular_linha(indice, i, 0.3)) for i in itens])
    assert (res.kg, res.total, res.abaixo_do_piso, res.precisam_largura) == (110, 250, 1, 1)


@pytest.mark.parametrize("txt,esperado", [
    ("1,32", 1.32), ("1.234,56", 1234.56), ("1.060", 1060.0), ("74.4", 74.4),
    ("R$ 2,50", 2.5), ("28,65%", 28.65), ("", None), ("abc", None), (None, None)])
def test_ler_numero(txt, esperado):
    assert ler_numero(txt) == esperado


def test_formatos():
    assert numero(1234.5, 2) == "1.234,50" and dinheiro(1350) == "R$ 1.350,00"
    assert percentual(0.2866) == "28,7%"
