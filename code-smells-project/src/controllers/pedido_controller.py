import logging

from src.config.constants import STATUS_PEDIDO
from src.middlewares.error_handler import ValidationError
from src.models import pedido_model
from src.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


def criar(dados: dict | None, notifier: NotificationService) -> dict:
    if not dados:
        raise ValidationError("Dados inválidos")
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    resultado = pedido_model.criar(usuario_id, itens)
    notifier.pedido_criado(resultado["pedido_id"], usuario_id)
    return resultado


def listar_por_usuario(usuario_id: int) -> list[dict]:
    return pedido_model.get_by_usuario(usuario_id)


def listar_todos() -> list[dict]:
    return pedido_model.get_all()


def atualizar_status(pedido_id: int, dados: dict | None, notifier: NotificationService) -> None:
    if not dados:
        raise ValidationError("Dados inválidos")
    novo_status = dados.get("status", "")
    if novo_status not in STATUS_PEDIDO:
        raise ValidationError("Status inválido")
    pedido_model.atualizar_status(pedido_id, novo_status)
    notifier.status_atualizado(pedido_id, novo_status)
    logger.info("Status do pedido %s atualizado para %s", pedido_id, novo_status)
