"""A janela em modo offscreen: do cliente ao preço calculado antes da negociação."""

import pytest
from PySide6.QtWidgets import QApplication

from orcamentos.dados.estoque import ler_estoque
from orcamentos.dados.margens import ler_margens
from orcamentos.dados.repositorio_margens import RepositorioMargens
from orcamentos.dados.repositorio_orcamentos import RepositorioOrcamentos
from orcamentos.interface.estilo import aplicar_tema
from orcamentos.interface.janela import (
    C_AVISO,
    C_CUSTO,
    C_DESC,
    C_INI,
    C_KG,
    C_LARG,
    C_LOTE,
    C_NEG,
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
    j = JanelaPrincipal(repo, RepositorioOrcamentos(tmp_path / "t.db"), tmp_path, "teste - pc")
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
    assert texto(janela, 0, C_INI) == "R$ 2,68"  # 2,00 × 1,30 × 1,03
    # como na planilha: o negociado já nasce igual ao preço inicial e o total acompanha
    assert texto(janela, 0, C_NEG) == "R$ 2,68" and texto(janela, 0, C_TOTAL) == "R$ 267,80"
    assert texto(janela, 0, C_DESC) == ""


def test_desconto_abate_do_negociado_e_do_total(janela):
    janela.definir_cliente("Cliente Teste")
    janela.preencher_linha(0, "MG-1", "", "100", "2")  # 2% da base de R$ 2,60
    assert texto(janela, 0, C_DESC) == "2,00%"
    assert texto(janela, 0, C_NEG) == "R$ 2,63"  # 2,678 − 2,60 × 0,02 = 2,626
    assert texto(janela, 0, C_TOTAL) == "R$ 262,60" and texto(janela, 0, C_AVISO) == ""


def test_desconto_acima_da_margem_de_negociacao_avisa(janela):
    janela.definir_cliente("Cliente Teste")
    janela.preencher_linha(0, "MG-1", "", "100", "5")  # o máximo é 3% (10% da margem de 30%)
    assert texto(janela, 0, C_AVISO) == "Abaixo do piso"
    assert texto(janela, 0, C_NEG) == "R$ 2,55" and texto(janela, 0, C_TOTAL) == "R$ 254,80"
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


# ---------------------------------------------------------------- salvar, abrir e capa
def test_salvar_sem_cliente_nao_salva_e_explica(janela):
    janela.preencher_linha(0, "MG-1", "", "100", "1")
    assert janela.salvar() is None
    assert "Escolha o cliente" in janela.retorno.texto()


def test_salvar_com_lote_pendente_nao_salva(janela):
    janela.definir_cliente("Cliente Teste")
    janela.preencher_linha(0, "MG-2", "", "50")  # lote repetido sem largura
    assert janela.salvar() is None and "resolva" in janela.retorno.texto()


def test_salvar_da_numero_e_guarda_a_foto_do_estoque(janela):
    janela.definir_cliente("Cliente Teste")
    janela.preencher_linha(0, "MG-1", "", "100", "1")
    salvo = janela.salvar()
    assert salvo.numero.startswith("001/") and "Salvo" in janela.retorno.texto()
    assert janela.lbl_numero.text() == salvo.numero
    assert salvo.itens[0].custo == 2.0 and salvo.itens[0].piso == pytest.approx(2.6)
    segundo = janela.salvar()  # salvar de novo atualiza o mesmo, não cria outro número
    assert segundo.numero == salvo.numero and segundo.versao == 2


def test_abrir_devolve_o_que_foi_salvo(janela):
    janela.definir_cliente("Cliente Teste")
    janela.solicitante.setText("Beto")
    janela.preencher_linha(0, "MG-2", "80", "50", "1")
    salvo = janela.salvar()
    janela.orc = None
    janela.solicitante.setText("")
    janela.preencher_linha(0, "", "", "")
    janela.carregar_orcamento(salvo)
    assert janela.solicitante.text() == "Beto"
    assert texto(janela, 0, C_LOTE) == "MG-2" and texto(janela, 0, C_LARG) == "80"
    assert texto(janela, 0, C_DESC) == "1,00%"  # o desconto volta do preço negociado salvo


def test_pdf_sem_cliente_nao_tem_preco(janela):
    janela.preencher_linha(0, "MG-1", "", "100")  # sem cliente: sem margem, sem preço
    janela.imprimir_capa()
    assert "Sem PDF" in janela.retorno.texto()


def test_pdf_exige_aprovador_quando_abaixo_do_piso(janela):
    janela.definir_cliente("Cliente Teste")
    janela.preencher_linha(0, "MG-1", "", "100", "5")  # piso é 2,60
    janela.imprimir_capa()
    assert "Aprovado por" in janela.retorno.texto()


def test_pdf_gera_o_arquivo(janela, tmp_path, monkeypatch):
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QFileDialog

    destino = tmp_path / "capa.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(destino), ""))
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda *_: True)
    janela.definir_cliente("Cliente Teste")
    janela.local.setCurrentIndex(3)
    janela.preencher_linha(0, "MG-1", "", "100", "1")
    janela.imprimir_capa()
    assert destino.read_bytes().startswith(b"%PDF") and "PDF gerado" in janela.retorno.texto()


def test_colunas_do_estoque_preenchem_sozinhas(janela):
    from orcamentos.interface.janela import C_CLASS, C_COMP, C_DUR, C_ESP

    janela.preencher_linha(0, "MG-1", "", "100")
    # a planilha fictícia só tem espessura e classificação (comprimento e dureza ficam vazios)
    assert texto(janela, 0, C_ESP) == "1,5" and texto(janela, 0, C_CLASS) == "1006"
    assert texto(janela, 0, C_COMP) == "" and texto(janela, 0, C_DUR) == ""
    janela.preencher_linha(0, "", "", "")
    assert not any(texto(janela, 0, c) for c in (C_ESP, C_COMP, C_DUR, C_CLASS))


def test_desfazer_e_refazer(janela):
    assert not janela.btn_desfazer.isEnabled()
    janela.preencher_linha(0, "MG-1", "", "100")
    janela.preencher_linha(0, "MG-1", "", "250")
    assert texto(janela, 0, C_KG) == "250"
    janela.desfazer()
    assert texto(janela, 0, C_KG) == "100" and texto(janela, 0, C_CUSTO) == "R$ 2,00"
    janela.desfazer()
    assert texto(janela, 0, C_LOTE) == "" and not janela.btn_desfazer.isEnabled()
    assert janela.btn_refazer.isEnabled()
    janela.refazer()
    janela.refazer()
    assert texto(janela, 0, C_KG) == "250" and not janela.btn_refazer.isEnabled()
