"""Escolha da linha do estoque para um lote.

O mesmo lote pode aparecer em várias linhas: a bobina-mãe (LOT) e as sobras de corte (ORD),
cada uma com uma largura. Regra decidida pelo usuário (2026-12-07):
  1) usa a linha com a LARGURA digitada na entrada;
  2) se sobrar mais de uma, usa a MENOR cuja disponibilidade cobre o kg pedido;
     se nenhuma cobrir, usa a de MAIOR disponibilidade;
  3) sem largura (e com mais de uma linha), não escolhe: devolve as candidatas
     para o usuário decidir na tela.
Nunca soma linhas.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field

from orcamentos.dados.estoque import LinhaEstoque, normalizar

TOLERANCIA_LARGURA = 0.01  # mm


@dataclass(frozen=True)
class Escolha:
    linha: LinhaEstoque | None  # None = não deu para decidir sozinho
    candidatas: list[LinhaEstoque] = field(default_factory=list)
    motivo: str = ""  # texto curto para mostrar ao usuário quando linha é None


def indexar_por_lote(linhas: Iterable[LinhaEstoque]) -> dict[str, list[LinhaEstoque]]:
    """Agrupa as linhas pelo código do lote (sem ligar para maiúsculas/espaços)."""
    indice: dict[str, list[LinhaEstoque]] = defaultdict(list)
    for linha in linhas:
        indice[normalizar(linha.lote)].append(linha)
    return dict(indice)


def escolher_linha(
    indice: dict[str, list[LinhaEstoque]],
    lote: str,
    largura: float | None = None,
    kg_pedido: float | None = None,
) -> Escolha:
    todas = indice.get(normalizar(lote), [])
    if not todas:
        return Escolha(None, [], "Lote não encontrado no estoque.")

    if largura is None:
        if len(todas) == 1:
            return Escolha(todas[0], todas)
        return Escolha(None, todas, "Este lote tem mais de uma linha: informe a largura.")

    certas = [x for x in todas if abs(x.largura - largura) <= TOLERANCIA_LARGURA]
    if not certas:
        return Escolha(None, todas, "Nenhuma linha do lote tem essa largura.")
    if len(certas) == 1:
        return Escolha(certas[0], certas)

    if kg_pedido is not None:
        cobrem = [x for x in certas if x.disponivel >= kg_pedido]
        if cobrem:
            return Escolha(min(cobrem, key=lambda x: x.disponivel), certas)
    return Escolha(max(certas, key=lambda x: x.disponivel), certas)
