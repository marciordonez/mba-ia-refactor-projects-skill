# code-smells-project

API de E-commerce em Python/Flask — refatorada para arquitetura MVC.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

> **Nota:** se você tem um `loja.db` gerado por uma versão anterior do projeto (senhas em texto puro), apague-o antes de iniciar para que o seed recrie os usuários com hash seguro.

## Configuração via variáveis de ambiente

Copie `.env.example` para `.env` e ajuste os valores. As variáveis disponíveis são:

| Variável | Padrão | Descrição |
|---|---|---|
| `SECRET_KEY` | gerado aleatoriamente | Chave secreta Flask |
| `FLASK_DEBUG` | `false` | Habilita debug do Werkzeug |
| `HOST` | `127.0.0.1` | Endereço de bind |
| `PORT` | `5000` | Porta do servidor |
| `DATABASE_PATH` | `loja.db` | Caminho do banco SQLite |
| `CORS_ORIGINS` | `*` | Origens permitidas pelo CORS |
| `LOG_LEVEL` | `INFO` | Nível de log (DEBUG/INFO/WARNING/ERROR) |
| `ENABLE_ADMIN_ENDPOINTS` | `false` | Habilita `/admin/reset-db` |

## Estrutura do projeto

```
code-smells-project/
├── app.py                              # thin launcher (preserva python app.py)
├── .env.example                        # template de variáveis de ambiente
├── requirements.txt
└── src/
    ├── app.py                          # create_app() — composition root
    ├── database.py                     # conexão por request via flask.g
    ├── config/
    │   ├── settings.py                 # configs via os.environ
    │   └── constants.py               # constantes de domínio
    ├── models/
    │   ├── produto_model.py            # queries de produto (parametrizadas)
    │   ├── usuario_model.py            # queries de usuário + hash de senha
    │   ├── pedido_model.py             # queries de pedido (transação atômica + JOIN)
    │   └── relatorio_model.py         # agregação com GROUP BY
    ├── controllers/
    │   ├── produto_controller.py       # validação centralizada + orquestração
    │   ├── usuario_controller.py
    │   ├── pedido_controller.py
    │   └── relatorio_controller.py
    ├── views/
    │   ├── produto_routes.py           # Blueprint: roteamento HTTP
    │   ├── usuario_routes.py
    │   ├── pedido_routes.py
    │   └── relatorio_routes.py
    ├── services/
    │   └── notification_service.py    # notificações desacopladas do fluxo
    └── middlewares/
        └── error_handler.py           # AppError, NotFoundError, ValidationError
```

## Endpoints

| Método | Path | Descrição |
|---|---|---|
| GET | `/` | Índice da API |
| GET | `/produtos` | Listar produtos |
| GET | `/produtos/busca?q=&categoria=&preco_min=&preco_max=` | Buscar produtos |
| GET | `/produtos/<id>` | Buscar produto por ID |
| POST | `/produtos` | Criar produto |
| PUT | `/produtos/<id>` | Atualizar produto |
| DELETE | `/produtos/<id>` | Deletar produto |
| GET | `/usuarios` | Listar usuários |
| GET | `/usuarios/<id>` | Buscar usuário por ID |
| POST | `/usuarios` | Criar usuário |
| POST | `/login` | Autenticar usuário |
| POST | `/pedidos` | Criar pedido |
| GET | `/pedidos` | Listar todos os pedidos |
| GET | `/pedidos/usuario/<id>` | Listar pedidos de um usuário |
| PUT | `/pedidos/<id>/status` | Atualizar status do pedido |
| GET | `/relatorios/vendas` | Relatório de vendas |
| GET | `/health` | Health check |

Usuários de exemplo (seed): `admin@loja.com` / `admin123`, `joao@email.com` / `123456`.
