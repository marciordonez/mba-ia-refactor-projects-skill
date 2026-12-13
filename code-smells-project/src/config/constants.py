CATEGORIAS_VALIDAS = frozenset({"informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"})
STATUS_PEDIDO = frozenset({"pendente", "aprovado", "enviado", "entregue", "cancelado"})
STATUS_PENDENTE = "pendente"

MIN_NOME_PRODUTO = 2
MAX_NOME_PRODUTO = 200

# (limite mínimo de faturamento, percentual de desconto), do maior para o menor
DESCONTO_POR_FATURAMENTO = ((10_000, 0.10), (5_000, 0.05), (1_000, 0.02))

PRODUTO_FIELDS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")
USER_PUBLIC_FIELDS = ("id", "nome", "email", "tipo", "criado_em")
