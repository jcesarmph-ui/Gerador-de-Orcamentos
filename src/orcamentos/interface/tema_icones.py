"""Ícones (Material Symbols, Apache 2.0 — ver `icones/LEIAME.md`) pintados na cor do tema."""

import re
import tempfile
from pathlib import Path

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

PASTA = Path(__file__).parent / "icones"
TAMANHO_BOTAO = 22


def svg_colorido(nome: str, cor: str) -> str:
    texto = (PASTA / f"{nome}.svg").read_text(encoding="utf-8")
    return re.sub(r"<path ", f'<path fill="{cor}" ', texto)


def icone(nome: str, cor: str, tamanho: int = 48) -> QIcon:
    renderizador = QSvgRenderer(QByteArray(svg_colorido(nome, cor).encode("utf-8")))
    imagem = QPixmap(tamanho, tamanho)
    imagem.fill(Qt.transparent)
    pintor = QPainter(imagem)
    pintor.setRenderHint(QPainter.Antialiasing)
    renderizador.render(pintor)
    pintor.end()
    return QIcon(imagem)


def por_icone(botao, nome: str, cor: str) -> None:
    """Ícone na frente do texto do botão. No botão vermelho (principal) é sempre branco."""
    botao.setIconSize(QSize(TAMANHO_BOTAO, TAMANHO_BOTAO))
    botao.setIcon(icone(nome, "#ffffff" if botao.objectName() == "principal" else cor))


def arquivo_do_icone(nome: str, cor: str) -> str:
    """Grava o SVG colorido na pasta temporária (o estilo do Qt só aceita imagem por arquivo)."""
    arquivo = Path(tempfile.gettempdir()) / f"orcamentos_{nome}_{cor.lstrip('#')}.svg"
    conteudo = svg_colorido(nome, cor)
    try:
        if not arquivo.is_file() or arquivo.read_text(encoding="utf-8") != conteudo:
            arquivo.write_text(conteudo, encoding="utf-8")
    except OSError:
        return ""
    return arquivo.as_posix()
