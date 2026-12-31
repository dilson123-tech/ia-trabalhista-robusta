# Matriz Comercial x Técnica — IA Trabalhista Robusta

> **Planos (PROD-004, 2026-12-30):** Basic, Pro e Office, conforme
> `docs/TABELA_COMERCIAL_INICIAL.md`. "Piloto Controlado" é condição
> promocional (preço e duração a definir), não um plano.

## Objetivo
Este documento amarra a realidade técnica atual do produto com a comunicação comercial oficial, para evitar promessa acima da maturidade real e orientar entrada comercial controlada.

Ele complementa:
- `README.md`
- `docs/PRODUTO_OFICIAL.md`
- `docs/GO_TO_MARKET_MINIMO.md`
- `docs/TABELA_COMERCIAL_INICIAL.md`
- `docs/RUNBOOK_PRODUCAO.md`

---

## Leitura executiva oficial
O **IA Trabalhista Robusta** já possui base funcional e documental suficiente para:
- piloto controlado
- entrada comercial inicial
- onboarding acompanhado
- venda com discurso honesto e escopo bem definido

O produto **não** deve ser comunicado nesta fase como:
- automação jurídica irrestrita
- substituto integral do advogado
- operação enterprise ampla sem validação prévia
- plataforma pronta para customização profunda incluída no preço base

---

## O que já está sustentado tecnicamente e pode ser comunicado com segurança

### 1. Acesso e autenticação
**Status:** validado  
**Pode comunicar:** sim

Entregas já sustentadas:
- login dedicado
- fluxo de sessão ativa
- redirect sem sessão para `/login`
- redirect com sessão ativa para o painel
- troca de acesso
- submit com Enter
- base de autenticação JWT
- segregação por tenant

---

### 2. Operação jurídica principal
**Status:** validado  
**Pode comunicar:** sim

Entregas já sustentadas:
- criação de caso
- consulta de caso
- análise jurídica inicial
- executive summary
- executive report
- executive PDF

---

### 3. Governança operacional mínima
**Status:** validado em nível inicial  
**Pode comunicar:** sim, com honestidade de fase

Entregas já sustentadas:
- health/readiness
- smoke operacional
- backoffice administrativo inicial
- governança mínima documentada
- runbook inicial de produção

---

### 4. Posicionamento de mercado
**Status:** validado  
**Pode comunicar:** sim

Comunicação segura:
- apoio inteligente à operação trabalhista
- ganho de produtividade
- padronização de fluxo
- geração de artefatos executivos
- entrada controlada com onboarding acompanhado

---

## O que existe comercialmente, mas exige cuidado de comunicação

### 1. Limites por plano
A tabela comercial inicial já define:
- usuários
- casos ativos
- análises por mês

**Regra oficial:** esses limites só devem ser vendidos como oferta padrão na medida em que estejam:
- tecnicamente aplicados com segurança
- ou operacionalmente controlados de forma consciente na fase piloto

Se houver divergência entre limite prometido e enforcement real, prevalece a realidade operacional do produto.

---

### 2. Planos de maior volume
Os planos **Pro** e **Office** podem existir comercialmente, mas a recomendação desta fase é:
- vender primeiro **Piloto Controlado**
- vender depois **Basic**
- ofertar **Pro** e **Office** apenas com validação comercial/técnica caso a caso

---

### 3. Suporte
Os termos:
- suporte padrão
- prioridade moderada
- suporte prioritário

ainda devem ser entendidos nesta fase como **política comercial inicial**, e não como SLA corporativo robusto.

Não prometer:
- SLA enterprise
- tempos rígidos de resposta
- atendimento fora da capacidade operacional real

---

### 4. Onboarding e implantação
A cobrança de onboarding e o desconto anual podem ser praticados nesta fase, mas devem ser tratados como:
- política comercial inicial
- passível de revisão conforme maturidade operacional
- condicionados à estabilidade do processo de onboarding

---

## O que não deve ser prometido nesta fase
- resultado jurídico garantido
- automação sem revisão humana
- cobertura irrestrita de todos os cenários complexos
- operação massiva sem acompanhamento
- integrações abertas com terceiros ainda não blindadas
- customizações profundas incluídas no preço base
- implantação enterprise sob medida sem contrato separado

---

## Oferta recomendada para entrada real de mercado

### Faixa 1 — venda segura imediata
- **Piloto Controlado**
- **Basic**

### Faixa 2 — venda assistida e validada caso a caso
- **Pro**
- **Office**

### Faixa 3 — ainda não vender como discurso padrão
- enterprise customizado
- escala ampla sem onboarding acompanhado
- suporte premium com obrigação operacional não formalizada

---

## Ajustes documentais obrigatórios para coerência total

### Ajuste 1 — nomes dos planos
Unificar nomenclatura entre:
- `docs/GO_TO_MARKET_MINIMO.md`
- `docs/TABELA_COMERCIAL_INICIAL.md`

Sugestão oficial:
- Piloto Controlado
- Basic
- Pro
- Office

---

### Ajuste 2 — health endpoint
Unificar documentação entre:
- `README.md`
- `docs/RUNBOOK_PRODUCAO.md`

A documentação oficial deve apontar com clareza o endpoint correto:
- `/health`

Sem coexistência ambígua com `/healthz`.

---

### Ajuste 3 — explicitar natureza dos limites
Registrar de forma clara se os limites por plano são:
- enforcement técnico já aplicado
- controle operacional assistido
- ou modelo híbrido nesta fase

---

## Decisão comercial oficial deste estágio
O produto está apto para:
- piloto controlado
- abertura comercial inicial
- oferta enxuta com onboarding acompanhado

O produto ainda não deve ser tratado como:
- operação enterprise madura
- venda massiva sem acompanhamento
- plataforma pronta para promessas amplas de escala e customização

---

## Regra de ouro
Sempre que houver conflito entre empolgação comercial e maturidade real do produto, prevalece a maturidade real.

O IA Trabalhista Robusta deve crescer com:
- honestidade técnica
- coerência comercial
- expansão gradual
- validação real de uso

