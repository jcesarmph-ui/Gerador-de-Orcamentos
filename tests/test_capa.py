"""A capa mostra só o que o cliente pode ver e vira um PDF de verdade."""

import pytest
from PySide6.QtWidgets import QApplication

from orcamentos.dados.repositorio_orcamentos import ItemSalvo, OrcamentoSalvo
from orcamentos.interface.capa import gerar_pdf, html_capa


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def orcamento():
    return OrcamentoSalvo(
        "Cliente A", [ItemSalvo("MG-1", 100, 3.5, espessura=1.5, largura=500, acabamento="FF",
                                classificacao="1006", custo=2.0, piso=2.6, inicial=2.66)],
        numero="001/26", criado_em="2026-12-07T10:00:00", margem_cliente=0.30,
        condicao_pagamento="À vista", local_entrega="3 - Interior / Litoral",
        aprovado_por="Dona Maria")


def test_capa_mostra_o_que_o_cliente_precisa():
    h = html_capa(orcamento())
    for esperado in ("001/26", "Cliente A", "MG-1", "R$ 3,50", "R$ 350,00", "07/12/2026",
                     "À vista", "Dona Maria"):
        assert esperado in h


def test_capa_nunca_mostra_custo_margem_ou_piso():
    h = html_capa(orcamento()).lower()
    for proibido in ("custo", "margem", "piso", "fornecedor", "2,60", "2,66", "30,0%"):
        assert proibido not in h


def test_gera_pdf(app, tmp_path):
    destino = tmp_path / "capa.pdf"
    gerar_pdf(orcamento(), destino)
    dados = destino.read_bytes()
    assert dados.startswith(b"%PDF") and len(dados) > 2000
