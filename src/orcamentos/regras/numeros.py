"""Números do jeito brasileiro: o que a pessoa digita e como o programa mostra."""

from __future__ import annotations

import re

_MILHAR = re.compile(r"^\d{1,3}(\.\d{3})+$")


def ler_numero(texto: str | None) -> float | None:
    """'1.234,56' -> 1234.56; '1,32' -> 1.32; '1.060' -> 1060; '74.4' -> 74.4; lixo -> None."""
    t = (texto or "").strip().replace("R$", "").replace("%", "").replace(" ", "")
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif _MILHAR.match(t):
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def numero(valor: float, casas: int = 0) -> str:
    """1234.5 -> '1.234,50' (casas=2)."""
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def dinheiro(valor: float) -> str:
    """Sempre com centavos e ponto no milhar: 'R$ 1.350,00'."""
    return "R$ " + numero(valor, 2)


def percentual(valor: float, casas: int = 1) -> str:
    """0.2865 -> '28,7%'."""
    return numero(valor * 100, casas) + "%"
