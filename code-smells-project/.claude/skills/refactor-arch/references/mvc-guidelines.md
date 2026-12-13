# Guidelines de Arquitetura — Padrão MVC Alvo (Fase 3)

Em uma API backend, o "V" do MVC é a **camada de apresentação HTTP**: rotas e a serialização da
resposta. Não existe template HTML. O objetivo é que cada arquivo tenha **um motivo para mudar**.

---

## 1. Estrutura alvo

```
<projeto>/
├── src/
│   ├── config/            # Configuração (lê variáveis de ambiente; nenhum segredo literal)
│   │   └── settings.(py|js)
│   ├── models/            # Acesso a dados + entidades (SQL/ORM só aqui)
│   │   └── <entidade>_model.(py|js)
│   ├── controllers/       # Fluxo da aplicação e regras de negócio por caso de uso
│   │   └── <dominio>_controller.(py|js)
│   ├── views/             # Rotas HTTP: mapeiam URL → controller, extraem input, formatam resposta
│   │   └── <dominio>_routes.(py|js)
│   ├── services/          # (opcional) integrações e efeitos colaterais: e-mail, pagamento, cache, notificação
│   ├── middlewares/       # Error handler central, logging de request, auth
│   │   └── error_handler.(py|js)
│   ├── utils/             # (opcional) funções puras sem estado: validação, datas, formatação
│   ├── database.(py|js)   # Conexão/sessão do banco + schema/seed de desenvolvimento
│   └── app.(py|js)        # Composition root: cria a app, injeta dependências, registra rotas e handlers
├── app.py | server.js     # Launcher fino que mantém o comando de execução original (opcional)
├── .env.example           # Variáveis de ambiente documentadas
└── README.md              # Atualizado com estrutura e comandos
```

- Nomes de pastas: use `views/` (nome do padrão) ou `routes/` (convenção comum em APIs). Escolha um
  e seja consistente. Em projetos que já usam `routes/`, mantenha `routes/` dentro de `src/`.
- Um arquivo por domínio em cada camada (`produto_model`, `produto_controller`, `produto_routes`).
  Domínios pequenos e relacionados podem dividir um arquivo.

---

## 2. Responsabilidades e proibições por camada

| Camada | DEVE | NÃO DEVE |
|---|---|---|
| **config** | Ler env vars com defaults seguros de desenvolvimento; expor um objeto/módulo de settings; centralizar constantes de runtime (porta, debug, URI do banco, CORS) | Conter segredos de produção; ter lógica de negócio |
| **models** | Executar SQL parametrizado / ORM; mapear linhas em entidades/dicts; oferecer serialização segura (sem senha); encapsular regras intrínsecas da entidade (ex.: `is_overdue()`, `check_password()`) | Conhecer HTTP (`request`, `res`, status codes); acessar outro domínio por SQL sem necessidade; ler variável de ambiente |
| **controllers** | Orquestrar o caso de uso: validar entrada, chamar models/services, aplicar regras de negócio, controlar a transação, lançar erros de domínio | Montar SQL; acessar `request`/`req` diretamente (recebem dados já extraídos); formatar JSON de resposta HTTP |
| **views / routes** | Declarar rotas (método + path); extrair params/body/query; chamar o controller; devolver a resposta com o status code correto | Conter regra de negócio, SQL ou `try/except` genérico |
| **services** | Encapsular integrações externas e efeitos colaterais, recebendo configuração por injeção | Acessar `request`; decidir regra de negócio central |
| **middlewares** | Tratar erros de forma única (mapear exceções → status + corpo padronizado); logar; autenticar | Conter regra de negócio |
| **app (composition root)** | Criar a app, carregar config, inicializar banco, instanciar e injetar dependências, registrar rotas e middlewares | Conter rotas de negócio ou SQL |

### Regra de dependência

```
views/routes  →  controllers  →  models
                     ↓
                  services
config  ← lido por qualquer camada (apenas leitura)
middlewares  → registrados no composition root
```

- Dependências apontam **para dentro**: models não importam controllers nem views.
- Nenhuma camada importa o composition root (`app`).
- Sem importação circular. Se aparecer, a responsabilidade está no lugar errado.

---

## 3. Contrato de erros

- Defina erros de domínio (ex.: `NotFoundError`, `ValidationError`, `ConflictError`) em um módulo
  comum (`src/middlewares/error_handler` ou `src/utils/errors`).
- Controllers **lançam**; o error handler central **traduz** para HTTP:
  `ValidationError → 400`, `Unauthorized → 401`, `NotFoundError → 404`, `ConflictError → 409`,
  inesperado → `500` com mensagem genérica (detalhe só no log).
- **Preserve o formato de erro original do projeto** (ex.: `{"erro": "..."}` ou
  `{"error": "..."}`, ou texto puro em `res.send("...")`). O handler central reproduz o formato
  existente; ele não inventa um novo.

---

## 4. Mapeamento por stack

### Python / Flask

| Conceito | Implementação |
|---|---|
| Composition root | `create_app(config=None)` em `src/app.py` (app factory) |
| Views/Routes | `Blueprint` por domínio, registrado em `create_app` |
| Config | `src/config/settings.py` com `os.environ.get(...)`; carregar `.env` com `python-dotenv` só se já for dependência |
| Banco (driver cru) | `src/database.py` com `get_connection()` usando `flask.g` + `teardown_appcontext`; schema e seed em `init_db()` |
| Banco (ORM) | `db = SQLAlchemy()` em `src/database.py`; `db.init_app(app)` no factory |
| Error handler | `app.register_error_handler(AppError, handler)` + handler para `Exception` |
| Senha | `werkzeug.security.generate_password_hash` / `check_password_hash` (já vem com o Flask) |
| Imports | `src/` é pacote (`__init__.py` em cada pasta); imports absolutos `from src.models...`; rodar da raiz do projeto |
| Execução | Launcher na raiz: `app.py` com `from src.app import create_app; app = create_app()`, preservando `python app.py`; ou `python -m src.app` |

### Node.js / Express

| Conceito | Implementação |
|---|---|
| Composition root | `src/app.js` exporta `createApp(deps)`; `src/server.js` faz `listen` |
| Views/Routes | `express.Router()` por domínio, montado em `createApp` |
| Config | `src/config/settings.js` com `process.env.X ?? default` |
| Banco (sqlite3) | `src/database.js` com wrapper em Promise (`run/get/all`) + `initDb()`/seed |
| Controllers | Funções/classes `async` que recebem models por injeção (`createCheckoutController({ userModel, ... })`) |
| Error handler | Middleware `(err, req, res, next)` registrado por último + wrapper `asyncHandler` nas rotas |
| Senha | `crypto.scrypt` + salt aleatório (`crypto.randomBytes`), sem dependência nova |
| Execução | `package.json` → `"start": "node src/server.js"`, preservando `npm start` |

### Outras stacks

Aplique os mesmos papéis com as convenções da linguagem: FastAPI (`APIRouter` + `Depends`), NestJS
(Module/Controller/Service já são MVC, mova lógica do controller para o service), Spring
(`@RestController` → `@Service` → `@Repository`), Go (`handlers/` → `services/` → `repositories/`).

---

## 5. Estratégia por nível de organização

| Situação | Estratégia |
|---|---|
| **Monolito** (tudo em poucos arquivos) | Criar a estrutura completa; quebrar o God File por domínio; mover SQL para models, regras para controllers e rotas para views |
| **Camadas parciais** (`models/`, `routes/`, `services/` existem) | Mover para `src/` preservando o que está bom; extrair a lógica das rotas para `controllers/`; consolidar serialização e regras duplicadas nos models; criar `config/` e `middlewares/`; reaproveitar e corrigir helpers existentes em vez de duplicá-los |
| **God Class** (classe que inicializa banco, define rotas e processa pagamento) | Dissolver a classe: `initDb` → `database`; cada `app.<verbo>` → rota + controller; pagamento → service; utilitários → `utils/` ou `services/` |

---

## 6. Critérios de pronto (checklist da Fase 3)

- [ ] Estrutura de diretórios segue o padrão MVC (`config`, `models`, `views`/`routes`, `controllers`, `middlewares`)
- [ ] Configuração extraída para o módulo de config (nenhum segredo hardcoded no código)
- [ ] Models abstraem todo o acesso a dados (nenhum SQL/ORM fora de `models/` e `database`)
- [ ] Views/Routes apenas roteiam e formatam resposta
- [ ] Controllers concentram o fluxo e as regras de negócio
- [ ] Error handling centralizado (sem `try/except` genérico repetido nas rotas)
- [ ] Entry point claro (composition root + comando de execução documentado)
- [ ] A aplicação inicia sem erros
- [ ] Todos os endpoints originais respondem com o mesmo contrato
