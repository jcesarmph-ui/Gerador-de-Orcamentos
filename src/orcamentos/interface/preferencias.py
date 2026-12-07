"""O que cada pessoa escolheu (guardado por usuário do Windows): tema e arquivos importados."""

from PySide6.QtCore import QSettings


def _config() -> QSettings:
    return QSettings("MG Centro de Serviços", "Orcamentos")


def ler(chave: str, padrao: str = "") -> str:
    return str(_config().value(chave, padrao) or padrao)


def gravar(chave: str, valor: str) -> None:
    _config().setValue(chave, valor)
