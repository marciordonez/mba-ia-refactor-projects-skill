from flask import Blueprint, jsonify, request

from src.controllers import produto_controller

produto_bp = Blueprint("produtos", __name__)


@produto_bp.get("/produtos")
def listar_produtos():
    return jsonify({"dados": produto_controller.listar(), "sucesso": True}), 200


@produto_bp.get("/produtos/busca")
def buscar_produtos():
    resultados = produto_controller.buscar_com_filtros(
        termo=request.args.get("q", ""),
        categoria=request.args.get("categoria"),
        preco_min=request.args.get("preco_min"),
        preco_max=request.args.get("preco_max"),
    )
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


@produto_bp.get("/produtos/<int:produto_id>")
def buscar_produto(produto_id: int):
    return jsonify({"dados": produto_controller.buscar(produto_id), "sucesso": True}), 200


@produto_bp.post("/produtos")
def criar_produto():
    novo_id = produto_controller.criar(request.get_json(silent=True))
    return jsonify({"dados": novo_id, "sucesso": True, "mensagem": "Produto criado"}), 201


@produto_bp.put("/produtos/<int:produto_id>")
def atualizar_produto(produto_id: int):
    produto_controller.atualizar(produto_id, request.get_json(silent=True))
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


@produto_bp.delete("/produtos/<int:produto_id>")
def deletar_produto(produto_id: int):
    produto_controller.deletar(produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
