from src.database import get_connection
from src.config.constants import DESCONTO_POR_FATURAMENTO


def _calcular_desconto(faturamento: float) -> float:
    for limite, percentual in DESCONTO_POR_FATURAMENTO:
        if faturamento > limite:
            return faturamento * percentual
    return 0.0


def vendas() -> dict:
    conn = get_connection()

    row = conn.execute(
        "SELECT COUNT(*) AS total, COALESCE(SUM(total), 0) AS faturamento FROM pedidos"
    ).fetchone()
    total_pedidos = row["total"]
    faturamento = row["faturamento"]

    status_rows = conn.execute(
        "SELECT status, COUNT(*) AS qtd FROM pedidos GROUP BY status"
    ).fetchall()
    status_counts = {r["status"]: r["qtd"] for r in status_rows}

    desconto = _calcular_desconto(faturamento)
    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": status_counts.get("pendente", 0),
        "pedidos_aprovados": status_counts.get("aprovado", 0),
        "pedidos_cancelados": status_counts.get("cancelado", 0),
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }
