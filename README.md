# Desafio 03 — Skill `refactor-arch`

Skill do Claude Code que analisa, audita e refatora projetos legados para o padrão MVC, independente
da stack. A skill fica em `.claude/skills/refactor-arch/` dentro de cada um dos 3 projetos.

---

## A) Análise Manual

> Tenho conhecimento básico de Python (venho do C#). Fiz esta análise lendo o código com o Claude
> Code como tutor: ele explicou os trechos que eu não conhecia, e eu validei cada problema no código
> antes de registrá-lo.

### Projeto 1 — code-smells-project (Python/Flask — API de E-commerce)

| # | Severidade | Problema | Local | Justificativa |
|---|---|---|---|---|
| 1 | CRITICAL | Chave secreta escrita no código | `app.py:7` | A `SECRET_KEY` está fixa no código-fonte. Qualquer pessoa com acesso ao repositório vê a chave, e ela não pode ser trocada por ambiente. Deveria vir de uma variável de ambiente. |
| 2 | CRITICAL | Rotas administrativas sem proteção | `app.py:47-78` | `POST /admin/reset-db` apaga todas as tabelas (os `DELETE` sem `WHERE` são de propósito) e `POST /admin/query` executa qualquer SQL enviado no corpo da requisição. As duas estão abertas para qualquer pessoa, sem login. |
| 3 | CRITICAL | SQL Injection | `models.py:28, 47-50, 57-61, 109-111` | O SQL é montado juntando textos com `+` e as aspas são colocadas manualmente. Um produto chamado `Pão d'água` já quebra a query, e no login o e-mail `' OR '1'='1` permite entrar sem senha. O correto é usar parâmetros (`?`), como os `@parametros` do C#. |
| 4 | CRITICAL | Senha dos usuários devolvida pela API | `models.py:72-103` | As consultas usam `SELECT *` e montam a resposta com o campo `senha`. Assim, `GET /usuarios` mostra a senha de todos os usuários para quem chamar. |
| 5 | HIGH | API sem autenticação | `controllers.py:167-186` (login) e todas as rotas | O `/login` confere a senha, mas não devolve nenhum token, e nenhuma rota verifica quem está chamando. Qualquer pessoa lista usuários, altera status de pedidos e vê o relatório de vendas. |
| 6 | MEDIUM | Validação duplicada e inconsistente | `controllers.py:28-54` e `72-90` | As mesmas validações foram copiadas em `criar_produto` e `atualizar_produto`, e as cópias já divergiram: a atualização aceita nome com 1 letra e categoria inexistente, que o cadastro bloqueia. |
| 7 | MEDIUM | Consultas N+1 (consulta dentro de loop) | `models.py:171-201` e `203-233` | Para cada pedido é feita uma consulta dos itens e, para cada item, outra do produto. Com 100 pedidos de 3 itens, são 401 consultas para uma única requisição. Um `JOIN` resolveria com 1. A função ainda está duplicada. |
| 8 | MEDIUM | Erro interno enviado ao cliente e `try/except` repetido | `controllers.py:218-220` (e todas as funções) | Cada função repete o mesmo `except Exception` e devolve `str(e)` (o equivalente ao `e.Message` do C#) na resposta, expondo detalhes internos como nomes de tabelas. Deveria haver um tratamento de erro central que registra o detalhe no log e devolve só "Erro interno". |
| 9 | LOW | Lista de categorias solta no controller | `controllers.py:52` | A regra "quais categorias existem" fica escondida dentro da função. Se outra parte do sistema precisar dela, a lista será copiada e as cópias vão divergir. Deveria ser uma constante central. |
| 10 | LOW | `print` usado como log | `controllers.py:8, 57, 219` (e outros) | O `print` não tem data/hora nem nível (informação/erro), mistura mensagens de sucesso com erros e se perde quando o terminal fecha. Deveria usar o módulo `logging` (como o `ILogger` no C#). |

**Resumo:** CRITICAL: 4 | HIGH: 1 | MEDIUM: 3 | LOW: 2 — total de 10 problemas.

### Projeto 2 — ecommerce-api-legacy (Node.js/Express — LMS API com checkout)

| # | Severidade | Problema | Local | Justificativa |
|---|---|---|---|---|
| 1 | CRITICAL | Credenciais escritas no código | `src/utils.js:1-7` | A senha do banco de produção, a chave real do gateway de pagamento (`pk_live`) e o usuário SMTP estão fixos no código e são exportados para o sistema todo. Quem tiver acesso ao repositório pode usar a chave para movimentar pagamentos. Deveriam vir de variáveis de ambiente (como o `appsettings`/User Secrets no C#). |
| 2 | CRITICAL | Cartão de crédito e chave do gateway gravados no log | `src/AppManager.js:45` | Em toda compra, o log recebe o número completo do cartão e a chave de produção do gateway. Quem tiver acesso aos logs obtém dados financeiros dos clientes, o que viola PCI-DSS e LGPD. O cartão deveria aparecer mascarado (`final 4444`) e a chave nunca deveria ser logada. |
| 3 | CRITICAL | Senha "criptografada" com Base64 | `src/utils.js:17-23`, `src/AppManager.js:68` | A função `badCrypto` converte a senha para Base64 (que é reversível), pega só os 2 primeiros caracteres e os repete até formar 10 letras. O "hash" depende apenas do começo da senha: `senhaforte` e `sapato` geram o mesmo valor (`c2c2c2c2c2`). O loop de 10.000 voltas não acrescenta segurança nenhuma, e, sem senha informada, o sistema usa `123456`. Deveria usar um hash de senha com salt (scrypt/bcrypt). |
| 4 | HIGH | Rotas administrativas sem autenticação | `src/AppManager.js:80, 131` | O relatório financeiro (`GET /api/admin/financial-report`) expõe nomes de alunos e valores pagos, e `DELETE /api/users/:id` apaga qualquer usuário. Nenhuma das duas verifica quem está chamando (no C#, seria um controller sem `[Authorize]`). |
| 5 | MEDIUM | Validação de entrada ausente no checkout | `src/AppManager.js:35` | Só verifica se os campos existem, e a senha nem entra na verificação. Não há tamanho mínimo de senha (`"123"` é aceito) nem validação de formato de e-mail e cartão. No C#, seria um DTO sem `[Required]`, `[MinLength]` ou `[EmailAddress]`. |
| 6 | MEDIUM | Consultas N+1 no relatório financeiro | `src/AppManager.js:83-106` | Há um `forEach` dentro de outro, com consultas ao banco em cada volta: para cada curso são buscadas as matrículas e, para cada matrícula, o aluno e o pagamento. Com 10 cursos de 50 alunos, são 1.011 consultas para gerar um relatório. Um único `JOIN` resolveria. |
| 7 | LOW | `console.log` usado como log | `src/utils.js:13`, `src/AppManager.js:45` | Não tem nível nem data/hora (o `[LOG]` é escrito à mão no texto), e as mensagens se perdem quando o terminal fecha. Deveria usar um logger com níveis (como o `ILogger` no C#). |
| 8 | LOW | Código morto (`totalRevenue`) | `src/utils.js:10, 25`, `src/AppManager.js:2` | A variável é declarada, exportada e importada, mas nunca é usada nem atualizada (o relatório calcula a receita por conta própria). Como é um número exportado por valor, nem funcionaria se fosse atualizada. Só confunde quem lê e deveria ser removida. |

**Resumo:** CRITICAL: 3 | HIGH: 1 | MEDIUM: 2 | LOW: 2 — total de 8 problemas.

### Projeto 3 — task-manager-api (Python/Flask — API de Task Manager)

Este projeto já tem alguma separação em pastas (`models/`, `routes/`, `services/`, `utils/`), mas os
problemas continuam presentes: a organização em pastas não garante que cada camada faça só o seu
papel.

| # | Severidade | Problema | Local | Justificativa |
|---|---|---|---|---|
| 1 | CRITICAL | Senha (hash) exposta nas respostas da API | `models/user.py:21` | O `to_dict()` do usuário inclui o campo `password`, e esse método é usado no login, no cadastro e em `GET /users/<id>`. Qualquer pessoa que faça login recebe o hash da própria senha, e quem consulta usuários recebe o dos outros. |
| 2 | CRITICAL | Senha guardada com MD5 sem salt | `models/user.py:29, 32` | O MD5 gera sempre o mesmo resultado para a mesma senha: usuários com senhas iguais ficam com hashes iguais, existem tabelas prontas na internet e o algoritmo é rápido de quebrar. O hash `81dc9bdb...` que a API devolve no login é o MD5 de `1234` e se descobre numa busca no Google. Deveria usar `generate_password_hash` do Werkzeug (scrypt com salt), como o `PasswordHasher` no C#. |
| 3 | MEDIUM | Regra de "tarefa atrasada" duplicada | `routes/task_routes.py:30-39` (e cópias em `user_routes.py` e `report_routes.py`) | O cálculo de `overdue` é feito com 3 `if` aninhados e copiado em várias rotas, embora o model `Task` já tenha o método `is_overdue()` com a mesma regra. Uma mudança na regra exige alterar todas as cópias, e é fácil esquecer uma. |
| 4 | MEDIUM | Consultas N+1 na listagem de tarefas | `routes/task_routes.py:41-57` | Dentro do `for` que percorre as tarefas, o código busca o usuário e a categoria de cada uma no banco. Com 100 tarefas, `GET /tasks` faz 201 consultas, quando uma só com `JOIN` (`joinedload`, o `.Include()` do Entity Framework) resolveria. |
| 5 | LOW | Imports de módulos não usados | `routes/task_routes.py:7`, `app.py:7` | `json`, `os`, `sys` e `time` são importados e nunca usados. Poluem o arquivo e confundem quem lê, que procura onde eles são usados. Deveriam ser removidos (como os `using` acinzentados no C#). |
| 6 | LOW | Dependências declaradas e não usadas | `requirements.txt` | `marshmallow`, `requests` e `python-dotenv` são instalados, mas nenhum arquivo os importa. Aumentam o tempo de instalação e a superfície de vulnerabilidades sem trazer benefício (como pacotes NuGet referenciados e não usados). |

**Resumo:** CRITICAL: 2 | HIGH: 0 | MEDIUM: 2 | LOW: 2 — total de 6 problemas.

### Resumo geral da análise manual

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|---|
| code-smells-project | 4 | 1 | 3 | 2 | 10 |
| ecommerce-api-legacy | 3 | 1 | 2 | 2 | 8 |
| task-manager-api | 2 | 0 | 2 | 2 | 6 |
| **Total** | **9** | **2** | **7** | **6** | **24** |

Problemas que se repetiram nos 3 projetos e que, por isso, a skill precisa detectar em qualquer stack:
senhas e segredos tratados de forma insegura, consultas N+1 (consulta ao banco dentro de loop) e
código duplicado ou morto.

---

## B) Construção da Skill

> A skill foi escrita com o Claude Code a partir da análise manual acima. Eu defini o que ela
> precisava detectar e como deveria se comportar, revisei os arquivos e validei o resultado nos 3
> projetos.

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                          # orquestra as 3 fases e as regras gerais
└── references/
    ├── project-analysis.md           # Análise de projeto (Fase 1)
    ├── anti-patterns-catalog.md      # Catálogo de anti-patterns (Fase 2)
    ├── report-template.md            # Template do relatório (Fase 2)
    ├── mvc-guidelines.md             # Guidelines da arquitetura MVC alvo (Fase 3)
    └── refactoring-playbook.md       # Playbook de transformações (Fase 3)
```

Cada arquivo de referência cobre uma das 5 áreas obrigatórias. A pasta é idêntica nos 3 projetos
(conferido com `diff -r`).

### Decisões de design

- **O `SKILL.md` só orquestra.** Ele diz *o que* fazer em cada fase e *quando* ler cada referência.
  O conhecimento (sinais de detecção, exemplos de código, formato do relatório) fica nos arquivos
  de referência. Assim o prompt principal fica curto, e cada fase carrega só o que precisa.
- **`disable-model-invocation: true`.** A skill reescreve o projeto inteiro, então ela só roda
  quando eu digito `/refactor-arch`. O Claude nunca a dispara sozinho.
- **Argumento opcional com o caminho do relatório.** Exemplo:
  `/refactor-arch ../reports/audit-project-1.md`. Sem argumento, o relatório vai para
  `reports/audit-report.md`.
- **Regras que a skill não pode quebrar:**
  1. Não altera nenhum arquivo antes da confirmação da Fase 2.
  2. A Fase 2 termina com `Proceed with refactoring (Phase 3)? [y/n]` e encerra o turno, ou seja,
     espera de verdade a resposta.
  3. Todo finding precisa de `arquivo:linha` real, conferido com leitura numerada do arquivo.
  4. O contrato da API é preservado: rotas, métodos, status codes e formato do JSON. As únicas
     exceções permitidas são remover dados sensíveis da resposta e não vazar erro interno, e toda
     mudança de contrato é listada no final.
- **A Fase 3 começa medindo o original.** Antes de mexer no código, a skill instala as
  dependências, sobe a aplicação original e grava as respostas dos endpoints. Depois da
  refatoração, compara as novas respostas com essa gravação.
- **O comando de execução não muda.** `python app.py` e `npm start` continuam funcionando: no
  Python, o `app.py` da raiz virou um lançador fino que chama o `create_app()` de `src/`.

### Anti-patterns do catálogo (25)

O catálogo foi montado a partir do que encontrei na análise manual, seguindo as definições de
severidade do enunciado. Cada item tem ID, severidade, sinais de detecção (genéricos, Python e
JavaScript) e o padrão do playbook que o corrige.

| Severidade | Anti-patterns | Por que entraram |
|---|---|---|
| CRITICAL | SQL Injection, credenciais hardcoded, God Class/God File, endpoint perigoso (SQL arbitrário, reset do banco), senha guardada de forma insegura (MD5, base64), exposição de dados sensíveis | Encontrados nos 3 projetos: vazam dados ou permitem invadir o sistema |
| HIGH | Fat controller, estado global mutável, falta de injeção de dependência, escrita sem transação/integridade, callback hell, configuração insegura (`debug=True`), autenticação ausente ou falsa | Violações de MVC/SOLID que dificultam teste e manutenção |
| MEDIUM | Queries N+1, validação ausente ou duplicada, tratamento de erro genérico, código duplicado, agregação ineficiente, efeitos colaterais acoplados, **APIs deprecated** | Performance e duplicação. A seção de APIs deprecated tem uma tabela de API obsoleta → equivalente moderno para Python, SQLAlchemy, Flask, Werkzeug, Node e Express |
| LOW | Magic numbers, nomes ruins, código e dependências mortos, `print`/`console.log` como log, código não idiomático | Legibilidade |

O playbook tem **17 transformações** (P-01 a P-17), todas com código antes/depois em Python e em
JavaScript. Exemplos: query parametrizada, configuração via variável de ambiente, divisão do God
File, JOIN no lugar de N+1, async/await no lugar de callbacks, error handler central, hash de
senha com salt e substituição de APIs deprecated.

### Como garanti que a skill é agnóstica de tecnologia

- **A detecção não supõe a stack.** A Fase 1 identifica linguagem, framework e banco pelos
  manifestos (`requirements.txt`, `package.json`, `go.mod`, `pom.xml`, `*.csproj` etc.) e pelos
  imports. Há tabelas para Flask, FastAPI, Django, Express, NestJS, Spring, Rails, Laravel e
  outros.
- **Os sinais de detecção são descritos pelo conceito**, por exemplo "query dentro de loop", e
  depois exemplificados em cada linguagem.
- **As guidelines definem as camadas MVC de forma genérica**, com um mapeamento para Flask
  (Blueprints, app factory) e outro para Express (Router, middleware de erro).
- **Nenhum nome de arquivo, tabela ou rota dos projetos aparece nas regras da skill.** Os exemplos
  usam código genérico.
- **A Fase 3 se adapta ao nível de organização.** Projeto monolítico: separa as camadas do zero.
  Projeto com camadas parciais: evolui o que já existe, sem reescrever tudo.

Limitação: na prática a skill só foi testada nas duas stacks do desafio (Python/Flask e
Node/Express). As outras linguagens estão cobertas nas heurísticas, mas não foram executadas.

### Desafios encontrados e como resolvi

| Desafio | Solução |
|---|---|
| Corrigir segurança sem quebrar quem consome a API | Regra explícita de preservar o contrato, com duas exceções permitidas (dado sensível e erro vazado) e a lista "Contract Changes" no final. A autenticação real ficou como recomendação nos 3 projetos, porque exigir token quebraria todos os clientes. |
| Números de linha imprecisos nos findings | O `SKILL.md` exige leitura numerada antes de citar `arquivo:linha` e proíbe estimar. |
| Trocar `datetime.utcnow()` podia quebrar o cálculo de tarefas atrasadas | `datetime.now(timezone.utc)` devolve data *com* fuso horário, e o banco guarda datas *sem* fuso. Compará-las gera erro (como `DateTimeOffset` × `DateTime` no C#). O playbook (P-14) manda usar um helper que devolve UTC sem fuso. A skill seguiu e o `overdue` continuou funcionando. |
| Processo preso na porta depois da validação | No Windows, parar o `npm start` deixava o `node` filho ocupando a porta 3000. A skill encerra só o processo que ela iniciou e confere se a porta liberou. |
| Projeto 3 já tinha pastas `models/` e `routes/` | Estratégia "evoluir, não reescrever" nas guidelines: os models existentes foram aproveitados e corrigidos dentro de `src/`. |
| A pausa da Fase 2 passou despercebida | No projeto 3, a sessão ficou parada esperando o `y` enquanto eu achava que ela ainda estava trabalhando. O modo automático aprova permissões, mas não responde a confirmação. É o comportamento correto, só exige atenção. |
| Ambiente Python sem versão global (pyenv-win) | `pyenv global 3.12.1` e um `.venv` por projeto. |

---

## C) Resultados

### Resumo das auditorias

| Projeto | Stack | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---|---|---|---|---|---|---|---|
| code-smells-project | Python + Flask 3.1.1 | 6 | 6 | 6 | 5 | **23** | [audit-project-1.md](reports/audit-project-1.md) |
| ecommerce-api-legacy | Node.js + Express 4.18 | 5 | 6 | 6 | 4 | **21** | [audit-project-2.md](reports/audit-project-2.md) |
| task-manager-api | Python + Flask 3.0.0 | 4 | 4 | 6 | 5 | **19** | [audit-project-3.md](reports/audit-project-3.md) |

**Comparação com a análise manual:** a skill encontrou **todos** os problemas que eu tinha
documentado (10/10, 8/8 e 6/6) e mais alguns que eu não vi, como callback hell e falta de
transação no checkout (projeto 2) e a autenticação falsa (`fake-jwt-token`) do projeto 3.

**APIs deprecated:** nos projetos 1 e 2, a skill verificou e informou que não havia nenhuma (está
correto). No projeto 3 ela apontou `datetime.utcnow()` (obsoleto desde o Python 3.12) e
`Model.query.get()` (legado no SQLAlchemy 2.x), com as linhas e o substituto moderno.

### Antes e depois da estrutura

**Projeto 1 — code-smells-project** (monolito em 4 arquivos → MVC)

```
ANTES                         DEPOIS
app.py                        app.py                  # lançador fino
controllers.py                .env.example
models.py                     src/
database.py                   ├── app.py              # create_app() — composition root
requirements.txt              ├── database.py         # conexão por requisição (flask.g)
                              ├── config/             # settings.py, constants.py
                              ├── models/             # produto, usuario, pedido, relatorio
                              ├── controllers/        # produto, usuario, pedido, relatorio
                              ├── views/              # Blueprints: só rotas
                              ├── services/           # notification_service.py
                              └── middlewares/        # error_handler.py
```

**Projeto 2 — ecommerce-api-legacy** (God Class `AppManager.js` → MVC)

```
ANTES                         DEPOIS
src/                          src/
├── app.js                    ├── app.js              # composition root
├── AppManager.js             ├── config/settings.js
└── utils.js                  ├── models/             # db (wrapper com Promise), User, Course, Enrollment, Payment, Audit
                              ├── services/           # CheckoutService, ReportService, UserService
                              ├── controllers/        # Checkout, Admin, User
                              ├── routes/             # checkout, admin, user
                              ├── middlewares/        # errorHandler.js (asyncHandler + handler central)
                              └── utils/logger.js
```

**Projeto 3 — task-manager-api** (camadas parciais → MVC completo)

```
ANTES                         DEPOIS
app.py                        app.py                  # lançador fino
database.py                   seed.py                 # atualizado (hash werkzeug)
seed.py                       .env.example
models/   (task, user,        src/
          category)           ├── app.py              # create_app()
routes/   (task, user,        ├── config/settings.py
          report)             ├── models/             # task (is_overdue), user (sem senha no to_dict), category
services/ (notification)      ├── controllers/        # task, user, category, report (regras de negócio)
utils/    (helpers)           ├── routes/             # rotas finas
                              ├── services/           # notification_service.py
                              ├── middlewares/        # error_handler.py
                              └── utils/dates.py      # utcnow() moderno
```

### Mudanças de contrato (documentadas pela skill)

| Projeto | Mudança | Motivo |
|---|---|---|
| 1 | Campo `senha` removido de `/usuarios` e `/login` | Dado sensível |
| 1 | `secret_key`, `debug`, `db_path` removidos do `/health` | Dado sensível |
| 1 | `POST /admin/query` removido; `POST /admin/reset-db` só com `ENABLE_ADMIN_ENDPOINTS=true` | Endpoint perigoso |
| 1 | Erro 500 devolve "Erro interno do servidor" em vez de `str(e)` | Erro vazado |
| 2 | `DELETE /api/users/:id` responde "Usuário deletado" e apaga matrículas e pagamentos em cascata | Integridade dos dados |
| 2 | Relatório financeiro com ordem fixa por curso (antes variava) | Callbacks fora de ordem |
| 3 | Campo `password` (hash MD5) removido das respostas de usuário e login | Dado sensível |

### Checklist de validação

| Item | Projeto 1 | Projeto 2 | Projeto 3 |
|---|---|---|---|
| **Fase 1 — Análise** | | | |
| Linguagem detectada corretamente | ✅ Python | ✅ JavaScript (Node) | ✅ Python |
| Framework detectado corretamente | ✅ Flask 3.1.1 | ✅ Express ^4.18.2 | ✅ Flask 3.0.0 |
| Domínio descrito corretamente | ✅ E-commerce | ✅ LMS com checkout | ✅ Task Manager |
| Nº de arquivos condiz com a realidade | ✅ 4 | ✅ 3 | ✅ 15 |
| **Fase 2 — Auditoria** | | | |
| Relatório segue o template | ✅ | ✅ | ✅ |
| Cada finding com arquivo e linhas exatos | ✅ | ✅ | ✅ |
| Findings ordenados CRITICAL → LOW | ✅ | ✅ | ✅ |
| Mínimo de 5 findings | ✅ 23 | ✅ 21 | ✅ 19 |
| APIs deprecated incluídas | ✅ verificado: nenhuma | ✅ verificado: nenhuma | ✅ `utcnow`, `Query.get` |
| Pausa e pede confirmação antes da Fase 3 | ✅ | ✅ | ✅ |
| **Fase 3 — Refatoração** | | | |
| Estrutura de diretórios segue MVC | ✅ | ✅ | ✅ |
| Configuração em módulo de config (sem hardcoded) | ✅ | ✅ | ✅ |
| Models abstraem os dados | ✅ | ✅ | ✅ |
| Views/Routes separadas | ✅ | ✅ | ✅ |
| Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| Error handling centralizado | ✅ | ✅ | ✅ |
| Entry point claro | ✅ `python app.py` | ✅ `npm start` | ✅ `python app.py` |
| Aplicação inicia sem erros | ✅ | ✅ | ✅ |
| Endpoints originais respondem corretamente | ✅ 17 + 2 admin removidos | ✅ 3 rotas (6 cenários) | ✅ 23 rotas |

### Logs das aplicações rodando após a refatoração

Além da validação feita pela própria skill, subi cada aplicação refatorada separadamente e chamei
os endpoints com `curl` (respostas abreviadas).

**Projeto 1 — code-smells-project** (`python app.py`, porta 5000)

```
GET    /                     -> 200 {"endpoints":{...},"mensagem":...,"versao":...}
GET    /health               -> 200 {"counts":{"pedidos":1,"produtos":10,"usuarios":4},"database":"connected","status":"ok"}   # sem secret_key
GET    /produtos             -> 200 {"dados":[{"categoria":"informatica",...}],"sucesso":true}
GET    /produtos/999         -> 404 {"erro":"Produto não encontrado","sucesso":false}
POST   /produtos             -> 201 {"dados":{"id":12},"mensagem":"Produto criado","sucesso":true}
POST   /produtos (sem preço) -> 400 {"erro":"Preço é obrigatório","sucesso":false}
PUT    /produtos/12          -> 200 {"mensagem":"Produto atualizado","sucesso":true}
DELETE /produtos/12          -> 200 {"mensagem":"Produto deletado","sucesso":true}
GET    /usuarios/1           -> 200 {"dados":{"email":"admin@loja.com","id":1,"nome":"Admin","tipo":"admin",...}}   # sem senha
POST   /login                -> 200 {"mensagem":"Login OK","sucesso":true,...}
POST   /login ' OR '1'='1    -> 401 {"erro":"Email ou senha inválidos","sucesso":false}   # SQL injection bloqueado
POST   /pedidos              -> 201 {"dados":{"pedido_id":2,"total":5999.99},"mensagem":"Pedido criado com sucesso"}
PUT    /pedidos/2/status     -> 200 {"mensagem":"Status atualizado","sucesso":true}
GET    /relatorios/vendas    -> 200 {"dados":{"faturamento_bruto":17999.97,...},"sucesso":true}
POST   /admin/query          -> 404 (removido)
```

Senhas no banco depois da refatoração: `scrypt:32768:8:1$...` (antes ficavam em texto puro).

**Projeto 2 — ecommerce-api-legacy** (`npm start`, porta 3000)

```
GET    /api/admin/financial-report       -> 200 [{"course":"Clean Architecture","revenue":997,"students":[...]},{"course":"Docker",...}]
POST   /api/checkout (cartão 4...)       -> 200 {"msg":"Sucesso","enrollment_id":2}
POST   /api/checkout (cartão 5...)       -> 400 Pagamento recusado
POST   /api/checkout (sem dados)         -> 400 Bad Request
POST   /api/checkout (curso inexistente) -> 404 Curso não encontrado
DELETE /api/users/1                      -> 200 Usuário deletado   # matrículas e pagamentos removidos juntos

[INFO] LMS API rodando na porta 3000
[INFO] Checkout concluído: enrollment 2, usuário 2, curso 1        # sem número do cartão nem chave do gateway
```

**Projeto 3 — task-manager-api** (`python seed.py && python app.py`, porta 5000)

Executado com `-W error::DeprecationWarning`, que transforma aviso de API obsoleta em erro: o seed
e o app rodaram sem nenhum aviso. No original, o `seed.py` gerava aviso de `utcnow`.

```
GET    /tasks/stats          -> 200 {"cancelled":1,"completion_rate":10.0,"done":1,"in_progress":2,"overdue":2,"pending":6,"total":10}
GET    /tasks/1              -> 200 {"id":1,"overdue":true,...}
GET    /tasks/999            -> 404 {"error":"Task não encontrada"}
GET    /users/1              -> 200 {"email":"joao@email.com","id":1,"role":"admin","tasks":[...]}   # sem password
GET    /reports/summary      -> 200 {"overdue":{"count":2,"tasks":[{"days_overdue":3,...}]},...}
GET    /reports/user/1       -> 200 {"statistics":{...},"user":{...}}
GET    /categories           -> 200 [{"name":"Backend","task_count":6,...}]
POST   /tasks                -> 201 {"id":11,"title":"Nova tarefa",...}
POST   /tasks (título curto) -> 400 {"error":"Título muito curto"}
POST   /tasks (status xyz)   -> 400 {"error":"Status inválido"}
POST   /login (1234)         -> 200 {"message":"Login realizado com sucesso",...}   # sem hash na resposta
POST   /login (senha errada) -> 401 {"error":"Credenciais inválidas"}
DELETE /categories/1         -> 200 {"message":"Categoria deletada"}   # tasks ficam com category_id: null
```

### Como a skill se comportou em cada stack

- **Python monolítico (projeto 1):** separou as 4 camadas do zero. Foi o caso mais direto.
  Observação: na Fase 1 ela classificou o projeto como "camadas parciais" (porque já havia
  arquivos `controllers.py` e `models.py`), enquanto o enunciado o trata como monolítico. A
  diferença não afetou a refatoração.
- **Node/Express (projeto 2):** a mesma skill, sem nenhuma alteração, reconheceu os problemas
  típicos de Node antigo (callback hell, `forEach` com consultas aninhadas, estado global
  exportado) e aplicou as transformações de JavaScript do playbook (wrapper com Promise,
  `async/await`, `asyncHandler`). Observação: no bloco final, ela colocou os endpoints admin
  abertos (AP-04) entre os itens tratados, mas eles só foram registrados como recomendação, assim
  como a autenticação.
- **Python com camadas parciais (projeto 3):** reaproveitou os models existentes, moveu a regra de
  negócio das rotas para os controllers e passou a usar o `is_overdue()` que já existia no model
  e nunca era chamado. Foi o único projeto com APIs deprecated, e as substituições funcionaram.
  Aqui o modo automático do Claude Code barrou a remoção das pastas antigas, e a skill pediu
  confirmação antes de apagar.
- **Nos 3 projetos:** nenhuma dependência nova foi adicionada, os comandos de execução continuaram
  os mesmos, e a autenticação real ficou como recomendação, para não quebrar o contrato da API.

---

## D) Como Executar

### Pré-requisitos

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) instalado e autenticado
  (testado com a versão 2.1)
- Python 3.10+ (testado com 3.12.1) para os projetos 1 e 3
- Node.js 18+ (testado com 25.7) para o projeto 2
- Git

A skill já está em `.claude/skills/refactor-arch/` dentro de cada projeto.

### Executar a skill

Rode cada projeto numa sessão nova do Claude Code, a partir da pasta do projeto. O argumento é
opcional e define onde o relatório da Fase 2 é salvo.

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch ../reports/audit-project-1.md"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch ../reports/audit-project-2.md"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch ../reports/audit-project-3.md"
```

Ao final da Fase 2, a skill imprime o relatório e pergunta
`Proceed with refactoring (Phase 3)? [y/n]`. Leia o relatório e responda `y` para refatorar, ou
`n` para só salvar o relatório sem alterar o código.

### Validar a refatoração

A própria Fase 3 sobe a aplicação, chama todos os endpoints e imprime o resultado no bloco
`PHASE 3: REFACTORING COMPLETE`. Para conferir manualmente:

```bash
# Projeto 1 (porta 5000)
cd code-smells-project
python -m venv .venv && .venv/Scripts/activate      # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
python app.py
curl http://localhost:5000/produtos
curl http://localhost:5000/health                   # não deve mostrar secret_key
curl http://localhost:5000/usuarios                 # não deve mostrar senha

# Projeto 2 (porta 3000)
cd ecommerce-api-legacy
npm install
npm start
curl http://localhost:3000/api/admin/financial-report
curl -X POST http://localhost:3000/api/checkout -H "Content-Type: application/json" \
  -d '{"usr":"Ana","eml":"ana@x.com","pwd":"123","c_id":1,"card":"4111111111111111"}'

# Projeto 3 (porta 5000)
cd task-manager-api
python -m venv .venv && .venv/Scripts/activate
pip install -r requirements.txt
python seed.py
python app.py
curl http://localhost:5000/tasks
curl http://localhost:5000/tasks/stats
curl -X POST http://localhost:5000/login -H "Content-Type: application/json" \
  -d '{"email":"joao@email.com","password":"1234"}'  # não deve devolver o hash
```

> No PowerShell do Windows, use `curl.exe` em vez de `curl`. Os projetos 1 e 3 usam a mesma porta
> (5000), então rode um de cada vez.

Se o login do projeto 1 falhar, apague o `loja.db` e suba o app de novo. O banco antigo guardava
as senhas em texto puro, e o código refatorado espera hash.

---

## Enunciado do desafio

Ao longo do curso você aprendeu o que são Skills e como elas permitem que um agente de IA atue como um especialista em tarefas específicas. Agora imagine o seguinte cenário: você herdou 3 projetos legados com problemas de arquitetura, segurança e qualidade de código. Revisar e corrigir tudo manualmente levaria dias.

Neste desafio, você vai criar uma Skill que automatiza esse processo — analisando, auditando e refatorando qualquer projeto para o padrão MVC, independente da tecnologia.

## Objetivo

Você deve entregar uma Skill capaz de:

- Analisar uma codebase detectando linguagem, framework e arquitetura atual
- Identificar anti-patterns e code smells, classificando por severidade com arquivo e linha exatos
- Gerar um relatório de auditoria estruturado com todos os achados
- Refatorar o projeto para o padrão MVC (Model-View-Controller), eliminando os problemas encontrados
- Validar o resultado garantindo que a aplicação continua funcionando após as mudanças

A skill deve ser agnóstica de tecnologia, funcionando com diferentes linguagens e frameworks.

## Contexto

### Definição de Severidades

Para padronizar a sua auditoria e os relatórios gerados pela IA, utilize a seguinte escala de classificação baseada em problemas de MVC e SOLID:

- **CRITICAL:** Falhas graves de arquitetura ou segurança que impedem o funcionamento correto, expõem dados sensíveis (ex: credenciais hardcoded, SQL Injection) ou violam completamente a separação de responsabilidades (ex: "God Class" contendo banco de dados, lógicas complexas e roteamento no mesmo arquivo).
- **HIGH:** Fortes violações do padrão MVC ou princípios SOLID que dificultam muito a manutenção e testes (ex: lógicas de negócio pesadas presas dentro de Controllers, forte acoplamento sem Injeção de Dependência, ou uso de estado global mutável em toda a aplicação).
- **MEDIUM:** Problemas de padronização, duplicação de código ou gargalos de performance moderada (ex: Queries N+1 no banco de dados, uso inadequado de middlewares, validações ausentes nas rotas).
- **LOW:** Melhorias de legibilidade, nomenclatura de variáveis ruins, ou "magic numbers" soltos pelo código.

### Exemplo de Uso no CLI

```bash
# Executar a skill no projeto com problemas
cd code-smells-project
claude "/refactor-arch"
```

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:      Flask 3.1.1
Dependencies:  flask-cors
Domain:        E-commerce API (produtos, pedidos, usuários)
Architecture:  Monolítica — tudo em 4 arquivos, sem separação de camadas
Source files:  4 files analyzed
DB tables:     produtos, usuarios, pedidos, itens_pedido
================================
```

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask
Files:   4 analyzed | ~800 lines of code

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 2 | LOW: 3

## Findings

### [CRITICAL] God Class / God Method
File: models.py:1-350
Description: Arquivo único contém toda lógica de negócio, queries SQL, validação e formatação para 4 domínios diferentes.
Impact: Impossível testar em isolamento, qualquer mudança afeta tudo.
Recommendation: Separar em models e controllers por domínio.

### [CRITICAL] Hardcoded Credentials
File: app.py:8
Description: SECRET_KEY hardcoded como 'minha-chave-super-secreta-123'
...

================================
Total: 14 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
> y
```

```
[... refatoração executada ...]

================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
src/
├── config/settings.py
├── models/
│   ├── produto_model.py
│   └── usuario_model.py
├── views/
│   └── routes.py
├── controllers/
│   ├── produto_controller.py
│   └── pedido_controller.py
├── middlewares/error_handler.py
└── app.py (composition root)

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly
  ✓ Zero anti-patterns remaining
================================
```

## Tecnologias obrigatórias

- **Ferramenta:** uma das três opções abaixo (não são aceitas outras ferramentas):
  - Claude Code
  - Gemini CLI
  - OpenAI Codex
- **Recurso:** Custom Skills (ou o equivalente na ferramenta escolhida)
- **Formato dos arquivos de referência:** Markdown
- **Projetos-alvo:** Python/Flask (2 projetos) e Node.js/Express (1 projeto) (fornecidos no repositório base)

> **Nota sobre a ferramenta:** Os exemplos deste documento usam o Claude Code (`.claude/skills/`) como referência, pois é a ferramenta utilizada no curso. Se você optar por Gemini CLI ou Codex, adapte o nome da pasta e o comando de invocação conforme a convenção dela — o conceito de skill e a estrutura interna (SKILL.md + arquivos de referência) permanecem os mesmos.

## Requisitos

### 1. Análise Manual dos Projetos

Antes de criar a skill, você deve entender os problemas que ela vai resolver.

**Tarefas:**

- Analisar o projeto `code-smells-project/` (Python/Flask — API de E-commerce)
- Analisar o projeto `ecommerce-api-legacy/` (Node.js/Express — LMS API com fluxo de checkout)
- Analisar o projeto `task-manager-api/` (Python/Flask — API de Task Manager)

Para cada projeto, identificar e documentar no mínimo 5 problemas, incluindo pelo menos:

- 1 de severidade CRITICAL ou HIGH
- 2 de severidade MEDIUM
- 2 de severidade LOW

Documentar os achados na seção "Análise Manual" do seu `README.md`

> **Dica:** Não precisa encontrar todos os problemas — foque nos que têm maior impacto arquitetural. Use os projetos como insumo para entender quais padrões sua skill precisa detectar.

> **Por que 3 projetos?** Dois são Python/Flask (com níveis de organização diferentes) e um é Node.js/Express. Sua skill precisa funcionar nos 3 para provar que é verdadeiramente agnóstica de tecnologia — lidando tanto com código completamente desestruturado quanto com projetos que já possuem alguma separação de camadas.

### 2. Criação da Skill

Agora que você conhece os problemas, crie uma skill que os detecte, gere um relatório de auditoria e corrija automaticamente.

**Tarefas:**

Criar a skill dentro do projeto `code-smells-project/` e implementar o SKILL.md com 3 fases sequenciais:

- **Fase 1 — Análise:** Detectar stack, mapear arquitetura atual, imprimir resumo
- **Fase 2 — Auditoria:** Cruzar código contra catálogo de anti-patterns, gerar relatório, pedir confirmação
- **Fase 3 — Refatoração:** Reestruturar para o padrão MVC, validar que funciona

Criar arquivos de referência em Markdown que forneçam à skill o conhecimento necessário para executar as 3 fases. Os arquivos devem cobrir **obrigatoriamente** as seguintes áreas de conhecimento:

| Área de conhecimento | O que deve conter |
|---|---|
| Análise de projeto | Heurísticas para detecção de linguagem, framework, banco de dados e mapeamento de arquitetura |
| Catálogo de anti-patterns | Anti-patterns com sinais de detecção e classificação de severidade |
| Template de relatório | Formato padronizado do relatório de auditoria (Fase 2) |
| Guidelines de arquitetura | Regras do padrão MVC alvo (camadas Models, Views/Routes e Controllers, responsabilidades de cada uma) |
| Playbook de refatoração | Padrões concretos de transformação para cada anti-pattern (com exemplos de código) |

> **Nota:** Você tem liberdade para organizar os arquivos de referência como preferir — pode usar os nomes e a quantidade de arquivos que fizer sentido para sua skill. O importante é que todas as 5 áreas de conhecimento estejam cobertas. O nome da skill (`refactor-arch`) e o arquivo `SKILL.md` são obrigatórios e não devem ser alterados. O path da skill segue a convenção da ferramenta escolhida (no Claude Code, por exemplo, é `.claude/skills/refactor-arch/`).

**Requisitos da skill:**

- Deve ser agnóstica de tecnologia — deve funcionar corretamente nos 3 projetos fornecidos, independente da stack ou nível de organização
- O catálogo de anti-patterns deve conter no mínimo 8 anti-patterns com severidade distribuída (CRITICAL, HIGH, MEDIUM, LOW)
- O catálogo deve incluir detecção de APIs deprecated — identificar uso de APIs obsoletas e recomendar o equivalente moderno
- O playbook deve ter no mínimo 8 padrões de transformação com exemplos de código antes/depois
- A Fase 2 deve pausar e pedir confirmação antes de modificar qualquer arquivo
- A Fase 3 deve validar o resultado (boot da aplicação + endpoints funcionando)

### 3. Execução da Skill

Execute sua skill nos 3 projetos e valide que ela funciona em todas as stacks.

#### Projeto 1 — code-smells-project (Python/Flask)

Invocar a skill no Claude Code:

```bash
claude "/refactor-arch"
```

> **Nota:** O comando acima é o exemplo com Claude Code. Se você estiver usando Gemini CLI ou Codex, utilize o comando equivalente para invocar uma skill na sua ferramenta.

- Verificar que a Fase 1 detecta corretamente a stack e imprime o resumo
- Verificar que a Fase 2 encontra no mínimo 5 dos problemas documentados na sua análise manual
- Confirmar a execução da Fase 3
- Verificar que a Fase 3:
  - Cria a estrutura de diretórios baseada em MVC
  - A aplicação inicia sem erros
  - Os endpoints originais continuam respondendo
- Salvar o relatório de auditoria (output da Fase 2) em `reports/audit-project-1.md`
- Commitar o código refatorado do projeto no repositório

#### Projeto 2 — ecommerce-api-legacy (Node.js/Express)

Prove que sua skill é reutilizável em outro projeto de backend, mas com stack diferente.

- Copiar a pasta `.claude/skills/refactor-arch/` para dentro de `ecommerce-api-legacy/`
- Invocar a skill:

```bash
cd ../ecommerce-api-legacy
claude "/refactor-arch"
```

- Verificar que as 3 fases executam corretamente neste projeto
- Salvar o relatório em `reports/audit-project-2.md`
- Commitar o código refatorado do projeto no repositório

#### Projeto 3 — task-manager-api (Python/Flask)

Agora o teste com um projeto Python/Flask que já possui alguma organização de camadas (models, routes, services, utils).

- Copiar a pasta `.claude/skills/refactor-arch/` para dentro de `task-manager-api/`
- Invocar a skill:

```bash
cd ../task-manager-api
claude "/refactor-arch"
```

- Verificar que:
  - A Fase 1 detecta corretamente Python/Flask como stack e identifica o domínio de Task Manager
  - A Fase 2 identifica problemas mesmo em um projeto parcialmente organizado
  - A Fase 3 melhora a estrutura sem quebrar a aplicação (todos os endpoints devem continuar respondendo)
- Salvar o relatório em `reports/audit-project-3.md`
- Commitar o código refatorado do projeto no repositório

> **Nota:** Este projeto já possui alguma separação de camadas, mas isso não significa que a arquitetura está adequada. A skill deve identificar tanto problemas de código (segurança, performance, qualidade) quanto oportunidades de melhoria arquitetural. Se houver mudanças estruturais necessárias, a skill deve propô-las e executá-las.

#### Validação

Para cada projeto refatorado, valide o seguinte checklist:

```markdown
## Checklist de Validação

### Fase 1 — Análise
- [ ] Linguagem detectada corretamente
- [ ] Framework detectado corretamente
- [ ] Domínio da aplicação descrito corretamente
- [ ] Número de arquivos analisados condiz com a realidade

### Fase 2 — Auditoria
- [ ] Relatório segue o template definido nos arquivos de referência
- [ ] Cada finding tem arquivo e linhas exatos
- [ ] Findings ordenados por severidade (CRITICAL → LOW)
- [ ] Mínimo de 5 findings identificados
- [ ] Detecção de APIs deprecated incluída (se aplicável)
- [ ] Skill pausa e pede confirmação antes da Fase 3

### Fase 3 — Refatoração
- [ ] Estrutura de diretórios segue padrão MVC
- [ ] Configuração extraída para módulo de config (sem hardcoded)
- [ ] Models criados para abstrair dados
- [ ] Views/Routes separadas para visualização ou roteamento
- [ ] Controllers concentram o fluxo da aplicação
- [ ] Error handling centralizado
- [ ] Entry point claro
- [ ] Aplicação inicia sem erros
- [ ] Endpoints originais respondem corretamente
```

> **Dica:** Se a skill não detectou problemas suficientes ou a refatoração falhou, ajuste os arquivos de referência e execute novamente. É normal precisar de 2-4 iterações.

## Entregável

Repositório público no GitHub (fork do repositório base) contendo:

- Skill completa em `.claude/skills/refactor-arch/` (dentro dos 3 projetos)
- Código refatorado dos 3 projetos (resultado da execução da Fase 3, commitado no repositório)
- Relatórios de auditoria em `reports/` (3 arquivos)
- `README.md` atualizado

### Estrutura do repositório

Faça um fork do repositório base contendo os três projetos com code smells.

> **Nota:** A estrutura abaixo usa Claude Code como exemplo (`.claude/skills/`). Se estiver usando outra ferramenta, adapte os caminhos conforme a convenção dela.

```
desafio-skills/
├── README.md                              # Sua documentação
│
├── code-smells-project/                   # Projeto 1 — Python/Flask (API de E-commerce)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← SUA SKILL AQUI
│   │           ├── SKILL.md
│   │           └── (arquivos de referência)
│   ├── app.py
│   ├── controllers.py
│   ├── models.py
│   ├── database.py
│   └── requirements.txt
│
├── ecommerce-api-legacy/                  # Projeto 2 — Node.js/Express (LMS API com checkout)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← CÓPIA DA SKILL
│   │           └── ...
│   ├── src/
│   │   ├── app.js
│   │   ├── AppManager.js
│   │   └── utils.js
│   ├── api.http
│   └── package.json
│
├── task-manager-api/                      # Projeto 3 — Python/Flask (API de Task Manager)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← CÓPIA DA SKILL
│   │           └── ...
│   ├── app.py
│   ├── database.py
│   ├── seed.py
│   ├── requirements.txt
│   ├── models/
│   ├── routes/
│   ├── services/
│   └── utils/
│
└── reports/                               # Relatórios gerados
    ├── audit-project-1.md                 # Saída da Fase 2 no projeto 1
    ├── audit-project-2.md                 # Saída da Fase 2 no projeto 2
    └── audit-project-3.md                 # Saída da Fase 2 no projeto 3
```

**O que você vai criar:**

- `.claude/skills/refactor-arch/` — A skill completa (SKILL.md + arquivos de referência)
- Código refatorado dos 3 projetos — resultado da execução da Fase 3, commitado no repositório
- `reports/audit-project-{1,2,3}.md` — Relatório de auditoria de cada projeto
- `README.md` — Documentação do seu processo

**O que já vem pronto:**

- `code-smells-project/` — API de E-commerce Python/Flask com code smells intencionais
- `ecommerce-api-legacy/` — LMS API Node.js/Express (com fluxo de checkout) e problemas de implementação
- `task-manager-api/` — API de Task Manager Python/Flask com organização parcial e problemas de segurança/qualidade

> **Dica:** Cada projeto contém problemas intencionais de diferentes severidades (CRITICAL, HIGH, MEDIUM, LOW), incluindo falhas de segurança, violações arquiteturais e problemas de qualidade de código. Parte do desafio é identificá-los por conta própria através da análise manual do código.

### README.md deve conter

**A) Seção "Análise Manual":**

- Lista dos problemas identificados manualmente em cada projeto
- Classificação por severidade
- Justificativa de por que cada problema é relevante

**B) Seção "Construção da Skill":**

- Decisões de design: como estruturou o SKILL.md e os arquivos de referência
- Quais anti-patterns incluiu no catálogo e por quê
- Como garantiu que a skill é agnóstica de tecnologia
- Desafios encontrados e como resolveu

**C) Seção "Resultados":**

- Resumo dos relatórios de auditoria dos 3 projetos (quantos findings por severidade em cada)
- Comparação antes/depois da estrutura de cada projeto
- Checklist de validação preenchido para cada projeto
- Screenshots ou logs mostrando as aplicações rodando após refatoração
- Observações sobre como a skill se comportou em stacks diferentes

**D) Seção "Como Executar":**

- Pré-requisitos (a ferramenta escolhida — Claude Code, Gemini CLI ou Codex — instalada e configurada)
- Comandos para executar a skill em cada projeto
- Como validar que a refatoração funcionou

### Ordem de execução sugerida

**1. Analisar os projetos manualmente**

Leia o código dos três projetos e documente os problemas encontrados.

**2. Criar a skill**

Escreva o SKILL.md e os arquivos de referência.

**3. Executar nos 3 projetos**

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch"
```

Salve a saída da Fase 2 de cada projeto em `reports/audit-project-{1,2,3}.md`.

**4. Iterar**

Se a skill não detectou problemas suficientes ou a refatoração falhou, ajuste os arquivos de referência e execute novamente. É normal precisar de 2-4 iterações.

## Critérios de Aceite

A skill deve atingir os seguintes mínimos em **todos os 3 projetos**:

| Critério | Requisito |
|---|---|
| Fase 1 detecta stack corretamente | OBRIGATÓRIO (3/3 projetos) |
| Fase 2 encontra >= 5 findings | OBRIGATÓRIO (3/3 projetos) |
| Fase 2 inclui pelo menos 1 CRITICAL ou HIGH | OBRIGATÓRIO (3/3 projetos) |
| Fase 3 aplicação funciona após refatoração | OBRIGATÓRIO (3/3 projetos) |

**IMPORTANTE:** Todos os critérios devem ser atingidos nos 3 projetos, não apenas em um!

> **Sobre o projeto 3 (task-manager-api):** Este projeto já possui alguma organização. "aplicação funciona" significa que a API inicia sem erros e todos os endpoints continuam respondendo corretamente.

## Referências

- [Claude Code: Skills](https://docs.anthropic.com/en/docs/claude-code/skills) — Documentação oficial sobre como criar e estruturar Skills
- [Claude Code: Overview](https://docs.anthropic.com/en/docs/claude-code/overview) — Visão geral do Claude Code e suas capacidades
- [The Complete Guide to Building Skills for Claude (PDF)](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf) — Guia completo da Anthropic sobre construção de Skills
- [Equipping Agents for the Real World with Agent Skills](https://claude.com/blog/equipping-agents-for-the-real-world-with-agent-skills) — Blog oficial da Anthropic sobre Agent Skills

---

## Dicas Finais

- **Comece pela análise manual** — entender os problemas profundamente é essencial para criar uma skill que os detecte.
- **O SKILL.md é um prompt** — ele instrui o agente sobre o que fazer, enquanto os arquivos de referência fornecem o conhecimento de domínio.
- **Seja específico nos sinais de detecção** — "código ruim" não ajuda; "query SQL dentro de loop for" é acionável.
- **Teste incrementalmente** — não tente criar a skill perfeita de primeira.
- **A skill deve ser copiável** — se ela só funciona em um projeto específico, está acoplada demais. Teste nos 3 projetos para validar.
- **Projetos diferentes exigem adaptação** — a Fase 3 de um projeto já parcialmente organizado não vai ter as mesmas transformações de um monolito. Sua skill deve se adaptar ao contexto.
- **Pedir confirmação na Fase 2 é obrigatório** — o humano deve revisar o relatório antes de qualquer modificação.
- **Consulte as referências do curso** — revise a documentação oficial da ferramenta escolhida e os materiais das aulas para relembrar a estrutura e anatomia de uma skill.