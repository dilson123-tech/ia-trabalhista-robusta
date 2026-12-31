# Barreira obrigatória da tarefa 2.5 — transição de assinaturas e cotas

**Regra:** nenhum deploy do código de `PROD-004` (PR #332) enquanto qualquer
condição abaixo estiver sem solução registrada.

**Natureza:** barreira de processo. Não há trava técnica no deploy; quem
autoriza o deploy (DICO) confere os itens antes.

## Como consultar

- Somente leitura, pela conexão administrativa (role membro de `ia_rls_admin`).
  Com a role runtime o RLS oculta linhas, e resultado vazio **não é evidência**.
- Registrar data e hora da consulta. O resultado vale para aquele instante:
  repetir imediatamente antes do deploy, com escritas suspensas.

## 1. Tenants sem assinatura válida

```sql
-- Q1
SELECT t.id AS tenant_id,
       CASE WHEN s.id IS NULL THEN 'sem assinatura' ELSE 'trial sem vencimento' END AS motivo
FROM tenants t
LEFT JOIN subscriptions s ON s.tenant_id = t.id
WHERE s.id IS NULL OR (s.status = 'trial' AND s.expires_at IS NULL)
ORDER BY t.id;
```

Cada tenant listado recebe uma destinação registrada: assinatura regularizada
com base comprovada, ou permanência em somente leitura aceita por DICO. Depois
de regularizar, rodar Q2 novamente.

## 2. Contadores históricos afetados pela transição

```sql
-- Q2: ciclo vigente iniciado em mês anterior, com consumo gravado por mês-calendário
WITH base AS (
  SELECT tenant_id, expires_at, coalesce(expires_at, created_at) AS anchor
  FROM subscriptions
), ciclo AS (
  SELECT tenant_id,
         CASE WHEN expires_at IS NOT NULL AND anchor <= now() THEN anchor - interval '720 hours'
              ELSE anchor - ceil(extract(epoch FROM anchor - now()) / 2592000) * interval '720 hours'
         END AS inicio
  FROM base
)
SELECT c.tenant_id,
       c.inicio,
       sum(u.cases_created) AS casos_teto,
       sum(u.ai_analyses_generated) AS analises_teto
FROM ciclo c
JOIN usage_counters u ON u.tenant_id = c.tenant_id
 AND extract(day FROM u.month) = 1
 AND u.month >= date_trunc('month', c.inicio AT TIME ZONE 'UTC')::date
 AND u.updated_at >= c.inicio
WHERE date_trunc('month', c.inicio AT TIME ZONE 'UTC') < date_trunc('month', now() AT TIME ZONE 'UTC')
  AND NOT EXISTS (SELECT 1 FROM usage_counters x
                  WHERE x.tenant_id = c.tenant_id AND extract(day FROM x.month) <> 1)
GROUP BY c.tenant_id, c.inicio
HAVING sum(u.cases_created) + sum(u.ai_analyses_generated) > 0
ORDER BY c.tenant_id;
```

## 3. Consumo impossível de reconstruir: tratamento conservador

Os contadores são agregados por mês; não dá para separar o que foi consumido
antes e depois do início do ciclo.

**Status: PROPOSTA PENDENTE DE APROVAÇÃO.** Nada disto está implementado e
nenhuma cota pode ser debitada com base nesta seção até a coordenação aprovar.
Regra proposta:

- cobrar do ciclo vigente o **teto** devolvido por Q2 (todo o consumo dos meses
  que o ciclo toca);
- nunca reduzir um valor já gravado no ciclo (usar o maior entre os dois);
- a regra pode cobrar a mais, nunca a menos; cliente prejudicado é tratado por
  decisão humana registrada, caso a caso;
- o ajuste é escrita em banco: exige script revisado, teste com dados
  sintéticos e autorização específica. **Ainda não existe.**

## 4. Impedir reinício indevido de cotas

- Não apagar nem zerar `usage_counters`.
- Aplicar o ajuste do item 3 antes de liberar escritas.
- Entre o levantamento e a liberação, não alterar plano ou vencimento.
- Rollback também reinicia cotas: o código anterior lê somente as linhas de
  mês-calendário. Só reverter com tratamento equivalente definido antes.

## 5. Condições de liberação (todas)

- [ ] Q1 sem tenant pendente de destinação.
- [ ] Q2 vazio, ou ajuste aprovado, aplicado e conferido tenant a tenant.
- [ ] Plano de rollback com tratamento das cotas.
- [ ] Evidências das consultas anexadas à tarefa 2.5.
- [ ] Autorização específica de DICO para o deploy.

Falhou qualquer item, ou não há como comprovar: **o deploy não acontece**.
