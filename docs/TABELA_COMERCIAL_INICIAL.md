# Tabela Comercial Inicial — IA Trabalhista Robusta

## Objetivo

Este documento formaliza a camada comercial inicial do **IA Trabalhista Robusta** para uso em mercado controlado, sem promessas acima da maturidade real do produto.

Ele complementa:

- `docs/GO_TO_MARKET_MINIMO.md`
- `docs/PRODUTO_OFICIAL.md`
- `README.md`

## Princípios comerciais desta fase

- vender com honestidade técnica
- priorizar piloto controlado e entrada gradual
- evitar escopo aberto e customização sem contrato
- não prometer automações ou integrações ainda não blindadas
- manter coerência entre discurso comercial, limites operacionais e estágio real do produto

---

## Fase comercial oficial no momento

A fase atual recomendada do produto é:

**piloto controlado + abertura comercial inicial com oferta enxuta**

Isso significa:

- entrada com poucos clientes
- onboarding acompanhado
- coleta de feedback real
- ajuste fino antes de expansão comercial maior

---

## Oferta comercial inicial

Estrutura aprovada por DICO em 2026-12-30 (`PROD-004` em `DECISIONS.md`). Os
valores aplicados pelo sistema vêm de `backend/app/core/plans.py`.

### 1) Basic

**Perfil indicado:** advogado autônomo ou escritório enxuto

**Mensalidade:** **R$ 247/mês**

**Inclui**
- até 2 usuários
- até 50 casos ativos
- até 200 registros no acervo
- até 20 análises de IA por ciclo da assinatura
- Executive Summary, Executive Report e Executive PDF

---

### 2) Pro

**Perfil indicado:** escritório em crescimento, operação recorrente

**Mensalidade:** **R$ 497/mês**

**Inclui**
- até 5 usuários
- até 200 casos ativos
- até 1.000 registros no acervo
- até 100 análises de IA por ciclo da assinatura
- Executive Summary, Executive Report e Executive PDF

---

### 3) Office

**Perfil indicado:** escritório estruturado, operação multiusuário

**Mensalidade:** **R$ 1.097/mês**

**Inclui**
- até 10 usuários
- até 1.000 casos ativos
- até 10.000 registros no acervo
- até 500 análises de IA por ciclo da assinatura
- Executive Summary, Executive Report e Executive PDF

---

### Piloto (condição promocional)

O Piloto **não é um plano**: é uma condição promocional sobre os planos acima.
Preço e duração promocionais ainda não foram definidos; não ofertar valores até
a decisão.

### Trial, vencimento e renovação

- trial de 7 dias;
- assinatura mensal, em ciclos de 30 dias, com renovação pelo próprio cliente;
- não há cobrança recorrente automática nesta versão;
- após o vencimento ou cancelamento, novas operações ficam bloqueadas; consulta
  e exportação dos dados continuam disponíveis.

A viabilidade econômica das cotas de IA será validada antes da liberação
comercial (tarefa 5.4 do roadmap).

---

## Regra comercial importante

A venda aberta deve respeitar os limites reais do sistema.

Se, em algum momento, a tabela comercial divergir dos limites técnicos implementados em backend, o correto é:

1. ajustar a comunicação comercial para refletir a realidade
2. ou ajustar os limites técnicos antes da abertura ampla

**Não vender limite que o produto ainda não suporta com segurança operacional.**

---

## O que está incluso nesta fase

- acesso ao painel do advogado
- carteira de casos
- análise jurídica
- Executive Summary
- Executive Report
- Executive PDF
- fluxo de login dedicado
- fluxo de sessão e acesso já blindado no frontend

---

## O que não prometer nesta fase

- integração irrestrita com sistemas de terceiros
- implantação enterprise sob medida sem contrato separado
- operação massiva sem acompanhamento
- SLA corporativo robusto sem estrutura dedicada
- customizações profundas incluídas no preço base
- substituição integral da atuação jurídica humana

---

## Modelo de cobrança inicial

- mensalidade, sem recorrência automática nesta versão;
- desconto anual: reservado para decisão futura, não ofertar;
- taxas de onboarding: não integram a estrutura aprovada, não cobrar.

---

## Oferta recomendada para início real

1. **Basic**, com cadastro assistido
2. **Pro** ou **Office** quando houver aderência real do cliente

---

## Roteiro comercial enxuto

### Pitch objetivo
O IA Trabalhista Robusta é uma plataforma de apoio jurídico trabalhista com foco em produtividade, clareza executiva e organização da análise, permitindo transformar dados do caso em artefatos estratégicos mais rápidos para operação e apresentação.

### Dor que resolve
- tempo gasto consolidando caso manualmente
- dificuldade de transformar leitura técnica em material executivo
- falta de padronização na produção de resumos e relatórios
- baixa previsibilidade na operação de análise

### Forma correta de vender nesta fase
- vender ganho de produtividade
- vender clareza operacional
- vender estruturação executiva do caso
- não vender “milagre jurídico”
- não vender automação total do escritório

---

## Próximos gatilhos para revisão desta tabela

Este documento deve ser revisado quando houver:

- aumento relevante da maturidade do produto
- mudança nos limites técnicos
- entrada de novos módulos
- melhoria robusta do onboarding
- definição de política formal de implantação
- abertura comercial mais ampla
- criação de oferta enterprise separada

---

## Status desta tabela

**Status atual:** válida para fase de mercado controlado  
**Uso recomendado:** proposta inicial, onboarding comercial, alinhamento de pricing e discurso  
**Natureza:** tabela comercial inicial, sujeita a revisão conforme maturidade e feedback real
