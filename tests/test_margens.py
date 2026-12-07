"""Testes das margens por cliente (dados fictícios, banco temporário)."""

import pytest
from openpyxl import Workbook

from orcamentos.dados.margens import MargemPlanilha, ler_margens
from orcamentos.dados.repositorio_margens import (
    ConflitoDeEdicao,
    MargemInvalida,
    RepositorioMargens,
)


@pytest.fixture
def repo(tmp_path):
    return RepositorioMargens(tmp_path / "t.db")


def test_ler_planilha_de_margem(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Tabela"
    ws.append(["Cliente", "Maio", "Total margem", "Total kg"])
    ws.append(["Aço Forte", 0.1, 0.25, 1000])
    ws.append([None, None, None, None])
    ws.append(["Sem margem", None, None, 5])
    arq = tmp_path / "m.xlsx"
    wb.save(arq)
    assert ler_margens(arq) == [MargemPlanilha("Aço Forte", 0.25, 1000.0)]


def test_cliente_nao_cadastrado_devolve_none(repo):
    assert repo.obter("Ninguém") is None


def test_importar_e_buscar_sem_ligar_para_acento_e_maiuscula(repo):
    r = repo.importar([MargemPlanilha("Serralgodão", 0.21, 100)], "ana - pc1")
    assert (r.novos, r.atualizados, r.mantidos_manuais) == (1, 0, 0)
    assert repo.obter("SERRALGODAO").margem == 0.21


def test_reimportar_atualiza_o_que_mudou(repo):
    repo.importar([MargemPlanilha("A", 0.2, 10)], "x")
    r = repo.importar([MargemPlanilha("A", 0.3, 20)], "x")
    assert r.atualizados == 1 and repo.obter("A").versao == 2


def test_reimportar_nao_apaga_ajuste_manual(repo):
    repo.importar([MargemPlanilha("A", 0.2, 10)], "x")
    m = repo.obter("A")
    repo.salvar("A", 0.5, m.versao, "ana")
    r = repo.importar([MargemPlanilha("A", 0.3, 99)], "x")
    assert r.mantidos_manuais == 1
    assert repo.obter("A").margem == 0.5 and repo.obter("A").origem == "manual"


def test_salvar_guarda_quem_e_incrementa_versao(repo):
    repo.importar([MargemPlanilha("A", 0.2, 10)], "x")
    m = repo.salvar("A", 0.4, 1, "ana - pc1")
    assert (m.versao, m.alterado_por, m.margem) == (2, "ana - pc1", 0.4)


def test_conflito_quando_outra_pessoa_salvou_antes(repo):
    repo.importar([MargemPlanilha("A", 0.2, 10)], "x")
    repo.salvar("A", 0.4, 1, "ana")  # ana salva primeiro
    with pytest.raises(ConflitoDeEdicao) as e:  # bia ainda via a versão 1
        repo.salvar("A", 0.6, 1, "bia")
    assert e.value.atual.alterado_por == "ana"
    assert repo.obter("A").margem == 0.4  # nada foi gravado por cima


def test_cliente_novo_pedido_na_hora(repo):
    m = repo.salvar("Cliente Novo", 0.3, None, "ana")
    assert m.versao == 1 and m.origem == "manual"


def test_margem_invalida(repo):
    with pytest.raises(MargemInvalida):
        repo.salvar("A", -1.0, None, "ana")
