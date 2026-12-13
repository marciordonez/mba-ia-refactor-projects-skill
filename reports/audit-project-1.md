# Architecture Audit Report — code-smells-project

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-12

## Summary
CRITICAL: 6 | HIGH: 6 | MEDIUM: 6 | LOW: 5

| # | Severity | ID | Finding | Location |
|---|---|---|---|---|
| 1 | CRITICAL | AP-01 | SQL Injection | models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-130, 289-299 |
| 2 | CRITICAL | AP-02 | Hardcoded Credentials | app.py:7, controllers.py:289 |
| 3 | CRITICAL | AP-03 | God File | models.py:1-314 |
| 4 | CRITICAL | AP-04 | Dangerous Unprotected Endpoints | app.py:47-78 |
| 5 | CRITICAL | AP-05 | Insecure Password Storage | database.py:75-83, models.py:109-131 |
| 6 | CRITICAL | AP-06 | Sensitive Data Exposure | models.py:79-103, controllers.py:285-290 |
| 7 | HIGH | AP-07 | Fat Controller | controllers.py:24-96 |
| 8 | HIGH | AP-08 | Global Mutable State | database.py:4, 8 |
| 9 | HIGH | AP-09 | Tight Coupling without DI | models.py:1, controllers.py:3 |
| 10 | HIGH | AP-10 | Multi-step Write without Transaction Atomicity | models.py:133-168 |
| 11 | HIGH | AP-12 | Insecure Runtime Configuration | app.py:7-9, 88 |
| 12 | HIGH | AP-13 | Missing Authentication/Authorization | app.py:11-30 |
| 13 | MEDIUM | AP-14 | Queries N+1 | models.py:171-233 |
| 14 | MEDIUM | AP-15 | Duplicated/Inconsistent Validation | controllers.py:24-96 |
| 15 | MEDIUM | AP-16 | Generic Error Handling / No Central Handler | controllers.py (16 handlers) |
| 16 | MEDIUM | AP-17 | Duplicated Code | models.py:4-313 |
| 17 | MEDIUM | AP-18 | Inefficient Aggregation | models.py:239-253 |
| 18 | MEDIUM | AP-19 | Side Effects Coupled to Flow | controllers.py:208-210, 247-250 |
| 19 | LOW | AP-21 | Magic Numbers and Strings | models.py:256-262, controllers.py:52, 242 |
| 20 | LOW | AP-22 | Bad Naming | models.py:187, 192, 219, 223 |
| 21 | LOW | AP-23 | Dead Imports | database.py:2, models.py:2 |
| 22 | LOW | AP-24 | print as Log Mechanism | controllers.py:8-219, app.py:56, 83-85 |
| 23 | LOW | AP-25 | Non-idiomatic / Verbose Code | controllers.py:8, 54, 57; models.py:47-50 |

## Findings

### [CRITICAL] SQL Injection
ID: AP-01
File: models.py:47-50, 57-61, 109-111, 126-130, 289-299 (principais); models.py:28, 68, 92, 174, 279-281 (params inteiros)
Description: Todas as queries que recebem entrada do usuário são montadas por concatenação de string — sem nenhum placeholder. As ocorrências mais críticas são: `login_usuario` (email e senha diretamente na query, bypass de autenticação com `' OR '1'='1`), `buscar_produtos` (parâmetro `termo` livre), e as funções de criação/atualização de produto e usuário (campos de texto do body). Em `app.py:69`, o endpoint `/admin/query` executa diretamente o valor `dados["sql"]` recebido do request (coberto também por AP-04).
Evidence:
```python
cursor.execute(
    "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"
)
```
Impact: Bypass completo de login com `' OR '1'='1`; leitura, alteração e exclusão arbitrária de qualquer tabela; extração de senhas e dados pessoais de todos os usuários.
Recommendation: Substituir toda concatenação por queries parametrizadas com `?` e tuplas de parâmetros em 100% das chamadas a `cursor.execute()` (Playbook: P-01).

---

### [CRITICAL] Hardcoded Credentials
ID: AP-02
File: app.py:7, controllers.py:289
Description: `SECRET_KEY` atribuída literalmente como `"minha-chave-super-secreta-123"` no código-fonte de `app.py`. O mesmo valor literal é repetido como campo `"secret_key"` na resposta JSON do endpoint `/health` em `controllers.py:289`, combinando com AP-06.
Evidence:
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
```
Impact: O segredo vazará junto com qualquer clone do repositório e não pode ser rotacionado por ambiente (dev/staging/prod) sem alterar o código.
Recommendation: Mover todos os valores de configuração sensíveis para variáveis de ambiente lidas com `os.environ.get()`, com um default seguro apenas para desenvolvimento. Criar `.env.example` documentando as variáveis (Playbook: P-02).

---

### [CRITICAL] God File
ID: AP-03
File: models.py:1-314
Description: `models.py` concentra 15 funções de acesso a dados de 4 domínios distintos (produtos, usuários, pedidos e relatórios) em 314 linhas, sem qualquer separação. As funções misturam serialização de dicionários, SQL bruto, lógica de baixa de estoque e cálculos de desconto — todas no mesmo arquivo.
Evidence:
```python
# domínio produtos: get_todos_produtos, get_produto_por_id, criar_produto,
#                   atualizar_produto, deletar_produto, buscar_produtos (linhas 4-313)
# domínio usuários: get_todos_usuarios, get_usuario_por_id, login_usuario,
#                   criar_usuario (linhas 72-131)
# domínio pedidos: criar_pedido, get_pedidos_usuario, get_todos_pedidos,
#                  atualizar_status_pedido (linhas 133-283)
# domínio relatórios: relatorio_vendas (linhas 235-273)
```
Impact: Impossível testar uma entidade em isolamento; qualquer alteração em produtos pode introduzir bugs silenciosos nas funções de pedidos ou usuários no mesmo arquivo.
Recommendation: Dividir em módulos por domínio — `src/models/produto_model.py`, `src/models/usuario_model.py`, `src/models/pedido_model.py`, `src/models/relatorio_model.py` — com cada arquivo responsável exclusivamente pelo seu domínio (Playbook: P-03).

---

### [CRITICAL] Dangerous Unprotected Endpoints
ID: AP-04
File: app.py:47-57, app.py:59-78
Description: `POST /admin/reset-db` apaga todas as linhas das quatro tabelas sem nenhuma checagem de autenticação ou autorização. `POST /admin/query` aceita qualquer SQL do campo `"sql"` do request e o executa diretamente via `cursor.execute(query)`, sem filtragem, sem autenticação. Qualquer cliente HTTP pode destruir ou exfiltrar todo o banco.
Evidence:
```python
@app.route("/admin/query", methods=["POST"])
def executar_query():
    dados = request.get_json()
    query = dados.get("sql", "")
    ...
    cursor.execute(query)
```
Impact: Exfiltração completa do banco (incluindo senhas), destruição irreversível de todos os dados, e execução arbitrária de SQL de qualquer origem, sem autenticação.
Recommendation: Remover `/admin/query` (execução arbitrária não tem uso legítimo em API). Proteger `/admin/reset-db` com flag `ENABLE_ADMIN_ENDPOINTS` desabilitada por padrão (Playbook: P-15).

---

### [CRITICAL] Insecure Password Storage
ID: AP-05
File: database.py:75-83, models.py:122-131, models.py:109-111
Description: As senhas são armazenadas em texto puro em toda a pilha: o seed insere literais `"admin123"`, `"123456"`, `"senha123"` diretamente na coluna `senha`; `criar_usuario` persiste a senha recebida sem qualquer hash; `login_usuario` compara a senha em texto puro diretamente na query SQL.
Evidence:
```python
usuarios = [
    ("Admin", "admin@loja.com", "admin123", "admin"),
    ("João Silva", "joao@email.com", "123456", "cliente"),
]
```
Impact: Um vazamento do arquivo `loja.db` expõe as senhas reais de todos os usuários. A combinação com AP-01 (SQL injection no login) permite extrair essas senhas diretamente via query.
Recommendation: Substituir por `werkzeug.security.generate_password_hash` (scrypt por padrão no Werkzeug 3.x) no cadastro e verificar com `check_password_hash` no login. Regravar o seed com os hashes gerados para o login continuar funcionando (Playbook: P-09).

---

### [CRITICAL] Sensitive Data Exposure
ID: AP-06
File: models.py:83, 99; controllers.py:285-290
Description: `get_todos_usuarios` e `get_usuario_por_id` incluem `"senha": row["senha"]` no dicionário serializado, expondo a senha de todos os usuários em qualquer `GET /usuarios` ou `GET /usuarios/<id>`. O health check `/health` retorna `secret_key`, `db_path`, `debug=True` e `ambiente="producao"` no corpo JSON.
Evidence:
```python
"db_path": "loja.db",
"debug": True,
"secret_key": "minha-chave-super-secreta-123"
```
Impact: Senhas de todos os usuários (mesmo em texto puro — AP-05) são retornadas em qualquer listagem de usuários. O health check expõe o valor de `SECRET_KEY` a qualquer cliente, invalidando qualquer proteção baseada nesse segredo. Viola LGPD e princípio do mínimo privilégio.
Recommendation: Criar DTOs de serialização que excluam `senha` em todos os retornos de usuário; remover `secret_key`, `db_path` e flags internas do health check, substituindo por campos de status operacional (Playbook: P-10 + P-02).

---

### [HIGH] Fat Controller
ID: AP-07
File: controllers.py:24-62, controllers.py:64-96
Description: `criar_produto` tem 39 linhas que misturam: parsing do request, validação de tipos (`preco < 0`, `len(nome)`), aplicação de regras de negócio (lista de categorias válidas) e chamada ao model. `atualizar_produto` replica a mesma estrutura mas omite a validação de categoria (linhas 64-96), gerando divergência de comportamento entre create e update.
Evidence:
```python
categorias_validas = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
if categoria not in categorias_validas:
    return jsonify({"erro": "Categoria inválida. Válidas: " + str(categorias_validas)}), 400
```
Impact: A regra de categorias válidas vive no controller, não pode ser reutilizada nem testada sem HTTP. A divergência entre create e update permite criar produto com categoria inválida via PUT.
Recommendation: Mover regras de negócio e validações de domínio para o model/service. O controller deve apenas parsear o request, delegar ao model e formatar a resposta (Playbook: P-04).

---

### [HIGH] Global Mutable State
ID: AP-08
File: database.py:4, 8
Description: `db_connection` é uma variável de módulo inicializada como `None` e reatribuída dentro de `get_db()` via `global db_connection`. Essa conexão singleton é compartilhada entre todos os requests simultâneos.
Evidence:
```python
db_connection = None   # módulo

def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect(db_path, check_same_thread=False)
```
Impact: Estado mutável compartilhado entre requests gera condições de corrida; `check_same_thread=False` mascara o problema sem resolvê-lo. Testes são não determinísticos porque um teste suja o estado de outro.
Recommendation: Substituir o singleton global por uma fábrica de conexão sem estado externo; usar `flask.g` para escopar a conexão ao request (Playbook: P-05).

---

### [HIGH] Tight Coupling without Dependency Injection
ID: AP-09
File: models.py:1, controllers.py:3
Description: Todos os models importam `get_db` diretamente (`from database import get_db`) e chamam `get_db()` em cada função. `controllers.py` também importa `get_db` diretamente para o `health_check`. Nenhuma função recebe a conexão como parâmetro — a dependência é resolvida por import-time global em toda a codebase.
Evidence:
```python
from database import get_db   # models.py:1 e controllers.py:3

def get_todos_produtos():
    db = get_db()   # hard-dependency no singleton global
```
Impact: Impossível trocar o backend de banco (ex.: PostgreSQL, banco de testes in-memory) sem alterar todos os arquivos. Testes unitários não conseguem injetar um fake/mock de conexão.
Recommendation: Criar um composition root em `src/app.py` que exponha uma fábrica, e usar `flask.g` para escopar a conexão ao request (Playbook: P-05 + P-03).

---

### [HIGH] Multi-step Write without Transaction Atomicity
ID: AP-10
File: models.py:133-168
Description: `criar_pedido` executa uma sequência de escritas em duas fases: (1) loop de validação de estoque nas linhas 139-146; (2) INSERT em `pedidos` (linha 148-152); (3) loop de INSERT em `itens_pedido` + UPDATE de estoque (linhas 154-166). Não há `ROLLBACK` explícito em caso de exceção entre os passos, e a checagem de estoque e o decremento ficam separados no tempo — race condition clássica.
Evidence:
```python
for item in itens:
    cursor.execute("SELECT * FROM produtos WHERE id = " + str(item["produto_id"]))
    if produto["estoque"] < item["quantidade"]:   # check
        return {"erro": "Estoque insuficiente para " + produto["nome"]}
# ... INSERT pedido ...
cursor.execute("UPDATE produtos SET estoque = estoque - " + str(item["quantidade"]) + ...)
```
Impact: Dois requests simultâneos para o mesmo produto podem ambos passar na validação de estoque e decrementar abaixo de zero. Uma exceção entre o INSERT de pedido e os INSERT de itens deixa dados parcialmente escritos sem rollback automático.
Recommendation: Envolver toda a operação em `with conn:` (bloco de transação do sqlite3) para garantir commit atômico e rollback automático; mover a checagem e o decremento de estoque para a mesma instrução SQL (Playbook: P-12).

---

### [HIGH] Insecure Runtime Configuration
ID: AP-12
File: app.py:7-9, app.py:88
Description: `DEBUG = True` está hardcoded tanto em `app.config["DEBUG"]` quanto em `app.run(debug=True)`. O Werkzeug debugger (ativado por `debug=True`) expõe um console Python interativo no browser que permite execução remota de código. `CORS(app)` sem parâmetros libera todas as origens, e `host="0.0.0.0"` expõe o servidor em todas as interfaces.
Evidence:
```python
app.config["DEBUG"] = True
CORS(app)
...
app.run(host="0.0.0.0", port=5000, debug=True)
```
Impact: Em produção, o console do Werkzeug permite execução arbitrária de código Python no servidor. CORS aberto permite que qualquer site faça requests autenticados em nome do usuário.
Recommendation: Ler `DEBUG`, `HOST` e origens permitidas do CORS de variáveis de ambiente com defaults seguros (`DEBUG=False`, `HOST=127.0.0.1`, `CORS_ORIGINS=*`) (Playbook: P-02).

---

### [HIGH] Missing Authentication/Authorization
ID: AP-13
File: app.py:11-30
Description: Nenhum dos 19 endpoints possui middleware de autenticação. O campo `tipo` ("cliente"/"admin") existe na tabela `usuarios` mas nunca é verificado em nenhuma rota. Consequências diretas: `GET /usuarios` lista todos os usuários com senhas; `DELETE /produtos/<id>` apaga sem autenticação; `GET /relatorios/vendas` expõe dados financeiros a qualquer cliente; `POST /admin/reset-db` destrói o banco sem auth (AP-04).
Evidence:
```python
app.add_url_rule("/usuarios", "listar_usuarios", controllers.listar_usuarios, methods=["GET"])
app.add_url_rule("/relatorios/vendas", "relatorio_vendas", controllers.relatorio_vendas, methods=["GET"])
app.add_url_rule("/produtos/<int:id>", "deletar_produto", controllers.deletar_produto, methods=["DELETE"])
```
Impact: Qualquer cliente não autenticado acessa dados pessoais de todos os usuários, pode destruir dados e ler relatórios financeiros completos.
Recommendation: Implementar autenticação JWT ou sessão com verificação por middleware; verificar o campo `tipo` nas rotas administrativas. **Nota:** a implementação de auth muda o contrato de API (adiciona header obrigatório), portanto deve ser feita em uma PR separada e não está no escopo desta refatoração de Fase 3 (Playbook: P-15).

---

### [MEDIUM] Queries N+1
ID: AP-14
File: models.py:171-233
Description: `get_pedidos_usuario` e `get_todos_pedidos` executam queries aninhadas em 3 níveis: (1) SELECT todos os pedidos; (2) para cada pedido, SELECT todos os itens; (3) para cada item, SELECT o nome do produto. Com P pedidos e I itens por pedido, isso gera 1 + P + P×I queries por request.
Evidence:
```python
cursor2 = db.cursor()
cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
itens = cursor2.fetchall()
for item in itens:
    cursor3 = db.cursor()
    cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
Impact: Latência cresce linearmente com o volume de pedidos e itens; com 100 pedidos de 5 itens cada, são 601 queries por request GET /pedidos.
Recommendation: Substituir pelos loops por uma query com JOIN entre `pedidos`, `itens_pedido` e `produtos`, retornando todos os dados necessários em uma única viagem ao banco (Playbook: P-06).

---

### [MEDIUM] Duplicated/Inconsistent Validation
ID: AP-15
File: controllers.py:24-62, controllers.py:64-96
Description: A validação dos campos de produto está duplicada entre `criar_produto` e `atualizar_produto`, mas com divergência: `criar_produto` valida a categoria contra `categorias_validas` (linhas 52-54); `atualizar_produto` não contém essa validação, permitindo atualizar um produto para uma categoria inválida via PUT.
Evidence:
```python
# criar_produto (linhas 52-54) — validação presente:
categorias_validas = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
if categoria not in categorias_validas:
    return jsonify({"erro": "Categoria inválida. Válidas: " + str(categorias_validas)}), 400
# atualizar_produto (linhas 64-96) — validação ausente
```
Impact: Regras de domínio divergentes entre criação e atualização; produtos podem ser atualizados para categorias não permitidas, corrompendo dados silenciosamente.
Recommendation: Centralizar a lógica de validação de produto em um único validador ou no model, chamado por ambas as funções (Playbook: P-11).

---

### [MEDIUM] Generic Error Handling / No Central Handler
ID: AP-16
File: controllers.py:11, 22, 61, 95, 108, 125, 134, 143, 164, 184, 219, 226, 234, 254, 261, 291
Description: O padrão `except Exception as e: return jsonify({"erro": str(e)}), 500` está repetido em todas as 16 funções de controller. Não há `@app.errorhandler` centralizado. `str(e)` envia a mensagem de exceção Python diretamente ao cliente, podendo expor nomes de tabelas, paths de arquivo ou stack traces.
Evidence:
```python
except Exception as e:
    print("ERRO: " + str(e))
    return jsonify({"erro": str(e)}), 500
```
Impact: Detalhes internos da aplicação (mensagens do sqlite3, paths, etc.) são vazados para clientes maliciosos que podem usá-los para refinar ataques. Código de tratamento de erro duplicado em 16 lugares.
Recommendation: Registrar um `@app.errorhandler(Exception)` central em `src/middlewares/error_handler.py`; retornar mensagens genéricas ao cliente e logar o detalhe internamente (Playbook: P-08).

---

### [MEDIUM] Duplicated Code
ID: AP-17
File: models.py:12-21, 30-40, 303-313; models.py:171-200, 203-233
Description: O dicionário de serialização de produto (`id, nome, descricao, preco, estoque, categoria, ativo, criado_em`) está copiado identicamente em três funções: `get_todos_produtos` (linhas 12-21), `get_produto_por_id` (linhas 30-40) e `buscar_produtos` (linhas 303-313). Além disso, `get_pedidos_usuario` e `get_todos_pedidos` são quase idênticas (difere apenas no WHERE), duplicando todo o padrão N+1.
Evidence:
```python
# mesmo bloco em get_todos_produtos:12-21, get_produto_por_id:30-40, buscar_produtos:303-313
result.append({
    "id": row["id"], "nome": row["nome"], "descricao": row["descricao"],
    "preco": row["preco"], "estoque": row["estoque"], "categoria": row["categoria"],
    "ativo": row["ativo"], "criado_em": row["criado_em"]
})
```
Impact: Correções (ex.: adicionar campo, remover senha) precisam ser feitas em múltiplos lugares; as cópias já divergem (AP-15).
Recommendation: Extrair um único método `_to_produto(row)` por entidade; unificar `get_pedidos_usuario` e `get_todos_pedidos` com um parâmetro `usuario_id=None` (Playbook: P-04 + P-10).

---

### [MEDIUM] Inefficient Aggregation
ID: AP-18
File: models.py:239-253
Description: `relatorio_vendas` executa 5 queries separadas ao banco: `COUNT(*)` total, `SUM(total)`, e três `COUNT(*) WHERE status = X` (pendente, aprovado, cancelado). Isso poderia ser feito em 2 queries: uma com `GROUP BY status` e outra com `SUM`.
Evidence:
```python
cursor.execute("SELECT COUNT(*) FROM pedidos WHERE status = 'pendente'")
pendentes = cursor.fetchone()[0]
cursor.execute("SELECT COUNT(*) FROM pedidos WHERE status = 'aprovado'")
aprovados = cursor.fetchone()[0]
cursor.execute("SELECT COUNT(*) FROM pedidos WHERE status = 'cancelado'")
cancelados = cursor.fetchone()[0]
```
Impact: 5 round-trips ao banco para dados que poderiam ser obtidos em 1-2 queries; a carga cresce a cada novo status adicionado.
Recommendation: Substituir por `SELECT status, COUNT(*) as qtd FROM pedidos GROUP BY status` para obter contagens por status em uma única query (Playbook: P-06).

---

### [MEDIUM] Side Effects Coupled to Flow
ID: AP-19
File: controllers.py:208-210, controllers.py:247-250
Description: `criar_pedido` chama diretamente três `print("ENVIANDO EMAIL/SMS/PUSH: ...")` inline no fluxo principal de criação do pedido. `atualizar_status_pedido` faz o mesmo com notificações de aprovação e cancelamento. Esses `print`s simulam notificações que, em produção, seriam chamadas a serviços externos acopladas ao request HTTP.
Evidence:
```python
print("ENVIANDO EMAIL: Pedido " + str(resultado["pedido_id"]) + " criado para usuario " + str(usuario_id))
print("ENVIANDO SMS: Seu pedido foi recebido!")
print("ENVIANDO PUSH: Novo pedido recebido pelo sistema")
```
Impact: Quando esses `print`s forem substituídos por integrações reais, qualquer falha no envio de email/SMS vai abortar a criação do pedido; a lógica de notificação fica presa no controller sem possibilidade de reuso ou troca.
Recommendation: Extrair para um `NotificationService` injetável que encapsule as chamadas a serviços externos; o controller invoca o service após a operação de negócio ser concluída com sucesso (Playbook: P-17).

---

### [LOW] Magic Numbers and Strings
ID: AP-21
File: models.py:256-262, controllers.py:52, controllers.py:242
Description: Thresholds de desconto (10000, 5000, 1000) e taxas (0.1, 0.05, 0.02) estão literais em `relatorio_vendas`. As listas de categorias válidas e status válidos de pedido estão como literais inline em dois controllers diferentes, sem compartilhar uma constante.
Evidence:
```python
if faturamento > 10000:
    desconto = faturamento * 0.1
elif faturamento > 5000:
    desconto = faturamento * 0.05
elif faturamento > 1000:
    desconto = faturamento * 0.02
```
Impact: Alterar uma regra de negócio (ex.: novo threshold) exige buscar e editar literais espalhados pelo código; listas duplicadas divergem (AP-15 já demonstra isso com categorias).
Recommendation: Definir constantes nomeadas em `src/config/constants.py`: `CATEGORIAS_VALIDAS`, `STATUS_PEDIDO`, `DESCONTO_POR_FATURAMENTO` (Playbook: P-13).

---

### [LOW] Bad Naming
ID: AP-22
File: models.py:187, 192, 219, 223
Description: Cursores auxiliares nomeados `cursor2` e `cursor3` nos loops de N+1 de `get_pedidos_usuario` e `get_todos_pedidos`. O nome não comunica propósito. Em `controllers.py:56` e `controllers.py:160`, a variável local `id` shadeia o built-in Python.
Evidence:
```python
cursor2 = db.cursor()
cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
...
cursor3 = db.cursor()
cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
Impact: Reduz legibilidade e dificulta manutenção; `id = models.criar_produto(...)` pode causar bugs sutis se houver refatoração posterior.
Recommendation: Renomear para nomes descritivos ao mover o código para a nova estrutura (Playbook: P-03/P-04).

---

### [LOW] Dead Imports
ID: AP-23
File: database.py:2, models.py:2
Description: `import os` em `database.py` é importado mas nenhuma função do módulo usa o namespace `os`. `import sqlite3` em `models.py` é importado mas o acesso ao banco é feito exclusivamente via `get_db()` importado de `database` — `sqlite3` nunca é referenciado diretamente em `models.py`.
Evidence:
```python
import os    # database.py:2 — nunca usado
import sqlite3  # models.py:2 — nunca usado diretamente
```
Impact: Baixo — apenas polui o namespace e gera confusão sobre dependências reais do módulo.
Recommendation: Remover ambos os imports mortos durante a refatoração.

---

### [LOW] print as Log Mechanism
ID: AP-24
File: controllers.py:8, 11, 57, 106, 161, 179, 181, 208-210, 219, 248, 250; app.py:56, 83-85
Description: 16 chamadas a `print()` em `controllers.py` e 4 em `app.py` servem como mecanismo de log — incluindo banners de startup, rastreamento de operações e mensagens de erro. Não há níveis de severidade, timestamps, nem como desligar o output em produção.
Evidence:
```python
print("ENVIANDO EMAIL: Pedido " + str(resultado["pedido_id"]) + " criado para usuario " + str(usuario_id))
print("ERRO CRITICO ao criar pedido: " + str(e))
```
Impact: Em produção, `print` vai para stdout sem estrutura; erros de segurança (como falhas de autenticação) não têm severidade destacada; impossível filtrar por nível ou redirecionar para um sistema de logs.
Recommendation: Substituir por `import logging; logger = logging.getLogger(__name__)` e usar `logger.info()`, `logger.error()` etc. (Playbook: P-16).

---

### [LOW] Non-idiomatic / Verbose Code
ID: AP-25
File: controllers.py:8, 54, 57; models.py:47-50, 57-61
Description: Concatenação de strings com `+ str(...)` é usada em vez de f-strings em toda a codebase. No `controllers.py:54`, `str(categorias_validas)` serializa uma lista para uma mensagem de erro. No `models.py:47-50` e `57-61`, as queries SQL também são montadas via concatenação em vez de f-strings — agravando o AP-01.
Evidence:
```python
print("Listando " + str(len(produtos)) + " produtos")
return jsonify({"erro": "Categoria inválida. Válidas: " + str(categorias_validas)}), 400
```
Impact: Código mais verboso e difícil de ler; o padrão de concatenação normaliza a abordagem que leva ao AP-01 (SQL injection por concatenação).
Recommendation: Adotar f-strings ao mover o código; para as queries SQL, usar placeholders `?` em vez de qualquer forma de interpolação (Playbook: simplificar ao mover).

---

## Deprecated APIs

Nenhuma API deprecated detectada para as versões declaradas. O projeto usa Flask 3.1.1 com sqlite3 puro (sem SQLAlchemy); as APIs obsoletas do catálogo (`before_first_request`, `FLASK_ENV`, `app.json_encoder`, `datetime.utcnow()`, `werkzeug.security` com método deprecado) não aparecem no código.

---

## Refactoring Plan (preview)

```
code-smells-project/
├── app.py                              # thin launcher: importa a app de src/
├── .env.example                        # template de variáveis de ambiente
├── requirements.txt                    # sem novas dependências
└── src/
    ├── config/settings.py              # configs via os.environ com defaults de dev
    ├── config/constants.py             # constantes de domínio (categorias, status, descontos)
    ├── database.py                     # fábrica de conexão via flask.g sem estado global
    ├── models/produto_model.py         # queries de produto com placeholders + _to_produto()
    ├── models/usuario_model.py         # queries de usuário + hash werkzeug.security
    ├── models/pedido_model.py          # queries de pedido com transação atômica + JOIN
    ├── models/relatorio_model.py       # agregação com GROUP BY único
    ├── controllers/produto_controller.py   # validação centralizada + delegação ao model
    ├── controllers/usuario_controller.py   # validação + delegação ao model
    ├── controllers/pedido_controller.py    # validação + delegação; sem side-effects inline
    ├── controllers/relatorio_controller.py # delegação direta ao model
    ├── views/produto_routes.py         # Blueprint: só roteamento + formatação HTTP
    ├── views/usuario_routes.py
    ├── views/pedido_routes.py
    ├── views/relatorio_routes.py
    ├── services/notification_service.py    # notificações extraídas do controller
    ├── middlewares/error_handler.py    # AppError, NotFoundError, ValidationError + handlers
    └── app.py                          # create_app() — composition root
```

================================
Total: 23 findings
================================
```
