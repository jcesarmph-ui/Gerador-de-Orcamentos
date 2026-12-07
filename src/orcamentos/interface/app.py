"""Abre o programa: banco e estoque da pasta de dados e a janela em tela cheia."""

from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from orcamentos.dados.backup import backup_do_dia
from orcamentos.dados.repositorio_margens import RepositorioMargens
from orcamentos.dados.repositorio_orcamentos import RepositorioOrcamentos
from orcamentos.dados.usuario import quem_sou
from orcamentos.interface import preferencias
from orcamentos.interface.estilo import aplicar_tema
from orcamentos.interface.janela import JanelaPrincipal

ESTOQUES_PADRAO = ("Estoque.xlsx", "Composição preço de venda NOVO.xlsx")
MARGENS_PADRAO = "Margem por cliente (gráficos).xlsx"


def pasta_dados_padrao() -> Path:
    """Variável ORCAMENTOS_DADOS; senão dados/ ao lado do .exe (ou na pasta do projeto)."""
    if os.environ.get("ORCAMENTOS_DADOS"):
        return Path(os.environ["ORCAMENTOS_DADOS"])
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent / "dados"
    return Path(__file__).resolve().parents[3] / "dados"


def main() -> int:
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MG.OrcamentosSobras")
    app = QApplication(sys.argv)
    pasta = pasta_dados_padrao()
    pasta.mkdir(parents=True, exist_ok=True)
    aplicar_tema(preferencias.ler("tema", "escuro"))
    banco = pasta / "orcamentos.db"
    repo = RepositorioMargens(banco)
    repo_orc = RepositorioOrcamentos(banco)
    backup_do_dia(banco, pasta / "backup")  # uma cópia por dia, guarda as últimas 14
    janela = JanelaPrincipal(repo, repo_orc, pasta, quem_sou())
    icone = pasta / "icone_mg.png"
    if icone.is_file():
        app.setWindowIcon(QIcon(str(icone)))

    # Primeira vez: usa o que estiver na pasta de dados; depois lembra o último arquivo escolhido.
    if not repo.listar() and (pasta / MARGENS_PADRAO).is_file():
        janela.importar_margens(str(pasta / MARGENS_PADRAO), avisar=False)
    candidatos = [preferencias.ler("estoque")] + [str(pasta / n) for n in ESTOQUES_PADRAO]
    for caminho in candidatos:
        if caminho and Path(caminho).is_file():
            try:
                janela.carregar_estoque(caminho)
                break
            except Exception as e:  # noqa: BLE001 — mostra o problema em vez de abrir vazio
                QMessageBox.warning(janela, "Estoque", f"Não consegui ler {caminho}:\n{e}")
    else:
        janela.info_estoque.setText("Sem estoque: clique em Atualizar estoque.")

    janela.showMaximized()
    foto = os.environ.get("ORCAMENTOS_FOTO")  # conferência: tira a foto da janela e fecha
    if foto:
        def fotografar_e_sair() -> None:
            janela.grab().save(foto)
            janela.close()
        QTimer.singleShot(2500, fotografar_e_sair)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
