"""Testes da regra de escolha da linha do lote (dados fictícios)."""

from orcamentos.dados.estoque import LinhaEstoque
from orcamentos.regras.lotes import escolher_linha, indexar_por_lote


def linha(lote, largura, disponivel, origem="ORD"):
    return LinhaEstoque(
        origem=origem, data=None, lote=lote, espessura=1.0, largura=largura, comprimento=0,
        disponivel=disponivel, acabamento="", dureza=0, classificacao="X", preco=2.0,
        icms=0, ipi=0, local="A-1", fornecedor="Forn",
    )


def indice():
    return indexar_por_lote([
        linha("MG-1", 1200, 5000, "LOT"),
        linha("MG-1", 74.4, 158),
        linha("MG-1", 74.4, 557),
        linha("MG-1", 74.4, 90),
        linha("MG-2", 300, 100, "LOT"),
    ])


def test_lote_inexistente():
    r = escolher_linha(indice(), "MG-99")
    assert r.linha is None and "não encontrado" in r.motivo


def test_lote_com_uma_linha_nao_precisa_de_largura():
    assert escolher_linha(indice(), "mg-2").linha.largura == 300


def test_lote_repetido_sem_largura_pede_escolha():
    r = escolher_linha(indice(), "MG-1")
    assert r.linha is None and len(r.candidatas) == 4


def test_largura_unica_escolhe_a_linha():
    assert escolher_linha(indice(), "MG-1", largura=1200).linha.origem == "LOT"


def test_largura_inexistente():
    r = escolher_linha(indice(), "MG-1", largura=50)
    assert r.linha is None and "largura" in r.motivo


def test_mesma_largura_pega_a_menor_que_cobre_o_pedido():
    assert escolher_linha(indice(), "MG-1", 74.4, kg_pedido=100).linha.disponivel == 158


def test_mesma_largura_nenhuma_cobre_pega_a_maior():
    assert escolher_linha(indice(), "MG-1", 74.4, kg_pedido=900).linha.disponivel == 557


def test_mesma_largura_sem_kg_pega_a_maior():
    assert escolher_linha(indice(), "MG-1", 74.4).linha.disponivel == 557
