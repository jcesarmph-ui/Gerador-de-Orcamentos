"""Janela principal (visual A "Azul Naval"): cliente, lotes e preço antes da negociação."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCompleter,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from orcamentos import __version__
from orcamentos.dados.estoque import EstoqueInvalido, LinhaEstoque, ler_estoque
from orcamentos.dados.margens import ler_margens
from orcamentos.dados.repositorio_margens import Margem, RepositorioMargens
from orcamentos.interface import preferencias
from orcamentos.interface.componentes import FiltroRodaDoMouse
from orcamentos.interface.dialogos import DialogoMargem
from orcamentos.interface.estilo import TEMAS, aplicar_tema
from orcamentos.interface.tema_icones import icone, por_icone
from orcamentos.regras.lotes import indexar_por_lote
from orcamentos.regras.numeros import dinheiro, ler_numero, numero, percentual
from orcamentos.regras.orcamento import (
    ESCOLHER,
    NAO_ENCONTRADO,
    OK,
    ItemPedido,
    ResultadoItem,
    calcular_linha,
    resumir,
)
from orcamentos.regras.preco import margem_com_folga

LINHAS = 10  # a capa da planilha tem 10 lotes
COLUNAS = ["Lote", "Largura", "Kg pedido", "Disp. kg", "Custo/kg", "Piso/kg", "Inicial/kg",
           "Negociado/kg", "Margem", "Total", "Aviso"]
C_LOTE, C_LARG, C_KG, C_DISP, C_CUSTO, C_PISO, C_INI, C_NEG, C_MARG, C_TOTAL, C_AVISO = range(11)
EDITAVEIS = (C_LOTE, C_LARG, C_KG, C_NEG)
OUTRO_CLIENTE = "+ Outro cliente"


class EditorCelula(QStyledItemDelegate):
    """Campo da célula: no lote sugere os lotes do estoque; no negociado mostra o preço inicial."""

    def __init__(self, janela: JanelaPrincipal):
        super().__init__(janela.tabela)
        self.janela = janela

    def createEditor(self, parent, option, index):  # noqa: N802 — nome exigido pelo Qt
        campo = QLineEdit(parent)
        campo.setFrame(False)
        if index.column() == C_LOTE:
            sugestoes = QCompleter(self.janela.lotes_conhecidos, campo)
            sugestoes.setCaseSensitivity(Qt.CaseInsensitive)
            sugestoes.setFilterMode(Qt.MatchContains)
            sugestoes.popup().setObjectName("listaSugestoes")
            campo.setCompleter(sugestoes)
        else:
            campo.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        if index.column() == C_NEG:
            ini = index.sibling(index.row(), C_INI).data(Qt.UserRole)
            if ini:
                campo.setPlaceholderText(numero(ini, 2))
        return campo


class JanelaPrincipal(QMainWindow):
    def __init__(self, repo: RepositorioMargens, pasta: Path, quem: str):
        super().__init__()
        self.repo, self.pasta, self.quem = repo, pasta, quem
        self.indice: dict[str, list[LinhaEstoque]] = {}
        self.lotes_conhecidos: list[str] = []
        self.margem: Margem | None = None
        self._ocupado = False
        self._resultados: list[ResultadoItem] = []
        self.tema_nome = preferencias.ler("tema", "escuro")
        self.setWindowTitle(f"Orçamentos de sobras {__version__}")
        self._montar()
        self.filtro = FiltroRodaDoMouse(self)
        from PySide6.QtWidgets import QApplication
        QApplication.instance().installEventFilter(self.filtro)
        self._aplicar_tema()
        self._carregar_clientes()
        self._recalcular()

    # ------------------------------------------------------------------ montagem
    def _montar(self) -> None:
        central = QWidget()
        central.setObjectName("fundo")
        raiz = QVBoxLayout(central)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)
        raiz.addWidget(self._cabecalho())
        corpo = QHBoxLayout()
        corpo.setSpacing(0)
        corpo.addWidget(self._lateral())
        corpo.addLayout(self._pagina(), 1)
        raiz.addLayout(corpo, 1)
        self.setCentralWidget(central)

    def _cabecalho(self) -> QFrame:
        quadro = QFrame()
        quadro.setObjectName("cabecalho")
        lay = QHBoxLayout(quadro)
        lay.setContentsMargins(22, 8, 22, 8)
        self.logo = QLabel()
        titulo = QLabel("ORÇAMENTO · VENDAS DE SOBRAS")
        titulo.setObjectName("titulo")
        titulo.setAlignment(Qt.AlignCenter)
        modo = QLabel("Modo edição")
        modo.setObjectName("modo")
        self.tema_btn = QPushButton()
        self.tema_btn.setObjectName("tema")
        self.tema_btn.clicked.connect(self._trocar_tema)
        versao = QLabel(f"v{__version__}")
        versao.setObjectName("versao")
        lay.addWidget(self.logo, 1, Qt.AlignLeft)
        lay.addWidget(titulo, 3)
        direita = QHBoxLayout()
        direita.addWidget(modo)
        direita.addWidget(self.tema_btn)
        direita.addWidget(versao)
        lay.addLayout(direita, 1)
        return quadro

    def _lateral(self) -> QFrame:
        quadro = QFrame()
        quadro.setObjectName("lateral")
        quadro.setFixedWidth(210)
        lay = QVBoxLayout(quadro)
        lay.setContentsMargins(10, 14, 10, 14)
        ativo = QPushButton("Orçamento")
        ativo.setObjectName("ativo")
        lay.addWidget(ativo)
        lay.addStretch(1)
        self.info_estoque = QLabel("")
        self.info_estoque.setObjectName("dica")
        self.info_estoque.setWordWrap(True)
        lay.addWidget(self.info_estoque)
        self.btn_estoque = QPushButton("Atualizar estoque")
        self.btn_estoque.clicked.connect(self.atualizar_estoque)
        self.btn_margens = QPushButton("Importar margens")
        self.btn_margens.clicked.connect(self.importar_margens)
        limpar = QPushButton("Limpar orçamento")
        limpar.clicked.connect(self.limpar)
        for b in (self.btn_estoque, self.btn_margens, limpar):
            b.setStyleSheet("text-align: left;")
            lay.addWidget(b)
        return quadro

    def _pagina(self) -> QVBoxLayout:
        lay = QVBoxLayout()
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(self._barra_cliente())
        self.faixa = QLabel("")
        self.faixa.setObjectName("faixaAviso")
        self.faixa.setWordWrap(True)
        lay.addWidget(self.faixa)
        lay.addWidget(self._tabela(), 1)
        rodape = QHBoxLayout()
        self.lbl_kg = QLabel("")
        self.lbl_kg.setObjectName("destaque")
        self.lbl_total = QLabel("")
        self.lbl_total.setObjectName("destaque")
        rodape.addWidget(self.lbl_kg)
        rodape.addStretch(1)
        rodape.addWidget(self.lbl_total)
        lay.addLayout(rodape)
        return lay

    def _barra_cliente(self) -> QFrame:
        quadro = QFrame()
        quadro.setObjectName("caixa")
        lay = QHBoxLayout(quadro)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(18)

        def bloco(rotulo: str, widget: QWidget, peso: int) -> None:
            col = QVBoxLayout()
            r = QLabel(rotulo.upper())
            r.setObjectName("rotulo")
            col.addWidget(r)
            col.addWidget(widget)
            lay.addLayout(col, peso)

        from PySide6.QtWidgets import QComboBox
        self.combo = QComboBox()
        self.combo.setPlaceholderText("Escolha o cliente")
        self.combo.activated.connect(self._cliente_escolhido)
        bloco("Cliente", self.combo, 3)

        caixa_m = QWidget()
        lm = QHBoxLayout(caixa_m)
        lm.setContentsMargins(0, 0, 0, 0)
        self.lbl_margem = QLabel("—")
        self.lbl_margem.setObjectName("destaque")
        self.btn_ajustar = QPushButton("ajustar")
        self.btn_ajustar.setObjectName("link")
        self.btn_ajustar.clicked.connect(self.ajustar_margem)
        lm.addWidget(self.lbl_margem)
        lm.addWidget(self.btn_ajustar)
        lm.addStretch(1)
        bloco("Margem do cliente", caixa_m, 2)

        self.lbl_inicial = QLabel("—")
        self.lbl_inicial.setObjectName("destaque")
        bloco("Preço inicial usa", self.lbl_inicial, 3)

        self.solicitante = QLineEdit()
        bloco("Solicitante", self.solicitante, 2)
        return quadro

    def _tabela(self) -> QTableWidget:
        t = QTableWidget(LINHAS, len(COLUNAS))
        self.tabela = t
        t.setHorizontalHeaderLabels(COLUNAS)
        t.verticalHeader().setVisible(False)
        t.verticalHeader().setSectionResizeMode(QHeaderView.Stretch)  # preenche a tela
        t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.SelectedClicked
                          | QAbstractItemView.EditKeyPressed | QAbstractItemView.AnyKeyPressed)
        t.setItemDelegate(EditorCelula(self))
        t.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        cab = t.horizontalHeader()
        cab.setSectionResizeMode(QHeaderView.Interactive)
        cab.setStretchLastSection(True)
        for c, larg in zip(range(10), (130, 90, 100, 90, 100, 100, 110, 130, 90, 130), strict=True):
            t.setColumnWidth(c, larg)
        for r in range(LINHAS):
            for c in range(len(COLUNAS)):
                item = QTableWidgetItem("")
                if c not in EDITAVEIS:
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if c not in (C_LOTE, C_AVISO):
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                t.setItem(r, c, item)
        t.itemChanged.connect(lambda _i: self._recalcular())
        t.cellClicked.connect(self._clicou)
        return t

    # ------------------------------------------------------------------ tema
    def _aplicar_tema(self) -> None:
        t = aplicar_tema(self.tema_nome)
        self.cores = t
        nome_logo = "logo_mg.png" if self.tema_nome == "escuro" else "logo_mg_escuro.png"
        arquivo = self.pasta / nome_logo
        if arquivo.is_file():
            self.logo.setPixmap(QPixmap(str(arquivo)).scaledToHeight(
                36, Qt.SmoothTransformation))
        else:
            self.logo.setText("MG Centro de Serviços")
        proximo = "claro" if self.tema_nome == "escuro" else "escuro"
        self.tema_btn.setIcon(icone("light_mode" if self.tema_nome == "escuro" else "dark_mode",
                                    t["titulo"]))
        self.tema_btn.setToolTip(f"Mudar para modo {proximo}")
        por_icone(self.btn_estoque, "refresh", t["titulo"])
        por_icone(self.btn_margens, "download", t["titulo"])
        if hasattr(self, "tabela"):
            self._recalcular()

    def _trocar_tema(self) -> None:
        self.tema_nome = "claro" if self.tema_nome == "escuro" else "escuro"
        preferencias.gravar("tema", self.tema_nome)
        self._aplicar_tema()

    # ------------------------------------------------------------------ dados
    def carregar_estoque(self, caminho: str | Path) -> int:
        linhas = ler_estoque(caminho)
        self.indice = indexar_por_lote(linhas)
        self.lotes_conhecidos = sorted({x.lote for x in linhas})
        preferencias.gravar("estoque", str(caminho))
        data = Path(caminho).stat().st_mtime
        from datetime import datetime
        self.info_estoque.setText(
            f"Estoque: {len(self.indice)} lotes\n{Path(caminho).name}\n"
            f"arquivo de {datetime.fromtimestamp(data):%d/%m/%Y %H:%M}")
        self._recalcular()
        return len(linhas)

    def atualizar_estoque(self) -> None:
        caminho, _ = QFileDialog.getOpenFileName(
            self, "Escolha a lista de estoque atualizada", str(self.pasta), "Excel (*.xlsx *.xlsm)")
        if not caminho:
            return
        try:
            n = self.carregar_estoque(caminho)
        except EstoqueInvalido as e:
            QMessageBox.warning(self, "Estoque", str(e))
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "Estoque", f"Não consegui ler o arquivo:\n{e}")
        else:
            QMessageBox.information(self, "Estoque atualizado", f"{n} linhas lidas.")

    def importar_margens(self, caminho: str | None = None, avisar: bool = True) -> None:
        if not caminho:
            caminho, _ = QFileDialog.getOpenFileName(
                self, "Escolha a planilha de margem por cliente", str(self.pasta),
                "Excel (*.xlsx *.xlsm)")
        if not caminho:
            return
        try:
            r = self.repo.importar(ler_margens(caminho), self.quem)
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "Margens", f"Não consegui importar:\n{e}")
            return
        self._carregar_clientes(self.combo.currentText())
        if avisar:
            QMessageBox.information(
                self, "Margens importadas",
                f"{r.novos} clientes novos, {r.atualizados} atualizados.\n"
                f"{r.mantidos_manuais} já ajustados à mão ficaram como estavam.")

    def _carregar_clientes(self, manter: str = "") -> None:
        self.combo.blockSignals(True)
        self.combo.clear()
        for m in self.repo.listar():
            self.combo.addItem(m.cliente)
        self.combo.addItem(OUTRO_CLIENTE)
        idx = self.combo.findText(manter) if manter else -1
        self.combo.setCurrentIndex(idx)
        self.combo.blockSignals(False)
        self._cliente_mudou()

    # ------------------------------------------------------------------ cliente e margem
    def definir_cliente(self, nome: str) -> None:
        self.combo.setCurrentIndex(self.combo.findText(nome))
        self._cliente_mudou()

    def _cliente_escolhido(self, _indice: int) -> None:
        if self.combo.currentText() != OUTRO_CLIENTE:
            return self._cliente_mudou()
        dlg = DialogoMargem(self.repo, self.quem, None, self)
        if dlg.exec() and dlg.resultado:
            self._carregar_clientes(dlg.resultado.cliente)
        else:
            self.combo.setCurrentIndex(-1)
            self._cliente_mudou()

    def _cliente_mudou(self) -> None:
        nome = self.combo.currentText()
        self.margem = self.repo.obter(nome) if nome and nome != OUTRO_CLIENTE else None
        if self.margem:
            self.lbl_margem.setText(percentual(self.margem.margem, 2))
            self.lbl_inicial.setText(
                f"{percentual(margem_com_folga(self.margem.margem), 2)}  "
                "(margem + 10% dela)")
        else:
            self.lbl_margem.setText("—")
            self.lbl_inicial.setText("—")
        self.btn_ajustar.setVisible(self.margem is not None)
        self._recalcular()

    def ajustar_margem(self) -> None:
        if not self.margem:
            return
        dlg = DialogoMargem(self.repo, self.quem, self.margem, self)
        if dlg.exec():
            self._cliente_mudou()

    # ------------------------------------------------------------------ cálculo e tela
    def _texto(self, r: int, c: int) -> str:
        return self.tabela.item(r, c).text()

    def _pedido(self, r: int) -> ItemPedido:
        return ItemPedido(self._texto(r, C_LOTE).strip(), ler_numero(self._texto(r, C_LARG)),
                          ler_numero(self._texto(r, C_KG)), ler_numero(self._texto(r, C_NEG)))

    def preencher_linha(self, r: int, lote: str, largura: str = "", kg: str = "",
                        negociado: str = "") -> None:
        self._ocupado = True
        for c, v in ((C_LOTE, lote), (C_LARG, largura), (C_KG, kg), (C_NEG, negociado)):
            self.tabela.item(r, c).setText(v)
        self._ocupado = False
        self._recalcular()

    def _padronizar_digitado(self) -> None:
        """Deixa o que foi digitado no formato brasileiro (1060 -> 1.060; 3.3 -> 3,30)."""
        casas = {C_LARG: 1, C_KG: 3, C_NEG: 2}
        for r in range(LINHAS):
            for c, n in casas.items():
                item = self.tabela.item(r, c)
                v = ler_numero(item.text())
                if v is None:
                    continue
                texto = numero(v, n)
                if c != C_NEG and "," in texto:
                    texto = texto.rstrip("0").rstrip(",")
                if texto != item.text():
                    item.setText(texto)

    def _recalcular(self) -> None:
        if self._ocupado or not hasattr(self, "tabela"):
            return
        self._ocupado = True
        try:
            self._padronizar_digitado()
            m = self.margem.margem if self.margem else None
            pares = []
            self._resultados = []
            for r in range(LINHAS):
                item = self._pedido(r)
                res = calcular_linha(self.indice, item, m)
                self._resultados.append(res)
                pares.append((item, res))
                self._mostrar_linha(r, item, res)
            self._mostrar_resumo(resumir(pares))
        finally:
            self._ocupado = False

    def _mostrar_linha(self, r: int, item: ItemPedido, res: ResultadoItem) -> None:
        t, cores = self.tabela, self.cores
        saidas = {c: "" for c in (C_DISP, C_CUSTO, C_PISO, C_INI, C_MARG, C_TOTAL, C_AVISO)}
        destaque = res.estado in (ESCOLHER, NAO_ENCONTRADO) or res.abaixo_do_piso
        cor_marg = cores["aviso"] if res.abaixo_do_piso else cores["certo"]
        ini = None
        if res.estado == OK:
            saidas[C_DISP] = numero(res.linha.disponivel, 0)
            saidas[C_CUSTO] = dinheiro(res.custo)
            if res.preco:
                saidas[C_PISO] = dinheiro(res.preco.piso)
                saidas[C_INI] = dinheiro(res.preco.inicial)
                ini = res.preco.inicial
                if res.preco.margem_real is not None:
                    saidas[C_MARG] = percentual(res.preco.margem_real)
            if res.total is not None:
                saidas[C_TOTAL] = dinheiro(res.total)
            if res.abaixo_do_piso:
                saidas[C_AVISO] = "Abaixo do piso"
            elif res.mensagem:
                saidas[C_AVISO] = res.mensagem
                destaque = True
        elif res.estado == ESCOLHER:
            saidas[C_AVISO] = "Clique aqui e escolha a largura."
        elif res.estado == NAO_ENCONTRADO:
            saidas[C_AVISO] = res.mensagem
        fundo = QColor(255, 213, 79, 36) if destaque else QColor(0, 0, 0, 0)
        for c in range(len(COLUNAS)):
            it = t.item(r, c)
            if c in saidas:
                it.setText(saidas[c])
            it.setBackground(fundo)
            cor = cores["texto"]
            if c == C_MARG:
                cor = cor_marg
            elif c == C_AVISO:
                cor = cores["aviso"]
            it.setForeground(QColor(cor))
        t.item(r, C_INI).setData(Qt.UserRole, ini)
        t.item(r, C_AVISO).setToolTip(
            "; ".join(f"{x.largura:g} mm ({x.disponivel:g} kg)" for x in res.candidatas)
            if res.estado == ESCOLHER else "")

    def _mostrar_resumo(self, s) -> None:
        avisos = []
        if self.margem is None:
            avisos.append("Escolha o cliente: sem a margem não dá para calcular o preço.")
        if s.abaixo_do_piso:
            avisos.append(f"{s.abaixo_do_piso} item(ns) abaixo do piso: a venda pode seguir, "
                          "mas precisa de aprovação.")
        if s.precisam_largura:
            avisos.append(f"{s.precisam_largura} lote(s) com mais de uma linha: escolha a largura.")
        if s.nao_encontrados:
            avisos.append(f"{s.nao_encontrados} lote(s) não encontrado(s) no estoque.")
        self.faixa.setText("  ·  ".join(avisos))
        self.faixa.setVisible(bool(avisos))
        self.lbl_kg.setText(f"{numero(s.kg, 0)} kg pedidos")
        self.lbl_total.setText(f"Total negociado  {dinheiro(s.total)}" if s.total else "")

    def _clicou(self, linha: int, coluna: int) -> None:
        if coluna != C_AVISO or self._resultados[linha].estado != ESCOLHER:
            return
        cands = self._resultados[linha].candidatas
        opcoes = [f"{x.largura:g} mm · {x.disponivel:g} kg · {x.local} ({x.origem})"
                  for x in cands]
        escolhido, ok = QInputDialog.getItem(
            self, "Escolher a largura",
            f"Lote {self._texto(linha, C_LOTE)}: qual linha do estoque?", opcoes, 0, False)
        if ok:
            largura = cands[opcoes.index(escolhido)].largura
            self._ocupado = True
            self.tabela.item(linha, C_LARG).setText(numero(largura, 1).rstrip("0").rstrip(","))
            self._ocupado = False
            self._recalcular()

    def limpar(self) -> None:
        if QMessageBox.question(self, "Limpar", "Apagar todos os lotes digitados?") \
                != QMessageBox.Yes:
            return
        self._ocupado = True
        for r in range(LINHAS):
            for c in EDITAVEIS:
                self.tabela.item(r, c).setText("")
        self._ocupado = False
        self._recalcular()

    def changeEvent(self, evento) -> None:  # noqa: N802
        super().changeEvent(evento)
        if evento.type() == QEvent.PaletteChange:
            pass


__all__ = ["JanelaPrincipal", "TEMAS"]
