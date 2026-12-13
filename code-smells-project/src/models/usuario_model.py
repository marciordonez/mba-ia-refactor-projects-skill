from werkzeug.security import check_password_hash, generate_password_hash

from src.database import get_connection
from src.config.constants import USER_PUBLIC_FIELDS


def _to_usuario_public(row) -> dict:
    return {field: row[field] for field in USER_PUBLIC_FIELDS}


def get_all() -> list[dict]:
    rows = get_connection().execute("SELECT * FROM usuarios").fetchall()
    return [_to_usuario_public(row) for row in rows]


def get_by_id(usuario_id: int) -> dict | None:
    row = get_connection().execute(
        "SELECT * FROM usuarios WHERE id = ?", (usuario_id,)
    ).fetchone()
    return _to_usuario_public(row) if row else None


def create(nome: str, email: str, senha: str, tipo: str = "cliente") -> int:
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, generate_password_hash(senha), tipo),
    )
    conn.commit()
    return cursor.lastrowid


def login(email: str, senha: str) -> dict | None:
    row = get_connection().execute(
        "SELECT * FROM usuarios WHERE email = ?", (email,)
    ).fetchone()
    if row is None or not check_password_hash(row["senha"], senha):
        return None
    return _to_usuario_public(row)
