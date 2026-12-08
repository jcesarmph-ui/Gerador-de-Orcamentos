"""Visual A "Cinza" (barra lateral, Trebuchet MS): escuro (padrão) e claro, por pessoa (sol/lua).

Significado das cores (regra do usuário): vermelho só no botão principal e em erros; amarelo em
todo aviso; verde no que está certo.
"""

from PySide6.QtWidgets import QApplication

from orcamentos.interface.tema_icones import arquivo_do_icone

TEMAS = {
    "escuro": dict(
        fundo="#1e1e1e", caixa="#2a2a2a", campo="#181818", borda="#4a4a4a", acento="#626262",
        texto="#eeeeee", mudo="#a0a0a0", aviso="#ffd54f", certo="#43a047", erro="#ef5350",
        hover="#353535", selecao="#444444", titulo="#ffffff", link="#64b5f6"),
    "claro": dict(
        fundo="#d4d4d4", caixa="#e6e6e6", campo="#f7f7f7", borda="#8a8a8a", acento="#4a4a4a",
        texto="#1a1a1a", mudo="#555555", aviso="#8d6e00", certo="#2e7d32", erro="#c62828",
        hover="#d9d9d9", selecao="#c4c4c4", titulo="#1a1a1a", link="#1565c0"),
}
FONTE = '"Trebuchet MS", "Segoe UI", sans-serif'


def qss(t: dict[str, str]) -> str:
    seta = arquivo_do_icone("expand_more", t["titulo"])
    return f"""
* {{ font-family: {FONTE}; font-size: 12pt; color: {t['texto']}; }}
QMainWindow, QDialog, QMessageBox, #fundo {{ background: {t['fundo']}; }}
QLabel {{ background: transparent; }}
#cabecalho {{ background: {t['caixa']}; border-bottom: 1px solid {t['borda']}; }}
#titulo {{ font-size: 18pt; font-weight: bold; letter-spacing: 3px; }}
#versao, #dica {{ color: {t['mudo']}; font-size: 10pt; }}
#dica {{ font-style: italic; }}
#modo {{ background: #000000; color: #ffffff; font-size: 9pt; padding: 2px 8px;
    border-radius: 3px; }}
#lateral {{ background: {t['caixa']}; border-right: 1px solid {t['borda']}; }}
#lateral QPushButton {{ text-align: left; border: 0; padding: 10px 12px; border-radius: 8px;
    color: {t['mudo']}; background: transparent; }}
#lateral QPushButton:hover {{ background: {t['campo']}; color: {t['texto']}; }}
#lateral QPushButton#ativo {{ background: {t['acento']}; color: #ffffff; font-weight: bold; }}
#caixa {{ background: {t['caixa']}; border: 1px solid {t['borda']}; border-radius: 10px; }}
#rotulo {{ color: {t['mudo']}; font-size: 9pt; letter-spacing: 1px; }}
#destaque {{ font-size: 15pt; font-weight: bold; }}
QLineEdit, QComboBox {{ background: {t['campo']}; border: 1px solid {t['borda']};
    border-radius: 7px; padding: 6px 10px; selection-background-color: {t['selecao']}; }}
QLineEdit:focus, QComboBox:focus {{ border: 1px solid {t['acento']}; }}
QComboBox::drop-down {{ border: 0; width: 30px; }}
QComboBox::down-arrow {{ image: url({seta}); width: 20px; height: 20px; }}
QComboBox QAbstractItemView, #listaSugestoes {{ background: {t['campo']}; color: {t['texto']};
    border: 1px solid {t['borda']}; selection-background-color: {t['selecao']};
    selection-color: {t['texto']}; outline: 0; }}
QPushButton {{ background: transparent; border: 1px solid {t['borda']}; border-radius: 8px;
    padding: 8px 16px; }}
QPushButton:hover {{ background: {t['hover']}; }}
QPushButton:pressed {{ padding-top: 10px; padding-bottom: 6px; }}
QPushButton:disabled {{ color: {t['mudo']}; }}
QPushButton#principal {{ background: #c62828; color: #ffffff; border: 0; font-weight: bold;
    font-size: 14pt; padding: 10px 30px; }}
QPushButton#principal:hover {{ background: #e53935; }}
QPushButton#link {{ border: 0; padding: 0 4px; color: {t['link']}; text-decoration: underline; }}
QPushButton#tema {{ background: {t['campo']}; padding: 5px; min-width: 24px; }}
#faixaAviso {{ background: #ffd54f; color: #111111; border-radius: 8px; padding: 8px 12px;
    font-weight: bold; }}
#aviso {{ color: {t['aviso']}; font-weight: bold; }}
#erro {{ color: {t['erro']}; font-weight: bold; }}
#certo {{ color: {t['certo']}; font-weight: bold; }}
QTableWidget {{ background: {t['caixa']}; border: 1px solid {t['borda']}; border-radius: 10px;
    gridline-color: {t['borda']}; selection-background-color: {t['selecao']};
    selection-color: {t['texto']}; }}
QTableWidget::item {{ padding: 4px 6px; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section {{ background: {t['caixa']}; color: {t['mudo']}; border: 0;
    border-bottom: 1px solid {t['borda']}; padding: 8px 6px; font-size: 9pt; }}
QTableCornerButton::section {{ background: {t['caixa']}; border: 0; }}
QScrollBar:vertical, QScrollBar:horizontal {{ background: {t['caixa']}; border: 0; }}
QScrollBar::handle {{ background: {t['borda']}; border-radius: 4px; min-height: 24px;
    min-width: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QToolTip {{ background: {t['campo']}; color: {t['texto']}; border: 1px solid {t['borda']};
    padding: 4px; }}
"""


def aplicar_tema(nome: str) -> dict[str, str]:
    t = TEMAS.get(nome, TEMAS["escuro"])
    QApplication.instance().setStyleSheet(qss(t))
    return t
