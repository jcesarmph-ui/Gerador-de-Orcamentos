"""Calcula as linhas de um orçamento: acha o lote, escolhe a linha do estoque e dá o preço.

É a regra de negócio da tela: recebe o que a pessoa digitou (lote, largura, kg, preço negociado)
e devolve tudo o que a tela mostra. Não conhece janela nenhuma.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from orcamentos.dados.estoque import LinhaEstoque
from orcamentos.regras.lotes import escolher_linha
from orcamentos.regras.preco import PrecoItem, calcular_item, custo_unitario


@dataclass(frozen=True)
class ItemPedido:
    lote: str = ""
    largura: float | None = None
    kg: float | None = None
    negociado: float | None = None  # R$/kg fixo (uso interno/testes); a tela usa o desconto
    desconto: float | None = None  # fração da base (custo + margem), digitada pelo vendedor


TOLERANCIA_KG = 0.5  # pedir 95 kg de um lote com 94,992 kg não é erro

VAZIO, NAO_ENCONTRADO, ESCOLHER, OK = "vazio", "nao_encontrado", "escolher", "ok"


@dataclass(frozen=True)
class ResultadoItem:
    estado: str
    mensagem: str = ""
    linha: LinhaEstoque | None = None
    candidatas: list[LinhaEstoque] = field(default_factory=list)
    custo: float | None = None
    preco: PrecoItem | None = None  # None enquanto o cliente não tem margem
    total: float | None = None  # kg × negociado

    @property
    def abaixo_do_piso(self) -> bool:
        return bool(self.preco and self.preco.abaixo_do_piso)


def calcular_linha(indice, item: ItemPedido, margem_cliente: float | None,
                   frete: float = 0.0, fator_pagamento: float = 1.0) -> ResultadoItem:
    if not item.lote.strip():
        return ResultadoItem(VAZIO)
    escolha = escolher_linha(indice, item.lote, item.largura, item.kg)
    if escolha.linha is None:
        estado = NAO_ENCONTRADO if not escolha.candidatas else ESCOLHER
        return ResultadoItem(estado, escolha.motivo, None, escolha.candidatas)
    x = escolha.linha
    aviso = ""
    if item.kg is not None and item.kg > x.disponivel + TOLERANCIA_KG:
        aviso = f"Só há {x.disponivel:g} kg no estoque."
    if margem_cliente is None:
        return ResultadoItem(OK, aviso, x, escolha.candidatas, custo_unitario(x.preco, x.icms))
    # Como na planilha: o negociado nasce igual ao preço inicial (+ margem negoc.) e o desconto
    # digitado abate dele: negociado = inicial − base × desconto.
    sem_desconto = calcular_item(x.preco, x.icms, margem_cliente, None, frete, fator_pagamento)
    negociado = item.negociado
    if negociado is None:
        base = sem_desconto.custo * (1 + margem_cliente)
        negociado = sem_desconto.inicial - base * (item.desconto or 0.0)
    preco = calcular_item(x.preco, x.icms, margem_cliente, negociado, frete, fator_pagamento)
    total = item.kg * negociado if item.kg and negociado else None
    return ResultadoItem(OK, aviso, x, escolha.candidatas, preco.custo, preco, total)


@dataclass(frozen=True)
class ResumoOrcamento:
    kg: float
    total: float
    abaixo_do_piso: int
    precisam_largura: int
    nao_encontrados: int


def resumir(resultados: list[tuple[ItemPedido, ResultadoItem]]) -> ResumoOrcamento:
    kg = sum(i.kg or 0 for i, r in resultados if r.estado != VAZIO)
    total = sum(r.total or 0 for _, r in resultados)
    return ResumoOrcamento(
        kg, total,
        sum(1 for _, r in resultados if r.abaixo_do_piso),
        sum(1 for _, r in resultados if r.estado == ESCOLHER),
        sum(1 for _, r in resultados if r.estado == NAO_ENCONTRADO),
    )
