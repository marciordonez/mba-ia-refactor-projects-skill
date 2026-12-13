# Template do Relatório de Auditoria (Fase 2)

O relatório é impresso no chat **e** salvo em Markdown após a resposta do usuário (ver SKILL.md).
Siga a estrutura abaixo exatamente: os cabeçalhos, os rótulos e a ordem são obrigatórios.

---

## Estrutura

````markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome da pasta do projeto>
Stack:   <Linguagem> + <Framework> <versão>
Files:   <N> analyzed | ~<L> lines of code
Date:    <AAAA-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

| # | Severity | ID | Finding | Location |
|---|---|---|---|---|
| 1 | CRITICAL | AP-01 | SQL Injection | models.py:28 |
| ... | | | | |

## Findings

### [CRITICAL] <Título do anti-pattern>
ID: <AP-xx>
File: <caminho/arquivo.ext>:<linha ou inicio-fim>[, <outras linhas>]
Description: <o que o código faz de errado, concretamente, citando nomes de funções/variáveis>
Evidence:
```<linguagem>
<trecho mínimo (1–6 linhas) copiado do arquivo>
```
Impact: <consequência real para segurança, manutenção, testes ou performance>
Recommendation: <correção concreta> (Playbook: <P-xx>)

### [HIGH] ...

### [MEDIUM] ...

### [LOW] ...

## Deprecated APIs
| API | Location | Modern replacement |
|---|---|---|
| <api> | <arquivo:linha> | <equivalente> |
<ou: "Nenhuma API deprecated detectada para as versões declaradas.">

## Refactoring Plan (preview)
<árvore MVC proposta para a Fase 3, resumida, com 1 linha por diretório>

================================
Total: <N> findings
================================
````

Logo após o relatório, imprima em uma linha separada:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

---

## Regras de preenchimento

1. **Ordem:** todos os CRITICAL, depois HIGH, MEDIUM e LOW. A tabela do Summary segue a mesma ordem e
   numeração dos findings.
2. **Contagem:** os números do `Summary` batem com a quantidade de blocos `### [SEVERIDADE]` e com o
   `Total`.
3. **Localização:** `File:` sempre com linha(s) exata(s), conferidas na leitura numerada. Caminhos
   relativos à raiz do projeto.
4. **Evidence:** trecho real e curto. Nunca parafraseie código dentro do bloco.
5. **Description/Impact/Recommendation:** específicas do projeto. Evite frases genéricas como "código
   ruim" e explique o porquê.
6. **APIs deprecated:** também viram finding (AP-20) quando presentes. A seção `Deprecated APIs`
   aparece **sempre**, mesmo vazia (com a frase padrão).
7. **Refactoring Plan:** apenas uma prévia. Nenhum arquivo é alterado na Fase 2.

---

## Exemplo preenchido (trecho)

````markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~800 lines of code
Date:    2026-01-15

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 4 | LOW: 3

| # | Severity | ID | Finding | Location |
|---|---|---|---|---|
| 1 | CRITICAL | AP-01 | SQL Injection | models.py:28, 47-50, 109-111 |
| 2 | CRITICAL | AP-02 | Hardcoded Credentials | app.py:7 |

## Findings

### [CRITICAL] SQL Injection
ID: AP-01
File: models.py:28, 47-50, 57-61, 109-111
Description: Todas as queries são montadas concatenando entrada do usuário, inclusive o login (`login_usuario`).
Evidence:
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
```
Impact: Bypass de login com `' OR '1'='1` e leitura/alteração arbitrária do banco.
Recommendation: Usar placeholders `?` com tupla de parâmetros em todas as queries (Playbook: P-01).

### [CRITICAL] Hardcoded Credentials
ID: AP-02
File: app.py:7
Description: SECRET_KEY hardcoded como 'minha-chave-super-secreta-123'.
...
````
