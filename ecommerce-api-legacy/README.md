# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express refatorada para arquitetura MVC.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Variáveis de ambiente

Copie `.env.example` para `.env` e preencha os valores. Em desenvolvimento, os defaults são usados automaticamente.

```bash
cp .env.example .env
```

| Variável | Descrição | Default dev |
|---|---|---|
| `PORT` | Porta da aplicação | `3000` |
| `DB_PATH` | Caminho do banco SQLite | `:memory:` |
| `PAYMENT_GATEWAY_KEY` | Chave da API do gateway de pagamento | `` |
| `DB_USER` | Usuário do banco (para bancos externos) | `` |
| `DB_PASS` | Senha do banco (para bancos externos) | `` |
| `SMTP_USER` | Usuário SMTP para envio de e-mails | `` |

## Estrutura

```
src/
├── config/
│   └── settings.js          # Variáveis de ambiente com defaults de dev
├── models/
│   ├── db.js                # Wrapper Promise para sqlite3 + initDb + seed
│   ├── UserModel.js         # Queries de usuários
│   ├── CourseModel.js       # Queries de cursos
│   ├── EnrollmentModel.js   # Queries de matrículas
│   └── PaymentModel.js      # Queries de pagamentos (inclui relatório com JOIN)
├── services/
│   ├── CheckoutService.js   # Regra de pagamento + matrícula em transação atômica
│   ├── ReportService.js     # Agregação do relatório financeiro
│   └── UserService.js       # Deleção de usuário com cascade
├── controllers/
│   ├── CheckoutController.js  # Valida input, chama CheckoutService
│   ├── AdminController.js     # Relatório financeiro
│   └── UserController.js      # Deleção de usuário
├── routes/
│   ├── checkoutRoutes.js    # POST /api/checkout
│   ├── adminRoutes.js       # GET /api/admin/financial-report
│   └── userRoutes.js        # DELETE /api/users/:id
├── middlewares/
│   └── errorHandler.js      # AppError, NotFoundError, asyncHandler, handler central
├── utils/
│   └── logger.js            # Logger simples (console.info/warn/error)
└── app.js                   # Composition root + server (npm start)
.env.example                 # Variáveis documentadas sem valores reais
```

## Endpoints

| Método | Path | Descrição |
|---|---|---|
| `POST` | `/api/checkout` | Realiza checkout de um curso |
| `GET` | `/api/admin/financial-report` | Relatório financeiro por curso |
| `DELETE` | `/api/users/:id` | Remove usuário e dados dependentes |

### Exemplo de checkout

```json
POST /api/checkout
{
  "usr": "Nome",
  "eml": "email@exemplo.com",
  "pwd": "senha",
  "c_id": 1,
  "card": "4111222233334444"
}
```

Cartões iniciados em `4` são aprovados; demais são recusados.
