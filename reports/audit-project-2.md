================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript + Express ^4.18.2
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-12

## Summary
CRITICAL: 5 | HIGH: 6 | MEDIUM: 6 | LOW: 4

| #  | Severity | ID    | Finding                                 | Location                                        |
|----|----------|-------|-----------------------------------------|-------------------------------------------------|
| 1  | CRITICAL | AP-02 | Credenciais e segredos hardcoded        | src/utils.js:1-7                                |
| 2  | CRITICAL | AP-03 | God Class / God File                    | src/AppManager.js:1-141                         |
| 3  | CRITICAL | AP-04 | Endpoints admin sem proteção            | src/AppManager.js:80, 131                       |
| 4  | CRITICAL | AP-05 | Armazenamento inseguro de senha         | src/utils.js:17-23; src/AppManager.js:18, 68    |
| 5  | CRITICAL | AP-06 | Exposição de dados sensíveis            | src/AppManager.js:45, 135                       |
| 6  | HIGH     | AP-07 | Fat Controller (regra de negócio na rota) | src/AppManager.js:28-78                        |
| 7  | HIGH     | AP-08 | Estado global mutável                   | src/utils.js:9-10, 14                           |
| 8  | HIGH     | AP-09 | Acoplamento forte sem DI                | src/AppManager.js:7                             |
| 9  | HIGH     | AP-10 | Escrita multi-etapa sem transação       | src/AppManager.js:50-62, 131-137                |
| 10 | HIGH     | AP-11 | Callback Hell                           | src/AppManager.js:37-77, 83-128                 |
| 11 | HIGH     | AP-13 | Autenticação/autorização ausente        | src/AppManager.js:80, 131                       |
| 12 | MEDIUM   | AP-14 | Queries N+1                             | src/AppManager.js:89-128                        |
| 13 | MEDIUM   | AP-15 | Validação ausente/inconsistente         | src/AppManager.js:35, 132                       |
| 14 | MEDIUM   | AP-16 | Tratamento de erro genérico/ignorado    | src/AppManager.js:41, 51, 55, 70, 104-106, 133  |
| 15 | MEDIUM   | AP-17 | Código duplicado                        | src/AppManager.js:41, 51, 55, 70                |
| 16 | MEDIUM   | AP-18 | Agregação ineficiente                   | src/AppManager.js:108-115                       |
| 17 | MEDIUM   | AP-19 | Efeitos colaterais acoplados ao fluxo   | src/AppManager.js:45, 59                        |
| 18 | LOW      | AP-21 | Magic numbers e strings                 | src/AppManager.js:46, 48; src/utils.js:19-21    |
| 19 | LOW      | AP-22 | Nomenclatura ruim                       | src/AppManager.js:29-33; src/utils.js:17        |
| 20 | LOW      | AP-23 | Código e variáveis mortas               | src/utils.js:10, 25                             |
| 21 | LOW      | AP-24 | console.log como mecanismo de log       | src/app.js:13; src/AppManager.js:45; src/utils.js:13 |

## Findings

### [CRITICAL] Credenciais e segredos hardcoded
ID: AP-02
File: src/utils.js:1-7
Description: O objeto `config` declara em texto puro quatro credenciais de produção: `dbPass` com
senha de banco, `paymentGatewayKey` com prefixo `pk_live_` indicando chave real de gateway de
pagamento, `smtpUser` e `dbUser`. Qualquer desenvolvedor com acesso ao repositório possui essas
chaves.
Evidence:
```js
const config = {
    dbUser: "admin_master",
    dbPass: "senha_super_secreta_prod_123",
    paymentGatewayKey: "pk_live_1234567890abcdef",
    smtpUser: "no-reply@fullcycle.com.br",
    port: 3000
};
```
Impact: Rotação de credenciais exige alterar o código-fonte; qualquer clone do repositório carrega
chaves de produção; a chave `pk_live_` é exposta em logs via AP-06.
Recommendation: Mover todos os valores sensíveis para variáveis de ambiente (`.env` +
`process.env.X`), criar `.env.example` com as variáveis documentadas sem valores reais e manter
somente `port` com default seguro (Playbook: P-02).

---

### [CRITICAL] God Class / God File
ID: AP-03
File: src/AppManager.js:1-141
Description: A classe `AppManager` concentra seis responsabilidades distintas em 141 linhas: (1)
criação do schema do banco (`initDb`, linhas 10-23), (2) seed de dados iniciais (linhas 18-21), (3)
definição e registro de rotas (`setupRoutes`, linha 25), (4) lógica de negócio (pagamento, matrícula,
criação de usuário, linhas 43-77), (5) acesso direto ao banco via driver SQL (linhas 37-128) e (6)
auditoria (linha 57). Nenhuma dessas responsabilidades pode ser testada em isolamento.
Evidence:
```js
class AppManager {
    constructor() { this.db = new sqlite3.Database(':memory:'); }
    initDb() { /* CREATE TABLE + INSERT seeds */ }
    setupRoutes(app) { /* 100 linhas: 3 rotas com SQL + regras de negócio */ }
}
```
Impact: Impossível escrever testes unitários; uma mudança em qualquer domínio (cursos, pagamentos,
usuários) exige mexer no mesmo arquivo enorme; o acoplamento impede trocar o banco ou o framework.
Recommendation: Separar em camadas MVC — models por entidade, controllers/services por domínio,
rotas finas — usando o composition root de `src/app.js` para montar as dependências (Playbook: P-03).

---

### [CRITICAL] Endpoints admin sem proteção
ID: AP-04
File: src/AppManager.js:80, 131
Description: A rota `GET /api/admin/financial-report` (linha 80) retorna receita e dados de todos
os estudantes sem nenhuma verificação de autenticação ou papel. A rota `DELETE /api/users/:id`
(linha 131) exclui qualquer usuário do banco sem autenticação, sem confirmar propriedade e sem tratar
dados dependentes, apenas com o `id` na URL.
Evidence:
```js
app.get('/api/admin/financial-report', (req, res) => {
    // nenhuma checagem de token, role ou session
    this.db.all("SELECT * FROM courses", [], ...);
});
app.delete('/api/users/:id', (req, res) => {
    let id = req.params.id;
    this.db.run("DELETE FROM users WHERE id = ?", [id], ...);
});
```
Impact: Qualquer cliente não autenticado pode obter o relatório financeiro completo ou excluir
qualquer usuário da plataforma.
Recommendation: Adicionar middleware de autenticação/autorização antes dessas rotas; para o relatório,
exigir role de admin; para o DELETE, verificar identidade ou role (Playbook: P-15). Atenção: adicionar
autenticação muda o contrato — a Fase 3 reportará isso como Contract Change e não implementará
autenticação real (somente stub de middleware).

---

### [CRITICAL] Armazenamento inseguro de senha
ID: AP-05
File: src/utils.js:17-23; src/AppManager.js:18, 68
Description: A função `badCrypto` (utils.js:17-23) não é um hash criptográfico: ela aplica
`Buffer.from(pwd).toString('base64')` em loop 10.000 vezes e extrai os 10 primeiros caracteres — um
esquema caseiro que produz saídas idênticas para a mesma entrada e sem salt. O seed inicial grava a
senha `'123'` em texto puro (AppManager.js:18). Novos usuários têm a senha processada por
`badCrypto` (AppManager.js:68) com fallback para `'123456'` quando a senha não é fornecida.
Evidence:
```js
// utils.js:17-23
function badCrypto(pwd) {
    let hash = "";
    for(let i = 0; i < 10000; i++) {
        hash += Buffer.from(pwd).toString('base64').substring(0, 2);
    }
    return hash.substring(0, 10);
}
// AppManager.js:18 — seed
this.db.run("INSERT INTO users ... VALUES ('Leonan', 'leonan@fullcycle.com.br', '123')");
// AppManager.js:68 — novo usuário
let hash = badCrypto(p || "123456");
```
Impact: Um vazamento do banco expõe senhas recuperáveis em segundos; o output de `badCrypto` é
determinístico e tem apenas 10 chars em base64 — espaço de busca trivial por rainbow table.
Recommendation: Substituir `badCrypto` por `crypto.scrypt` (nativo no Node) ou adicionar `bcryptjs`;
atualizar o seed para usar o novo hash; remover o fallback `'123456'` (Playbook: P-09).

---

### [CRITICAL] Exposição de dados sensíveis
ID: AP-06
File: src/AppManager.js:45, 135
Description: Na linha 45, o log imprime o número do cartão de crédito (`cc`) e a chave de gateway de
pagamento (`config.paymentGatewayKey` = `pk_live_...`) juntos em texto puro no stdout. Na linha 135,
a resposta HTTP ao cliente revela um detalhe de estado interno do banco de dados: *"matrículas e
pagamentos ficaram sujos no banco"*, confirmando a existência de dados órfãos para qualquer cliente.
Evidence:
```js
// AppManager.js:45
console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`);
// AppManager.js:135
res.send("Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.");
```
Impact: Violação de PCI-DSS (dados de cartão em log) e LGPD (vazamento de estrutura interna);
a chave `pk_live_` aparece em qualquer agregador de logs ou monitoramento.
Recommendation: Remover o `console.log` com dados de cartão e chave; mascarar o cartão se necessário
logar (`****4444`); substituir a mensagem de resposta por uma genérica sem detalhes internos (Playbook:
P-10 + P-02 + P-16).

---

### [HIGH] Fat Controller — Regra de negócio na rota
ID: AP-07
File: src/AppManager.js:28-78
Description: O handler de `POST /api/checkout` tem 50 linhas e executa diretamente: (1) validação de
entrada, (2) consulta de curso, (3) busca ou criação de usuário, (4) lógica de aprovação de pagamento
(`cc.startsWith("4")`), (5) inserções em três tabelas e (6) montagem da resposta — tudo dentro da
callback da rota, sem nenhuma camada intermediária.
Evidence:
```js
app.post('/api/checkout', (req, res) => {
    // 50 linhas: validação + SQL + regra de pagamento + INSERT × 3 + logAndCache + res.json
    let status = cc.startsWith("4") ? "PAID" : "DENIED";
    // ...
});
```
Impact: A regra de negócio (aprovação de pagamento pelo BIN do cartão) não pode ser testada sem
levantar o servidor HTTP; qualquer mudança no fluxo de checkout afeta também o roteamento.
Recommendation: Extrair a lógica para um `CheckoutService` e mover as queries para models por
entidade; o controller deve apenas validar, chamar o service e formatar a resposta (Playbook: P-04).

---

### [HIGH] Estado global mutável
ID: AP-08
File: src/utils.js:9-10, 14
Description: `globalCache` e `totalRevenue` são variáveis declaradas em escopo de módulo e exportadas.
`globalCache` é mutado pela função `logAndCache` (linha 14) a cada checkout. `totalRevenue` é
exportado mas nunca atualizado — código morto que sinaliza uma intenção abandonada de rastrear receita
em memória global.
Evidence:
```js
let globalCache = {};
let totalRevenue = 0;

function logAndCache(key, data) {
    globalCache[key] = data;  // mutação de estado global por efeito colateral
}
```
Impact: Em ambientes com múltiplos workers ou testes paralelos, o cache compartilhado vaza estado
entre requisições; `totalRevenue` nunca atualizado indica abandono silencioso de funcionalidade.
Recommendation: Substituir o cache global por um módulo de serviço com escopo explícito, injetável;
remover `totalRevenue` (Playbook: P-05).

---

### [HIGH] Acoplamento forte sem Injeção de Dependência
ID: AP-09
File: src/AppManager.js:7
Description: `AppManager` instancia `new sqlite3.Database(':memory:')` diretamente no construtor,
acoplando a classe a uma implementação concreta de banco em memória. Não há como passar uma conexão
alternativa para testes, trocar para banco persistente sem editar a classe, nem mockar o DB.
Evidence:
```js
constructor() {
    this.db = new sqlite3.Database(':memory:');
}
```
Impact: Impossível testar `AppManager` com banco isolado ou fake; a string `':memory:'` hardcoded
impede configuração por ambiente.
Recommendation: Receber a conexão por injeção de dependência no constructor ou via factory; a
instância de DB deve ser criada no composition root (`src/app.js`) e passada para os models (Playbook:
P-05 + P-03).

---

### [HIGH] Escrita multi-etapa sem transação / integridade referencial ausente
ID: AP-10
File: src/AppManager.js:50-62, 131-137
Description: O checkout executa três INSERTs sequenciais (enrollment → payment → audit_log) sem
`BEGIN TRANSACTION / COMMIT`. Se o INSERT de payment falhar (linha 55), a matrícula já foi gravada
e não existe pagamento associado. O DELETE de usuário (linha 133) remove o registro em `users` sem
tratar as linhas órfãs em `enrollments` e `payments` — fato admitido pela própria mensagem de
resposta na linha 135.
Evidence:
```js
// INSERT enrollment (linha 50) → INSERT payment (linha 54) → INSERT audit (linha 57)
// sem BEGIN/COMMIT ao redor
this.db.run("DELETE FROM users WHERE id = ?", [id], (err) => {
    res.send("Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.");
});
```
Impact: Falhas parciais corrompem os dados (matrícula sem pagamento); deleção de usuário deixa
registros órfãos de matrículas e pagamentos que nunca serão coletados.
Recommendation: Envolver as três escritas do checkout em `BEGIN/COMMIT/ROLLBACK` via
`this.db.serialize`; adicionar `ON DELETE CASCADE` nas FK de `enrollments` e `payments`, ou
limpar manualmente antes do DELETE (Playbook: P-12).

---

### [HIGH] Callback Hell
ID: AP-11
File: src/AppManager.js:37-77, 83-128
Description: O checkout aninha quatro níveis de callbacks (`db.get curso → db.get user → db.run
enrollment → db.run payment → db.run audit`). O relatório financeiro usa dois `forEach` com dois
`db.get` aninhados cada, e controla o fim da operação por dois contadores manuais
(`coursesPending--` e `enrPending--`). Erros nos callbacks internos do relatório (linhas 104 e 106)
são ignorados silenciosamente.
Evidence:
```js
this.db.get("SELECT * FROM courses ...", [cid], (err, course) => {
    this.db.get("SELECT id FROM users ...", [e], (err, user) => {
        this.db.run("INSERT INTO enrollments ...", [...], function(err) {
            self.db.run("INSERT INTO payments ...", [...], function(err) {
                self.db.run("INSERT INTO audit_logs ...", [...], (err) => { ... });
            });
        });
    });
});
```
Impact: Fluxo de erro ilegível; erros engolidos causam respostas que nunca chegam ao cliente
(timeout); manutenção exige rastrear 4 níveis de indentação.
Recommendation: Converter para `async/await` com `db.run`/`db.get` promisificados via
`util.promisify`; usar try/catch único em vez de checagens de `err` repetidas (Playbook: P-07).

---

### [HIGH] Autenticação/autorização ausente
ID: AP-13
File: src/AppManager.js:80, 131
Description: Nenhuma rota da aplicação verifica identidade do chamador. O relatório financeiro em
`/api/admin/financial-report` e o DELETE em `/api/users/:id` não possuem middleware, header de
token, sessão ou qualquer verificação de papel. O checkout cria usuários automaticamente com qualquer
e-mail, sem confirmar propriedade do e-mail ou autenticar usuários existentes.
Evidence:
```js
app.get('/api/admin/financial-report', (req, res) => {
    // nenhum middleware antes; acesso irrestrito
```
Impact: Qualquer agente externo pode listar toda a receita financeira da plataforma ou excluir
qualquer conta de usuário.
Recommendation: Implementar middleware JWT ou session para as rotas protegidas; para não quebrar o
contrato atual durante a Fase 3, adicionar um stub de middleware configurável por variável de
ambiente (Playbook: P-15). Implementação completa de auth está fora do escopo desta refatoração.

---

### [MEDIUM] Queries N+1
ID: AP-14
File: src/AppManager.js:89-128
Description: O relatório financeiro executa 1 query para todos os cursos, depois dentro do `forEach`
de cursos executa 1 query para as matrículas de cada curso, e dentro do `forEach` de matrículas
executa 2 queries por matrícula (1 para o usuário, 1 para o pagamento). Com C cursos e M matrículas
por curso o total é `1 + C + C×M×2` consultas ao banco.
Evidence:
```js
this.db.all("SELECT * FROM courses", [], (err, courses) => {
    courses.forEach(c => {
        this.db.all("SELECT * FROM enrollments WHERE course_id = ?", [c.id], (err, enrollments) => {
            enrollments.forEach(enr => {
                this.db.get("SELECT name, email FROM users WHERE id = ?", [enr.user_id], ...);
                this.db.get("SELECT amount, status FROM payments WHERE enrollment_id = ?", [enr.id], ...);
            });
        });
    });
});
```
Impact: Com 10 cursos e 50 matrículas cada, serão ~1001 round-trips ao banco para gerar um único
relatório; a latência cresce linearmente com os dados.
Recommendation: Substituir por uma query com JOINs entre `courses`, `enrollments`, `users` e
`payments` retornando o relatório completo de uma vez (Playbook: P-06).

---

### [MEDIUM] Validação ausente/inconsistente
ID: AP-15
File: src/AppManager.js:35, 132
Description: O checkout valida `!u || !e || !cid || !cc` mas omite `!p` (senha), permitindo criar
usuário com senha vazia — o código usa `p || "123456"` como fallback inseguro (linha 68). Não há
validação de formato de e-mail, nem que `cid` seja numérico. O endpoint DELETE (linha 132) usa
diretamente `req.params.id` sem verificar se é um inteiro válido.
Evidence:
```js
// AppManager.js:35
if (!u || !e || !cid || !cc) return res.status(400).send("Bad Request");
// 'p' não é checado; AppManager.js:68:
let hash = badCrypto(p || "123456");
// AppManager.js:132 — sem validação de id
let id = req.params.id;
this.db.run("DELETE FROM users WHERE id = ?", [id], ...);
```
Impact: Usuários criados sem senha real usam um fallback fixo; `id` não-numérico pode causar
comportamento indefinido no driver SQLite.
Recommendation: Adicionar validação centralizada de entrada — incluir `pwd` na checagem obrigatória;
validar que `c_id` e `:id` sejam inteiros positivos; retornar 400 com mensagem clara (Playbook: P-11).

---

### [MEDIUM] Tratamento de erro genérico / erros ignorados
ID: AP-16
File: src/AppManager.js:41, 51, 55, 70, 104-106, 133
Description: Erros de DB no checkout são tratados com mensagens genéricas (`"Erro DB"`,
`"Erro Matrícula"`, `"Erro Pagamento"`) que não distinguem o problema. Nos callbacks internos do
relatório financeiro (linhas 104-106), os parâmetros `err` existem mas nunca são verificados —
qualquer falha de DB é silenciosamente ignorada e a resposta pode ficar pendente ou retornar dados
incompletos. No DELETE (linha 133) o `err` também é ignorado: mesmo que a deleção falhe, a resposta
de sucesso é enviada.
Evidence:
```js
// AppManager.js:104-106 — err ignorado
this.db.get("SELECT name, email FROM users ...", [enr.user_id], (err, user) => {
    this.db.get("SELECT amount, status FROM payments ...", [enr.id], (err, payment) => {
// AppManager.js:133 — err ignorado no DELETE
this.db.run("DELETE FROM users WHERE id = ?", [id], (err) => {
    res.send("Usuário deletado ...");
```
Impact: Falhas de banco passam silenciosamente; respostas parciais são enviadas ao cliente; sem
handler central, cada rota precisa duplicar a lógica de erro.
Recommendation: Adicionar middleware de error handler Express (`(err, req, res, next)`); usar
`next(err)` em vez de `res.send` em cada callback (Playbook: P-08).

---

### [MEDIUM] Código duplicado
ID: AP-17
File: src/AppManager.js:41, 51, 55, 70
Description: O padrão `if (err) return res.status(500).send("Erro ...")` é repetido quatro vezes
com mensagens ligeiramente diferentes, todas no mesmo handler de checkout. A lógica de verificação
de erro de callback é idêntica em estrutura mas sem abstração comum.
Evidence:
```js
if (err) return res.status(500).send("Erro DB");          // linha 41
if (err) return res.status(500).send("Erro Matrícula");   // linha 51
if (err) return res.status(500).send("Erro Pagamento");   // linha 55
if (err) return res.status(500).send("Erro ao criar usuário"); // linha 70
```
Impact: Qualquer mudança no tratamento de erro (adicionar log, mudar status code) exige quatro
edições; as mensagens divergem sem razão técnica.
Recommendation: Centralizar em um error handler e, nos services, usar `throw` / `Promise.reject`
com erros tipados; eliminar os `if (err)` inline (Playbook: P-04 + P-08).

---

### [MEDIUM] Agregação ineficiente em memória
ID: AP-18
File: src/AppManager.js:108-115
Description: A receita por curso é calculada somando `payment.amount` em memória dentro de um loop
Node.js (linha 109), após trazer todos os pagamentos individuais do banco. O banco SQLite poderia
retornar o total diretamente com `SUM(amount)` e um `GROUP BY`.
Evidence:
```js
if (payment && payment.status === 'PAID') {
    courseData.revenue += payment.amount;  // soma manual em memória
}
```
Impact: Todos os pagamentos individuais são transferidos para a memória da aplicação; a carga
aumenta linearmente com o volume de transações.
Recommendation: Usar `SELECT course_id, SUM(amount) as revenue FROM payments WHERE status='PAID'
GROUP BY course_id` para obter as receitas em uma única query (Playbook: P-06).

---

### [MEDIUM] Efeitos colaterais acoplados ao fluxo
ID: AP-19
File: src/AppManager.js:45, 59
Description: O handler de checkout chama `logAndCache` (linha 59) inline, acoplando o efeito colateral
de cache ao fluxo principal de negócio. O `console.log` na linha 45 simula uma chamada ao gateway de
pagamento diretamente dentro da rota, misturando integração externa com roteamento.
Evidence:
```js
console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`); // linha 45
// ...
logAndCache(`last_checkout_${userId}`, course.title); // linha 59
```
Impact: Substituir o gateway ou o mecanismo de cache exige editar o handler de rota; efeitos
colaterais dificultam testes unitários do fluxo de checkout.
Recommendation: Extrair para um `PaymentService` injetável e um `CacheService` com interface clara;
o controller só chama os serviços (Playbook: P-17).

---

### [LOW] Magic numbers e strings
ID: AP-21
File: src/AppManager.js:46, 48; src/utils.js:19-21
Description: A lógica de aprovação de pagamento usa a string `"4"` como magic BIN prefix (linha 46)
e as strings `"PAID"` / `"DENIED"` sem constantes nomeadas (linha 48). Em `utils.js`, os literais
`10000` (iterações de hash) e `2` (chars de base64) são usados sem nomes explicativos.
Evidence:
```js
let status = cc.startsWith("4") ? "PAID" : "DENIED"; // AppManager.js:46
for(let i = 0; i < 10000; i++) {                      // utils.js:19
    hash += Buffer.from(pwd).toString('base64').substring(0, 2); // utils.js:20
```
Recommendation: Declarar constantes nomeadas (`VISA_BIN_PREFIX`, `PaymentStatus.PAID`) ao mover
o código para o service (Playbook: P-13).

---

### [LOW] Nomenclatura ruim
ID: AP-22
File: src/AppManager.js:29-33; src/utils.js:17
Description: As variáveis locais do checkout usam abreviações crípticas: `u` (user name), `e`
(email), `p` (password), `cid` (course id), `cc` (credit card). No relatório, `c` e `enr` seguem
o mesmo padrão. O nome `badCrypto` documenta que a função está errada — é sinal de dívida técnica
assumida mas não resolvida.
Evidence:
```js
let u = req.body.usr;   let e = req.body.eml;
let p = req.body.pwd;   let cid = req.body.c_id;
let cc = req.body.card;
```
Recommendation: Renomear para `name`, `email`, `password`, `courseId`, `cardNumber` ao mover o
código para controllers/services (Playbook: P-03/P-04).

---

### [LOW] Código e variáveis mortas
ID: AP-23
File: src/utils.js:10, 25
Description: `totalRevenue` (linha 10) é declarado como `let totalRevenue = 0` e exportado (linha 25),
mas nunca é lido nem atualizado em nenhum ponto da aplicação. `globalCache` é exportado mas nunca
consumido fora de `utils.js` — apenas escrito por `logAndCache`.
Evidence:
```js
let totalRevenue = 0;
// ...
module.exports = { config, logAndCache, badCrypto, globalCache, totalRevenue };
```
Recommendation: Remover `totalRevenue` e o export de `globalCache`; encapsular o cache dentro do
serviço que o usa (Playbook: AP-23 — remoção direta).

---

### [LOW] console.log como mecanismo de log
ID: AP-24
File: src/app.js:13; src/AppManager.js:45; src/utils.js:13
Description: Três ocorrências de `console.log` em código de aplicação: boot da aplicação (`app.js:13`),
dados de cartão + chave de gateway (já reportado em AP-06, `AppManager.js:45`) e status de cache
(`utils.js:13`). Nenhum tem nível de log configurável.
Evidence:
```js
console.log(`Frankenstein LMS rodando na porta ${config.port}...`);  // app.js:13
console.log(`[LOG] Salvando no cache: ${key}`);                       // utils.js:13
```
Recommendation: Substituir por um logger com nível (ex.: `pino` ou `winston`) ou pelo menos usar
`console.info`/`console.warn`/`console.error` adequadamente; o log de cartão deve ser removido
completamente (Playbook: P-16).

---

## Deprecated APIs
Nenhuma API deprecated detectada para as versões declaradas.

> Verificado: Express ^4.18.2 — não usa `req.param()`, `res.send(status, body)` nem `body-parser`
> separado. Node.js — usa `Buffer.from()` (moderno), não `new Buffer()`. sqlite3 ^5.1.6 — uso de
> callbacks é o padrão da lib, não deprecated.

## Refactoring Plan (preview)
```
ecommerce-api-legacy/
├── app.js                      ← launcher fino (entry point original preservado)
├── .env.example                ← variáveis documentadas sem valores reais
└── src/
    ├── app.js                  ← composition root: monta DB, injeção, rotas, error handler
    ├── config/
    │   └── env.js              ← process.env com defaults de dev
    ├── models/
    │   ├── db.js               ← factory de conexão SQLite + init schema + seed
    │   ├── UserModel.js        ← CRUD de usuários (async/await)
    │   ├── CourseModel.js      ← queries de cursos
    │   ├── EnrollmentModel.js  ← queries de matrículas
    │   └── PaymentModel.js     ← queries de pagamentos com SUM/JOIN
    ├── services/
    │   ├── CheckoutService.js  ← regra de pagamento + matrícula em transação
    │   └── ReportService.js    ← agregação financeira por curso
    ├── controllers/
    │   ├── CheckoutController.js  ← valida input, chama service, formata resposta
    │   ├── AdminController.js     ← relatório financeiro
    │   └── UserController.js      ← deleção de usuário
    ├── routes/
    │   ├── checkoutRoutes.js
    │   ├── adminRoutes.js
    │   └── userRoutes.js
    └── middlewares/
        └── errorHandler.js     ← handler central (err, req, res, next)
```

================================
Total: 21 findings
================================
