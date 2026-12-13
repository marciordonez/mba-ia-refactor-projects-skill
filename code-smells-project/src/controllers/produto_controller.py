import logging

from src.config.constants import CATEGORIAS_VALIDAS, MAX_NOME_PRODUTO, MIN_NOME_PRODUTO
from src.middlewares.error_handler import NotFoundError, ValidationError
from src.models import produto_model

logger = logging.getLogger(__name__)


def _validate_produto(dados: dict | None) -> dict:
    if not dados:
        raise ValidationError("Dados inválidos")
    for campo, rotulo in (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque")):
        if campo not in dados:
            raise ValidationError(f"{rotulo} é obrigatório")
    preco = dados["preco"]
    estoque = dados["estoque"]
    nome = str(dados["nome"]).strip()
    if not isinstance(preco, (int, float)) or preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if not isinstance(estoque, int) or estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(nome) < MIN_NOME_PRODUTO:
        raise ValidationError("Nome muito curto")
    if len(nome) > MAX_NOME_PRODUTO:
        raise ValidationError("Nome muito longo")
    categoria = dados.get("categoria", "geral")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError(f"Categoria inválida. Válidas: {sorted(CATEGORIAS_VALIDAS)}")
    return {
        "nome": nome,
        "descricao": dados.get("descricao", ""),
        "preco": preco,
        "estoque": estoque,
        "categoria": categoria,
    }


def listar() -> list[dict]:
    return produto_model.get_all()


def buscar(produto_id: int) -> dict:
    produto = produto_model.get_by_id(produto_id)
    if produto is None:
        raise NotFoundError("Produto não encontrado")
    return produto


def criar(dados: dict | None) -> dict:
    campos = _validate_produto(dados)
    novo_id = produto_model.create(**campos)
    logger.info("Produto criado id=%s", novo_id)
    return {"id": novo_id}


def atualizar(produto_id: int, dados: dict | None) -> None:
    if produto_model.get_by_id(produto_id) is None:
        raise NotFoundError("Produto não encontrado")
    campos = _validate_produto(dados)
    produto_model.update(produto_id, **campos)


def deletar(produto_id: int) -> None:
    if produto_model.get_by_id(produto_id) is None:
        raise NotFoundError("Produto não encontrado")
    produto_model.delete(produto_id)
    logger.info("Produto deletado id=%s", produto_id)


def buscar_com_filtros(termo: str, categoria: str | None,
                       preco_min: str | None, preco_max: str | None) -> list[dict]:
    min_val = float(preco_min) if preco_min is not None else None
    max_val = float(preco_max) if preco_max is not None else None
    return produto_model.search(termo, categoria, min_val, max_val)
