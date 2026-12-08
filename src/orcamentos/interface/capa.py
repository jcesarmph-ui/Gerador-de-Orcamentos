"""Capa do orçamento em PDF (A4 horizontal), para entregar ao cliente.

Mostra só o que o cliente precisa ver. Nunca entram custo, margem, piso, fornecedor nem data de
entrada do material (regra do usuário, 2026-12-07).
"""

from __future__ import annotations

import html
from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import QMarginsF, QSizeF
from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument

from orcamentos.dados.repositorio_orcamentos import OrcamentoSalvo
from orcamentos.regras.numeros import dinheiro, numero


def _e(texto: str) -> str:
    return html.escape(texto or "")


def _medida(v: float) -> str:
    return numero(v, 3).rstrip("0").rstrip(",") if v else "—"


def emissao_de(orc: OrcamentoSalvo) -> date:
    try:
        return datetime.fromisoformat(orc.criado_em).date()
    except ValueError:
        return date.today()


def html_capa(orc: OrcamentoSalvo, logo: Path | None = None, teste: bool = False) -> str:
    linhas = ""
    for i in orc.itens:
        total = (i.kg or 0) * (i.negociado or 0)
        linhas += (
            f"<tr><td>{_e(i.lote)}</td><td>{_medida(i.espessura)} × {_medida(i.largura)}</td>"
            f"<td>{_e(i.acabamento)}</td><td>{_e(i.classificacao)}</td>"
            f"<td align='right'>{numero(i.kg or 0, 0)}</td>"
            f"<td align='right'>{dinheiro(i.negociado or 0)}</td>"
            f"<td align='right'>{dinheiro(total)}</td></tr>")
    aviso_teste = ("<br><b style='color:#c62828;'>VERSÃO DE TESTE — SEM VALOR</b>" if teste else "")
    img = f"<img src='{logo.as_posix()}' height='44'>" if logo and logo.is_file() else "<b>MG</b>"
    estilo_celula = "padding:5px; border-bottom:1px solid #cccccc;"
    return f"""
<html><body style="font-family:Arial; font-size:10pt; color:#111111;">
<table width="100%" cellspacing="0" cellpadding="0"><tr>
<td width="25%">{img}</td>
<td width="50%" align="center"><span style="font-size:17pt; font-weight:bold;">
ORÇAMENTO · VENDAS DE SOBRAS</span><br>Estado de São Paulo{aviso_teste}</td>
<td width="25%" align="right">Nº<br><span style="font-size:17pt; font-weight:bold;">
{_e(orc.numero)}</span><br>Data: {emissao_de(orc):%d/%m/%Y}</td></tr></table>
<hr style="border:2px solid #111111;">
<table width="100%" cellspacing="0" cellpadding="3">
<tr><td width="50%"><span style="color:#555555; font-size:8pt;">CLIENTE</span><br>
<b>{_e(orc.cliente)}</b></td>
<td width="50%"><span style="color:#555555; font-size:8pt;">SOLICITANTE</span><br>
{_e(orc.solicitante) or '&nbsp;'}</td></tr>
<tr><td><span style="color:#555555; font-size:8pt;">ENDEREÇO</span><br>
{_e(orc.endereco) or '&nbsp;'}</td>
<td><span style="color:#555555; font-size:8pt;">DATA DE ENTREGA</span><br>
{_e(orc.data_entrega) or '&nbsp;'}</td></tr></table>
<br>
<table width="100%" cellspacing="0" cellpadding="0">
<tr bgcolor="#111111" style="color:#ffffff; font-weight:bold;">
<td style="padding:6px;">Lote</td><td>Espessura × largura (mm)</td><td>Acabamento</td>
<td>Classificação</td><td align="right">Quantidade (kg)</td>
<td align="right">Preço (R$/kg)</td><td align="right">Total</td></tr>
{linhas.replace('<td', f'<td style="{estilo_celula}"')}
</table>
<p align="right" style="font-size:12pt;"><b>{numero(orc.kg, 0)} kg &nbsp;&nbsp;&nbsp;
Total: {dinheiro(orc.total)}</b></p>
<table width="100%" cellspacing="8" cellpadding="6"><tr>
<td bgcolor="#f2f2f2"><span style="color:#555555; font-size:8pt;">CONDIÇÃO DE PAGAMENTO</span><br>
{_e(orc.condicao_pagamento)}</td>
<td bgcolor="#f2f2f2"><span style="color:#555555; font-size:8pt;">LOCAL DE ENTREGA</span><br>
{_e(orc.local_entrega)}</td>
<td bgcolor="#f2f2f2"><span style="color:#555555; font-size:8pt;">SERVIÇOS</span><br>
{_e(orc.servicos)}</td></tr></table>
<br><br><br>
<table width="100%" cellspacing="0" cellpadding="0"><tr>
<td width="38%" style="border-top:1px solid #111111;">Responsável vendas</td><td width="3%"></td>
<td width="14%" style="border-top:1px solid #111111;">Data</td><td width="6%"></td>
<td width="25%" style="border-top:1px solid #111111;">Aprovado por: {_e(orc.aprovado_por)}</td>
<td width="3%"></td><td width="11%" style="border-top:1px solid #111111;">Data</td></tr></table>
</body></html>"""


def gerar_pdf(orc: OrcamentoSalvo, destino: str | Path, logo: Path | None = None,
              teste: bool = False) -> None:
    escritor = QPdfWriter(str(destino))
    escritor.setPageSize(QPageSize(QPageSize.A4))
    escritor.setPageOrientation(QPageLayout.Landscape)
    escritor.setPageMargins(QMarginsF(12, 12, 12, 12), QPageLayout.Millimeter)
    escritor.setResolution(96)
    escritor.setTitle(f"Orçamento {orc.numero}")
    doc = QTextDocument()
    doc.setHtml(html_capa(orc, logo, teste))
    doc.setPageSize(QSizeF(escritor.width(), escritor.height()))
    doc.print_(escritor)
