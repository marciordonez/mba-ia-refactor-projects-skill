# task-manager-api

API de Task Manager em Python/Flask refatorada para a arquitetura MVC.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`.

O `seed.py` popula o banco SQLite com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot** para que os endpoints retornem dados.

## Configuração de ambiente

Copie `.env.example` para `.env` e preencha as variáveis antes de iniciar:

```bash
cp .env.example .env
```

| Variável | Padrão | Descrição |
|---|---|---|
| `SECRET_KEY` | aleatória (gerada a cada boot em dev) | Chave secreta do Flask |
| `FLASK_DEBUG` | `false` | Habilita modo debug |
| `HOST` | `127.0.0.1` | Endereço de bind |
| `PORT` | `5000` | Porta |
| `DATABASE_URL` | `sqlite:///tasks.db` | URI do banco |
| `CORS_ORIGINS` | `*` | Origens CORS permitidas |
| `SMTP_HOST/PORT/USER/PASSWORD` | — | Servidor de e-mail para notificações |

## Estrutura do projeto

```
task-manager-api/
├── src/
│   ├── app.py                     # Composition root (create_app)
│   ├── database.py                # Instância do SQLAlchemy
│   ├── config/
│   │   └── settings.py            # Configuração via variáveis de ambiente
│   ├── models/
│   │   ├── user.py                # Model User (hash seguro werkzeug)
│   │   ├── task.py                # Model Task (is_overdue, constantes)
│   │   └── category.py            # Model Category
│   ├── controllers/
│   │   ├── task_controller.py     # CRUD de tasks, stats, busca
│   │   ├── user_controller.py     # CRUD de usuários, login
│   │   ├── category_controller.py # CRUD de categorias
│   │   └── report_controller.py   # Relatórios aggregados
│   ├── routes/
│   │   ├── task_routes.py         # Blueprint /tasks
│   │   ├── user_routes.py         # Blueprint /users, /login
│   │   ├── category_routes.py     # Blueprint /categories
│   │   └── report_routes.py       # Blueprint /reports
│   ├── services/
│   │   └── notification_service.py # Envio de e-mail via SMTP
│   ├── middlewares/
│   │   └── error_handler.py       # Handler centralizado + AppError
│   └── utils/
│       └── dates.py               # utcnow() timezone-aware
├── app.py                         # Launcher (preserva `python app.py`)
├── seed.py                        # Popula o banco com dados de exemplo
├── .env.example                   # Variáveis de ambiente documentadas
└── requirements.txt
```

## Endpoints

| Método | Path | Descrição |
|---|---|---|
| GET | `/` | Info da API |
| GET | `/health` | Health check |
| GET | `/tasks` | Lista tasks (com user_name, category_name, overdue) |
| POST | `/tasks` | Cria task |
| GET | `/tasks/<id>` | Detalhe da task |
| PUT | `/tasks/<id>` | Atualiza task |
| DELETE | `/tasks/<id>` | Remove task |
| GET | `/tasks/search` | Busca tasks (`?q=`, `?status=`, `?priority=`, `?user_id=`) |
| GET | `/tasks/stats` | Estatísticas (GROUP BY status, overdue via SQL) |
| GET | `/users` | Lista usuários |
| POST | `/users` | Cria usuário |
| GET | `/users/<id>` | Detalhe do usuário com tasks |
| PUT | `/users/<id>` | Atualiza usuário |
| DELETE | `/users/<id>` | Remove usuário (e suas tasks) |
| GET | `/users/<id>/tasks` | Tasks do usuário |
| POST | `/login` | Autenticação |
| GET | `/categories` | Lista categorias (com contagem de tasks via GROUP BY) |
| POST | `/categories` | Cria categoria |
| PUT | `/categories/<id>` | Atualiza categoria |
| DELETE | `/categories/<id>` | Remove categoria (desassocia tasks) |
| GET | `/reports/summary` | Relatório geral (agregações via GROUP BY) |
| GET | `/reports/user/<id>` | Relatório por usuário |
