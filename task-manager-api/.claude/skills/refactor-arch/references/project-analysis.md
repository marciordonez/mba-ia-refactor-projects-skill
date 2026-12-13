# Análise de Projeto — Heurísticas de Detecção (Fase 1)

Objetivo: descobrir **o que** é o projeto (stack, banco, domínio) e **como** ele está organizado
(arquitetura atual), sem modificar nada. Toda afirmação precisa vir de um arquivo lido.

---

## 1. Inventário de arquivos

1. Prefira `git ls-files` (respeita o `.gitignore`). Sem git, liste recursivamente.
2. Exclua: `.claude/`, `.git/`, `node_modules/`, `venv/`, `.venv/`, `__pycache__/`, `dist/`,
   `build/`, `coverage/`, `*.db`, `*.sqlite*`, `*.lock`, `package-lock.json`, `yarn.lock`,
   `poetry.lock`, imagens e binários.
3. **Arquivos-fonte** são os de código da linguagem detectada (`.py`, `.js`, `.ts`, `.go`, `.java`,
   `.rb`, `.php`, `.cs`...). Manifestos, README e `.http` são contexto, não entram na contagem.
4. Conte linhas com comando real (ex.: `wc -l` sobre a lista). Reporte `~N` arredondado para a
   dezena.

---

## 2. Linguagem (por manifesto, depois por extensão)

| Sinal (manifesto) | Linguagem | Onde ler a versão |
|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py` | Python | `python_requires`, `.python-version`, `runtime.txt`, `Dockerfile` (`FROM python:X`) |
| `package.json` | JavaScript / TypeScript (TS se houver `tsconfig.json` ou `.ts`) | `engines.node`, `.nvmrc`, `Dockerfile` |
| `go.mod` | Go | diretiva `go 1.xx` |
| `pom.xml`, `build.gradle(.kts)` | Java / Kotlin | `maven.compiler.source`, `sourceCompatibility` |
| `Gemfile` | Ruby | `ruby 'x.y'` |
| `composer.json` | PHP | `require.php` |
| `*.csproj` | C# | `TargetFramework` |

Sem manifesto, use a extensão predominante. Se a versão não estiver declarada, escreva apenas a
linguagem (não invente versão).

---

## 3. Framework

| Linguagem | Sinal no manifesto | Sinal no código | Framework |
|---|---|---|---|
| Python | `flask` | `Flask(__name__)`, `@app.route`, `Blueprint` | Flask |
| Python | `fastapi` | `FastAPI()`, `@app.get` | FastAPI |
| Python | `django` | `settings.py`, `urls.py`, `INSTALLED_APPS` | Django |
| JS/TS | `express` | `express()`, `app.get(`, `express.Router()` | Express |
| JS/TS | `@nestjs/core` | `@Controller()`, `@Module()` | NestJS |
| JS/TS | `fastify` / `koa` | `fastify()`, `new Koa()` | Fastify / Koa |
| Go | `gin-gonic/gin`, `labstack/echo`, `go-chi/chi` | `gin.Default()`, `echo.New()` | Gin / Echo / Chi |
| Java | `spring-boot-starter-web` | `@RestController` | Spring Boot |
| Ruby | `rails` / `sinatra` | `config/routes.rb` / `get '/' do` | Rails / Sinatra |
| PHP | `laravel/framework` | `routes/web.php` | Laravel |

**Versão:** use a versão do manifesto exatamente como declarada (`flask==3.1.1` vira `Flask 3.1.1`;
`"express": "^4.18.2"` vira `Express ^4.18.2`). Se o lockfile existir, ele pode confirmar a versão
resolvida.

**Dependências relevantes:** liste as libs de runtime que não são o próprio framework (ex.:
`flask-cors`, `flask-sqlalchemy`, `marshmallow`, `sqlite3`). Indique as declaradas mas **não
importadas** em nenhum arquivo: isso vira finding de dependência morta.

---

## 4. Banco de dados e forma de acesso

| Sinal | Banco / acesso |
|---|---|
| `import sqlite3`, `sqlite3.connect(` | SQLite, driver cru (SQL manual) |
| `require('sqlite3')`, `new sqlite3.Database(` | SQLite, driver cru (callbacks) |
| `':memory:'` | Banco em memória: os dados somem a cada boot |
| `flask_sqlalchemy`, `SQLAlchemy()`, `db.Model` | ORM SQLAlchemy |
| `SQLALCHEMY_DATABASE_URI = 'sqlite:///x.db'` | SQLite via ORM (Flask-SQLAlchemy grava em `instance/`) |
| `psycopg2`, `pg`, `mysql`, `mysql2`, `pymongo`, `mongoose` | Postgres / MySQL / MongoDB |
| `prisma`, `sequelize`, `typeorm`, `knex` | ORM / query builder JS |

**Tabelas/entidades:** extraia de `CREATE TABLE`, de `__tablename__`/classes `db.Model`, de schemas
de ORM ou de migrations. Liste os nomes reais.

---

## 5. Entry point, execução e porta

- Python: arquivo com `if __name__ == "__main__":` e `app.run(...)`. A porta vem de `port=`
  (padrão do Flask: 5000). Comando: `python <arquivo>`.
- Node: `scripts.start` / `main` do `package.json` e `app.listen(<porta>)`. A porta pode vir de
  um objeto de config. Comando: `npm start`.
- Siga o README do projeto se ele indicar passos extras (ex.: rodar `seed.py` antes).
- Registre se a aplicação cria o banco/seed automaticamente no boot.

---

## 6. Inventário de endpoints (o contrato)

Procure todas as rotas:

| Stack | Padrões de busca |
|---|---|
| Flask | `@app.route(`, `@<bp>.route(`, `app.add_url_rule(`, `methods=[...]` (padrão: GET) |
| Express | `app.get/post/put/patch/delete(`, `router.<verbo>(`, `app.use('<prefixo>', router)` |
| FastAPI | `@app.get(`, `@router.post(`, `include_router(prefix=)` |
| Outros | anotações `@GetMapping`, arquivos `routes/*` |

Para cada rota registre `MÉTODO /path -> arquivo:linha`. Considere prefixos de Blueprint/Router.
Esse inventário é o que a Fase 3 precisa manter respondendo.

---

## 7. Domínio da aplicação

Infira pelas entidades (tabelas/models) e pelos paths das rotas, e descreva em uma frase com as
entidades principais entre parênteses. Exemplos:

- tabelas `produtos, usuarios, pedidos, itens_pedido` → "E-commerce API (produtos, pedidos, usuários)"
- tabelas `users, courses, enrollments, payments` + rota `/checkout` → "LMS API com checkout (cursos, matrículas, pagamentos)"
- models `Task, User, Category` + rotas `/tasks`, `/reports` → "Task Manager API (tarefas, usuários, categorias, relatórios)"

Use README e nomes de projeto apenas como confirmação, nunca como única fonte.

---

## 8. Classificação da arquitetura atual

| Classificação | Sinais |
|---|---|
| **Monolítica sem camadas** | Poucos arquivos com responsabilidades misturadas: rotas, SQL e regra de negócio no mesmo arquivo/classe; arquivo "models" com SQL + validação + formatação de vários domínios; classe "Manager"/"God" que faz tudo |
| **Camadas parciais** | Já existem pastas `models/`, `routes/`, `services/`, `utils/`, mas as rotas contêm regra de negócio e queries, há serialização duplicada, config hardcoded e nenhum error handler central |
| **MVC / camadas adequadas** | Rotas finas delegam a controllers; regra de negócio em controllers/services; acesso a dados só nos models; config centralizada; error handler único |

Justifique em uma frase citando a evidência (ex.: "Monolítica — 4 arquivos, `models.py` concentra
SQL de 4 domínios; `app.py` executa SQL direto").

---

## 9. Checklist antes de imprimir o resumo

- [ ] Linguagem e framework vêm do manifesto e foram confirmados no código
- [ ] A contagem de arquivos e linhas veio de um comando, não de estimativa
- [ ] Todas as tabelas/entidades foram listadas
- [ ] O inventário de endpoints está completo (conferido contra todos os arquivos de rota)
- [ ] O domínio foi descrito pelas entidades reais
- [ ] A arquitetura foi classificada com evidência
