"""A janela em modo offscreen: do cliente ao preço calculado antes da negociação."""

import pytest
from PySide6.QtWidgets import QApplication

from orcamentos.dados.estoque import ler_estoque
from orcamentos.dados.margens import ler_margens
from orcamentos.dados.repositorio_margens import RepositorioMargens
from orcamentos.interface.estilo import aplicar_tema
from orcamentos.interface.janela import (
    C_AVISO,
    C_CUSTO,
    C_INI,
    C_KG,
    C_MARG,
    C_PISO,
    C_TOTAL,
    JanelaPrincipal,
)


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def janela(app, tmp_path, arquivo_estoque, arquivo_margens):
    repo = RepositorioMargens(tmp_path / "t.db")
    repo.importar(ler_margens(arquivo_margens), "teste")
    aplicar_tema("escuro")
    j = JanelaPrincipal(repo, tmp_path, "teste - pc")
    j.carregar_estoque(arquivo_estoque)
    return j


def texto(j, r, c):
    return j.tabela.item(r, c).text()


def test_estoque_ficticio_le_sem_a_linha_lixo(arquivo_estoque):
    assert len(ler_estoque(arquivo_estoque)) == 3


def test_sem_cliente_mostra_so_o_custo_e_avisa(janela):
    janela.preencher_linha(0, "MG-1", "", "100")
    assert texto(janela, 0, C_CUSTO) == "R$ 2,00" and texto(janela, 0, C_PISO) == ""
    assert "Escolha o cliente" in janela.faixa.text()


def test_preco_calculado_antes_da_negociacao(janela):
    janela.definir_cliente("Cliente Teste")
    janela.preencher_linha(0, "mg-1", "", "100")
    assert texto(janela, 0, C_PISO) == "R$ 2,60"  # 2,00 × 1,30
    assert texto(janela, 0, C_INI) == "R$ 2,66"  # 2,00 × 1,33
    assert texto(janela, 0, C_TOTAL) == ""


def test_negociado_abaixo_do_piso_avisa_e_calcula_total(janela):
    janela.definir_cliente("Cliente Teste")
    janela.preencher_linha(0, "MG-1", "", "100", "2,50")
    assert texto(janela, 0, C_AVISO) == "Abaixo do piso"
    assert texto(janela, 0, C_MARG) == "25,0%" and texto(janela, 0, C_TOTAL) == "R$ 250,00"
    assert "abaixo do piso" in janela.faixa.text()


def test_lote_repetido_pede_largura_e_resolve_com_ela(janela):
    janela.definir_cliente("Cliente Teste")
    janela.preencher_linha(0, "MG-2", "", "50")
    assert "largura" in texto(janela, 0, C_AVISO)
    janela.preencher_linha(0, "MG-2", "80", "50")
    assert texto(janela, 0, C_AVISO) == "" and texto(janela, 0, C_CUSTO) == "R$ 3,99"


def test_digitado_vira_formato_brasileiro(janela):
    janela.preencher_linha(0, "MG-1", "", "1060")
    assert texto(janela, 0, C_KG) == "1.060"


def test_pedido_quase_igual_ao_estoque_nao_avisa(janela):
    janela.definir_cliente("Cliente Teste")
    janela.preencher_linha(0, "MG-1", "", "1000,2")
    assert texto(janela, 0, C_AVISO) == ""
