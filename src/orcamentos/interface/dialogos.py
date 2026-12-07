"""Janelinha para cadastrar ou ajustar a margem de um cliente."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from orcamentos.dados.repositorio_margens import (
    ConflitoDeEdicao,
    Margem,
    MargemInvalida,
    RepositorioMargens,
)
from orcamentos.regras.numeros import ler_numero, numero, percentual
from orcamentos.regras.preco import margem_com_folga


def _quando(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return iso


class DialogoMargem(QDialog):
    """Cliente existente: ajusta a margem. Cliente novo (atual=None): pede nome e margem."""

    def __init__(self, repo: RepositorioMargens, quem: str, atual: Margem | None, parent=None,
                 nome_sugerido: str = ""):
        super().__init__(parent)
        self.repo, self.quem, self.atual = repo, quem, atual
        self.resultado: Margem | None = None
        self.setWindowTitle("Margem do cliente" if atual else "Cliente novo")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.setSpacing(8)

        rotulo = QLabel("CLIENTE")
        rotulo.setObjectName("rotulo")
        lay.addWidget(rotulo)
        self.nome = QLineEdit(atual.cliente if atual else nome_sugerido)
        self.nome.setReadOnly(atual is not None)
        lay.addWidget(self.nome)

        rotulo = QLabel("MARGEM SOBRE O CUSTO (%)")
        rotulo.setObjectName("rotulo")
        lay.addWidget(rotulo)
        inicial = "" if atual is None else f"{atual.margem * 100:.2f}".replace(".", ",")
        self.margem = QLineEdit(inicial)
        self.margem.setPlaceholderText("ex.: 28,65")
        self.margem.textChanged.connect(self._previa)
        lay.addWidget(self.margem)

        self.previa = QLabel("")
        self.previa.setObjectName("dica")
        lay.addWidget(self.previa)
        if atual:
            origem = "ajustada à mão" if atual.origem == "manual" else "vinda da planilha"
            info = QLabel(f"Margem {origem}; salva por {atual.alterado_por} em "
                          f"{_quando(atual.alterado_em)} (versão {atual.versao}). "
                          f"Vendidos no período: {numero(atual.kg)} kg.")
            info.setObjectName("dica")
            info.setWordWrap(True)
            lay.addWidget(info)

        linha = QHBoxLayout()
        self.retorno = QLabel("")  # ao lado do SALVAR (regra do usuário)
        self.retorno.setWordWrap(True)
        linha.addWidget(self.retorno, 1)
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        self.salvar_btn = QPushButton("SALVAR")
        self.salvar_btn.setObjectName("principal")
        self.salvar_btn.clicked.connect(self._salvar)
        linha.addWidget(cancelar)
        linha.addWidget(self.salvar_btn)
        lay.addLayout(linha)
        self._previa()

    def _previa(self) -> None:
        v = ler_numero(self.margem.text())
        self.previa.setText(
            "" if v is None else
            f"O preço inicial vai usar {percentual(margem_com_folga(v / 100))} "
            "(a margem + 10% dela).")

    def _erro(self, texto: str) -> None:
        self.retorno.setObjectName("erro")
        self.retorno.setText("✖ " + texto)
        self.retorno.setStyleSheet("")  # reaplica o estilo pelo novo objectName
        self.style().unpolish(self.retorno)
        self.style().polish(self.retorno)

    def _salvar(self) -> None:
        nome = self.nome.text().strip()
        valor = ler_numero(self.margem.text())
        if not nome:
            return self._erro("Digite o nome do cliente.")
        if valor is None:
            return self._erro("Digite a margem em %, por exemplo 28,65.")
        versao = self.atual.versao if self.atual else None
        while True:
            try:
                self.resultado = self.repo.salvar(nome, valor / 100, versao, self.quem)
                return self.accept()
            except MargemInvalida as e:
                return self._erro(str(e))
            except ConflitoDeEdicao as c:
                outra = self._perguntar_conflito(c.atual)
                if outra is None:
                    return None
                versao = outra
            except Exception as e:  # noqa: BLE001 — erro inesperado nunca pode deixar a tela muda
                return self._erro(f"Não consegui salvar: {e}")

    def _perguntar_conflito(self, atual: Margem) -> int | None:
        """Devolve a versão em que salvar por cima, ou None para voltar."""
        while True:
            caixa = QMessageBox(self)
            caixa.setWindowTitle("Alguém salvou antes de você")
            caixa.setText(f"{atual.cliente} foi alterado por {atual.alterado_por} em "
                          f"{_quando(atual.alterado_em)}.")
            ver = caixa.addButton("Ver o que foi salvo", QMessageBox.ActionRole)
            por_cima = caixa.addButton("Salvar o meu por cima", QMessageBox.AcceptRole)
            caixa.addButton("Voltar", QMessageBox.RejectRole)
            caixa.exec()
            if caixa.clickedButton() is ver:
                QMessageBox.information(
                    self, "O que foi salvo",
                    f"Margem salva: {percentual(atual.margem, 2)}\nPor: {atual.alterado_por}\n"
                    f"Em: {_quando(atual.alterado_em)}")
                continue
            return atual.versao if caixa.clickedButton() is por_cima else None
