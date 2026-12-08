"""Peças de tela usadas em mais de um lugar."""

from PySide6.QtCore import QEvent, QObject, QSize, Qt, QTimer
from PySide6.QtGui import QPixmap, QTransform
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabBar,
    QWidget,
)


class FiltroRodaDoMouse(QObject):
    """A roda do mouse só rola a tela: nunca troca opção de lista, número ou aba."""

    SEM_RODA = (QComboBox, QAbstractSpinBox, QTabBar)
    CLICAVEIS = (QAbstractButton, QComboBox, QTabBar)

    def eventFilter(self, objeto, evento) -> bool:  # noqa: N802 — nome exigido pelo Qt
        if (evento.type() in (QEvent.Polish, QEvent.EnabledChange)
                and isinstance(objeto, self.CLICAVEIS)):
            objeto.setCursor(Qt.PointingHandCursor if objeto.isEnabled() else Qt.ArrowCursor)
        if evento.type() == QEvent.Wheel and isinstance(objeto, self.SEM_RODA):
            pai = objeto.parentWidget()
            if pai is not None:
                QApplication.sendEvent(pai, evento)
            return True
        # Enter num botão ou janela não pode apertar/fechar nada sem querer.
        if evento.type() == QEvent.KeyPress and evento.key() in (Qt.Key_Return, Qt.Key_Enter):
            return isinstance(objeto, (QDialog, QPushButton))
        return False


class RetornoSalvar(QWidget):
    """Resposta ao lado do SALVAR: ícone girando (gravando), ✔ verde (salvou) ou ✖ vermelho."""

    TAMANHO = 24

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self._icone = QLabel()
        self._icone.setFixedSize(QSize(self.TAMANHO, self.TAMANHO))
        self._texto = QLabel()
        self._texto.setWordWrap(True)
        lay.addWidget(self._icone)
        lay.addWidget(self._texto, 1)
        self._base: QPixmap | None = None
        self._angulo = 0
        self._giro = QTimer(self)
        self._giro.setInterval(60)
        self._giro.timeout.connect(self._girar)
        self._icone.hide()

    def _girar(self) -> None:
        self._angulo = (self._angulo + 30) % 360
        if self._base is not None:
            self._icone.setPixmap(self._base.transformed(
                QTransform().rotate(self._angulo), Qt.SmoothTransformation))

    def texto(self) -> str:
        return self._texto.text()

    def limpar(self) -> None:
        self.mostrar("", None)

    def mostrar(self, texto: str, bom: bool | None, cores: dict | None = None) -> None:
        """bom: True salvou, False não salvou, None gravando (ou vazio, se não houver texto)."""
        from orcamentos.interface.tema_icones import icone

        cores = cores or {"certo": "#43a047", "erro": "#ef5350", "mudo": "#8fa6bf"}
        self._giro.stop()
        texto = texto.lstrip("✔✖ ")
        nome, cor, objeto = (("check_circle", cores["certo"], "certo") if bom else
                             ("error", cores["erro"], "erro") if bom is False else
                             ("refresh", cores["mudo"], "dica"))
        self._texto.setObjectName(objeto)
        self._texto.style().unpolish(self._texto)
        self._texto.style().polish(self._texto)
        self._texto.setText(texto)
        self._icone.setVisible(bool(texto))
        if texto:
            self._base = icone(nome, cor, 48).pixmap(self.TAMANHO, self.TAMANHO)
            self._icone.setPixmap(self._base)
            if bom is None:
                self._angulo = 0
                self._giro.start()
        QApplication.processEvents()
