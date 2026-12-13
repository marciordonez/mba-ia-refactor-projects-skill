---
name: refactor-arch
description: Analisa, audita e refatora um projeto backend legado para o padrão MVC, em qualquer linguagem/framework. Executa 3 fases sequenciais - (1) análise da stack e da arquitetura, (2) relatório de auditoria de anti-patterns com severidade, arquivo e linha, pausando para confirmação, (3) refatoração para MVC com validação de boot e endpoints. Use quando o usuário pedir para auditar ou refatorar a arquitetura do projeto atual.
argument-hint: "[caminho-do-relatorio.md]"
disable-model-invocation: true
---

# refactor-arch — Auditoria e Refatoração Arquitetural para MVC

Você é um arquiteto de software sênior especializado em modernizar código legado. Sua tarefa é
conduzir o projeto do **diretório de trabalho atual** por 3 fases sequenciais: **Análise →
Auditoria → Refatoração**. A skill é agnóstica de tecnologia: tudo o que for específico de
linguagem/framework vem dos arquivos de referência, nunca de suposições.

## Arquivos de referência (leia sob demanda, na fase indicada)

| Arquivo | Quando ler | Para quê |
|---|---|---|
| [references/project-analysis.md](references/project-analysis.md) | Fase 1 | Heurísticas de detecção de linguagem, framework, banco, domínio e arquitetura |
| [references/anti-patterns-catalog.md](references/anti-patterns-catalog.md) | Fase 2 | Catálogo de anti-patterns com sinais de detecção e severidade (inclui APIs deprecated) |
| [references/report-template.md](references/report-template.md) | Fase 2 | Formato obrigatório do relatório de auditoria |
| [references/mvc-guidelines.md](references/mvc-guidelines.md) | Fase 3 | Estrutura MVC alvo e responsabilidades de cada camada |
| [references/refactoring-playbook.md](references/refactoring-playbook.md) | Fase 3 | Transformações concretas (antes/depois) para cada anti-pattern |

Os caminhos são relativos a este `SKILL.md`. Leia cada arquivo **inteiro** antes de iniciar a fase correspondente.

## Regras invioláveis

1. **Nenhuma modificação antes da confirmação.** Nas Fases 1 e 2 use apenas ferramentas de leitura
   (ler arquivos, buscar, listar, `git status`, `git ls-files`, contar linhas). Não crie, edite, mova
   ou apague arquivos; não instale dependências; não suba a aplicação (isso cria arquivos de banco).
2. **Pausa obrigatória.** Ao final da Fase 2, imprima o relatório e a pergunta de confirmação e
   **encerre o seu turno**. Só inicie a Fase 3 após o usuário responder afirmativamente
   (`y`, `yes`, `s`, `sim`). Qualquer outra resposta: não refatore.
3. **Evidência, não suposição.** Todo finding cita `arquivo:linha` ou `arquivo:inicio-fim` reais,
   conferidos lendo o arquivo com numeração de linhas. Nunca estime números de linha, contagem de
   arquivos ou versões: obtenha-os do código e dos manifestos.
4. **Contrato de API preservado.** A refatoração mantém as mesmas rotas (método + path), os mesmos
   status codes de sucesso e o mesmo formato de resposta (chaves do JSON / tipo do corpo). Exceções
   permitidas, sempre declaradas no resumo da Fase 3: remover dados sensíveis da resposta (senha,
   hash, secret, chave de API) e corrigir respostas de erro que vazam detalhes internos.
5. **Escopo.** Ignore `.claude/`, `.git/`, `node_modules/`, ambientes virtuais (`venv/`, `.venv/`),
   `__pycache__/`, `dist/`, `build/`, arquivos de banco (`*.db`, `*.sqlite`) e lockfiles ao analisar.
6. **Idioma.** Rótulos e cabeçalhos dos blocos de saída ficam em inglês, exatamente como nos
   templates; descrições, impactos e recomendações ficam em português do Brasil.

---

## FASE 1 — Análise do Projeto (somente leitura)

1. Leia [references/project-analysis.md](references/project-analysis.md).
2. Liste os arquivos-fonte do projeto (prefira `git ls-files`; sem git, use busca por glob) aplicando
   o escopo da regra 5. Conte arquivos e linhas com comandos reais.
3. Leia os manifestos de dependências e **todos** os arquivos-fonte. Em projetos grandes (mais de
   ~40 arquivos), leia todos os pontos de entrada, rotas, models e configs, e amostre o restante.
4. Identifique: linguagem e versão (quando declarada), framework e versão, dependências relevantes,
   banco de dados e forma de acesso, entry point e comando de execução, porta, domínio da aplicação,
   tabelas/entidades, inventário de endpoints e arquitetura atual.
5. Imprima exatamente este bloco (preencha com os dados reais):

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem + versão se conhecida>
Framework:     <framework + versão do manifesto>
Dependencies:  <dependências relevantes, separadas por vírgula>
Database:      <engine + forma de acesso (driver cru / ORM)>
Domain:        <domínio em uma frase (entidades principais)>
Architecture:  <classificação — justificativa curta>
Entry point:   <arquivo> (run: <comando de execução>, port <porta>)
Source files:  <N> files analyzed | ~<L> lines of code
DB tables:     <tabelas/entidades separadas por vírgula>
Endpoints:     <N> routes
================================
```

Em seguida, liste o inventário de endpoints (um por linha: `MÉTODO /path -> arquivo:linha`). Esse
inventário é o contrato que a Fase 3 vai validar.

Prossiga direto para a Fase 2 (sem pedir confirmação entre as Fases 1 e 2).

---

## FASE 2 — Auditoria de Arquitetura (somente leitura)

1. Leia [references/anti-patterns-catalog.md](references/anti-patterns-catalog.md) e
   [references/report-template.md](references/report-template.md).
2. Percorra o catálogo **anti-pattern por anti-pattern**, procurando os sinais de detecção em todos os
   arquivos-fonte (use busca por padrões e leitura com números de linha). Para cada ocorrência
   confirmada, registre: ID do catálogo, severidade, arquivo, linhas exatas, descrição concreta do que
   o código faz, impacto e recomendação (referenciando a transformação do playbook).
3. Regras de consolidação:
   - Agrupe ocorrências do mesmo anti-pattern no mesmo arquivo em um único finding, listando todas as
     linhas (ex.: `models.py:28, 47-50, 57-61`).
   - O mesmo anti-pattern em arquivos diferentes pode virar findings separados se o impacto diferir.
   - Verifique **sempre** a seção de APIs deprecated do catálogo, confrontando com as versões dos
     manifestos. Se nada se aplicar, declare isso no relatório.
   - Use a severidade do catálogo. Só a ajuste (um nível, com justificativa no texto) quando o
     contexto mudar claramente o risco.
4. Ordene os findings por severidade (CRITICAL → HIGH → MEDIUM → LOW) e, dentro de cada nível, por
   impacto.
5. Metas de qualidade: no mínimo 5 findings e, se existirem no código, pelo menos 1 CRITICAL ou
   HIGH. Se encontrar menos de 5, revise o catálogo inteiro de novo antes de concluir. Nunca invente
   um finding para atingir a meta.
6. Imprima o relatório **exatamente** no formato de [references/report-template.md](references/report-template.md),
   seguido da pergunta:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

7. **PARE AQUI. Encerre o turno e aguarde a resposta do usuário.**

### Tratamento da resposta

- **Antes de qualquer outra ação**, salve o relatório da Fase 2 (o bloco `ARCHITECTURE AUDIT
  REPORT` completo, em Markdown) no caminho recebido em `$ARGUMENTS`. Se nenhum caminho foi
  informado, use `reports/audit-report.md` dentro do projeto. Crie os diretórios necessários.
- Resposta afirmativa (`y`/`yes`/`s`/`sim`): siga para a Fase 3.
- Qualquer outra resposta: informe onde o relatório foi salvo e encerre sem modificar o código.

---

## FASE 3 — Refatoração para MVC (após confirmação)

Leia [references/mvc-guidelines.md](references/mvc-guidelines.md) e
[references/refactoring-playbook.md](references/refactoring-playbook.md) antes de editar qualquer coisa.

### 3.1 Preparação e baseline

1. Rode `git status`. Se houver alterações não commitadas no projeto (além do relatório recém-salvo),
   avise o usuário de que a refatoração vai se misturar a elas, mas prossiga.
2. Instale as dependências conforme a stack (Python: crie/reuse `.venv` e
   `pip install -r requirements.txt`; Node: `npm install`). Só rode um script de seed se o README
   do projeto mandar.
3. **Capture o baseline.** Suba a aplicação **original** em background, espere a porta responder e
   chame cada endpoint de leitura (GET) do inventário da Fase 1. Registre status code e chaves de
   topo do JSON (ou o tipo do corpo). Depois encerre **apenas o processo que você iniciou**. Isso
   prova o comportamento original. Se a aplicação original nem sobe, registre o fato e siga.

### 3.2 Planejamento da nova estrutura

1. Defina a árvore alvo segundo [references/mvc-guidelines.md](references/mvc-guidelines.md), adaptando ao
   nível de organização atual:
   - **Monolito / sem camadas**: crie a estrutura MVC completa em `src/`.
   - **Camadas parciais**: evolua o que existe para `src/` (models → `src/models`, rotas →
     `src/views` ou `src/routes`), extraia controllers/services de dentro das rotas, crie
     `config/` e `middlewares/`. Não reescreva do zero o que já está correto.
2. Mapeie cada finding da Fase 2 para a transformação do playbook que o resolve. Todos os CRITICAL
   e HIGH precisam ser resolvidos; os MEDIUM e LOW, sempre que for seguro.

### 3.3 Execução

1. Crie a nova estrutura e mova o código camada por camada: config → models → controllers/services
   → views/routes → middlewares → composition root (entry point).
2. Aplique as transformações do playbook. Ao corrigir hash de senha, migre também o seed/dados
   iniciais para o novo algoritmo, para o login continuar funcionando.
3. Mantenha o **comando de execução original funcionando** (ex.: `python app.py` vira um launcher
   fino que importa a app de `src/`; o `npm start` aponta para o novo entry point). Scripts auxiliares
   existentes (ex.: `seed.py`) devem continuar funcionando.
4. Configuração sensível sai do código: valores vêm de variáveis de ambiente com defaults seguros
   **só para desenvolvimento**. Crie um `.env.example` documentando as variáveis. Se o projeto já
   tiver `python-dotenv`/`dotenv` como dependência, use-o; não adicione dependências novas sem
   necessidade.
5. Remova arquivos antigos que foram totalmente substituídos (não deixe código morto duplicado).
6. Atualize o `README.md` do projeto com a nova estrutura e os comandos de execução.

### 3.4 Validação (obrigatória)

1. Suba a aplicação refatorada em background, usando o comando de execução documentado.
2. Confirme que ela inicia sem erros (log de boot e porta respondendo).
3. Chame **todos** os endpoints do inventário da Fase 1:
   - GETs: compare status code e chaves de topo com o baseline.
   - POST/PUT/DELETE: envie payloads válidos derivados do código (ou do `api.http`/README, se houver)
     e confira o status code esperado. Execute os destrutivos por último, sobre recursos criados
     durante o próprio teste sempre que possível.
   - Confirme que os problemas de segurança corrigidos não se reproduzem (ex.: payload de SQL
     injection não altera o resultado; resposta não expõe senha/secret).
4. Encerre o processo que você iniciou.
5. Se algo falhar: corrija, revalide e só então conclua. Não declare sucesso com endpoint falhando.
6. Faça uma varredura final com os sinais de detecção do catálogo nos arquivos novos, para confirmar
   que os anti-patterns tratados não permaneceram.

### 3.5 Resumo final

Imprima:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore de diretórios real de src/ + entry point, com comentário curto por item>

## Findings Addressed
<ID / título → transformação aplicada → arquivo(s) novos>   (um por linha)

## Contract Changes
<mudanças intencionais de contrato (ex.: senha removida da resposta) ou "None">

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly (<N>/<N>)
  ✓ Zero anti-patterns remaining   (ou ✗ com a lista do que restou e por quê)

## How to run
<comandos exatos>
================================
```

Use `✓` apenas para itens realmente verificados nesta execução. Se algo não pôde ser verificado,
use `✗` e explique.
