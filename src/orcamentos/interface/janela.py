"""Janela principal (visual A "Cinza"): cliente, lotes e preço antes da negociação."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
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
from orcamentos.dados.repositorio_orcamentos import (
    ConflitoOrcamento,
    ItemSalvo,
    OrcamentoInvalido,
    OrcamentoSalvo,
    RepositorioOrcamentos,
)
from orcamentos.interface import preferencias
from orcamentos.interface.capa import gerar_pdf
from orcamentos.interface.componentes import FiltroRodaDoMouse, RetornoSalvar
from orcamentos.interface.dialogos import DialogoAbrir, DialogoMargem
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
from orcamentos.regras.preco import FRETES, PRAZOS, fator_prazo, frete_por_kg

LINHAS = 10  # a capa da planilha tem 10 lotes
COLUNAS = ["Lote", "Largura", "Espessura", "Comprimento", "Dureza", "Classificação", "Kg pedido",
           "Disp. kg", "Custo/kg", "Piso/kg", "Inicial/kg", "Negociado/kg", "Desconto", "Total",
           "Aviso"]
(C_LOTE, C_LARG, C_ESP, C_COMP, C_DUR, C_CLASS, C_KG, C_DISP, C_CUSTO, C_PISO, C_INI, C_NEG,
 C_DESC, C_TOTAL, C_AVISO) = range(15)
PREENCHIDAS = (C_ESP, C_COMP, C_DUR, C_CLASS)  # preenchem sozinhas a partir do lote
MAX_DESFAZER = 100
EDITAVEIS = (C_LOTE, C_LARG, C_KG, C_DESC)
OUTRO_CLIENTE = "+ Outro cliente"
CONDICOES = list(PRAZOS)
LOCAIS = list(FRETES)
SERVICOS = ["Não", "Sim"]


_FILTRO: FiltroRodaDoMouse | None = None


def _instalar_filtro_da_roda() -> None:
    """Uma vez só por programa (instalar de novo a cada janela deixava tudo mais lento)."""
    global _FILTRO
    app = QApplication.instance()
    if _FILTRO is None or _FILTRO.parent() is not app:
        _FILTRO = FiltroRodaDoMouse(app)
        app.installEventFilter(_FILTRO)


def _medida(v: float) -> str:
    """Medida no formato brasileiro, sem zeros sobrando (3 -> 3; 3.15 -> 3,15; 0 -> vazio)."""
    if not v:
        return ""
    return numero(v, 2).rstrip("0").rstrip(",")


class EditorCelula(QStyledItemDelegate):
    """Campo da célula: no lote sugere os lotes do estoque; nos números alinha à direita."""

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
        return campo


class JanelaPrincipal(QMainWindow):
    def __init__(self, repo: RepositorioMargens, repo_orc: RepositorioOrcamentos, pasta: Path,
                 quem: str):
        super().__init__()
        self.repo, self.repo_orc, self.pasta, self.quem = repo, repo_orc, pasta, quem
        self.teste = (pasta / "TESTE.txt").is_file()  # pasta de teste: dados não oficiais
        self.orc: OrcamentoSalvo | None = None  # orçamento salvo que está na tela (None = novo)
        self.indice: dict[str, list[LinhaEstoque]] = {}
        self.lotes_conhecidos: list[str] = []
        self.margem: Margem | None = None
        self._ocupado = False
        self._resultados: list[ResultadoItem] = []
        self._historico: list[list[tuple[str, ...]]] = []  # fotos da tabela, para Desfazer
        self._refeitos: list[list[tuple[str, ...]]] = []
        self.tema_nome = preferencias.ler("tema", "escuro")
        sufixo = " — VERSÃO DE TESTE" if self.teste else ""
        self.setWindowTitle(f"Orçamentos de sobras {__version__}{sufixo}")
        self._montar()
        _instalar_filtro_da_roda()
        self._aplicar_tema()
        self._carregar_clientes()
        self._recalcular()
        self.zerar_historico()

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
        titulo = QLabel("ORÇAMENTO · VENDAS DE SOBRAS" + (" — TESTE" if self.teste else ""))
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
        self.btn_novo = QPushButton("Novo orçamento")
        self.btn_novo.clicked.connect(self.novo)
        for b in (self.btn_estoque, self.btn_margens, self.btn_novo):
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
        acoes = QHBoxLayout()
        self.retorno = RetornoSalvar()  # resposta do SALVAR, ao lado do botão
        self.btn_desfazer = QPushButton("Desfazer")
        self.btn_desfazer.setToolTip("Desfazer a última mudança na tabela (Ctrl+Z)")
        self.btn_desfazer.clicked.connect(self.desfazer)
        self.btn_refazer = QPushButton("Refazer")
        self.btn_refazer.setToolTip("Refazer o que foi desfeito (Ctrl+Y)")
        self.btn_refazer.clicked.connect(self.refazer)
        QShortcut(QKeySequence.Undo, self, self.desfazer)
        QShortcut(QKeySequence.Redo, self, self.refazer)
        QShortcut(QKeySequence("Ctrl+Y"), self, self.refazer)
        self.btn_abrir = QPushButton("Abrir orçamento")
        self.btn_abrir.clicked.connect(self.abrir)
        self.btn_pdf = QPushButton("Imprimir capa (PDF)")
        self.btn_pdf.clicked.connect(self.imprimir_capa)
        self.btn_salvar = QPushButton("SALVAR")
        self.btn_salvar.setObjectName("principal")
        self.btn_salvar.clicked.connect(self.salvar)
        acoes.addWidget(self.retorno, 1)
        for b in (self.btn_desfazer, self.btn_refazer, self.btn_abrir, self.btn_pdf,
                  self.btn_salvar):
            acoes.addWidget(b)
        lay.addLayout(acoes)
        return lay

    def _barra_cliente(self) -> QFrame:
        quadro = QFrame()
        quadro.setObjectName("caixa")
        raiz = QVBoxLayout(quadro)
        raiz.setContentsMargins(14, 10, 14, 10)
        raiz.setSpacing(8)

        def linha(blocos) -> None:
            lay = QHBoxLayout()
            lay.setSpacing(16)
            for rotulo, widget, peso in blocos:
                col = QVBoxLayout()
                r = QLabel(rotulo.upper())
                r.setObjectName("rotulo")
                col.addWidget(r)
                col.addWidget(widget)
                lay.addLayout(col, peso)
            raiz.addLayout(lay)

        self.combo = QComboBox()
        self.combo.setPlaceholderText("Escolha o cliente")
        self.combo.activated.connect(self._cliente_escolhido)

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
        self.lbl_inicial = QLabel("—")
        self.lbl_inicial.setObjectName("destaque")
        self.lbl_numero = QLabel("novo")
        self.lbl_numero.setObjectName("destaque")
        linha([("Cliente", self.combo, 3), ("Margem do cliente", caixa_m, 2),
               ("Margem de negociação", self.lbl_inicial, 3), ("Orçamento nº", self.lbl_numero, 1)])

        self.solicitante = QLineEdit()
        self.endereco = QLineEdit()
        self.entrega = QLineEdit()
        self.condicao = QComboBox()
        self.condicao.addItems(CONDICOES)
        self.local = QComboBox()
        self.local.addItems(LOCAIS)
        self.local.setCurrentIndex(-1)
        self.condicao.currentIndexChanged.connect(lambda _i: self._recalcular())
        self.local.currentIndexChanged.connect(lambda _i: self._recalcular())
        self.servicos = QComboBox()
        self.servicos.addItems(SERVICOS)
        self.aprovado = QLineEdit()
        self.aprovado.setPlaceholderText("obrigatório se houver item abaixo do piso")
        linha([("Solicitante", self.solicitante, 2), ("Endereço", self.endereco, 3),
               ("Data de entrega", self.entrega, 1)])
        linha([("Condição de pagamento", self.condicao, 1), ("Local de entrega", self.local, 2),
               ("Serviços", self.servicos, 1), ("Aprovado por", self.aprovado, 3)])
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
        t.setWordWrap(False)
        cab = t.horizontalHeader()
        cab.setSectionResizeMode(QHeaderView.Interactive)
        cab.setStretchLastSection(True)
        larguras = (110, 80, 90, 105, 70, 230, 90, 80, 90, 90, 100, 110, 90, 110)
        for c, larg in zip(range(14), larguras, strict=True):
            t.setColumnWidth(c, larg)
        for r in range(LINHAS):
            for c in range(len(COLUNAS)):
                item = QTableWidgetItem("")
                if c not in EDITAVEIS:
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if c not in (C_LOTE, C_CLASS, C_AVISO):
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
        por_icone(self.btn_novo, "add", t["titulo"])
        por_icone(self.btn_desfazer, "undo", t["titulo"])
        por_icone(self.btn_refazer, "redo", t["titulo"])
        por_icone(self.btn_abrir, "edit", t["titulo"])
        por_icone(self.btn_pdf, "picture_as_pdf", t["titulo"])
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
                f"{percentual(abs(self.margem.margem) / 10, 2)}  (10% da margem; "
                "desconto máximo)")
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
        desconto = ler_numero(self._texto(r, C_DESC))  # digitado em %: 1,5 -> 1,5% da base
        return ItemPedido(self._texto(r, C_LOTE).strip(), ler_numero(self._texto(r, C_LARG)),
                          ler_numero(self._texto(r, C_KG)), None,
                          None if desconto is None else desconto / 100)

    def preencher_linha(self, r: int, lote: str, largura: str = "", kg: str = "",
                        desconto: str = "") -> None:
        self._ocupado = True
        for c, v in ((C_LOTE, lote), (C_LARG, largura), (C_KG, kg), (C_DESC, desconto)):
            self.tabela.item(r, c).setText(v)
        self._ocupado = False
        self._recalcular()

    def _padronizar_digitado(self) -> None:
        """Deixa o que foi digitado no formato brasileiro (1060 -> 1.060; 3.3 -> 3,30)."""
        casas = {C_LARG: 1, C_KG: 3, C_DESC: 2}
        for r in range(LINHAS):
            for c, n in casas.items():
                item = self.tabela.item(r, c)
                v = ler_numero(item.text())
                if v is None:
                    continue
                texto = numero(v, n)
                if c == C_DESC:
                    texto += "%"
                elif "," in texto:
                    texto = texto.rstrip("0").rstrip(",")
                if texto != item.text():
                    item.setText(texto)

    def _recalcular(self) -> None:
        if self._ocupado or not hasattr(self, "tabela"):
            return
        self._ocupado = True
        try:
            self._padronizar_digitado()
            self._guardar_foto()
            m = self.margem.margem if self.margem else None
            pares = []
            self._resultados = []
            for r in range(LINHAS):
                item = self._pedido(r)
                res = calcular_linha(self.indice, item, m, frete_por_kg(self.local.currentText()),
                                     fator_prazo(self.condicao.currentText()))
                self._resultados.append(res)
                pares.append((item, res))
                self._mostrar_linha(r, item, res)
            self._mostrar_resumo(resumir(pares))
        finally:
            self._ocupado = False

    # ------------------------------------------------------------------ desfazer / refazer
    def _foto(self) -> list[tuple[str, ...]]:
        return [tuple(self._texto(r, c) for c in EDITAVEIS) for r in range(LINHAS)]

    def _guardar_foto(self) -> None:
        """Chamado a cada mudança na tabela: guarda o estado para o Desfazer."""
        foto = self._foto()
        if self._historico and self._historico[-1] == foto:
            return
        self._historico.append(foto)
        del self._historico[:-MAX_DESFAZER]
        self._refeitos.clear()
        self._atualizar_desfazer()

    def zerar_historico(self) -> None:
        """Orçamento novo/aberto: o Desfazer recomeça daqui."""
        self._historico = [self._foto()]
        self._refeitos.clear()
        self._atualizar_desfazer()

    def _atualizar_desfazer(self) -> None:
        self.btn_desfazer.setEnabled(len(self._historico) > 1)
        self.btn_refazer.setEnabled(bool(self._refeitos))

    def _restaurar(self, foto: list[tuple[str, ...]]) -> None:
        self._ocupado = True
        for r, linha in enumerate(foto):
            for c, v in zip(EDITAVEIS, linha, strict=True):
                self.tabela.item(r, c).setText(v)
        self._ocupado = False
        hist, ref = self._historico, self._refeitos
        self._recalcular()  # não cria foto nova: o estado já é igual ao do histórico
        self._historico, self._refeitos = hist, ref
        self._atualizar_desfazer()

    def desfazer(self) -> None:
        if self.tabela.state() == QAbstractItemView.EditingState:
            return  # digitando numa célula: Ctrl+Z desfaz o texto da própria célula
        if len(self._historico) < 2:
            return
        self._refeitos.append(self._historico.pop())
        self._restaurar(self._historico[-1])

    def refazer(self) -> None:
        if not self._refeitos:
            return
        foto = self._refeitos.pop()
        self._historico.append(foto)
        self._restaurar(foto)

    def _mostrar_linha(self, r: int, item: ItemPedido, res: ResultadoItem) -> None:
        t, cores = self.tabela, self.cores
        saidas = {c: "" for c in (*PREENCHIDAS, C_DISP, C_CUSTO, C_PISO, C_INI, C_NEG, C_TOTAL,
                                  C_AVISO)}
        destaque = res.estado in (ESCOLHER, NAO_ENCONTRADO) or res.abaixo_do_piso
        cor_marg = cores["aviso"] if res.abaixo_do_piso else cores["certo"]
        if res.estado == OK:
            x = res.linha
            saidas[C_ESP] = _medida(x.espessura)
            saidas[C_COMP] = _medida(x.comprimento)
            saidas[C_DUR] = _medida(x.dureza)
            saidas[C_CLASS] = x.classificacao
            saidas[C_DISP] = numero(res.linha.disponivel, 0)
            saidas[C_CUSTO] = dinheiro(res.custo)
            if res.preco:
                saidas[C_PISO] = dinheiro(res.preco.piso)
                saidas[C_INI] = dinheiro(res.preco.inicial)
                if res.preco.negociado is not None:
                    saidas[C_NEG] = dinheiro(res.preco.negociado)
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
            if c in (C_NEG, C_DESC):
                cor = cor_marg
            elif c == C_AVISO:
                cor = cores["aviso"]
            it.setForeground(QColor(cor))
        dica = ""
        if res.estado == ESCOLHER:
            dica = "; ".join(f"{x.largura:g} mm ({x.disponivel:g} kg)" for x in res.candidatas)
        elif res.abaixo_do_piso:
            dica = "O desconto passou da margem de negociação (desconto máximo do cliente)."
        t.item(r, C_AVISO).setToolTip(dica)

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

    # ------------------------------------------------------------------ salvar, abrir, imprimir
    def _resposta(self, texto: str, bom: bool | None) -> None:
        """Retorno ao lado do SALVAR: ícone girando, ✔ verde ou ✖ vermelho."""
        self.retorno.mostrar(texto, bom, self.cores)

    def _da_tela(self) -> OrcamentoSalvo:
        itens = []
        for r, res in enumerate(self._resultados):
            it = self._pedido(r)
            if not it.lote or res.estado != OK:
                continue
            x, p = res.linha, res.preco
            itens.append(ItemSalvo(
                x.lote, it.kg, p.negociado if p else None, it.largura, x.espessura, x.largura,
                x.acabamento, x.classificacao, res.custo, p.piso if p else None,
                p.inicial if p else None))
        base = self.orc
        return OrcamentoSalvo(
            cliente=self.combo.currentText() if self.margem else "",
            itens=itens, solicitante=self.solicitante.text().strip(),
            endereco=self.endereco.text().strip(), data_entrega=self.entrega.text().strip(),
            condicao_pagamento=self.condicao.currentText(), local_entrega=self.local.currentText(),
            servicos=self.servicos.currentText(), aprovado_por=self.aprovado.text().strip(),
            margem_cliente=self.margem.margem if self.margem else None,
            id=base.id if base else None, versao=base.versao if base else 0,
            numero=base.numero if base else "")

    def salvar(self) -> OrcamentoSalvo | None:
        self._resposta("Salvando…", None)
        orc = self._da_tela()
        pendentes = [r for r in self._resultados if r.estado in (ESCOLHER, NAO_ENCONTRADO)]
        if pendentes:
            self._resposta("✖ Não salvou: resolva os lotes com aviso (largura ou lote errado).",
                           False)
            return None
        while True:
            try:
                salvo = self.repo_orc.salvar(orc, self.quem)
                break
            except OrcamentoInvalido as e:
                self._resposta(f"✖ Não salvou: {e}", False)
                return None
            except ConflitoOrcamento as c:
                versao = self._perguntar_conflito(c.atual)
                if versao is None:
                    self._resposta("✖ Não salvou: o orçamento foi alterado por outra pessoa.",
                                   False)
                    return None
                orc.versao = versao
            except Exception as e:  # noqa: BLE001 — erro inesperado nunca deixa a tela girando
                self._resposta(f"✖ Não salvou: {e}", False)
                return None
        self.orc = salvo
        self.lbl_numero.setText(salvo.numero)
        self._resposta(f"✔ Salvo: orçamento {salvo.numero}", True)
        return salvo

    def _perguntar_conflito(self, atual: OrcamentoSalvo) -> int | None:
        while True:
            caixa = QMessageBox(self)
            caixa.setWindowTitle("Alguém salvou antes de você")
            caixa.setText(f"O orçamento {atual.numero} foi alterado por {atual.alterado_por}.")
            ver = caixa.addButton("Ver o que foi salvo", QMessageBox.ActionRole)
            por_cima = caixa.addButton("Salvar o meu por cima", QMessageBox.AcceptRole)
            caixa.addButton("Voltar", QMessageBox.RejectRole)
            caixa.exec()
            if caixa.clickedButton() is ver:
                QMessageBox.information(
                    self, "O que foi salvo",
                    f"Cliente: {atual.cliente}\nTotal: {dinheiro(atual.total)}\n"
                    f"Por: {atual.alterado_por} em {atual.alterado_em}")
                continue
            return atual.versao if caixa.clickedButton() is por_cima else None

    def abrir(self) -> None:
        dlg = DialogoAbrir(self.repo_orc, self.quem, self.cores, self)
        if dlg.exec() and dlg.escolhido:
            self.carregar_orcamento(dlg.escolhido)

    def carregar_orcamento(self, o: OrcamentoSalvo) -> None:
        self.orc = o
        self.lbl_numero.setText(o.numero)
        if self.combo.findText(o.cliente) < 0:
            self._carregar_clientes(o.cliente)
        self.definir_cliente(o.cliente)
        self.solicitante.setText(o.solicitante)
        self.endereco.setText(o.endereco)
        self.entrega.setText(o.data_entrega)
        self.aprovado.setText(o.aprovado_por)
        for combo, valor in ((self.condicao, o.condicao_pagamento), (self.local, o.local_entrega),
                             (self.servicos, o.servicos)):
            combo.setCurrentIndex(combo.findText(valor))
        self._ocupado = True
        for r in range(LINHAS):
            for c in EDITAVEIS:
                self.tabela.item(r, c).setText("")
        for r, i in enumerate(o.itens[:LINHAS]):
            self.tabela.item(r, C_LOTE).setText(i.lote)
            if i.largura_digitada is not None:
                self.tabela.item(r, C_LARG).setText(numero(i.largura_digitada, 1))
            if i.kg is not None:
                self.tabela.item(r, C_KG).setText(numero(i.kg, 3))
            base = (i.custo or 0) * (1 + (o.margem_cliente or 0))
            if i.negociado is not None and i.inicial and base > 0:
                desc = (i.inicial - i.negociado) / base * 100
                if abs(desc) >= 0.005:
                    self.tabela.item(r, C_DESC).setText(numero(desc, 2) + "%")
        self._ocupado = False
        self._recalcular()
        self.zerar_historico()
        self._resposta(f"Orçamento {o.numero} aberto.", None)

    def imprimir_capa(self) -> None:
        sem_preco = [r for r, res in enumerate(self._resultados)
                     if res.estado == OK and (res.preco is None or res.preco.negociado is None)]
        if sem_preco:
            return self._resposta("✖ Sem PDF: sem margem do cliente não há preço negociado.",
                                  False)
        if any(r.abaixo_do_piso for r in self._resultados) and not self.aprovado.text().strip():
            return self._resposta(
                "✖ Sem PDF: há item abaixo do piso. Preencha \"Aprovado por\".", False)
        if self.local.currentIndex() < 0:
            return self._resposta("✖ Sem PDF: escolha o local de entrega.", False)
        salvo = self.salvar()
        if salvo is None:
            return None
        pasta_pdf = self.pasta / "orcamentos_pdf"
        pasta_pdf.mkdir(parents=True, exist_ok=True)
        nome = f"Orcamento {salvo.numero.replace('/', '-')} - {salvo.cliente}.pdf"
        destino, _ = QFileDialog.getSaveFileName(
            self, "Salvar a capa em PDF", str(pasta_pdf / nome), "PDF (*.pdf)")
        if not destino:
            return None
        logo = self.pasta / "logo_mg_escuro.png"
        try:
            gerar_pdf(salvo, destino, logo if logo.is_file() else None, self.teste)
        except Exception as e:  # noqa: BLE001
            return self._resposta(f"✖ Não gerou o PDF: {e}", False)
        self._resposta(f"✔ PDF gerado: {Path(destino).name}", True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(destino))
        return None

    def novo(self) -> None:
        if QMessageBox.question(self, "Novo orçamento",
                                "Começar um orçamento novo? O que está na tela e não foi salvo "
                                "se perde.") != QMessageBox.Yes:
            return
        self.orc = None
        self.lbl_numero.setText("novo")
        for campo in (self.solicitante, self.endereco, self.entrega, self.aprovado):
            campo.setText("")
        self.condicao.setCurrentIndex(0)
        self.local.setCurrentIndex(-1)
        self.servicos.setCurrentIndex(0)
        self._ocupado = True
        for r in range(LINHAS):
            for c in EDITAVEIS:
                self.tabela.item(r, c).setText("")
        self._ocupado = False
        self._recalcular()
        self.zerar_historico()
        self._resposta("", None)


__all__ = ["JanelaPrincipal", "TEMAS"]
