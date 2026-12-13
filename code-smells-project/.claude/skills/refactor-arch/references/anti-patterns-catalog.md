# Catálogo de Anti-Patterns (Fase 2)

Cada anti-pattern tem: **ID**, **severidade padrão**, **sinais de detecção** concretos (o que buscar
no código), **por que importa** e a **transformação** correspondente no
[refactoring-playbook.md](refactoring-playbook.md).

## Escala de severidade

| Severidade | Critério |
|---|---|
| **CRITICAL** | Falha grave de segurança ou arquitetura: expõe dados sensíveis, permite execução arbitrária/injeção ou viola completamente a separação de responsabilidades (God Class com banco + regra + roteamento) |
| **HIGH** | Forte violação de MVC/SOLID que dificulta muito manutenção e testes: regra de negócio no controller, acoplamento sem DI, estado global mutável, escrita não-atômica |
| **MEDIUM** | Padronização, duplicação, performance moderada: N+1, validação ausente/duplicada, tratamento de erro inadequado, APIs deprecated |
| **LOW** | Legibilidade: nomes ruins, magic numbers, imports mortos, `print` como log |

## Índice

| ID | Anti-pattern | Severidade |
|---|---|---|
| AP-01 | SQL Injection (SQL montado com concatenação/interpolação) | CRITICAL |
| AP-02 | Credenciais e segredos hardcoded | CRITICAL |
| AP-03 | God Class / God File | CRITICAL |
| AP-04 | Endpoint perigoso sem proteção (SQL arbitrário, reset de banco, admin aberto) | CRITICAL |
| AP-05 | Armazenamento inseguro de senha (texto puro, MD5/SHA1, base64, hash caseiro) | CRITICAL |
| AP-06 | Exposição de dados sensíveis (resposta, log ou health check) | CRITICAL |
| AP-07 | Regra de negócio no Controller/Rota (Fat Controller) | HIGH |
| AP-08 | Estado global mutável | HIGH |
| AP-09 | Acoplamento forte sem Injeção de Dependência | HIGH |
| AP-10 | Escrita multi-etapa sem transação / integridade referencial ausente | HIGH |
| AP-11 | Callback Hell (aninhamento profundo de callbacks) | HIGH |
| AP-12 | Configuração insegura de runtime (debug em produção, CORS aberto) | HIGH |
| AP-13 | Autenticação/autorização ausente ou falsa | HIGH |
| AP-14 | Queries N+1 | MEDIUM |
| AP-15 | Validação ausente, inconsistente ou duplicada | MEDIUM |
| AP-16 | Tratamento de erro genérico / vazamento de erro / sem handler central | MEDIUM |
| AP-17 | Código duplicado (serialização, regras, cálculos) | MEDIUM |
| AP-18 | Agregação ineficiente (várias queries de contagem / filtrar em memória) | MEDIUM |
| AP-19 | Efeitos colaterais acoplados ao fluxo (notificação, e-mail, cache inline) | MEDIUM |
| AP-20 | Uso de API deprecated / obsoleta | MEDIUM |
| AP-21 | Magic numbers e strings | LOW |
| AP-22 | Nomenclatura ruim | LOW |
| AP-23 | Imports, variáveis, funções ou dependências mortas | LOW |
| AP-24 | `print`/`console.log` como mecanismo de log | LOW |
| AP-25 | Código não idiomático / verboso | LOW |

---

## CRITICAL

### AP-01 — SQL Injection
**Sinais de detecção**
- Python: `cursor.execute("... " + var ...)`, `execute(f"... {var} ...")`, `execute("..." % var)`,
  `"... WHERE id = " + str(id)`, `query += " AND x = '" + valor + "'"`.
- JS: `` db.run(`... ${var} ...`) ``, `db.query("... " + req.body.x)`.
- Qualquer SQL em string que recebe valor de entrada sem placeholder (`?`, `%s`, `:nome`, `$1`).

**Por que importa:** permite ler/alterar/apagar o banco inteiro e burlar login (`' OR '1'='1`).

**Transformação:** P-01 (queries parametrizadas).

### AP-02 — Credenciais e segredos hardcoded
**Sinais de detecção**
- Atribuições literais a nomes como `SECRET_KEY`, `password`, `pass`, `pwd`, `senha`, `token`,
  `api_key`, `apiKey`, `paymentGatewayKey`, `dbPass`, `email_password`, `smtp*`.
- Prefixos de chave real: `pk_live_`, `sk_live_`, `AKIA`, `ghp_`, `xoxb-`.
- URIs com usuário e senha (`postgres://user:pass@`).
- Objetos `config = { ... }` com valores sensíveis literais no código-fonte.

**Por que importa:** o segredo vaza junto com o repositório e não pode ser rotacionado por ambiente.

**Transformação:** P-02 (config por variáveis de ambiente).

### AP-03 — God Class / God File
**Sinais de detecção**
- Um arquivo/classe que contém **3 ou mais** destas responsabilidades: definição de rotas, SQL/acesso a
  dados, regra de negócio, validação, formatação de resposta, inicialização de banco/seed,
  configuração.
- Arquivo `models.py`/`utils.js` com funções de vários domínios (produtos + usuários + pedidos +
  relatórios).
- Classe "Manager"/"Handler"/"App" com métodos `initDb()` + `setupRoutes()` + lógica de pagamento.
- Arquivos acima de ~300 linhas misturando domínios.

**Por que importa:** é impossível testar em isolamento, e qualquer mudança afeta tudo.

**Transformação:** P-03 (separar em camadas MVC por domínio).

### AP-04 — Endpoint perigoso sem proteção
**Sinais de detecção**
- Rota que executa SQL vindo do request (`cursor.execute(dados["sql"])`, `db.exec(req.body.query)`).
- Rotas `/admin/*`, `reset`, `drop`, `delete-all` sem qualquer checagem de autenticação/role.
- `eval`/`exec`/`child_process.exec` com entrada do usuário.

**Por que importa:** qualquer cliente pode destruir ou exfiltrar todos os dados.

**Transformação:** P-15 (remover ou proteger endpoint perigoso).

### AP-05 — Armazenamento inseguro de senha
**Sinais de detecção**
- Senha gravada como recebida: `INSERT ... senha` sem hash, comparação `WHERE senha = '...'`.
- `hashlib.md5(`, `hashlib.sha1(`, `sha256` sem salt/iterações, `crypto.createHash('md5')`.
- "Hash" caseiro: `Buffer.from(pwd).toString('base64')`, loops de concatenação, `btoa`.
- Seeds com senhas em texto puro.

**Por que importa:** um vazamento do banco expõe a senha real de todos os usuários.

**Transformação:** P-09 (hash forte com salt: scrypt/bcrypt/argon2).

### AP-06 — Exposição de dados sensíveis
**Sinais de detecção**
- Serialização de usuário que inclui `senha`/`password`/`pass`/hash (`to_dict` com `'password'`,
  `"senha": row["senha"]`).
- Health check/endpoint de status retornando `secret_key`, `db_path`, flags de debug ou config.
- Logs com dados de cartão, chave de API ou senha:
  `` console.log(`Processando cartão ${cc} na chave ${key}`) ``.
- Mensagens de erro com stack trace ou `str(e)` enviadas ao cliente (combine com AP-16).

**Por que importa:** vaza credenciais e dados pessoais/financeiros (LGPD/PCI).

**Transformação:** P-10 (serialização segura / DTO) + P-02 + P-16.

---

## HIGH

### AP-07 — Regra de negócio no Controller/Rota (Fat Controller)
**Sinais de detecção**
- Handler de rota com mais de ~30 linhas contendo cálculos, regras de status, decisões de domínio,
  queries e montagem de resposta ao mesmo tempo.
- Regras como "aprovar pagamento se cartão começa com 4", cálculo de desconto, cálculo de "overdue",
  baixa de estoque escritos dentro da rota/controller.
- Rotas acessando o ORM/driver diretamente (`Task.query...`, `db.get(...)`) **e** aplicando regras.

**Por que importa:** a regra não pode ser reutilizada nem testada sem HTTP.

**Transformação:** P-04 (extrair para model/service).

### AP-08 — Estado global mutável
**Sinais de detecção**
- Python: `global x` em funções; variáveis de módulo reatribuídas (`db_connection = None` + `global`).
- JS: `let cache = {}`/`let total = 0` em escopo de módulo, mutados por funções e exportados.
- Listas/dicts de instância usados como "banco" em memória (`self.notifications = []`).

**Por que importa:** gera condições de corrida, vazamento entre requests e testes não determinísticos.

**Transformação:** P-05 (estado com escopo explícito + injeção).

### AP-09 — Acoplamento forte sem Injeção de Dependência
**Sinais de detecção**
- Classes que instanciam suas dependências internamente (`this.db = new sqlite3.Database(...)` no
  construtor; `server = smtplib.SMTP(...)` dentro do método de negócio).
- Funções que buscam a conexão por import global em toda chamada (`from database import get_db`
  espalhado por todos os módulos).
- Controller chamando diretamente o driver do banco, sem model intermediário.

**Por que importa:** impossível trocar implementação ou usar mocks/fakes em testes.

**Transformação:** P-05 + P-03 (composition root que monta e injeta as dependências).

### AP-10 — Escrita multi-etapa sem transação / integridade ausente
**Sinais de detecção**
- Sequência de `INSERT`/`UPDATE` relacionados (pedido + itens + baixa de estoque; matrícula +
  pagamento + auditoria) sem `BEGIN/COMMIT/ROLLBACK`, `with conn:` ou `session` atômica.
- Retorno antecipado de erro no meio da sequência deixando escrita parcial.
- `DELETE` de entidade pai sem tratar filhos (sem `ON DELETE CASCADE`, sem limpeza, sem bloqueio),
  inclusive mensagens admitindo dados órfãos.
- Checagem de estoque/saldo separada da escrita (condição de corrida).

**Por que importa:** corrompe dados (pedido sem itens, pagamento sem matrícula, órfãos).

**Transformação:** P-12 (transações e integridade referencial).

### AP-11 — Callback Hell
**Sinais de detecção**
- 3 ou mais níveis de callbacks aninhados (`db.get(..., (err, x) => { db.run(..., function(err) { ...`).
- Contadores manuais para saber quando terminou (`pending--; if (pending === 0) res.json(...)`).
- Erros de callback ignorados (`(err, rows) => { rows.length ...` sem checar `err`).

**Por que importa:** fluxo ilegível, erros engolidos e respostas que nunca são enviadas.

**Transformação:** P-07 (promises + async/await).

### AP-12 — Configuração insegura de runtime
**Sinais de detecção**
- `app.run(debug=True)`, `app.config["DEBUG"] = True` hardcoded (o debugger do Werkzeug permite
  execução de código remoto).
- `host="0.0.0.0"` fixo junto com debug.
- `CORS(app)` / `app.use(cors())` liberando todas as origens, sem configuração.

**Por que importa:** expõe console de debug e superfície de ataque em produção.

**Transformação:** P-02 (flags vindas do ambiente, padrão seguro).

### AP-13 — Autenticação/autorização ausente ou falsa
**Sinais de detecção**
- Token previsível: `'fake-jwt-token-' + str(user.id)`.
- Rotas de listagem de usuários, relatórios financeiros e deleções sem nenhuma checagem.
- Campo `role`/`tipo` existe, mas nunca é verificado.

**Por que importa:** qualquer um acessa dados e operações de qualquer usuário.

**Transformação:** P-15. Se a correção mudar o contrato (exigir token), **não implemente**:
reporte e recomende, para não quebrar os endpoints existentes.

---

## MEDIUM

### AP-14 — Queries N+1
**Sinais de detecção**
- Query dentro de `for`/`forEach` sobre o resultado de outra query (`for row in rows: cursor.execute(...)`).
- ORM: `Model.query.get(x.fk_id)` dentro de loop; acessar relacionamento lazy (`u.tasks`) em loop.
- `Task.query.filter_by(category_id=c.id).count()` dentro de loop de categorias.

**Por que importa:** 1 + N idas ao banco; a latência cresce linearmente com os dados.

**Transformação:** P-06 (JOIN / eager loading / agregação no banco).

### AP-15 — Validação ausente, inconsistente ou duplicada
**Sinais de detecção**
- `request.get_json()` usado sem checar `None` antes de `.get(...)`.
- Comparações numéricas sem checar tipo (`if preco < 0` com string vinda do JSON).
- Mesmas validações copiadas entre create e update (e divergentes entre si).
- Helper de validação existente (`process_task_data`, `validate_email`) que não é usado.
- Campos atualizados sem validação (`user.active = data['active']`, `cat.color` sem formato).

**Por que importa:** gera erros 500 em vez de 400 e regras divergentes entre endpoints.

**Transformação:** P-11 (validação centralizada).

### AP-16 — Tratamento de erro genérico / vazamento de erro
**Sinais de detecção**
- `except:` puro ou `except Exception as e: return jsonify({"erro": str(e)}), 500` repetido em
  todas as funções.
- `catch` vazio ou erro de callback ignorado.
- Nenhum `@app.errorhandler` / middleware `(err, req, res, next)` central.

**Por que importa:** esconde bugs, vaza detalhes internos e duplica código.

**Transformação:** P-08 (error handler centralizado).

### AP-17 — Código duplicado
**Sinais de detecção**
- Blocos de serialização row→dict repetidos (mesmo dicionário montado em várias funções).
- Mesma regra repetida em vários arquivos (ex.: cálculo de "overdue" com `if` aninhado em 4 lugares,
  mesmo quando o model já tem `is_overdue()`).
- Funções quase idênticas (`get_pedidos_usuario` vs `get_todos_pedidos`).

**Por que importa:** correções precisam ser feitas N vezes e as cópias divergem.

**Transformação:** P-04 + P-10 (um único `to_dict`/serializer e regra no model).

### AP-18 — Agregação ineficiente
**Sinais de detecção**
- Várias queries `COUNT(*)` seguidas, uma por status/prioridade.
- `Model.query.all()` só para contar/filtrar em Python.
- Laços que somam valores que o banco poderia agregar (`SUM`, `GROUP BY`).

**Por que importa:** carga desnecessária no banco e na memória.

**Transformação:** P-06 (`GROUP BY` / agregação no banco).

### AP-19 — Efeitos colaterais acoplados ao fluxo
**Sinais de detecção**
- `print("ENVIANDO EMAIL ...")`, envio SMTP, cache ou notificação escritos dentro do controller/rota.
- Serviço de notificação instanciado e chamado inline, com credenciais próprias.

**Por que importa:** mistura responsabilidades e torna o fluxo principal frágil e lento.

**Transformação:** P-17 (extrair para service injetável).

### AP-20 — Uso de API deprecated / obsoleta
Sempre confronte o código com a versão declarada no manifesto. Reporte cada API encontrada com o
equivalente moderno.

| Ecossistema | API deprecated / legada | Equivalente moderno | Observação |
|---|---|---|---|
| Python 3.12+ | `datetime.utcnow()`, `datetime.utcfromtimestamp()` | `datetime.now(timezone.utc)`, `datetime.fromtimestamp(ts, timezone.utc)` | Deprecated desde 3.12. Cuidado ao comparar aware com naive (ver P-14) |
| SQLAlchemy 2.x / Flask-SQLAlchemy 3.x | `Model.query.get(id)` | `db.session.get(Model, id)` ou `db.get_or_404(Model, id)` | `Query.get` é legado no SQLAlchemy 2.0 |
| SQLAlchemy 2.x | `Model.query.filter(...).all()` (interface `Query` legada) | `db.session.execute(db.select(Model).where(...)).scalars().all()` | Recomendação; `Model.query` ainda funciona |
| Flask 2.3+ | `@app.before_first_request` | Inicialização no app factory / `with app.app_context()` | Removido no Flask 2.3 |
| Flask 2.3+ | `FLASK_ENV`, `app.config['ENV']` | `FLASK_DEBUG` / `--debug` | Removidos |
| Flask 2.2+ | `flask.json.JSONEncoder`, `app.json_encoder` | `app.json` (`DefaultJSONProvider`) | Removido no 2.3 |
| Werkzeug 2.3+/3 | `generate_password_hash(..., method='sha256')` / hashes simples | `generate_password_hash(pwd)` (scrypt padrão) | Métodos de hash simples foram removidos |
| Python | `hashlib.md5` para senha | `werkzeug.security` / `hashlib.scrypt` | Obsoleto como hash de senha (segurança) |
| Python | `imp`, `distutils`, `asyncio.get_event_loop()` fora de loop | `importlib`, `setuptools`, `asyncio.run` / `get_running_loop` | |
| Node.js | `new Buffer(x)` | `Buffer.from(x)` / `Buffer.alloc(n)` | DEP0005 |
| Node.js | `url.parse()` | `new URL()` | Legado |
| Node.js | `crypto.createCipher` | `crypto.createCipheriv` | Removido no Node 22 |
| Node.js | `fs.exists` | `fs.existsSync` / `fs.promises.access` | |
| Express 4 | `req.param('x')` | `req.params.x` / `req.query.x` / `req.body.x` | Removido no Express 5 |
| Express 4 | `res.send(status, body)`, `res.json(status, obj)` | `res.status(s).send(body)` | Removido no Express 5 |
| Express 4.16+ | `body-parser` separado | `express.json()` / `express.urlencoded()` | Embutido no Express |
| JS | APIs de callback quando há versão com promise (`fs.readFile(cb)`) | `fs.promises`, `util.promisify` | Modernização, não remoção |

**Severidade:** MEDIUM por padrão. Use LOW quando a API só emite warning e há uma única ocorrência
isolada. Se nada da tabela se aplicar, escreva no relatório: "Nenhuma API deprecated detectada
para as versões declaradas".

**Transformação:** P-14.

---

## LOW

### AP-21 — Magic numbers e strings
**Sinais de detecção**
- Literais de regra de negócio no meio do código: `if faturamento > 10000: desconto = 0.1`,
  `len(nome) > 200`, `priority <= 2`, `range(10000)`, `days=7`, `'#000000'`.
- Listas literais repetidas: `['pending', 'in_progress', 'done', 'cancelled']`,
  `["informatica", "moveis", ...]`.
- Constantes definidas em um módulo mas ignoradas pelo código (ex.: `VALID_STATUSES` existe e as rotas
  repetem a lista).

**Transformação:** P-13 (constantes/enums nomeados).

### AP-22 — Nomenclatura ruim
**Sinais de detecção**
- Variáveis de 1–3 letras fora de loops curtos: `u`, `e`, `p`, `cc`, `cid`, `t`, `c`.
- Campos de API crípticos (`usr`, `eml`, `pwd`, `c_id`). **Não renomeie o contrato público**:
  renomeie apenas internamente e mapeie na borda.
- Nomes que mentem sobre o que fazem (`badCrypto`, `AppManager`, `logAndCache`, `cursor2`, `cursor3`).
- Mistura de idiomas no mesmo nível sem padrão.

**Transformação:** renomear ao mover o código (P-03/P-04).

### AP-23 — Código ou dependência morta
**Sinais de detecção**
- Imports não usados (`import os, sys, json, time` sem uso; `import sqlite3` sem uso).
- Funções/helpers e variáveis exportadas nunca referenciadas (`totalRevenue`, `globalCache`
  exportado sem leitura, utilitários não chamados).
- Dependências no manifesto que nenhum arquivo importa (ex.: `marshmallow`, `requests`).

**Transformação:** remover durante a refatoração. Dependências mortas também saem do manifesto.

### AP-24 — `print`/`console.log` como log
**Sinais de detecção**
- `print("ERRO: " + str(e))`, `print("Produto criado...")`, banners `print("=" * 50)`,
  `console.log('[LOG] ...')` em código de aplicação.

**Transformação:** P-16 (logger com nível).

### AP-25 — Código não idiomático / verboso
**Sinais de detecção**
- `if cond: return True else: return False`.
- `type(x) == list` em vez de `isinstance`; `x = x + 1` em contadores.
- `if/else` aninhados que poderiam ser uma expressão.
- Concatenação de strings com `+ str(...)` em vez de f-string/template.

**Transformação:** simplificar ao mover o código.

---

## Notas de aplicação

- **Sempre** registre a linha exata. Para trechos, use `inicio-fim`; para ocorrências espalhadas,
  liste-as (`models.py:28, 47-50, 92`).
- Um mesmo trecho pode ter mais de um anti-pattern (ex.: concatenação de SQL com senha em texto puro
  dá AP-01 + AP-05). Reporte cada um no seu finding.
- Projetos **parcialmente organizados** também têm findings arquiteturais: rotas com regra de
  negócio (AP-07), duplicação (AP-17), N+1 (AP-14) e falta de error handler (AP-16) são comuns mesmo
  com pastas `models/` e `routes/`.
