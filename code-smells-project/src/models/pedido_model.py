from src.database import get_connection
from src.config.constants import STATUS_PENDENTE
from src.middlewares.error_handler import NotFoundError, ValidationError

_PEDIDOS_JOIN_SQL = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario,
           COALESCE(pr.nome, 'Desconhecido') AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _build_pedidos(rows) -> list[dict]:
    pedidos: dict[int, dict] = {}
    for r in rows:
        pedido = pedidos.setdefault(r["id"], {
            "id": r["id"],
            "usuario_id": r["usuario_id"],
            "status": r["status"],
            "total": r["total"],
            "criado_em": r["criado_em"],
            "itens": [],
        })
        if r["produto_id"] is not None:
            pedido["itens"].append({
                "produto_id": r["produto_id"],
                "produto_nome": r["produto_nome"],
                "quantidade": r["quantidade"],
                "preco_unitario": r["preco_unitario"],
            })
    return list(pedidos.values())


def criar(usuario_id: int, itens: list[dict]) -> dict:
    conn = get_connection()
    with conn:
        total = 0.0
        for item in itens:
            produto = conn.execute(
                "SELECT id, nome, preco, estoque FROM produtos WHERE id = ?",
                (item["produto_id"],),
            ).fetchone()
            if produto is None:
                raise NotFoundError(f"Produto {item['produto_id']} não encontrado")
            if produto["estoque"] < item["quantidade"]:
                raise ValidationError(f"Estoque insuficiente para {produto['nome']}")
            total += produto["preco"] * item["quantidade"]

        pedido_id = conn.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, STATUS_PENDENTE, total),
        ).lastrowid

        for item in itens:
            preco_unitario = conn.execute(
                "SELECT preco FROM produtos WHERE id = ?", (item["produto_id"],)
            ).fetchone()["preco"]
            conn.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) "
                "VALUES (?, ?, ?, ?)",
                (pedido_id, item["produto_id"], item["quantidade"], preco_unitario),
            )
            conn.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                (item["quantidade"], item["produto_id"]),
            )

    return {"pedido_id": pedido_id, "total": total}


def get_by_usuario(usuario_id: int) -> list[dict]:
    rows = get_connection().execute(
        _PEDIDOS_JOIN_SQL + " WHERE p.usuario_id = ? ORDER BY p.id",
        (usuario_id,),
    ).fetchall()
    return _build_pedidos(rows)


def get_all() -> list[dict]:
    rows = get_connection().execute(
        _PEDIDOS_JOIN_SQL + " ORDER BY p.id"
    ).fetchall()
    return _build_pedidos(rows)


def atualizar_status(pedido_id: int, novo_status: str) -> None:
    conn = get_connection()
    conn.execute(
        "UPDATE pedidos SET status = ? WHERE id = ?",
        (novo_status, pedido_id),
    )
    conn.commit()
