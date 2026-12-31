import { describe, expect, it } from 'vitest'
import { formatPlanLimits, formatPlanPrice, getPlanStatusLabel, type PlanCatalogEntry } from './pricing'

const catalog: PlanCatalogEntry[] = [
  { type: 'office', price_cents: 109700, users: 10, active_cases: 1000, case_records: 10000, ai_analyses_per_cycle: 500 },
]

describe('pricing', () => {
  it('formata preço e limites a partir do catálogo do backend', () => {
    expect(formatPlanPrice(catalog, 'office')).toBe('R$ 1.097/mês')
    expect(formatPlanLimits(catalog, 'office')).toBe(
      '10 usuários · 1.000 casos ativos · 10.000 no acervo · 500 análises de IA por ciclo',
    )
  })

  it('não inventa preço sem catálogo', () => {
    expect(formatPlanPrice(undefined, 'basic')).toBe('Preço sob consulta')
    expect(formatPlanLimits([], 'basic')).toBe('')
  })

  it('nomeia a assinatura vencida', () => {
    expect(getPlanStatusLabel('expired')).toBe('Vencido')
  })
})
