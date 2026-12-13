import logging
import os

from flask import Flask, jsonify
from flask_cors import CORS

from src.config.settings import Settings
from src.database import get_connection, init_app as init_database
from src.middlewares.error_handler import register_error_handlers
from src.services.notification_service import NotificationService
from src.views.pedido_routes import pedido_bp
from src.views.produto_routes import produto_bp
from src.views.relatorio_routes import relatorio_bp
from src.views.usuario_routes import usuario_bp


def create_app(settings=Settings) -> Flask:
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    app.config["DEBUG"] = settings.DEBUG
    app.config["DATABASE_PATH"] = settings.DATABASE_PATH

    CORS(app, origins=settings.CORS_ORIGINS)

    app.extensions["notifier"] = NotificationService()

    init_database(app)
    register_error_handlers(app)

    app.register_blueprint(produto_bp)
    app.register_blueprint(usuario_bp)
    app.register_blueprint(pedido_bp)
    app.register_blueprint(relatorio_bp)

    @app.get("/")
    def index():
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": settings.APP_VERSION,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        })

    @app.get("/health")
    def health_check():
        conn = get_connection()
        counts = {
            "produtos": conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0],
            "usuarios": conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0],
            "pedidos": conn.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0],
        }
        return jsonify({
            "status": "ok",
            "database": "connected",
            "counts": counts,
            "versao": settings.APP_VERSION,
        }), 200

    if settings.ENABLE_ADMIN_ENDPOINTS:
        _register_admin_routes(app)

    return app


def _register_admin_routes(app: Flask) -> None:
    from src.database import get_connection

    @app.post("/admin/reset-db")
    def reset_database():
        conn = get_connection()
        conn.execute("DELETE FROM itens_pedido")
        conn.execute("DELETE FROM pedidos")
        conn.execute("DELETE FROM produtos")
        conn.execute("DELETE FROM usuarios")
        conn.commit()
        logging.getLogger(__name__).warning("Banco de dados resetado via /admin/reset-db")
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200
