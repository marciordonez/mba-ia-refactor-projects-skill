# Playbook de Refatoração (Fase 3)

Transformações concretas para cada anti-pattern do [catálogo](anti-patterns-catalog.md). Cada padrão
traz **antes/depois** em Python (Flask) e/ou JavaScript (Express). Para outras stacks, aplique a
mesma ideia com as convenções da linguagem.

## Índice

| ID | Transformação | Resolve |
|---|---|---|
| P-01 | Queries parametrizadas | AP-01 |
| P-02 | Configuração por variáveis de ambiente | AP-02, AP-12 |
| P-03 | Dissolver God File/Class em camadas MVC | AP-03, AP-09, AP-22 |
| P-04 | Extrair regra de negócio do controller/rota | AP-07, AP-17 |
| P-05 | Estado global → escopo explícito + injeção de dependência | AP-08, AP-09 |
| P-06 | N+1 e agregações → JOIN / eager loading / GROUP BY | AP-14, AP-18 |
| P-07 | Callbacks → async/await | AP-11 |
| P-08 | Error handler centralizado | AP-16, AP-06 |
| P-09 | Hash de senha forte | AP-05 |
| P-10 | Serialização segura (sem dados sensíveis) | AP-06, AP-17 |
| P-11 | Validação centralizada | AP-15 |
| P-12 | Transações e integridade referencial | AP-10 |
| P-13 | Magic numbers → constantes nomeadas | AP-21 |
| P-14 | APIs deprecated → equivalentes modernos | AP-20 |
| P-15 | Remover/proteger endpoints perigosos | AP-04, AP-13 |
| P-16 | `print`/`console.log` → logger | AP-24 |
| P-17 | Efeitos colaterais → service injetável | AP-19 |

---

## P-01 — Queries parametrizadas

**Antes (Python / sqlite3)**
```python
cursor.execute("SELECT * FROM produtos WHERE id = " + str(id))
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
```

**Depois**
```python
cursor.execute("SELECT * FROM produtos WHERE id = ?", (id,))
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))  # senha conferida via hash (P-09)
```

**Filtros dinâmicos:** monte a query só com placeholders e acumule os parâmetros.
```python
def buscar(termo=None, categoria=None, preco_min=None, preco_max=None):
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
    return conn.execute(sql, params).fetchall()
```

**Antes (Node / sqlite3)**
```js
db.all(`SELECT * FROM users WHERE email = '${email}'`, cb);
```
**Depois**
```js
const user = await db.get('SELECT * FROM users WHERE email = ?', [email]);
```

> Nomes de tabela/coluna não aceitam placeholder. Se forem dinâmicos, valide contra uma whitelist.

---

## P-02 — Configuração por variáveis de ambiente

**Antes**
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.run(host="0.0.0.0", port=5000, debug=True)
```
```js
const config = { dbPass: "senha_super_secreta_prod_123", paymentGatewayKey: "pk_live_123", port: 3000 };
```

**Depois (Python — `src/config/settings.py`)**
```python
import os
import secrets


def _bool(value: str | None, default: bool = False) -> bool:
    return default if value is None else value.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)  # efêmera em dev
    DEBUG = _bool(os.environ.get("FLASK_DEBUG"), default=False)
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")  # restrinja em produção
```

**Depois (Node — `src/config/settings.js`)**
```js
const settings = Object.freeze({
  port: Number(process.env.PORT ?? 3000),
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY ?? '', // nunca literal
  dbUser: process.env.DB_USER ?? '',
  dbPass: process.env.DB_PASS ?? '',
});
module.exports = { settings };
```

**`.env.example` (versionado, sem valores reais)**
```
SECRET_KEY=
FLASK_DEBUG=false
PORT=5000
PAYMENT_GATEWAY_KEY=
```

> Mantenha o default de porta e de caminho do banco iguais aos originais para preservar o comando de
> execução e os dados. Nunca imprima segredos em logs.

---

## P-03 — Dissolver God File/Class em camadas MVC

**Antes:** `models.py` com SQL de produtos, usuários, pedidos e relatórios; `app.py` com rotas e SQL;
ou uma classe `AppManager` com `initDb()` + `setupRoutes()` + regra de pagamento.

**Depois (Python):**
```
src/
├── config/settings.py
├── database.py                    # get_connection(), init_db() (schema + seed)
├── models/produto_model.py        # SQL de produtos
├── models/usuario_model.py
├── models/pedido_model.py
├── controllers/produto_controller.py
├── controllers/pedido_controller.py
├── views/produto_routes.py        # Blueprint
├── middlewares/error_handler.py
└── app.py                         # create_app()
```

**Composition root (`src/app.py`)**
```python
from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.database import init_app as init_database
from src.middlewares.error_handler import register_error_handlers
from src.views.produto_routes import produto_bp
from src.views.pedido_routes import pedido_bp


def create_app(settings: type[Settings] = Settings) -> Flask:
    app = Flask(__name__)
    app.config.from_object(settings)
    CORS(app, origins=settings.CORS_ORIGINS)
    init_database(app)
    register_error_handlers(app)
    app.register_blueprint(produto_bp)
    app.register_blueprint(pedido_bp)
    return app
```

**Launcher na raiz (`app.py`): preserva `python app.py`**
```python
from src.app import create_app
from src.config.settings import Settings

app = create_app()

if __name__ == "__main__":
    app.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
```

**Depois (Node):** a classe `AppManager` desaparece.
```
src/
├── config/settings.js
├── database.js              # createDatabase(), initDb() — Promise wrapper
├── models/user.model.js
├── models/course.model.js
├── controllers/checkout.controller.js
├── services/payment.service.js
├── views/checkout.routes.js # express.Router()
├── middlewares/error-handler.js
├── app.js                   # createApp({ db })
└── server.js                # listen
```

---

## P-04 — Extrair regra de negócio do controller/rota

**Antes (Flask: rota com regra, query e formatação)**
```python
@task_bp.route('/tasks', methods=['GET'])
def get_tasks():
    tasks = Task.query.all()
    for t in tasks:
        task_data = {}
        task_data['id'] = t.id
        # ... 10 campos copiados
        if t.due_date:
            if t.due_date < datetime.utcnow():
                if t.status != 'done' and t.status != 'cancelled':
                    task_data['overdue'] = True
        # ...
```

**Depois**
```python
# src/models/task.py: a regra pertence à entidade
class Task(db.Model):
    def is_overdue(self) -> bool:
        return bool(self.due_date) and self.due_date < utcnow() and self.status not in CLOSED_STATUSES

    def to_dict(self) -> dict:
        return {..., "overdue": self.is_overdue()}

# src/controllers/task_controller.py: o fluxo
def list_tasks() -> list[dict]:
    return [task.to_dict(include_relations=True) for task in task_model.list_with_relations()]

# src/views/task_routes.py: apenas HTTP
@task_bp.get("/tasks")
def get_tasks():
    return jsonify(task_controller.list_tasks()), 200
```

**Antes (Express: regra de pagamento dentro da rota)**
```js
app.post('/api/checkout', (req, res) => {
  let status = cc.startsWith("4") ? "PAID" : "DENIED";
  // ... inserts aninhados
});
```

**Depois**
```js
// src/services/payment.service.js
function createPaymentService({ logger }) {
  return {
    charge({ cardNumber, amount }) {
      logger.info(`Cobrança de ${amount} no cartão final ${cardNumber.slice(-4)}`);
      return cardNumber.startsWith('4') ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    },
  };
}

// src/controllers/checkout.controller.js
function createCheckoutController({ courseModel, userModel, enrollmentModel, paymentService, db }) {
  return {
    async checkout({ name, email, password, courseId, cardNumber }) {
      const course = await courseModel.findActiveById(courseId);
      if (!course) throw new NotFoundError('Curso não encontrado');
      const status = paymentService.charge({ cardNumber, amount: course.price });
      if (status === PAYMENT_STATUS.DENIED) throw new PaymentDeniedError('Pagamento recusado');
      return db.transaction(async () => { /* user + enrollment + payment + audit (P-12) */ });
    },
  };
}

// src/views/checkout.routes.js: mapeia o contrato público (usr, eml...) para nomes claros
router.post('/api/checkout', asyncHandler(async (req, res) => {
  const { usr, eml, pwd, c_id, card } = req.body;
  if (!usr || !eml || !c_id || !card) return res.status(400).send('Bad Request');
  const result = await checkoutController.checkout({
    name: usr, email: eml, password: pwd, courseId: c_id, cardNumber: card,
  });
  res.status(200).json({ msg: 'Sucesso', enrollment_id: result.enrollmentId });
}));
```

---

## P-05 — Estado global → escopo explícito + injeção de dependência

**Antes (Python)**
```python
db_connection = None

def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("loja.db", check_same_thread=False)
    return db_connection
```

**Depois (`src/database.py`): conexão por request via `flask.g`**
```python
import sqlite3
from flask import current_app, g


def get_connection() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_connection(_exc=None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_app(app) -> None:
    app.teardown_appcontext(close_connection)
    with app.app_context():
        init_db(get_connection())  # schema + seed idempotente
```

**Antes (Node)**
```js
let globalCache = {};
let totalRevenue = 0;
function logAndCache(key, data) { globalCache[key] = data; }
module.exports = { globalCache, totalRevenue, logAndCache };
```

**Depois**
```js
// src/services/cache.service.js: estado encapsulado na instância
function createCacheService() {
  const store = new Map();
  return { set: (key, value) => store.set(key, value), get: (key) => store.get(key) };
}

// src/app.js: composition root injeta
const cache = createCacheService();
const checkoutController = createCheckoutController({ ..., cache });
```
> Remova estado exportado que ninguém lê (ex.: `totalRevenue`): é código morto (AP-23).

---

## P-06 — N+1 e agregações → JOIN / eager loading / GROUP BY

**Antes (SQL cru: 1 + N + N×M queries)**
```python
for row in pedidos:
    cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
    for item in cursor2.fetchall():
        cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```

**Depois (1 query + agrupamento em memória)**
```python
rows = conn.execute("""
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario,
           COALESCE(pr.nome, 'Desconhecido') AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    WHERE (? IS NULL OR p.usuario_id = ?)
    ORDER BY p.id
""", (usuario_id, usuario_id)).fetchall()

pedidos: dict[int, dict] = {}
for r in rows:
    pedido = pedidos.setdefault(r["id"], {
        "id": r["id"], "usuario_id": r["usuario_id"], "status": r["status"],
        "total": r["total"], "criado_em": r["criado_em"], "itens": [],
    })
    if r["produto_id"] is not None:
        pedido["itens"].append({
            "produto_id": r["produto_id"], "produto_nome": r["produto_nome"],
            "quantidade": r["quantidade"], "preco_unitario": r["preco_unitario"],
        })
return list(pedidos.values())
```

**ORM (SQLAlchemy): eager loading**
```python
# Antes: User.query.get(t.user_id) e Category.query.get(t.category_id) dentro do loop
# Depois
from sqlalchemy.orm import joinedload

tasks = db.session.execute(
    db.select(Task).options(joinedload(Task.user), joinedload(Task.category))
).scalars().all()
```

**Agregação no banco (em vez de N `COUNT` ou loops)**
```python
# Antes: 4 queries filter_by(status=...).count() + Task.query.all() para contar atrasadas
from sqlalchemy import func

counts = dict(db.session.execute(
    db.select(Task.status, func.count()).group_by(Task.status)
).all())
pending = counts.get("pending", 0)
```

**Node (relatório com 4 níveis de callback → 1 query)**
```js
const rows = await db.all(`
  SELECT c.id AS course_id, c.title, u.name AS student, p.amount, p.status
  FROM courses c
  LEFT JOIN enrollments e ON e.course_id = c.id
  LEFT JOIN users u ON u.id = e.user_id
  LEFT JOIN payments p ON p.enrollment_id = e.id
  ORDER BY c.id`);
```
> Monte a resposta no mesmo formato de antes (mesmas chaves e mesma ordem de cursos).

---

## P-07 — Callbacks → async/await

**Antes**
```js
this.db.get("SELECT * FROM courses WHERE id = ?", [cid], (err, course) => {
  this.db.get("SELECT id FROM users WHERE email = ?", [e], (err, user) => {
    this.db.run("INSERT INTO enrollments ...", [userId, cid], function (err) {
      self.db.run("INSERT INTO payments ...", [...], function (err) { /* ... */ });
    });
  });
});
```

**Depois (`src/database.js`: wrapper em Promise para `sqlite3`)**
```js
const sqlite3 = require('sqlite3');

function createDatabase(filename) {
  const raw = new sqlite3.Database(filename);
  const db = {
    run: (sql, params = []) => new Promise((resolve, reject) => {
      raw.run(sql, params, function onRun(err) {
        if (err) return reject(err);
        resolve({ lastID: this.lastID, changes: this.changes });
      });
    }),
    get: (sql, params = []) => new Promise((resolve, reject) => {
      raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    }),
    all: (sql, params = []) => new Promise((resolve, reject) => {
      raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    }),
    exec: (sql) => new Promise((resolve, reject) => {
      raw.exec(sql, (err) => (err ? reject(err) : resolve()));
    }),
    close: () => new Promise((resolve, reject) => raw.close((err) => (err ? reject(err) : resolve()))),
  };
  return db;
}
```

**Uso**
```js
const course = await courseModel.findActiveById(courseId);
const user = await userModel.findByEmail(email);
const { lastID: enrollmentId } = await enrollmentModel.create(userId, courseId);
```

> Com `sqlite3` em `':memory:'`, cada conexão é um banco diferente: crie **uma** instância no
> composition root, inicialize o schema/seed nela **antes** do `listen` (com `await`) e injete-a.

---

## P-08 — Error handler centralizado

**Antes (repetido em todas as funções)**
```python
try:
    ...
except Exception as e:
    print("ERRO: " + str(e))
    return jsonify({"erro": str(e)}), 500
```

**Depois (Python — `src/middlewares/error_handler.py`)**
```python
import logging
from flask import jsonify

logger = logging.getLogger(__name__)


class AppError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class NotFoundError(AppError):
    status_code = 404


class ValidationError(AppError):
    status_code = 400


def register_error_handlers(app, error_key: str = "erro") -> None:
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        return jsonify({error_key: err.message, "sucesso": False}), err.status_code

    @app.errorhandler(404)
    def handle_not_found(_err):
        return jsonify({error_key: "Recurso não encontrado"}), 404

    @app.errorhandler(Exception)
    def handle_unexpected(err: Exception):
        logger.exception("Erro inesperado: %s", err)
        return jsonify({error_key: "Erro interno do servidor"}), 500
```
> Use a chave de erro original do projeto (`"erro"` ou `"error"`) e inclua `"sucesso": False` só
> se o projeto já usava esse campo.

**Rota/controller depois**
```python
@produto_bp.get("/produtos/<int:id>")
def buscar_produto(id):
    return jsonify({"dados": produto_controller.buscar(id), "sucesso": True}), 200

# controller
def buscar(id: int) -> dict:
    produto = produto_model.find_by_id(id)
    if produto is None:
        raise NotFoundError("Produto não encontrado")
    return produto
```

**Depois (Express — `src/middlewares/error-handler.js`)**
```js
class AppError extends Error {
  constructor(message, statusCode = 400) { super(message); this.statusCode = statusCode; }
}
class NotFoundError extends AppError { constructor(m) { super(m, 404); } }

// Express 4 não captura rejeição de handlers async: envolva as rotas
const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

function errorHandler(logger) {
  // eslint-disable-next-line no-unused-vars
  return (err, req, res, next) => {
    if (err instanceof AppError) return res.status(err.statusCode).send(err.message);
    logger.error(err);
    return res.status(500).send('Erro interno');
  };
}
module.exports = { AppError, NotFoundError, asyncHandler, errorHandler };
```
> Registre `app.use(errorHandler(logger))` **depois** de todas as rotas. Mantenha `send` (texto)
> ou `json` conforme o contrato original de cada endpoint.

---

## P-09 — Hash de senha forte

**Antes**
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()            # Python
```
```js
function badCrypto(pwd) { /* base64 em loop */ }                  // Node
```

**Depois (Python — Werkzeug, já incluso no Flask; scrypt por padrão)**
```python
from werkzeug.security import check_password_hash, generate_password_hash


def set_password(self, raw: str) -> None:
    self.password = generate_password_hash(raw)


def check_password(self, raw: str) -> bool:
    return check_password_hash(self.password, raw)
```

**Depois (Node — `crypto` nativo, sem dependência nova)**
```js
const crypto = require('node:crypto');
const { promisify } = require('node:util');
const scrypt = promisify(crypto.scrypt);
const KEY_LENGTH = 64;

async function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const derived = await scrypt(password, salt, KEY_LENGTH);
  return `${salt}:${derived.toString('hex')}`;
}

async function verifyPassword(password, stored) {
  const [salt, hash] = stored.split(':');
  const derived = await scrypt(password, salt, KEY_LENGTH);
  return crypto.timingSafeEqual(Buffer.from(hash, 'hex'), derived);
}
```

**Login com SQL cru:** busque pelo e-mail e confira o hash na aplicação.
```python
row = conn.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
if row is None or not check_password_hash(row["senha"], senha):
    raise UnauthorizedError("Email ou senha inválidos")
```
> Atualize o **seed** para gravar senhas já com hash, senão o login dos usuários de exemplo quebra.
> Bancos SQLite antigos com senhas em texto puro: recrie-os (apague o `.db` de desenvolvimento) e
> documente isso no README.

---

## P-10 — Serialização segura (sem dados sensíveis)

**Antes**
```python
def to_dict(self):
    return {"id": self.id, "email": self.email, "password": self.password, ...}
```
```python
return jsonify({..., "secret_key": "minha-chave-super-secreta-123", "debug": True})  # health
```

**Depois**
```python
PUBLIC_USER_FIELDS = ("id", "name", "email", "role", "active", "created_at")

def to_dict(self) -> dict:
    data = {field: getattr(self, field) for field in PUBLIC_USER_FIELDS}
    data["created_at"] = str(self.created_at)
    return data
```
```python
# health: só o estado operacional
return jsonify({"status": "ok", "database": "connected", "counts": counts, "versao": APP_VERSION}), 200
```

Para SQL cru, centralize a conversão row→dict em **uma** função por entidade:
```python
PRODUTO_FIELDS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")

def _to_produto(row) -> dict:
    return {field: row[field] for field in PRODUTO_FIELDS}
```

---

## P-11 — Validação centralizada

**Antes (copiada e divergente entre create/update)**
```python
if "nome" not in dados: return jsonify({"erro": "Nome é obrigatório"}), 400
if preco < 0: return jsonify({"erro": "Preço não pode ser negativo"}), 400
# ... repetido em atualizar_produto, sem a checagem de tamanho do nome
```

**Depois (`src/utils/validators.py` ou dentro do controller do domínio)**
```python
def validate_produto(dados: dict | None) -> dict:
    if not dados:
        raise ValidationError("Dados inválidos")
    for campo, rotulo in (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque")):
        if campo not in dados:
            raise ValidationError(f"{rotulo} é obrigatório")
    if not isinstance(dados["preco"], (int, float)) or dados["preco"] < 0:
        raise ValidationError("Preço não pode ser negativo")
    if not isinstance(dados["estoque"], int) or dados["estoque"] < 0:
        raise ValidationError("Estoque não pode ser negativo")
    nome = str(dados["nome"]).strip()
    if not MIN_NOME <= len(nome) <= MAX_NOME:
        raise ValidationError("Nome muito curto" if len(nome) < MIN_NOME else "Nome muito longo")
    categoria = dados.get("categoria", "geral")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError(f"Categoria inválida. Válidas: {CATEGORIAS_VALIDAS}")
    return {"nome": nome, "descricao": dados.get("descricao", ""), "preco": dados["preco"],
            "estoque": dados["estoque"], "categoria": categoria}
```
> Preserve as **mensagens de erro e status codes originais**. Se o projeto já tem um helper de
> validação não usado (ex.: `process_task_data`), corrija-o e passe a usá-lo em vez de criar outro.
> Trate `request.get_json(silent=True)` para que um corpo inválido gere 400, e não 500.

---

## P-12 — Transações e integridade referencial

**Antes (Python: escrita parcial possível)**
```python
cursor.execute("INSERT INTO pedidos ...")
for item in itens:
    cursor.execute("INSERT INTO itens_pedido ...")
    cursor.execute("UPDATE produtos SET estoque = estoque - ...")
db.commit()
```

**Depois (sqlite3: `with conn` faz commit ou rollback automático)**
```python
def criar_pedido(conn, usuario_id: int, itens: list[dict]) -> dict:
    with conn:  # transação atômica
        total = 0.0
        for item in itens:
            produto = conn.execute("SELECT id, nome, preco, estoque FROM produtos WHERE id = ?",
                                   (item["produto_id"],)).fetchone()
            if produto is None:
                raise NotFoundError(f"Produto {item['produto_id']} não encontrado")
            if produto["estoque"] < item["quantidade"]:
                raise ValidationError(f"Estoque insuficiente para {produto['nome']}")
            total += produto["preco"] * item["quantidade"]
        pedido_id = conn.execute("INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                                 (usuario_id, STATUS_PENDENTE, total)).lastrowid
        for item in itens:
            conn.execute("INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) "
                         "SELECT ?, id, ?, preco FROM produtos WHERE id = ?",
                         (pedido_id, item["quantidade"], item["produto_id"]))
            conn.execute("UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                         (item["quantidade"], item["produto_id"]))
    return {"pedido_id": pedido_id, "total": total}
```

**Depois (Node: helper de transação no wrapper do P-07)**
```js
db.transaction = async (work) => {
  await db.exec('BEGIN');
  try {
    const result = await work();
    await db.exec('COMMIT');
    return result;
  } catch (err) {
    await db.exec('ROLLBACK');
    throw err;
  }
};
```
> Com uma única conexão compartilhada, serialize as transações (ex.: uma fila/mutex simples no
> wrapper) se houver risco de requisições concorrentes intercalarem `BEGIN`s.

**Delete com dependentes**
```js
// Antes: DELETE FROM users WHERE id = ?  → matrículas e pagamentos órfãos
// Depois: remover dependentes na mesma transação (ou ON DELETE CASCADE + PRAGMA foreign_keys = ON)
await db.transaction(async () => {
  await db.run('DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)', [id]);
  await db.run('DELETE FROM enrollments WHERE user_id = ?', [id]);
  await db.run('DELETE FROM users WHERE id = ?', [id]);
});
```

**SQLAlchemy:** um `db.session.commit()` por caso de uso, no controller, com
`db.session.rollback()` no tratamento de erro. Relacionamentos pai→filho com
`cascade="all, delete-orphan"` quando a regra de negócio pedir.

---

## P-13 — Magic numbers → constantes nomeadas

**Antes**
```python
if faturamento > 10000: desconto = faturamento * 0.1
elif faturamento > 5000: desconto = faturamento * 0.05
if status not in ['pending', 'in_progress', 'done', 'cancelled']: ...
```

**Depois (`src/config/constants.py` ou no model do domínio)**
```python
# (limite mínimo de faturamento, percentual de desconto), do maior para o menor
DESCONTO_POR_FATURAMENTO = ((10_000, 0.10), (5_000, 0.05), (1_000, 0.02))

TASK_STATUSES = ("pending", "in_progress", "done", "cancelled")
CLOSED_STATUSES = frozenset({"done", "cancelled"})


def calcular_desconto(faturamento: float) -> float:
    for limite, percentual in DESCONTO_POR_FATURAMENTO:
        if faturamento > limite:
            return faturamento * percentual
    return 0.0
```
```js
const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });
```

---

## P-14 — APIs deprecated → equivalentes modernos

**SQLAlchemy `Query.get` (legado no 2.0)**
```python
# Antes
task = Task.query.get(task_id)
# Depois
task = db.session.get(Task, task_id)
```

**`datetime.utcnow()` (deprecated no Python 3.12)**
```python
# Antes
created_at = db.Column(db.DateTime, default=datetime.utcnow)
if t.due_date < datetime.utcnow(): ...

# Depois (src/utils/dates.py): mantém datetime "naive" em UTC, compatível com os dados já gravados
from datetime import datetime, timezone

def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

created_at = db.Column(db.DateTime, default=utcnow)
if t.due_date < utcnow(): ...
```
> Não troque por `datetime.now(timezone.utc)` puro se as colunas guardam datetimes naive: a
> comparação aware × naive lança `TypeError`, e `str()` passaria a incluir `+00:00`, mudando o
> contrato do JSON.

**Node**
```js
new Buffer(pwd)            // Antes
Buffer.from(pwd)           // Depois

res.send(400, 'Erro')      // Antes (removido no Express 5)
res.status(400).send('Erro') // Depois

app.use(bodyParser.json()) // Antes
app.use(express.json())    // Depois
```

---

## P-15 — Remover/proteger endpoints perigosos

**Antes**
```python
@app.route("/admin/query", methods=["POST"])
def executar_query():
    cursor.execute(request.get_json()["sql"])   # SQL arbitrário vindo do cliente
```

**Depois:** escolha a opção mais segura que **não quebre o contrato documentado**.
1. **Remover**: endpoints de execução arbitrária (SQL/`eval`) não têm uso legítimo em uma API. Remova
   e registre em "Contract Changes".
2. **Proteger por configuração**: endpoints operacionais (ex.: reset de banco em dev) ficam
   desabilitados por padrão.
```python
def require_admin_feature(flag: str):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not current_app.config.get(flag):
                raise NotFoundError("Recurso não encontrado")
            return view(*args, **kwargs)
        return wrapper
    return decorator

@admin_bp.post("/admin/reset-db")
@require_admin_feature("ENABLE_ADMIN_ENDPOINTS")
def reset_database(): ...
```
3. **Autenticação ausente (AP-13):** se exigir token mudaria o contrato dos endpoints existentes,
   não implemente. Registre como recomendação pendente no resumo da Fase 3.

> Ao validar, confirme o novo comportamento (ex.: `/admin/query` retorna 404) e liste-o em
> "Contract Changes".

---

## P-16 — `print`/`console.log` → logger

**Antes**
```python
print("ERRO ao criar produto: " + str(e))
print("=" * 50); print("SERVIDOR INICIADO")
```
```js
console.log(`[LOG] Salvando no cache: ${key}`);
```

**Depois**
```python
import logging
logger = logging.getLogger(__name__)

logger.info("Produto criado id=%s", produto_id)
logger.exception("Falha ao criar produto")   # dentro do error handler
# configurar uma vez no composition root:
logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"),
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
```
```js
// src/utils/logger.js: fino, trocável por pino/winston depois
const logger = {
  info: (...args) => console.info('[INFO]', ...args),
  error: (...args) => console.error('[ERROR]', ...args),
};
module.exports = { logger };
```
> Nunca logue senha, número completo de cartão ou chaves. Mascare (`cartão final 4444`).

---

## P-17 — Efeitos colaterais → service injetável

**Antes (no controller)**
```python
print("ENVIANDO EMAIL: Pedido " + str(resultado["pedido_id"]) + " criado ...")
print("ENVIANDO SMS: Seu pedido foi recebido!")
```
```python
class NotificationService:
    def __init__(self):
        self.email_password = 'senha123'          # segredo + estado em memória
```

**Depois**
```python
# src/services/notification_service.py
class NotificationService:
    def __init__(self, logger, smtp_settings=None):
        self._logger = logger
        self._smtp = smtp_settings  # vindo de Settings; None = só registra em log

    def pedido_criado(self, pedido_id: int, usuario_id: int) -> None:
        self._logger.info("Notificação: pedido %s criado para usuário %s", pedido_id, usuario_id)

# controller recebe o service (injetado no composition root ou obtido de app.extensions)
def criar_pedido(dados, notifier: NotificationService) -> dict:
    resultado = pedido_model.criar(...)
    notifier.pedido_criado(resultado["pedido_id"], dados["usuario_id"])
    return resultado
```
> Em Flask, uma forma simples de injetar é registrar a instância em `app.extensions["notifier"]`
> dentro de `create_app` e lê-la no controller via `current_app.extensions["notifier"]`.
