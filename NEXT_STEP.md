# NEXT_STEP.md — Tarefa operacional corrente

## CHECKPOINT VIGENTE — 2026-12-29 (Árvore Mestra V1.0)

Esta secao prevalece sobre os checkpoints anteriores, preservados abaixo como
historico. Referencia oficial: `ROADMAP.md`, Secao O (`PROD-001`, `PROD-002`).

### Proxima tarefa operacional

**Tarefa 1.3 — Cotas e limites dos planos (`ARCH-002`)**, Bloco 01. Orcamento:
2,25 h (Claude 1 h; Codex 0,5 h; integracao 0,25 h; DICO 0,5 h). Depende da
1.2, concluida. Nao iniciada; exige autorizacao para execucao.

- `limits_for(plan_type)` e a fonte oficial dos limites (`ARCH-002`).
- Ha divergencia entre `COMMERCIAL_PLANS_MVP` e `TABELA_COMERCIAL_INICIAL`.
- Baixa quando houver uma unica tabela vigente, com revisao sem bloqueio,
  aceite de DICO e integracao a `main`.

### Saldo

Baixadas 4,00 h (1.1, 1.2, 1.5; `ROADMAP.md`, Secao O.7); saldo 169,25 h;
Bloco 01 com 5,75 h; reserva 52,00 h intacta; tarefas 3/42; blocos 0/8.

### Restricoes vigentes

- Antes de qualquer integracao a `main`, cumprir as verificacoes Railway
  abaixo ("Governanca Railway para merges futuros").
- Nao aplicar nem descartar mudancas staged; nao alterar gatilhos ou servicos.
- Sem deploy, credenciais, dados reais ou cobrancas sem autorizacao especifica.
- DICO AI OPS permanece congelado. Production nao validada.

## CHECKPOINT VIGENTE — 2026-12-25 (H6-T01, Etapa 32.76)

Esta secao prevalece sobre os checkpoints anteriores, preservados abaixo como
historico (inclusive as mencoes a integracao pendente e a merge nao autorizado
da PR #329).

### Estado

- H6-T01 integrada tecnicamente e tecnicamente concluida em 100% (PR #329).
- Encerramento geral CONDICIONADO a integracao dos documentos oficiais
  (NEXT_STEP.md, PROJECT_STATE.md e HANDOFF_MASTER.md do dico-ai-ops); sem essa
  comprovacao, H6-T01 nao esta encerrada.

### Cronologia

- 32.66: diagnostico estatico concluido. H6 historica sem escopo original
  recuperado. H6-T01 autorizada como frente especifica de consistencia
  assincrona da linha do tempo.
- 32.67: RED original — cinco falhas comportamentais e um controle positivo.
- 32.68: GREEN original — 6/6 testes direcionados, 33/33 na suite e build
  aprovado; ressalva de lint preexistente.
- 32.69: revisao independente NAO APROVADA — R1-01 (replay obsoleto) e R1-02
  (contaminacao de contexto).
- 32.70: regularizacao documental e RED complementar — tres falhas
  comportamentais, quatro controles positivos, seis testes originais
  aprovados; suite com 37 aprovados e tres falhas esperadas.
- 32.71: GREEN R1 — 13/13 direcionados, 40/40 na suite, build aprovado e
  nenhuma nova violacao de lint.
- 32.72: revisao independente APROVADA COM RESSALVAS — R1-01 aprovado com
  ressalva contratual sobre `updated_at`; R1-02 aprovado; sonda temporaria
  A -> B -> A aprovada.
- 32.73: PR #329 publicada, head f9cdf5a39a632761b589dba574ff2de01af13511,
  CI 51876446652 aprovada, 5/5.
- 32.74: conferencia Railway direcionada — cinco servicos de Production sem
  gatilhos ativos; dois gatilhos Canary residuais sem instancias. Risco
  residual aceito expressamente pelo proprietario para a PR #329.
- 32.75: squash merge concluido em 25/12/2026 as 22h34min09s UTC-3
  (26/12/2026 as 01h34min09s UTC).
- 32.76: consolidacao documental em preparacao.

### Integracao

- Commit integrado: 7ae2d2271aedb6b753dea2fe5dd5e2f8f3170ffe.
- Parent: 10e5564425c789645b0df796102d3274e1e9fcc7.
- Arvore integrada: 3ece3f95a79df6f6ec8d1dccddfc8dd9dc9616ba, identica a
  arvore aprovada.
- CI pos-merge: run 51878199155 — SUCCESS, 5/5.
- Nenhum deployment novo observado nas consultas direcionadas antes do merge,
  imediatamente apos e apos a CI, ate 26/12/2026 as 01h36min08s UTC.

### Integridade tecnica

SHA-256 (preservacao conferida em 32.76 na main sincronizada; testes
tecnicos nao repetidos, por ja comprovados pela CI):

- CaseTimelinePanel.tsx:
  ba38559966b265ffb784a821dbb76ca76e44546ba0db0a143949df0d17afe975
- CaseTimelinePanel.test.tsx:
  ae4396fddde4fa1d75ad37f049dd7fc85d9e8bddb5ab5c3803b56a7bda3025aa
- CaseTimelinePanel.r1.test.tsx:
  8378354c03e8772c3a601e4d55311aca7d0fb2bfdc7bc977d73cdf7c6de0ef73

### Ressalvas

- H6 historica permanece sem escopo original recuperado.
- `updated_at` nao constitui contador de versao nem garante ordenacao absoluta
  de gravacoes.
- Lint preexistente: um erro e cinco avisos.
- Vulnerabilidades das dependencias: pendentes de avaliacao comercial.
- Production nao publicada por esta missao e NAO VALIDADA.
- Backups de Production pendentes de verificacao.
- Dois gatilhos Canary residuais sem instancias nas ultimas consultas.
- Aceite de risco Railway restrito a PR #329.
- Conferencia obrigatoria dos gatilhos Railway antes de futuros merges.
- Alteracoes staged nao consultadas nem deliberadamente modificadas.
- Consultas Railway com limitacoes de visibilidade (limitadas aos projetos dos
  cinco servicos; automacoes externas nao verificadas).

### Bloqueios preservados

- STOP-02 historico permanece aberto.
- Missao 007 nao autorizada.
- D-C5 nao validado. D-C7 pendente.
- H2-R1 reprovada e preservada, sem integracao. H2-R2 nao autorizada.
- Demais bloqueios historicos e arquitetura operacional preservados.
- Nao reabrir H4 ou H6-T01 sem evidencia concreta.

### Tempos

Ver PROJECT_STATE.md, secao O.

### Continuidade

- Nenhuma nova frente tecnica autorizada.
- Proxima acao: conferencia e integracao dos tres documentos de continuidade,
  mediante autorizacao humana.
- Apos o encerramento documental definitivo, aguardar decisao humana sobre a
  proxima frente comercial. Nao selecionar autonomamente outra missao.

## CHECKPOINT VIGENTE — 2026-12-25 (H6-T01-R1, Etapa 32.73)

Esta secao prevalece sobre os checkpoints anteriores, preservados abaixo como
historico.

- Etapa 32.71: GREEN R1 aprovado.
- Etapa 32.72: revisao independente **APROVADA COM RESSALVAS**.
- R1-01: aprovado, com ressalva sobre `updated_at`.
- R1-02: aprovado.
- Testes direcionados: 13/13. Suite frontend: 40/40. Build aprovado.
- Sonda temporaria A -> B -> A: aprovada.
- Lint preexistente: 1 erro e 5 avisos, sem regressao.
- Ressalvas aceitas pela coordenacao.
- H6-T01 tecnicamente aprovada; **integracao pendente**.
- **Etapa 32.73 expressamente autorizada** (checkpoint, commit, push da branch
  `dico/ia-trab-h6-t01` e abertura de PR).
- Merge e deploy **nao autorizados**.
- H6 historica permanece sem escopo original recuperado.
- Vulnerabilidades das dependencias: pendentes de avaliacao comercial.
- Validacao de Production: pendente.
- Antes de qualquer futura integracao na main, e obrigatoria a conferencia dos
  gatilhos Railway.
- STOP-02 historico permanece aberto; demais restricoes e bloqueios historicos
  preservados.

## CHECKPOINT VIGENTE — 2026-12-25 (H6-T01-R1, Etapa 32.71)

Esta secao prevalece sobre os checkpoints anteriores, preservados abaixo como
historico.

- **GREEN R1 expressamente autorizado pelo proprietario** (R1-01 e R1-02).
- Unico arquivo produtivo autorizado:
  `frontend/src/components/CaseTimelinePanel.tsx`. Os testes originais e
  complementares permanecem inalterados.
- Commit, push, merge e deploy continuam **nao autorizados**.
- STOP-02 historico permanece aberto; demais restricoes e bloqueios historicos
  preservados. STOP operacional `runs/STOP` deve permanecer ausente.
- Apos o GREEN R1: aguardar revisao independente do Codex.

## CHECKPOINT VIGENTE — 2026-12-25 (H6-T01-R1, Etapa 32.70)

Esta secao prevalece sobre os checkpoints anteriores, preservados abaixo como
historico. A atualizacao deste checkpoint foi expressamente autorizada pelo
proprietario para regularizar o foco operacional H6-T01-R1.

- H4: encerrada em 100% no escopo tecnico e documental.
- H6 historica: permanece sem escopo original recuperado.
- H6-T01: autorizada pelo proprietario para tratar consistencia assincrona do
  `CaseTimelinePanel`.
- Etapa 32.66: diagnostico estatico concluido.
- Etapa 32.67: RED comprovado, com cinco falhas comportamentais e um controle
  positivo aprovado.
- Etapa 32.68: GREEN funcional, com 6/6 testes direcionados, 33/33 na suite e
  build aprovado.
- Lint preexistente: ressalva aceita pelo proprietario e confirmada em revisao
  independente.
- Etapa 32.69: **NAO APROVADA para integracao**.
- R1-01: risco de replay obsoleto em gravacoes concorrentes.
- R1-02: ampliacao do risco de contaminacao apos troca de contexto.
- Etapa 32.70: testes RED complementares expressamente autorizados pelo
  proprietario.
- Proxima acao autorizada: criar e executar exclusivamente
  `frontend/src/components/CaseTimelinePanel.r1.test.tsx`, conforme o prompt
  vigente da Etapa 32.70.
- GREEN R1, commit, push, merge e deploy continuam **nao autorizados**.
- STOP-02 historico permanece aberto; todas as restricoes historicas continuam
  preservadas.
- STOP operacional `runs/STOP` deve permanecer ausente para execucao.
- Demais bloqueios historicos permanecem preservados.

## CHECKPOINT VIGENTE — 2026-12-14 (Fechamento H4, atualizado a partir do checkpoint de 2026-12-04)

Esta secao prevalece sobre os checkpoints anteriores,
preservados abaixo como registro historico.

- H4 tecnica: 100% concluida e integrada.
- H4 encerrada: 100% no escopo tecnico e documental, CONDICIONADO a
  integracao bem-sucedida deste registro na main (PR, CI pre-merge,
  squash e CI pos-merge). Sem essa comprovacao, H4 geral permanece 90%.
- Publicacao em Production NAO realizada.
- Etapa 32.57: preparacao da integracao (branch dico/ia-trab-h4,
  head d3f1950, PR #327).
- Etapa 32.58: integracao interrompida antes da execucao pela
  descoberta de auto deploy Railway; auditorias 32.58-A, 32.58-B e
  32.58-C somente leitura.
- Proprietario desativou manualmente os quatro gatilhos de auto deploy
  em Production apontados pela auditoria.
- Etapa 32.59: integracao controlada por squash autorizada e executada.
- Etapa 32.60: fechamento documental (este checkpoint).
- Etapa 32.61: revisao documental Codex — APROVADO COM RESSALVAS.
- Etapa 32.62: saneamento documental (25/12/2026).
- Etapa 32.63: integracao documental definitiva autorizada pelo
  proprietario (25/12/2026), com a mesma ressalva residual do Canary.
  Preflight somente leitura: apenas os dois gatilhos residuais em
  canary-public, em servicos sem instancia; nenhum em Production.

### Evidencias H4

- H4.1–H4.7 (`EvidenceModulePanel`): concluidas.
- RED (Codex): 17 falhas comportamentais.
- GREEN (Claude): 21/21 testes direcionados e 27/27 testes frontend;
  build e lint aprovados.
- Revisao independente Codex: APROVADO COM RESSALVAS.
- PR #327: MERGED por squash.
- Commit integrado: c440e944e67b59f98bdc0c422e0e554eed1c516f.
- Merge: 2026-12-15T00:53:53Z (2026-12-14 21:53 -03:00), fixado ao
  head d3f1950d06d1b23faa8e9b35bb847c00627c48b9.
- CI pre-merge: run 47260749007, 5/5 SUCCESS (d3f1950).
- CI pos-merge: run 49433330102, 5/5 SUCCESS (c440e94).
- Integridade da arvore integrada: `git diff d3f1950 c440e94` vazio.
- SHA-256 do arquivo de testes preservado:
  87b646b17c804b1490e81a90c078582ce7174fdb5394d9749cca044a75d940c4.
- Nenhum deployment Railway inesperado observado apos o merge.

### Ressalvas preventivas (nao bloqueantes)

- Restauracao dos spies entre testes.
- Cobertura sob React StrictMode.
- Transicoes concorrentes interrompidas.
- Cobertura complementar de caminhos de erro/finally.
- Indicadores simultaneos no mesmo contexto.

### Pendencias operacionais Railway (separadas da H4)

- Production efetiva: servico ia-trabalhista-robusta-production-52cc.
- Ultimo commit publicado observado: afad7aa.
- Cinco servicos sem gatilho automatico em Production.
- Dois gatilhos residuais em canary-public (servicos sem instancia
  nesse ambiente, sem historico de deployment).
- 394 alteracoes pendentes no Canary (contagem reportada pelo
  proprietario a partir do painel); aplica-las ativaria os gatilhos
  residuais e excluiria um PostgreSQL.
- Exclusao pendente de PostgreSQL.
- Tres alteracoes pendentes da Aurea SRE Bot (contagem reportada pelo
  proprietario).
- Quatro servicos secundarios com falhas de deploy.
- Ausencia de backups nos volumes auditados.
- Banco efetivamente utilizado por Production nao confirmado.
- Frontend publicado nao verificado.
- Production permanece NAO VALIDADA.

### Governanca Railway para merges futuros

- Qualquer novo merge na main da IA Trabalhista exige revalidacao
  previa dos gatilhos Railway; a autorizacao dada para o PR #327 nao
  e permanente.
- Preservar as 394 alteracoes pendentes do Canary e as tres
  alteracoes pendentes da Aurea SRE Bot.

### Bloqueios preservados

- STOP-02 aberto.
- Missao 007 nao autorizada.
- H2-R2 nao autorizada; worktree H2 preservado.
- Worktree H4 preservado
  (~/.local/share/dico-ai-ops/runs/ia-trab-h4/worktree).
- H1-B1 pendente.
- H3, H6 e F3 conforme registros vigentes.
- Incompatibilidade do sandbox Codex pendente.
- Arquitetura C preservada.
- Nenhuma API paga ou fallback externo autorizado.

### Proxima tarefa operacional

Apos a integracao comprovada deste registro: decisao humana sobre a
proxima frente comercial.
Nenhuma nova frente, implementacao, commit, push, merge, deploy ou
acesso a Production esta automaticamente autorizado.

Preservar AGENTS.md e DECISIONS.md.

---

## CHECKPOINT VIGENTE — 2026-12-04 (H4, atualizado a partir do checkpoint de 2026-12-03)

Esta secao prevalece sobre os checkpoints anteriores,
preservados abaixo como registro historico.

- H1-REDUCED: fechamento documental concluido.
- H4: frente comercial selecionada pelo proprietario.
- Etapa 32.52: diagnostico independente concluido.
- Etapa 32.53: politicas de contexto aprovadas e infraestrutura de testes definida.
- Etapa 32.54: testes de aceitacao RED autorizados e executados.
- A dependencia `jsdom` (26.1.0) esta autorizada exclusivamente para desenvolvimento e testes.

### Diagnostico H4.1–H4.7 (`EvidenceModulePanel`)

- H4.1: contaminacao entre casos por respostas assincronas obsoletas.
- H4.2: geracoes de contexto indistintas na sequencia A -> B -> A.
- H4.3: operacoes de token anterior nao invalidadas.
- H4.4: sucesso, erro e finally obsoletos alterando indicadores atuais.
- H4.5: efeitos locais de upload, exclusao e checklist apos troca de contexto.
- H4.6: efeitos de navegador de downloads pendentes invalidados
  (troca de caso, token ou desmontagem).
- H4.7: formularios preservados na troca de caso ou token, permitindo envio
  de dados preparados para outro contexto.

### Evidencias

- RED (Codex, etapa 32.54): 17 falhas comportamentais comprovadas;
  direcionados 17 falharam / 4 passaram; suite frontend 17 falharam /
  10 passaram; nenhuma falha de infraestrutura.
- GREEN (Claude, etapa 32.55): 21/21 direcionados; 27/27 suite frontend;
  build aprovado; lint do componente aprovado.
- Implementacao Claude: `frontend/src/components/expansion/EvidenceModulePanel.tsx`,
  +90/-9 linhas (controle de geracao por token + caso, reset de contexto
  durante o render, protecao de sucesso/erro/finally e efeitos de navegador).
- SHA-256 de `EvidenceModulePanel.test.tsx` preservado:
  `87b646b17c804b1490e81a90c078582ce7174fdb5394d9749cca044a75d940c4`.
- Revisao independente Codex (etapa 32.56): APROVADO COM RESSALVAS;
  nenhum defeito funcional residual nem bloqueador de integracao confirmado.
- Aceitacao humana das ressalvas nao bloqueantes registrada pelo proprietario.
- Tempo acumulado de processamento dos agentes ate a etapa 32.56: 17min04s.
- Tempo de parede e tempo humano: nao medidos nesta frente; registrados
  separadamente do tempo de processamento dos agentes, sem dupla contagem,
  quando informados.

### Pendencias preventivas (nao bloqueantes)

- Restauracao dos spies no teardown dos testes.
- Cobertura adicional em React StrictMode.
- Cobertura de transicoes concorrentes interrompidas.
- Cobertura complementar de erro/finally nos handlers.

### Registros separados

- Indicadores escalares de operacoes simultaneas no mesmo contexto:
  limitacao preexistente, fora do escopo H4.
- Aviso de navegacao do jsdom: nao reproduzido na revisao independente.
- Production: NAO VERIFICADA.
- STOP-02 historico permanece aberto.
- A incompatibilidade entre sandboxes permanece pendente.
- Missao 007: nao autorizada.
- H2-R2: permanece nao autorizada.

### Proxima tarefa operacional

Etapa 32.57 — preparacao da integracao controlada da H4 (commit e PR para
`main`), conforme autorizacao humana especifica. O merge exige nova
autorizacao humana especifica. Nenhum deploy ou acesso a Production esta
autorizado. As pendencias preventivas acima nao sao corrigidas nesta etapa.

Preservar AGENTS.md e DECISIONS.md.

---

## CHECKPOINT VIGENTE — 2026-12-02

Esta secao prevalece sobre os checkpoints anteriores,
preservados abaixo como registro historico.

- OPS-005: concluido.
- F1/F2: concluidas e integradas.
- H5: concluida e integrada.
- H1: parcialmente concluida, com B2/B3 integrados pelo PR #325.
- H1-B1: pendente formalmente.
- H2/H3/H4/H6: pendentes.
- F3: achado latente, sem caminho produtivo confirmado.
- F4: correcao historica identificada no PR #131.
- A incompatibilidade entre os sandboxes permanece como
  pendencia operacional.
- Production: NAO VERIFICADA.

### Proxima tarefa operacional

Concluir o fechamento documental H1-REDUCED neste produto
e no HANDOFF_MASTER.md do DICO AI OPS.

Apos o fechamento, selecionar a proxima frente comercial
mediante decisao humana especifica.

Nao iniciar H1-R5 automaticamente.
Nao repetir F1/F2, H5 ou H1-B2/B3 sem evidencia concreta
de regressao.

Preservar AGENTS.md e DECISIONS.md.
Nenhuma nova implementacao, commit, push, merge,
deploy ou acesso a Production esta automaticamente autorizado.

---


## CHECKPOINT VIGENTE — 2026-12-01

Esta secao prevalece sobre os checkpoints anteriores,
preservados abaixo como registro historico.

- OPS-005: concluido e integrado.
- F1/F2: concluidas e integradas pelo PR #321.
- H5: concluida e integrada pelo PR #323.
- Commit H5: 6bdc0c7f1ee46a3ba3e6cf340d4cad5ec648ab86.
- Testes direcionados H5: 55 passed, 28 warnings.
- CI final: 5/5 checks aprovados.
- Revisao independente complementar aprovada com ressalvas.
- Aprovacao humana registrada e validada.
- Production: NAO VERIFICADA.
- Nenhum deploy manual realizado.

### Proxima tarefa operacional

Concluir o fechamento documental H5 neste produto
e no HANDOFF_MASTER.md do DICO AI OPS.

H4 permanece candidata a proxima frente tecnica,
dependente de planejamento e autorizacao humana especifica.

Preservar F1, F2 e H5 integralmente.

A incompatibilidade entre os sandboxes do DICO AI OPS
e do Codex permanece como pendencia operacional.
Nao repetir H5 nem remover protecoes para resolver
essa incompatibilidade.

As demais pendencias permanecem em PROJECT_STATE.md.

Preservar AGENTS.md e DECISIONS.md.
Nenhuma nova implementacao, commit, push, merge,
deploy ou acesso a Production esta automaticamente autorizado.

---


## CHECKPOINT VIGENTE — 2026-11-26

Esta secao prevalece sobre as orientacoes operacionais anteriores,
que permanecem abaixo como registro historico.

- OPS-005: concluido e integrado.
- F1/F2: concluido, aprovado e integrado pelo PR #321.
- Commit: fe8b96cb37ffab4260ef911560ddc8ef1896ab1a.
- CI final: 5/5 checks aprovados.
- Production: NAO VERIFICADA.
- Nenhum deploy manual realizado.

### Proxima tarefa operacional

Concluir o fechamento documental F1/F2.

Apos esse fechamento, manter este produto em espera supervisionada.
A prioridade estrategica passa ao DICO AI OPS: resolver os impedimentos
operacionais da arquitetura C e validar a cooperacao automatizada
entre executor Claude e revisor Codex.

As pendencias H1-H6 e F3 permanecem registradas em PROJECT_STATE.md.
Nenhuma nova implementacao esta autorizada neste produto.

Preservar as regras de AGENTS.md e DECISIONS.md.
Nenhum commit, push, merge, deploy ou acesso a Production
esta automaticamente autorizado.

---

## A. Finalidade

Este documento define a **única tarefa operacional corrente em foco**, no
sentido de `AGENTS.md` (Seção 4) e `DECISIONS.md` (`GOV-007`). Sua existência
**não constitui, por si só, autorização automática de execução** — qualquer
ação continua exigindo compatibilidade com `AGENTS.md`/`DECISIONS.md` e
autorização humana explícita quando exigida.

## B. Tarefa operacional corrente

**Tarefa corrente:** concluir a reconciliação documental do fechamento de
`OPS-005`, preservando a distinção entre histórico, estado comprovado e
trabalho futuro. Esta edição documental não autoriza nova implementação,
Git de escrita, Production ou integração externa.

A sequência técnica obrigatória definida por `OPS-005` foi executada e
concluída, nesta ordem:

- **BLOCO 1A:** PR #311,
  `c75d2e6c9a503bb1db7b76a690097b355bab7fa2` — infraestrutura de testes
  backend tornada hermética, com PostgreSQL de teste isolado, configuração
  de pytest e suporte específico aos testes PostgreSQL;
- **BLOCO 2:** PR #312,
  `29f7bd45b729766417781a80d7dfff56ddb3aa49` — RLS PostgreSQL tenant real
  e versionado, com migration, integração de tenant/session, segurança e
  testes associados;
- **BLOCO 1B:** PR #313,
  `1e7a686c602621ab5eaa86fdc9aaf3edd99e7833` — suíte backend completa
  incorporada ao CI, com `backend-full-suite` como status check obrigatório.
  Baseline final registrada: `316 passed, 0 failed`, `112 warnings`.

As decisões humanas **A = A1 (`ARCH-001`)** e **B = B2 (`ARCH-002`)**
permanecem registradas em `DECISIONS.md`. O fechamento técnico acima não
reescreve nem substitui essas decisões.

O problema de contrato registrado em `ARCH-002` continua fora desse
fechamento: `cases_per_month` é alias legado de `active_cases_limit`, enquanto
`remaining.cases` é calculado contra `cases_created`. A semântica de
`remaining.cases` / `cases_per_month` permanece **congelada** e exige decisão
humana própria futura antes de qualquer alteração.

`P-007` permanece resolvida (`OPS-003`). `P-002` foi resolvida em `OPS-004`
como prioridade e sua sequência técnica subsequente `OPS-005` foi concluída
pelos PRs #311, #312 e #313.

### Sequência de blocos aprovada — estado reconciliado

- **BLOCO 0** — governança/documentação anterior integrada.
- **BLOCO 1A** (`OPS-005`) — **CONCLUÍDO**, PR #311.
- **BLOCO 2** (`OPS-005`/`ARCH-001`) — **CONCLUÍDO**, PR #312.
- **BLOCO 1B** (`OPS-005`) — **CONCLUÍDO**, PR #313.
- **BLOCO 3** — segurança/LGPD — planejamento existente; **não autorizado
  automaticamente** por este documento.
- **BLOCO 4** — billing/Asaas — planejamento existente; **não autorizado
  automaticamente** por este documento.
- **BLOCO 5** — frontend faltante — planejamento existente; **não autorizado
  automaticamente** por este documento.
- **BLOCO 6** — gate de release — planejamento existente; **não autorizado
  automaticamente** por este documento.

A versão 16 do PostgreSQL usada nos testes não afirma a versão de Production.
Production permanece **NÃO VERIFICADA** neste checkpoint.

**PRÓXIMO PASSO:** concluir esta reconciliação documental. Depois disso,
qualquer nova frente técnica exige auditoria/proposta e autorização humana
específica; a conclusão de `OPS-005` não autoriza automaticamente BLOCO 3
nem qualquer outro bloco.

Nenhuma ação de Git de escrita, Production ou integração externa é
autorizada automaticamente por este estado.

## C. Estado atual do repositório

- Repositório principal: `/home/dilsondev/projetos/ia_trabalhista_robusta`.
- Em 2026-09-29, antes da criação desta branch documental, `main` local e
  `origin/main` foram comprovados sincronizados em
  `1e7a686c602621ab5eaa86fdc9aaf3edd99e7833` (PR #313).
- A reconciliação documental corrente ocorre na branch
  `docs/reconcile-ops005-completion-v1`.
- A sequência técnica `OPS-005` está integrada a `main`: BLOCO 1A via
  PR #311 (`c75d2e6c9a503bb1db7b76a690097b355bab7fa2`), BLOCO 2 via
  PR #312 (`29f7bd45b729766417781a80d7dfff56ddb3aa49`) e BLOCO 1B via
  PR #313 (`1e7a686c602621ab5eaa86fdc9aaf3edd99e7833`).
- Nesta reconciliação estão autorizadas somente alterações documentais em
  `PROJECT_STATE.md`, `NEXT_STEP.md` e `ROADMAP.md`. `DECISIONS.md`
  permanece inalterado.
- Até este checkpoint documental, não há autorização automática para
  staging, commit, push, PR, merge, deploy ou qualquer ação em Production.

## D. Escopo permitido no estado de espera

Enquanto nenhuma nova tarefa técnica tiver sido escolhida e, quando
aplicável, explicitamente autorizada pelo responsável humano:

- são permitidas verificações em leitura necessárias para compreender o
  estado real do repositório e da governança;
- análise ou proposta de próxima frente somente quando solicitada pelo
  responsável humano;
- nenhuma edição técnica ou documental começa automaticamente;
- qualquer futura tarefa deve ser compatível com `AGENTS.md`,
  `DECISIONS.md` e com o `NEXT_STEP.md` vigente, além das autorizações
  humanas aplicáveis.

A existência de uma tarefa em `NEXT_STEP.md` não constitui, por si só,
autorização automática de execução.

## E. Ações explicitamente fora do escopo desta tarefa

Nenhuma das ações abaixo é autorizada automaticamente pela conclusão
material da implantação (7/7) nem pelo fechamento documental:

- Nenhuma feature de produto.
- Nenhuma refatoração (incluindo `case_operational_assistant.py`, `P-003`).
- Nenhuma nova frente técnica.
- Nenhum fechamento, commit, push ou PR de branch técnica sem autorização
  específica para o ato — a antiga branch de produto
  `fix/editor-civil-professional-risk-specialization-v1` já foi encerrada e
  removida (`P-007`, resolvida em `OPS-003`) e não existe mais; esta regra
  permanece como princípio geral para qualquer branch/frente de produto
  atualmente em andamento.
- Nenhum `commit`, `push`, `PR`, `merge`, `pull`, `tag`, `release` ou
  `deploy` relacionado a esta atualização documental ocorre automaticamente;
  cada ato exige autorização humana explícita e específica.
- Nenhum acesso a Production, integração externa, teste, build, banco ou
  migração nesta etapa.

## F. Critério histórico de conclusão MATERIAL da implantação inicial

A implantação inicial da governança persistente já foi materialmente concluída
e integrada em `main`. Este bloco permanece somente como registro histórico do
critério usado naquele rollout.

Na implantação inicial, a conclusão material exigia:

1. os 7 arquivos de governança propostos, aprovados, criados e validados;
2. verificação objetiva de que os 7 arquivos estavam presentes e coerentes;
3. ausência de alterações indevidas, staging, commit ou push não autorizados;
4. parada obrigatória antes de qualquer nova frente técnica.

Esse marco histórico não constitui tarefa atual, não exige recriação de
worktree e não autoriza automaticamente nova implementação.

O estado operacional corrente é definido pelas Seções B, C, H e J deste
documento, em conjunto com `PROJECT_STATE.md` e `DECISIONS.md`.

## G. Regra histórica de parada após a implantação inicial

Durante o rollout inicial, ao atingir 7 de 7 arquivos de governança criados e
validados, o processo deveria parar antes de qualquer nova frente técnica.
Essa regra foi aplicada; a implantação foi posteriormente integrada em `main`
e o worktree temporário de governança foi removido.

O princípio continua válido: conclusão documental nunca autoriza, por si só,
uma nova tarefa técnica.

No estado atual, a sequência `OPS-005` — BLOCO 1A → BLOCO 2 → BLOCO 1B —
já foi concluída e integrada pelos PRs #311, #312 e #313. A tarefa vigente é
concluir a reconciliação documental desse fechamento. Qualquer nova frente
técnica posterior depende de auditoria/proposta e autorização humana
específica; nenhuma é iniciada automaticamente.

## H. Pendências humanas após o fechamento técnico de OPS-005

`P-007` permanece resolvida (`OPS-003`). `P-002` foi decidida como prioridade
em `OPS-004`; A1 (`ARCH-001`) e B2 (`ARCH-002`) foram decididas por humano em
2026-09-25. A sequência técnica subsequente 1A → 2 → 1B, registrada em
`OPS-005`, foi concluída pelos PRs #311, #312 e #313.

Essa conclusão não resolve automaticamente as demais decisões pendentes.
O defeito de `remaining.cases` registrado em `ARCH-002` continua sem solução
decidida e sua semântica permanece congelada. Também permanecem abertas
`P-001`, `P-003` a `P-006` e `P-008` a `P-010`, conforme `DECISIONS.md`.

Nenhuma dessas pendências constitui autorização automática para iniciar uma
nova implementação.

## I. Evidência necessária para qualquer futura declaração de conclusão

- A regressão direcionada `108 passed, 24 warnings`, já registrada em
  `PROJECT_STATE.md` (Seção D), cobre exatamente os quatro arquivos de teste
  ali listados. **Não deve ser tratada, nesta tarefa ou em nenhuma futura,
  como suíte completa ou validação geral do produto.**
- Qualquer declaração futura de conclusão desta tarefa, ou de qualquer nova
  tarefa técnica, deve seguir a regra de evidência de `AGENTS.md` (Seção 7)
  e `GOV-006` de `DECISIONS.md`: evidência objetiva, rastreável, vinculada a
  checkpoint conhecido, reexecutada se o código relevante mudar. Memória de
  agente ou afirmação de conversa não substitui evidência.

## J. Status operacional

- Tarefa em foco: **concluir a reconciliação documental do fechamento de
  `OPS-005`**.
- A sequência **BLOCO 1A → BLOCO 2 → BLOCO 1B** foi concluída e integrada:
  PR #311 → PR #312 → PR #313.
- Baseline final registrada do backend: **`316 passed, 0 failed`,
  `112 warnings`**.
- `backend-full-suite` está incorporado ao CI e foi configurado como status
  check obrigatório.
- `remaining.cases` / `cases_per_month` permanecem fora do fechamento de
  `OPS-005`, congelados e dependentes de decisão humana futura.
- Production permanece **NÃO VERIFICADA** neste checkpoint.
- Nenhum BLOCO 3–6 nem qualquer outra nova frente técnica é autorizado
  automaticamente pela conclusão de `OPS-005` ou por este documento.
- Este documento, por si só, não autoriza staging, commit, push, PR, merge,
  deploy, ação em Production ou integração externa.
