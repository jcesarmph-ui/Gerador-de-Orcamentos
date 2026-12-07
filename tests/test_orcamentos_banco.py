"""Testes do banco de orçamentos e do backup (dados fictícios)."""

from datetime import date

import pytest

from orcamentos.dados.backup import backup_do_dia
from orcamentos.dados.repositorio_orcamentos import (
    LIXEIRA,
    ConflitoOrcamento,
    ItemSalvo,
    OrcamentoInvalido,
    OrcamentoSalvo,
    RepositorioOrcamentos,
)


@pytest.fixture
def repo(tmp_path):
    return RepositorioOrcamentos(tmp_path / "t.db")


def novo(cliente="Cliente A", kg=100, neg=3.0):
    return OrcamentoSalvo(cliente, [ItemSalvo("MG-1", kg, neg, espessura=1.5, largura=500,
                                              acabamento="FF", classificacao="1006", custo=2.0)])


def test_numero_sequencial_do_ano(repo):
    a, b = repo.salvar(novo(), "ana"), repo.salvar(novo(), "ana")
    assert a.numero.startswith("001/") and b.numero.startswith("002/")


def test_guarda_a_foto_do_item_e_o_total(repo):
    o = repo.salvar(novo(kg=100, neg=3.5), "ana")
    assert o.total == 350 and o.itens[0].acabamento == "FF" and o.itens[0].custo == 2.0


def test_atualizar_sobe_a_versao_e_guarda_quem(repo):
    o = repo.salvar(novo(), "ana")
    o.solicitante = "Beto"
    o2 = repo.salvar(o, "bia")
    assert (o2.versao, o2.alterado_por, o2.solicitante, o2.numero) == (2, "bia", "Beto", o.numero)


def test_conflito_quando_outro_salvou_antes(repo):
    o = repo.salvar(novo(), "ana")
    mesma = repo.obter(o.id)
    repo.salvar(o, "ana")  # ana salva primeiro (versão 2)
    with pytest.raises(ConflitoOrcamento) as e:
        repo.salvar(mesma, "bia")  # bia ainda via a versão 1
    assert e.value.atual.alterado_por == "ana"


def test_sem_cliente_ou_sem_lote_nao_salva(repo):
    with pytest.raises(OrcamentoInvalido):
        repo.salvar(OrcamentoSalvo("", [ItemSalvo("MG-1", 1, 1)]), "ana")
    with pytest.raises(OrcamentoInvalido):
        repo.salvar(OrcamentoSalvo("A", []), "ana")


def test_lixeira_e_restaurar_sem_perder_nada(repo):
    o = repo.salvar(novo(), "ana")
    repo.mudar_estado(o.id, o.versao, LIXEIRA, "ana")
    assert repo.listar() == [] and len(repo.listar(LIXEIRA)) == 1
    o = repo.obter(o.id)
    repo.mudar_estado(o.id, o.versao, "ativo", "ana")
    assert len(repo.listar()) == 1


def test_busca_por_cliente_ou_numero(repo):
    repo.salvar(novo("Aço Forte"), "ana")
    repo.salvar(novo("Metais Beta"), "ana")
    assert [o.cliente for o in repo.listar(busca="beta")] == ["Metais Beta"]
    assert len(repo.listar(busca="002")) == 1


def test_backup_uma_vez_por_dia_e_guarda_so_as_ultimas(tmp_path, repo):
    banco = tmp_path / "t.db"
    pasta = tmp_path / "backup"
    assert backup_do_dia(banco, pasta, hoje=date(2026, 12, 1)) is not None
    assert backup_do_dia(banco, pasta, hoje=date(2026, 12, 1)) is None  # já tem o de hoje
    for d in range(2, 6):
        backup_do_dia(banco, pasta, guardar=3, hoje=date(2026, 12, d))
    assert [p.name for p in sorted(pasta.glob("*.db"))] == [
        "t-2026-12-03.db", "t-2026-12-04.db", "t-2026-12-05.db"]
