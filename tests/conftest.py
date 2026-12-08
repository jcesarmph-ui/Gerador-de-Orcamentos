"""Peças de teste: estoque e margens fictícios (nada da empresa entra no Git)."""

import os

import pytest
from openpyxl import Workbook

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

CABECALHO = [
    "Ori.", "Dt. Emissão", "Núm. Lote", "Liber./Util.", "Cód.Ref.", "Espessura (mm)",
    "Largura (mm)", "Compr./B.Maior (mm)", "Entrada", "Reserva/OF (T)", "Baixa/Saída (R)",
    "Disponibilidade", "Saldo (R)", "Res. Tração", "Lim. Escoam.", "Along.%(Lo 50)",
    "Along.%(Lo 80)", "Acabamento de Superfície", "Dureza (HRB)", "Classificação",
    "Preço Unit.", "%ICMS", "%IPI", "Núm. Int.", "T. Corte", "Local", "Nome Fantasia",
]


def _linha(origem, lote, larg, disp, preco, icms=0):
    v = [None] * len(CABECALHO)
    for nome, valor in (("Ori.", origem), ("Núm. Lote", lote), ("Largura (mm)", larg),
                        ("Espessura (mm)", 1.5), ("Disponibilidade", disp), ("Preço Unit.", preco),
                        ("%ICMS", icms), ("%IPI", 0), ("Acabamento de Superfície", "FF"),
                        ("Classificação", "1006"), ("Local", "A-1"), ("Nome Fantasia", "Forn")):
        v[CABECALHO.index(nome)] = valor
    return v


@pytest.fixture
def arquivo_estoque(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Estoque"
    ws.append(CABECALHO)
    ws.append(_linha("LOT", "MG-1", 500, 1000, 2.0))
    ws.append(_linha("LOT", "MG-2", 300, 800, 5.0, icms=12))
    ws.append(_linha("ORD", "MG-2", 80, 100, 5.0, icms=12))
    ws.append([None, None, 1, 2, 3])  # linha-lixo de índices no fim, como no ERP
    arq = tmp_path / "estoque.xlsx"
    wb.save(arq)
    return arq


@pytest.fixture
def arquivo_margens(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Tabela"
    ws.append(["Cliente", "Total margem", "Total kg"])
    ws.append(["Cliente Teste", 0.30, 5000])
    arq = tmp_path / "margens.xlsx"
    wb.save(arq)
    return arq


@pytest.fixture(autouse=True)
def _preferencias_isoladas(tmp_path, monkeypatch):
    """Os testes nunca mexem nas preferências reais do Windows (tema, último estoque)."""
    from PySide6.QtCore import QSettings

    from orcamentos.interface import preferencias

    monkeypatch.setattr(
        preferencias, "_config",
        lambda: QSettings(str(tmp_path / "prefs.ini"), QSettings.IniFormat))
