# ARCHITECTURE AUDIT REPORT

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   15 analyzed | ~1160 lines of code
Date:    2026-12-13

## Summary
CRITICAL: 4 | HIGH: 4 | MEDIUM: 6 | LOW: 5

| # | Severity | ID | Finding | Location |
|---|---|---|---|---|
| 1 | CRITICAL | AP-02 | Hardcoded Credentials | app.py:13, services/notification_service.py:9-10 |
| 2 | CRITICAL | AP-03 | God File | routes/task_routes.py:1-300 |
| 3 | CRITICAL | AP-05 | Insecure Password Storage | models/user.py:29, 32 |
| 4 | CRITICAL | AP-06 | Sensitive Data Exposure | models/user.py:17-25, routes/user_routes.py:33, 85, 128, 207 |
| 5 | HIGH | AP-07 | Fat Controller | routes/task_routes.py:30-39, 70-80, 283-287; routes/report_routes.py:30-43, 55-68 |
| 6 | HIGH | AP-10 | Missing Referential Integrity | routes/report_routes.py:211-222, models/task.py:14 |
| 7 | HIGH | AP-12 | Insecure Runtime Config | app.py:15, 34 |
| 8 | HIGH | AP-13 | False/Absent Authentication | routes/user_routes.py:210 |
| 9 | MEDIUM | AP-14 | N+1 Queries | routes/task_routes.py:41-57, routes/report_routes.py:55-68, 159-163 |
| 10 | MEDIUM | AP-15 | Duplicated/Unused Validation | routes/task_routes.py:110, routes/user_routes.py:125, utils/helpers.py:57-108 |
| 11 | MEDIUM | AP-16 | Generic Error Handling | routes/task_routes.py:62, 138; routes/user_routes.py:131, 149; routes/report_routes.py:187, 207, 220 |
| 12 | MEDIUM | AP-17 | Duplicated Code | routes/task_routes.py:30-39, 70-80, 283-287; routes/user_routes.py:170-180; routes/report_routes.py:33-43, 131-135 |
| 13 | MEDIUM | AP-18 | Inefficient Aggregation | routes/task_routes.py:274-279, routes/report_routes.py:19-28 |
| 14 | MEDIUM | AP-20 | Deprecated APIs | models/category.py:11, models/task.py:15-16, routes/task_routes.py:67, routes/user_routes.py:29, 94, 136, 155 |
| 15 | LOW | AP-21 | Magic Numbers and Strings | routes/task_routes.py:110, 177; routes/user_routes.py:71, 120 |
| 16 | LOW | AP-22 | Bad Naming | routes/task_routes.py:14, routes/report_routes.py:24-28, 55, 159 |
| 17 | LOW | AP-23 | Dead Code and Dependencies | app.py:7, routes/task_routes.py:7, services/notification_service.py, requirements.txt |
| 18 | LOW | AP-24 | print as Logging | routes/task_routes.py:149, 153, 219, 234; routes/user_routes.py:83, 89, 147 |
| 19 | LOW | AP-25 | Non-idiomatic Code | models/task.py:38-48, models/user.py:34-38, routes/task_routes.py:140 |

## Findings

### [CRITICAL] Hardcoded Credentials
ID: AP-02
File: app.py:13, services/notification_service.py:9-10
Description: A SECRET_KEY do Flask está fixada como literal no código-fonte (`'super-secret-key-123'`). Em `notification_service.py`, o endereço de e-mail e a senha SMTP também são literais de string, incluindo `'senha123'` como senha real de conta.
Evidence:
```python
# app.py:13
app.config['SECRET_KEY'] = 'super-secret-key-123'

# services/notification_service.py:9-10
self.email_user = 'taskmanager@gmail.com'
self.email_password = 'senha123'
```
Impact: Qualquer pessoa com acesso ao repositório obtém as credenciais. A SECRET_KEY vaza para qualquer clone; a senha de e-mail permite acesso à conta. Nenhuma das duas pode ser rotacionada por ambiente sem alterar o código.
Recommendation: Mover todos os segredos para variáveis de ambiente com `os.environ.get()` e criar `.env.example`. Usar `python-dotenv` (já listado no requirements.txt) para carregar o `.env` em desenvolvimento (Playbook: P-02).

---

### [CRITICAL] God File
ID: AP-03
File: routes/task_routes.py:1-300
Description: O arquivo `task_routes.py` tem 300 linhas e concentra cinco responsabilidades distintas: definição de rotas (Blueprint), consultas ORM (`Task.query.all()`, `User.query.get()`), regra de negócio (cálculo de `overdue`, validação de status e prioridade), serialização manual de resposta (dict construído manualmente em vez de `to_dict()`) e prints de log. O arquivo `report_routes.py` também viola o critério (224 linhas com rotas + queries + agregações de negócio + serialização).
Evidence:
```python
# routes/task_routes.py:14-57 — definição de rota + ORM + overdue + serialização manual no mesmo handler
task_data['id'] = t.id
...
user = User.query.get(t.user_id)   # ORM na rota
if t.due_date < datetime.utcnow():  # regra de negócio na rota
    task_data['overdue'] = True
```
Impact: Impossível testar o cálculo de `overdue` ou a validação de status sem subir um servidor HTTP. Qualquer mudança na serialização ou na regra de negócio exige tocar o mesmo arquivo de rotas.
Recommendation: Extrair validação e regra de negócio para controllers/services; extrair serialização para o `to_dict()` já existente nos models; manter rotas com responsabilidade única de receber a requisição e delegar (Playbook: P-03).

---

### [CRITICAL] Insecure Password Storage
ID: AP-05
File: models/user.py:29, 32
Description: O método `set_password()` grava a senha como hash MD5 sem salt. O método `check_password()` compara hashes MD5. MD5 é uma função de hash de propósito geral, extremamente rápida e vulnerável a ataques de dicionário e tabelas rainbow.
Evidence:
```python
def set_password(self, pwd):
    self.password = hashlib.md5(pwd.encode()).hexdigest()

def check_password(self, pwd):
    return self.password == hashlib.md5(pwd.encode()).hexdigest()
```
Impact: Se o banco vazar, todas as senhas dos usuários podem ser revertidas em segundos usando tabelas rainbow ou GPUs modernas. As senhas do seed (`'1234'`, `'abcd'`, `'pass'`) são triviais e seus MD5s são públicos.
Recommendation: Substituir por `werkzeug.security.generate_password_hash()` / `check_password_hash()` (já disponível via Flask, usa scrypt por padrão). Atualizar também o `seed.py` para usar o novo algoritmo (Playbook: P-09).

---

### [CRITICAL] Sensitive Data Exposure
ID: AP-06
File: models/user.py:17-25, routes/user_routes.py:33, 85, 128, 207-210
Description: O método `User.to_dict()` inclui o campo `'password'` com o hash MD5. Esse método é chamado diretamente nos retornos de `GET /users/<id>` (linha 33), `POST /users` (linha 85), `PUT /users/<id>` (linha 128) e `POST /login` (linha 207). Assim, o hash de senha é exposto em quatro endpoints — incluindo o de login, que ainda retorna `'token': 'fake-jwt-token-' + str(user.id)`.
Evidence:
```python
# models/user.py:17-25
def to_dict(self):
    return {
        'id': self.id,
        ...
        'password': self.password,   # hash MD5 exposto
        ...
    }
# routes/user_routes.py:85-86
response_data = user.to_dict()
return jsonify(response_data), 201   # devolve password ao criar usuário
```
Impact: Vazamento de hashes de senha para qualquer cliente que acesse esses endpoints, facilitando ataques offline. Viola LGPD (dado pessoal sensível). O token previsível `'fake-jwt-token-1'` permite impersonação sem passar pelo login.
Recommendation: Remover `password` do `to_dict()` ou criar um `to_safe_dict()` que o exclua. Nunca retornar o hash de senha em nenhuma resposta de API. Substituir o fake token por JWT real (Playbook: P-10, P-15).

---

### [HIGH] Fat Controller — Business Logic in Routes
ID: AP-07
File: routes/task_routes.py:30-39, 70-80, 283-287; routes/report_routes.py:30-43, 55-68; routes/user_routes.py:170-180
Description: A lógica de cálculo de `overdue` (data de vencimento + status) está escrita diretamente em handlers de rota em seis locais diferentes. O model `Task` já possui o método `is_overdue()` em `models/task.py:50-60`, mas ele nunca é chamado. `report_routes.py` concentra toda a lógica de agregação de produtividade por usuário (linhas 55-68) no handler de rota, incluindo loops, contadores e cálculo de taxa de conclusão.
Evidence:
```python
# routes/task_routes.py:30-39 — cálculo de overdue inline, repetido em 5 outros lugares
if t.due_date:
    if t.due_date < datetime.utcnow():
        if t.status != 'done' and t.status != 'cancelled':
            task_data['overdue'] = True
        else:
            task_data['overdue'] = False
```
Impact: Correção na regra de `overdue` precisa ser feita em seis arquivos. Regra de negócio não pode ser testada sem montar uma requisição HTTP.
Recommendation: Usar `task.is_overdue()` já existente no model; extrair agregações de relatório para um service ou controller dedicado; manter handlers de rota com responsabilidade única de delegação (Playbook: P-04).

---

### [HIGH] Missing Referential Integrity on Category Delete
ID: AP-10
File: routes/report_routes.py:211-222, models/task.py:14
Description: O endpoint `DELETE /categories/<cat_id>` deleta a categoria sem tratar as tarefas que a referenciam via FK `tasks.category_id`. A FK não tem `ON DELETE CASCADE` nem `ON DELETE SET NULL` definido. Sob SQLite com foreign keys habilitadas, isso causaria erro de integridade; com foreign keys desabilitadas (padrão do SQLite), cria registros órfãos em `tasks`.
Evidence:
```python
# models/task.py:14
category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
# sem ondelete='CASCADE' ou ondelete='SET NULL'

# routes/report_routes.py:214-222
db.session.delete(cat)
db.session.commit()   # tasks com esse category_id ficam órfãs
```
Impact: Tasks com `category_id` deletado não conseguem mais recuperar o nome da categoria. Se FK enforcement for ativado, o endpoint retorna erro 500 silencioso.
Recommendation: Adicionar `ondelete='SET NULL'` na FK `category_id` do model Task, ou deletar/desassociar as tasks da categoria antes de deletar a categoria (Playbook: P-12).

---

### [HIGH] Insecure Runtime Configuration
ID: AP-12
File: app.py:15, 34
Description: A aplicação sobe com `debug=True` e `host='0.0.0.0'` hardcoded no entry point. O modo debug do Werkzeug expõe um console Python interativo no browser, protegido apenas por um PIN facilmente contornável. O CORS é configurado com `CORS(app)` sem restrição de origens, aceitando requisições de qualquer domínio.
Evidence:
```python
# app.py:15
CORS(app)                                                     # todas as origens permitidas
# app.py:34
app.run(debug=True, host='0.0.0.0', port=5000)               # debug e bind global fixos
```
Impact: Em qualquer ambiente onde o servidor seja exposto, o console de debug permite execução arbitrária de código Python. CORS aberto permite que qualquer site externo faça requisições autenticadas em nome do usuário.
Recommendation: Ler `DEBUG` e `ALLOWED_ORIGINS` de variáveis de ambiente; usar padrão seguro `DEBUG=False` e origens explícitas. Separar configuração de produção e desenvolvimento (Playbook: P-02).

---

### [HIGH] Absent and False Authentication
ID: AP-13
File: routes/user_routes.py:207-210
Description: O endpoint `POST /login` retorna um token no formato `'fake-jwt-token-' + str(user.id)` — um token previsível e não verificável. Nenhum outro endpoint valida esse token ou qualquer forma de autenticação. Endpoints destrutivos como `DELETE /users/<id>`, `DELETE /tasks/<id>`, `DELETE /categories/<id>` e `GET /reports/summary` são abertos para qualquer cliente sem autenticação. O campo `role` existe no model mas nunca é verificado em nenhuma rota.
Evidence:
```python
# routes/user_routes.py:207-210
return jsonify({
    'message': 'Login realizado com sucesso',
    'user': user.to_dict(),
    'token': 'fake-jwt-token-' + str(user.id)   # token previsível e sem validação
}), 200
```
Impact: Qualquer pessoa pode deletar qualquer usuário, task ou categoria sem autenticação. O token retornado no login não protege nenhum recurso.
Recommendation: Implementar autenticação real com JWT (ou session segura). Adicionar middleware que valide o token antes de endpoints sensíveis. Verificar `role` para operações administrativas. **Atenção:** se a adição do middleware mudar o contrato de resposta dos endpoints existentes, declarar a mudança no resumo da Fase 3 (Playbook: P-15).

---

### [MEDIUM] N+1 Queries
ID: AP-14
File: routes/task_routes.py:41-57, routes/report_routes.py:55-68, 159-163
Description: Em `get_tasks()`, para cada task do loop `User.query.get(t.user_id)` e `Category.query.get(t.category_id)` disparam queries individuais — 1 query para listar tasks + N queries de user + N queries de category. Em `summary_report()`, um loop sobre todos os usuários executa `Task.query.filter_by(user_id=u.id).all()` para cada um. Em `get_categories()`, `Task.query.filter_by(category_id=c.id).count()` é chamado dentro do loop de categorias.
Evidence:
```python
# routes/task_routes.py:41-57
for t in tasks:         # 1ª query: Task.query.all()
    ...
    user = User.query.get(t.user_id)      # +1 query por task
    cat  = Category.query.get(t.category_id)  # +1 query por task
```
Impact: Com 100 tasks, `GET /tasks` dispara ~201 queries. O tempo de resposta cresce linearmente com o volume de dados.
Recommendation: Usar eager loading com `joinedload` ou `subqueryload` ao buscar tasks (`Task.query.options(joinedload(Task.user), joinedload(Task.category)).all()`); usar `GROUP BY` / agregação SQL para contagens por usuário (Playbook: P-06).

---

### [MEDIUM] Duplicated and Unused Validation
ID: AP-15
File: utils/helpers.py:57-108, 19-23; routes/task_routes.py:110, 177; routes/user_routes.py:71, 120, 125
Description: `utils/helpers.py` define `process_task_data()` (linhas 57-108) e `validate_email()` (linhas 19-23), mas nenhuma das rotas as usa — cada rota duplica a validação manualmente. As listas de status válidos são repetidas em task_routes.py:110 e 177, apesar de `VALID_STATUSES` estar definido em helpers.py:110. O campo `user.active` é atribuído sem validação de tipo em user_routes.py:125 (`user.active = data['active']`), podendo receber qualquer valor do JSON.
Evidence:
```python
# utils/helpers.py:110 — constante definida mas nunca usada nas rotas
VALID_STATUSES = ['pending', 'in_progress', 'done', 'cancelled']

# routes/task_routes.py:110 — mesma lista duplicada
if status not in ['pending', 'in_progress', 'done', 'cancelled']:
```
Impact: Regras de validação divergentes entre create e update (ex.: `password` aceita 4 caracteres no create, mas nenhuma rota valida o tipo de `active`), gerando respostas inconsistentes e bugs difíceis de rastrear.
Recommendation: Centralizar validação em um único lugar (schema Marshmallow já listado no requirements.txt, ou helper existente); usar as constantes definidas em helpers.py; adicionar validação de tipo para campos booleanos e de cor (Playbook: P-11).

---

### [MEDIUM] Generic Error Handling and No Central Error Handler
ID: AP-16
File: routes/task_routes.py:62, 138; routes/user_routes.py:131, 149; routes/report_routes.py:187, 207, 220
Description: Sete `except:` sem captura de tipo específico em diferentes handlers de rota. Qualquer exceção (inclusive erros de programação como `AttributeError` ou `KeyError`) é silenciada e retorna 500 genérico. Nenhum `@app.errorhandler` está definido em `app.py`. Em `update_category()`, o `request.get_json()` é usado sem checar `None` antes de acessar as chaves (linha 197).
Evidence:
```python
# routes/task_routes.py:62
except:
    return jsonify({'error': 'Erro interno'}), 500

# routes/report_routes.py:197 — sem checar se data é None
if 'name' in data:
    cat.name = data['name']
```
Impact: Erros de programação são mascarados como erros de banco. `NoneType has no attribute 'get'` vira 500 silencioso em vez de 400 informativo. Sem handler central, cada rota precisa duplicar o tratamento.
Recommendation: Substituir `except:` por `except Exception as e` logando o erro no servidor; adicionar `@app.errorhandler(Exception)` central em `app.py`; checar `if not data: return 400` antes de acessar campos do JSON (Playbook: P-08).

---

### [MEDIUM] Duplicated Code — Overdue Logic and Serialization
ID: AP-17
File: routes/task_routes.py:30-39, 70-80, 283-287; routes/user_routes.py:170-180; routes/report_routes.py:33-43, 131-135; models/task.py:50-60
Description: O bloco de cálculo de `overdue` (comparação de `due_date` com `datetime.utcnow()` + checagem de status) é copiado literalmente em **seis** locais diferentes nas rotas. O model `Task` já possui `is_overdue()` em `models/task.py:50-60`, mas **nunca é chamado**. Além disso, `get_tasks()` em task_routes.py:17-28 monta o dicionário de task manualmente, duplicando `Task.to_dict()` já existente em models/task.py:23-36.
Evidence:
```python
# routes/task_routes.py:30-37 (uma de seis cópias)
if t.due_date:
    if t.due_date < datetime.utcnow():
        if t.status != 'done' and t.status != 'cancelled':
            task_data['overdue'] = True
# models/task.py:50-60 — método já existe, nunca chamado
def is_overdue(self):
    if self.due_date:
        if self.due_date < datetime.utcnow(): ...
```
Impact: Se a regra de `overdue` mudar (ex.: incluir status `'archived'`), deve-se corrigir em seis lugares. As cópias já divergem levemente entre si (algumas adicionam `'overdue'` à resposta, outras não).
Recommendation: Usar `task.is_overdue()` já disponível no model em todos os handlers; usar `task.to_dict()` em vez de construir o dict manualmente; mover o campo `overdue` para o próprio `to_dict()` do Task (Playbook: P-04 + P-10).

---

### [MEDIUM] Inefficient Aggregation — Multiple COUNT Queries
ID: AP-18
File: routes/task_routes.py:274-279, routes/report_routes.py:19-28
Description: `task_stats()` dispara cinco queries `COUNT` separadas, uma por status (pending, in_progress, done, cancelled, total). `summary_report()` dispara mais cinco contagens por status e cinco por prioridade — totalizando mais de 10 round-trips ao banco para construir a resposta. O mesmo endpoint ainda carrega todas as tasks em memória para contar `overdue`.
Evidence:
```python
# routes/task_routes.py:274-279
total = Task.query.count()
pending = Task.query.filter_by(status='pending').count()
in_progress = Task.query.filter_by(status='in_progress').count()
done = Task.query.filter_by(status='done').count()
cancelled = Task.query.filter_by(status='cancelled').count()
```
Impact: Endpoints de estatísticas ficam cada vez mais lentos à medida que o banco cresce, pois cada `COUNT` é uma query separada.
Recommendation: Usar `GROUP BY status` com `db.session.query(Task.status, db.func.count()).group_by(Task.status).all()` para obter todas as contagens em uma única query; adicionar query de overdue com filtro SQL em vez de carregar todos os registros (Playbook: P-06).

---

### [MEDIUM] Deprecated APIs
ID: AP-20
File: models/category.py:11, models/task.py:15-16, models/user.py:14, routes/task_routes.py:67, routes/user_routes.py:29, 94, 136, 155, routes/report_routes.py:105, 190, 211
Description: Dois grupos de APIs obsoletas foram encontrados. (1) `datetime.utcnow()` está deprecado desde Python 3.12 (retorna datetime sem timezone, dificultando comparações aware/naive) — usado como `default` em três models e em cálculos de overdue em todas as rotas. (2) `Model.query.get(id)` é a interface legada `Query.get()`, deprecada no SQLAlchemy 2.0 (Flask-SQLAlchemy 3.x já usa SA 2.x) — encontrado em 10 locais nos arquivos de rota.
Evidence:
```python
# models/category.py:11
created_at = db.Column(db.DateTime, default=datetime.utcnow)   # utcnow deprecado

# routes/task_routes.py:67
task = Task.query.get(task_id)    # Query.get() legado no SA 2.x
```
Impact: `datetime.utcnow()` emite `DeprecationWarning` no Python 3.12+ e cria datetimes naive que não funcionam com comparações timezone-aware. `Query.get()` pode ser removido em versões futuras do SQLAlchemy.
Recommendation: Substituir `datetime.utcnow()` por `datetime.now(timezone.utc)` (importar `timezone` de `datetime`); substituir `Model.query.get(id)` por `db.session.get(Model, id)` (Playbook: P-14).

---

### [LOW] Magic Numbers and Strings
ID: AP-21
File: routes/task_routes.py:110, 177; routes/user_routes.py:71, 120; models/category.py:10
Description: As listas de valores válidos de status `['pending', 'in_progress', 'done', 'cancelled']` e roles `['user', 'admin', 'manager']` aparecem como literais repetidas em múltiplos pontos, apesar de `VALID_STATUSES` e `VALID_ROLES` já estarem definidos em `utils/helpers.py:110-112`. Os limites de tamanho do título (3 e 200) também estão definidos como constantes em helpers.py mas são ignorados nas rotas.
Evidence:
```python
# routes/task_routes.py:110 (e 177)
if status not in ['pending', 'in_progress', 'done', 'cancelled']:
# utils/helpers.py:110 — constante ignorada
VALID_STATUSES = ['pending', 'in_progress', 'done', 'cancelled']
```
Impact: Adicionar um novo status exige atualizar todas as cópias da lista; é fácil esquecer alguma.
Recommendation: Usar as constantes de `utils/helpers.py` (ou mover para um `enums.py` compartilhado) em todos os pontos de validação (Playbook: P-13).

---

### [LOW] Bad Naming — Single-Letter Loop Variables
ID: AP-22
File: routes/task_routes.py:14, routes/report_routes.py:24-28, 55, 159; routes/user_routes.py:14
Description: Variáveis de loop de uma letra (`t`, `u`, `c`) são usadas para iterar sobre tasks, users e categorias fora de loops muito curtos. Em `report_routes.py`, as cinco contagens de prioridade usam `p1`, `p2`, `p3`, `p4`, `p5` — nomes que não descrevem o que cada variável representa.
Evidence:
```python
# routes/report_routes.py:24-28
p1 = Task.query.filter_by(priority=1).count()   # p1 significa critical?
p2 = Task.query.filter_by(priority=2).count()
...
```
Impact: Leitura prejudicada; é preciso rastrear a variável para entender o que `p3` ou `c` representam.
Recommendation: Renomear ao mover o código para controllers: `task`, `user`, `category`; `priority_critical`, `priority_high`, etc. (Playbook: P-03/P-04).

---

### [LOW] Dead Code and Dead Dependencies
ID: AP-23
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, utils/helpers.py:3-6, services/notification_service.py, requirements.txt
Description: (1) Imports não usados: `os`, `sys`, `json`, `time` em `app.py:7` e `task_routes.py:7`; `hashlib`, `json` em `user_routes.py:6`; `os`, `json`, `sys`, `math`, `hashlib` em `utils/helpers.py:3-6`. (2) Funções definidas em `utils/helpers.py` mas nunca chamadas: `generate_id()` (linha 31), `log_action()` (linha 36), `is_valid_color()` (linha 52), `process_task_data()` (linha 57). (3) `services/notification_service.py` nunca é importado ou instanciado em nenhuma rota. (4) Dependências no `requirements.txt` não importadas em nenhum arquivo: `marshmallow==3.20.1`, `requests==2.31.0`, `python-dotenv==1.0.0` (declarado mas `load_dotenv()` nunca chamado). (5) `report_routes.py:7` importa `format_date` e `calculate_percentage` de utils mas nunca as chama.
Evidence:
```python
# app.py:7
import os, sys, json, datetime   # os, sys, json não são usados no arquivo

# requirements.txt
marshmallow==3.20.1  # nenhum arquivo faz `import marshmallow`
requests==2.31.0     # nenhum arquivo faz `import requests`
```
Impact: Dependências mortas aumentam o tamanho da instalação e criam falsa sensação de que marshmallow está sendo usado para validação.
Recommendation: Remover imports não usados; remover dependências mortas do requirements.txt (ou adicionar `load_dotenv()` para python-dotenv, que é necessário para o AP-02); remover `notification_service.py` ou integrá-lo à aplicação (Playbook: remover durante P-03).

---

### [LOW] print as Logging
ID: AP-24
File: routes/task_routes.py:149, 153, 219, 234; routes/user_routes.py:83, 89, 147; services/notification_service.py:21, 24
Description: Logs de operação e de erro são feitos com `print()` em oito locais das rotas e do serviço de notificação. Erros de banco (ex.: `print(f"Erro ao criar task: {str(e)}")`) aparecem somente no stdout sem nível de severidade, timestamp estruturado ou possibilidade de roteamento para arquivo.
Evidence:
```python
# routes/task_routes.py:149, 153
print(f"Task criada: {task.id} - {task.title}")
print(f"Erro ao criar task: {str(e)}")
```
Impact: Em produção, logs de erro se perdem junto a prints de debug. Impossível filtrar por severidade ou integrar com observabilidade.
Recommendation: Substituir por `import logging; logger = logging.getLogger(__name__)` e chamar `logger.info()` / `logger.error()` (Playbook: P-16).

---

### [LOW] Non-idiomatic / Verbose Code
ID: AP-25
File: models/task.py:38-48, models/user.py:34-38, routes/task_routes.py:140
Description: Três métodos dos models usam o padrão verboso `if cond: return True else: return False` em vez de `return cond`. O check de tipo em `task_routes.py:140` usa `type(tags) == list` em vez do idiomático `isinstance(tags, list)`.
Evidence:
```python
# models/task.py:38-43
def validate_status(self, new_status):
    valid = ['pending', 'in_progress', 'done', 'cancelled']
    if new_status in valid:
        return True
    else:
        return False   # poderia ser: return new_status in valid

# routes/task_routes.py:140
if type(tags) == list:    # deveria ser isinstance(tags, list)
```
Impact: Código mais longo sem benefício; `type()` não funciona com subclasses.
Recommendation: Simplificar ao mover o código para controllers/services: `return new_status in valid`, `return isinstance(tags, list)` (Playbook: simplificar em P-03/P-04).

---

## Deprecated APIs
| API | Location | Modern replacement |
|---|---|---|
| `datetime.utcnow()` | models/category.py:11, models/task.py:15-16, models/user.py:14, routes/task_routes.py:31,72,215,283-285, routes/user_routes.py:170-171, routes/report_routes.py:35,45-46,48,133 | `datetime.now(timezone.utc)` |
| `Model.query.get(id)` (legado SA 2.x) | routes/task_routes.py:67, routes/user_routes.py:29,94,136,155, routes/report_routes.py:105,190,211 | `db.session.get(Model, id)` |
| `hashlib.md5` para hash de senha | models/user.py:29,32 | `werkzeug.security.generate_password_hash()` |

## Refactoring Plan (preview)
```
task-manager-api/
├── src/
│   ├── app.py              # create_app() — composition root
│   ├── database.py         # db = SQLAlchemy()
│   ├── config/
│   │   └── settings.py     # SECRET_KEY, DB_URI, DEBUG, CORS from env vars
│   ├── models/
│   │   ├── user.py         # hash seguro (werkzeug), to_dict sem password
│   │   ├── task.py         # datetime.now(tz), is_overdue() usado pelos controllers
│   │   └── category.py     # FK com ondelete='SET NULL'
│   ├── controllers/
│   │   ├── task_controller.py   # regra de negócio extraída das rotas
│   │   ├── user_controller.py
│   │   ├── category_controller.py
│   │   └── report_controller.py
│   ├── routes/
│   │   ├── task_routes.py       # rotas finas, delegam ao controller
│   │   ├── user_routes.py
│   │   ├── category_routes.py
│   │   └── report_routes.py
│   ├── services/
│   │   └── notification_service.py  # credenciais via env vars
│   ├── middlewares/
│   │   └── error_handler.py    # @app.errorhandler centralizado
│   └── utils/
│       └── dates.py            # utcnow() helper timezone-aware
├── app.py                      # launcher (python app.py still works)
├── seed.py                     # atualizado para hash werkzeug
├── .env.example                # documenta SECRET_KEY, DATABASE_URL, DEBUG
└── requirements.txt            # remove marshmallow, requests mortos
```

================================
Total: 19 findings
================================
