import logging

from src.middlewares.error_handler import AppError, NotFoundError, ValidationError
from src.models import usuario_model

logger = logging.getLogger(__name__)


def listar() -> list[dict]:
    return usuario_model.get_all()


def buscar(usuario_id: int) -> dict:
    usuario = usuario_model.get_by_id(usuario_id)
    if usuario is None:
        raise NotFoundError("Usuário não encontrado")
    return usuario


def criar(dados: dict | None) -> dict:
    if not dados:
        raise ValidationError("Dados inválidos")
    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")
    novo_id = usuario_model.create(nome, email, senha)
    logger.info("Usuário criado email=%s", email)
    return {"id": novo_id}


def login(dados: dict | None) -> dict:
    if not dados:
        raise ValidationError("Dados inválidos")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not email or not senha:
        raise ValidationError("Email e senha são obrigatórios")
    usuario = usuario_model.login(email, senha)
    if usuario is None:
        logger.warning("Falha no login email=%s", email)
        raise AppError("Email ou senha inválidos", 401)
    logger.info("Login bem-sucedido email=%s", email)
    return usuario
