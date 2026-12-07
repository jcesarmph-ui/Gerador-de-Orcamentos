"""Cálculo do preço de venda da matéria-prima (decisões do usuário, 2026-12-07).

  custo        = preço unitário do estoque × fator do ICMS de entrada
  piso         = custo × (1 + margem do cliente)             (menor preço sem aviso)
  preço inicial= custo × (1 + margem + 10% DA margem)        (a folga de desconto do vendedor)
  preço negociado = digitado pelo vendedor; abaixo do piso => aviso amarelo, mas segue.

Frete, serviço e condição de pagamento entram só depois do fechamento (etapa futura).
Não há ICMS no preço de venda. O IPI não entra no custo (igual à planilha antiga).
"""

from __future__ import annotations

from dataclasses import dataclass

PIS_COFINS = 0.0925
FOLGA_DESCONTO = 0.10  # 10% da margem do cliente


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
    piso: float  # R$/kg: custo × (1 + margem do cliente)
    inicial: float  # R$/kg: custo × (1 + margem com folga)
    negociado: float | None
    margem_real: float | None  # do preço negociado, sobre o custo
    abaixo_do_piso: bool


def calcular_item(
    preco_unit: float, icms_pct: float, margem_cliente: float, negociado: float | None = None
) -> PrecoItem:
    custo = custo_unitario(preco_unit, icms_pct)
    piso = custo * (1 + margem_cliente)
    inicial = custo * (1 + margem_com_folga(margem_cliente))
    if negociado is None or custo <= 0:
        return PrecoItem(custo, piso, inicial, negociado, None, False)
    return PrecoItem(custo, piso, inicial, negociado, negociado / custo - 1,
                     negociado < piso - 1e-9)
