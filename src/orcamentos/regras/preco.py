"""Cálculo do preço de venda da matéria-prima (igual à aba Critérios da planilha, 2026-12-08).

  custo         = preço unitário do estoque × fator do ICMS de entrada
  base          = custo × (1 + margem do cliente)
  piso_bruto    = (base + frete R$/kg) × fator da condição de pagamento
  margem de negociação = 10% da margem do cliente (folga de desconto do vendedor)
  preço inicial = piso_bruto × (1 + margem de negociação)
  desconto      = (preço inicial − preço negociado) ÷ base 
  piso          = preço inicial − base × margem de negociação  (desconto máximo)
  preço negociado = digitado pelo vendedor; abaixo do piso (desconto acima do permitido)
                    => aviso amarelo, mas segue.

Sem frete e à vista, o piso é igual a custo × (1 + margem). Não há ICMS no preço de venda.
O IPI não entra no custo. Serviço e tabela de quantidade ficam de fora (a planilha não os usa).
"""

from __future__ import annotations

from dataclasses import dataclass

PIS_COFINS = 0.0925
FOLGA_DESCONTO = 0.10  # 10% da margem do cliente
TOLERANCIA = 0.005  # meio centavo por kg: arredondar o preço não vira aviso

# Tabelas da aba Critérios (frete em R$/kg; fator da condição de pagamento).
FRETES = {
    "0 - Sem Frete": 0.0, "1 - ABC Paulista": 0.006, "2 - Região Metropolitana": 0.008,
    "3 - Interior / Litoral": 0.010, "4 - Outro Estado": 0.012,
}
PRAZOS = {
    "À vista": 1.0, "15 dias": 1.002, "28 dias": 1.005, "60 dias": 1.010,
    "90 dias": 1.015, "120 dias": 1.020,
}


def frete_por_kg(local: str) -> float:
    return FRETES.get(local, 0.0)  # local ainda não escolhido = sem frete


def fator_prazo(condicao: str) -> float:
    return PRAZOS.get(condicao, 1.0)


def fator_icms(icms_pct: float) -> float:
    """ICMS 0% -> 1,0 (sem abater PIS/COFINS). Acima de 0: (1 - ICMS) × (1 - 9,25%)."""
    if icms_pct <= 0:
        return 1.0
    return (1 - icms_pct / 100) * (1 - PIS_COFINS)


def custo_unitario(preco_unit: float, icms_pct: float) -> float:
    return preco_unit * fator_icms(icms_pct)


def margem_com_folga(margem: float) -> float:
    """Margem + 10% da margem (usa o valor absoluto, para margem negativa também dar folga)."""
    return margem + FOLGA_DESCONTO * abs(margem)


@dataclass(frozen=True)
class PrecoItem:
    custo: float  # R$/kg
    piso: float  # R$/kg: menor preço sem aviso (desconto máximo aplicado)
    inicial: float  # R$/kg: preço inicial, sem desconto
    negociado: float | None
    margem_real: float | None  # do preço negociado, sobre o custo
    abaixo_do_piso: bool
    desconto: float | None = None  # do preço negociado, sobre a base (custo + margem)
    desconto_maximo: float = 0.0  # = margem de negociação


def calcular_item(
    preco_unit: float, icms_pct: float, margem_cliente: float, negociado: float | None = None,
    frete: float = 0.0, fator_pagamento: float = 1.0,
) -> PrecoItem:
    custo = custo_unitario(preco_unit, icms_pct)
    base = custo * (1 + margem_cliente)
    folga = FOLGA_DESCONTO * abs(margem_cliente)
    inicial = (base + frete) * fator_pagamento * (1 + folga)
    piso = inicial - base * folga
    if negociado is None or custo <= 0:
        return PrecoItem(custo, piso, inicial, negociado, None, False, None, folga)
    desconto = (inicial - negociado) / base if base else None
    return PrecoItem(custo, piso, inicial, negociado, negociado / custo - 1,
                     negociado < piso - TOLERANCIA, desconto, folga)
