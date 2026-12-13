from src.database import get_connection
from src.config.constants import PRODUTO_FIELDS


def _to_produto(row) -> dict:
    return {field: row[field] for field in PRODUTO_FIELDS}


def get_all() -> list[dict]:
    rows = get_connection().execute("SELECT * FROM produtos").fetchall()
    return [_to_produto(row) for row in rows]


def get_by_id(produto_id: int) -> dict | None:
    row = get_connection().execute(
        "SELECT * FROM produtos WHERE id = ?", (produto_id,)
    ).fetchone()
    return _to_produto(row) if row else None


def create(nome: str, descricao: str, preco: float, estoque: int, categoria: str) -> int:
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        (nome, descricao, preco, estoque, categoria),
    )
    conn.commit()
    return cursor.lastrowid


def update(produto_id: int, nome: str, descricao: str, preco: float, estoque: int, categoria: str) -> None:
    conn = get_connection()
    conn.execute(
        "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
        (nome, descricao, preco, estoque, categoria, produto_id),
    )
    conn.commit()


def delete(produto_id: int) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
    conn.commit()


def search(termo: str = "", categoria: str | None = None,
           preco_min: float | None = None, preco_max: float | None = None) -> list[dict]:
    sql, params = "SELECT * FROM produtos WHERE 1=1", []
    if termo:
        sql += " AND (nome LIKE ? OR descricao LIKE ?)"
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        sql += " AND categoria = ?"
        params.append(categoria)
    if preco_min is not None:
        sql += " AND preco >= ?"
        params.append(preco_min)
    if preco_max is not None:
        sql += " AND preco <= ?"
        params.append(preco_max)
    rows = get_connection().execute(sql, params).fetchall()
    return [_to_produto(row) for row in rows]
