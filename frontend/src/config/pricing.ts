export type PlanType = 'basic' | 'pro' | 'office'
export type PlanStatus = 'trial' | 'active' | 'past_due' | 'expired' | 'canceled' | 'missing'

// Preços e limites vêm do backend (usage/summary-v2 → catalog). Aqui só há texto.
export type PlanCatalogEntry = {
  type: string
  price_cents: number
  users: number
  active_cases: number
  case_records: number
  ai_analyses_per_cycle: number
}

export type PlanPricing = {
  type: PlanType
  label: string
  badge: string
  description: string
  recommendedFor: string
  onboardingNote: string
  ctaLabel: string
}

const planCatalog: Record<PlanType, PlanPricing> = {
  basic: {
    type: 'basic',
    label: 'Básico',
    badge: 'Entrada profissional',
    description: 'Para advogado(a) ou operação enxuta que quer ganhar organização e produtividade sem complexidade extra.',
    recommendedFor: 'Ideal para entrada controlada no produto.',
    onboardingNote: 'Implantação simples, sem promessa de customização profunda.',
    ctaLabel: 'Começar no Básico',
  },
  pro: {
    type: 'pro',
    label: 'Pro',
    badge: 'Mais escolhido',
    description: 'Para operação recorrente que precisa de mais capacidade, continuidade e uso mais forte da plataforma.',
    recommendedFor: 'Ideal para escritório ou operação que já validou valor e precisa subir de nível.',
    onboardingNote: 'Pode incluir apoio inicial de ativação, sem virar implantação enterprise.',
    ctaLabel: 'Fazer upgrade para Pro',
  },
  office: {
    type: 'office',
    label: 'Escritório',
    badge: 'Estrutura avançada',
    description: 'Para escritório com uso mais intenso, mais acervo e necessidade de operação jurídica mais estruturada.',
    recommendedFor: 'Ideal para operação com maior volume e rotina consolidada.',
    onboardingNote: 'Onboarding assistido/comercial pode ser tratado à parte, conforme proposta.',
    ctaLabel: 'Solicitar plano Escritório',
  },
}

const planStatusLabelMap: Record<PlanStatus, string> = {
  trial: 'Período de teste',
  active: 'Ativo',
  past_due: 'Pagamento pendente',
  expired: 'Vencido',
  canceled: 'Cancelado',
  missing: 'Sem assinatura',
}

export function getPlanPricing(planType: string | undefined | null): PlanPricing | null {
  if (!planType) return null
  if (planType === 'basic' || planType === 'pro' || planType === 'office') {
    return planCatalog[planType]
  }
  return null
}

export function listPlanPricing(): PlanPricing[] {
  return [planCatalog.basic, planCatalog.pro, planCatalog.office]
}

export function getPlanLabel(planType: string | undefined | null): string {
  return getPlanPricing(planType)?.label ?? 'Plano não identificado'
}

export function getPlanStatusLabel(status: string | undefined | null): string {
  if (!status) return 'Status não informado'
  if (status === 'trial' || status === 'active' || status === 'past_due' || status === 'expired' || status === 'canceled' || status === 'missing') {
    return planStatusLabelMap[status]
  }
  return status
}

function findEntry(catalog: PlanCatalogEntry[] | undefined, planType: string) {
  return catalog?.find((entry) => entry.type === planType)
}

export function formatPlanPrice(catalog: PlanCatalogEntry[] | undefined, planType: string): string {
  const entry = findEntry(catalog, planType)
  if (!entry) return 'Preço sob consulta'
  const value = (entry.price_cents / 100).toLocaleString('pt-BR', { maximumFractionDigits: 2 })
  return `R$ ${value}/mês`
}

export function formatPlanLimits(catalog: PlanCatalogEntry[] | undefined, planType: string): string {
  const entry = findEntry(catalog, planType)
  if (!entry) return ''
  const n = (value: number) => value.toLocaleString('pt-BR')
  return `${n(entry.users)} usuários · ${n(entry.active_cases)} casos ativos · ${n(entry.case_records)} no acervo · ${n(entry.ai_analyses_per_cycle)} análises de IA por ciclo`
}
