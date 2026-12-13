import logging

logger = logging.getLogger(__name__)


class NotificationService:
    def pedido_criado(self, pedido_id: int, usuario_id: int) -> None:
        logger.info(
            "Notificação: pedido %s criado para usuário %s", pedido_id, usuario_id
        )

    def status_atualizado(self, pedido_id: int, novo_status: str) -> None:
        logger.info(
            "Notificação: pedido %s status atualizado para %s", pedido_id, novo_status
        )
