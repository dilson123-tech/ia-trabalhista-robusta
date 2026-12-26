// @vitest-environment jsdom
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { CaseTimelineCreatePayload, CaseTimelineItem } from '../services/api'

const api = vi.hoisted(() => ({
  createCaseTimelineItem: vi.fn(),
  deleteCaseTimelineItem: vi.fn(),
  listCaseTimeline: vi.fn(),
  updateCaseTimelineItem: vi.fn(),
}))

vi.mock('../services/api', () => api)

import { CaseTimelinePanel } from './CaseTimelinePanel'

type Deferred<T> = {
  promise: Promise<T>
  resolve: (value: T) => void
  reject: (reason: Error) => void
}

function deferred<T>(): Deferred<T> {
  let resolve!: (value: T) => void
  let reject!: (reason: Error) => void
  const promise = new Promise<T>((resolvePromise, rejectPromise) => {
    resolve = resolvePromise
    reject = rejectPromise
  })
  return { promise, resolve, reject }
}

function timelineItem(id: number, title: string, caseId = 7): CaseTimelineItem {
  return {
    id,
    tenant_id: 1,
    case_id: caseId,
    title,
    description: `${title} descrição`,
    sort_order: id,
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
  }
}

let root: Root | undefined
let host: HTMLDivElement

async function mount(caseId = 7) {
  host = document.createElement('div')
  document.body.append(host)
  root = createRoot(host)
  await act(async () => {
    root?.render(<CaseTimelinePanel token="T1" caseId={caseId} />)
    await Promise.resolve()
    await Promise.resolve()
  })
}

async function settle<T>(operation: Deferred<T>, value: T) {
  await act(async () => {
    operation.resolve(value)
    await operation.promise.catch(() => undefined)
  })
}

async function reject<T>(operation: Deferred<T>, error: Error) {
  await act(async () => {
    operation.reject(error)
    await operation.promise.catch(() => undefined)
  })
}

function text() {
  return document.body.textContent ?? ''
}

function button(label: string) {
  const match = [...document.querySelectorAll('button')].find((item) => item.textContent?.trim() === label)
  if (!match) throw new Error(`Button not found: ${label}`)
  return match
}

async function click(label: string) {
  await act(async () => {
    const target = label === 'Atualizar' && ![...document.querySelectorAll('button')]
      .some((item) => item.textContent?.trim() === label)
      ? button('Atualizando...')
      : button(label)
    target.click()
    await Promise.resolve()
  })
}

async function setInput(label: string, value: string) {
  const fieldLabel = [...document.querySelectorAll('label')]
    .find((item) => item.querySelector('span')?.textContent === label)
  const input = fieldLabel?.querySelector('input, textarea')
  if (!(input instanceof HTMLInputElement || input instanceof HTMLTextAreaElement)) {
    throw new Error(`Field not found: ${label}`)
  }
  const prototype = input instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype
  const setter = Object.getOwnPropertyDescriptor(prototype, 'value')?.set
  await act(async () => {
    setter?.call(input, value)
    input.dispatchEvent(new Event('input', { bubbles: true }))
    input.dispatchEvent(new Event('change', { bubbles: true }))
  })
}

beforeEach(() => {
  Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true })
  api.listCaseTimeline.mockResolvedValue([])
  api.createCaseTimelineItem.mockImplementation((_token: string, caseId: number, payload: CaseTimelineCreatePayload) =>
    Promise.resolve(timelineItem(80, payload.title, caseId)),
  )
  api.updateCaseTimelineItem.mockResolvedValue(timelineItem(1, 'Atualizado'))
  api.deleteCaseTimelineItem.mockResolvedValue(undefined)
})

afterEach(async () => {
  if (root) {
    await act(async () => root?.unmount())
    root = undefined
  }
  document.body.replaceChildren()
  vi.clearAllMocks()
})

describe('CaseTimelinePanel — consistência assíncrona', () => {
  it('mantém a leitura mais recente quando duas leituras concorrentes do mesmo caso resolvem fora de ordem', async () => {
    const firstRead = deferred<CaseTimelineItem[]>()
    const secondRead = deferred<CaseTimelineItem[]>()
    api.listCaseTimeline.mockReturnValueOnce(firstRead.promise).mockReturnValueOnce(secondRead.promise)

    await mount()
    await click('Atualizar')
    await settle(secondRead, [timelineItem(2, 'Leitura recente')])
    await settle(firstRead, [timelineItem(1, 'Leitura obsoleta')])

    expect(text()).toContain('Leitura recente')
    expect(text()).not.toContain('Leitura obsoleta')
  })

  it('ignora uma leitura antiga concorrente com gravação seguida de atualização', async () => {
    const oldRead = deferred<CaseTimelineItem[]>()
    const refreshedRead = deferred<CaseTimelineItem[]>()
    api.listCaseTimeline.mockReturnValueOnce(oldRead.promise).mockReturnValueOnce(refreshedRead.promise)

    await mount()
    await setInput('Título do fato', 'Fato gravado')
    await setInput('Descrição do fato', 'Descrição gravada')
    await click('Adicionar à linha do tempo')
    await click('Atualizar')
    await settle(refreshedRead, [timelineItem(80, 'Fato confirmado após atualização')])
    await settle(oldRead, [timelineItem(1, 'Resposta antiga')])

    expect(text()).toContain('Fato confirmado após atualização')
    expect(text()).not.toContain('Resposta antiga')
  })

  it('não deixa resposta obsoleta sobrescrever os dados atuais', async () => {
    const oldRead = deferred<CaseTimelineItem[]>()
    const currentRead = deferred<CaseTimelineItem[]>()
    api.listCaseTimeline.mockReturnValueOnce(oldRead.promise).mockReturnValueOnce(currentRead.promise)

    await mount()
    await click('Atualizar')
    await settle(currentRead, [timelineItem(2, 'Dados atuais')])
    await settle(oldRead, [timelineItem(1, 'Dados obsoletos')])

    expect(text()).toContain('Dados atuais')
    expect(text()).not.toContain('Dados obsoletos')
  })

  it('não permite que erro obsoleto altere o estado da requisição vigente', async () => {
    const oldRead = deferred<CaseTimelineItem[]>()
    const currentRead = deferred<CaseTimelineItem[]>()
    api.listCaseTimeline.mockReturnValueOnce(oldRead.promise).mockReturnValueOnce(currentRead.promise)

    await mount()
    await click('Atualizar')
    await settle(currentRead, [timelineItem(2, 'Leitura válida')])
    await reject(oldRead, new Error('falha obsoleta'))

    expect(text()).toContain('Leitura válida')
    expect(text()).not.toContain('falha obsoleta')
  })

  it('mantém o loading vigente quando o finally de uma requisição obsoleta executa', async () => {
    const oldRead = deferred<CaseTimelineItem[]>()
    const currentRead = deferred<CaseTimelineItem[]>()
    api.listCaseTimeline.mockReturnValueOnce(oldRead.promise).mockReturnValueOnce(currentRead.promise)

    await mount()
    await click('Atualizar')
    await settle(oldRead, [])

    expect(text()).toContain('Atualizando...')
    expect(text()).toContain('Carregando linha do tempo...')

    await settle(currentRead, [])
    expect(button('Atualizar')).toBeTruthy()
  })

  it('preserva controles positivos para carregamento, gravação e atualização normais', async () => {
    api.listCaseTimeline.mockResolvedValueOnce([timelineItem(1, 'Fato carregado')])
      .mockResolvedValueOnce([timelineItem(1, 'Fato atualizado')])
    await mount()

    expect(text()).toContain('Fato carregado')
    await setInput('Título do fato', 'Novo fato válido')
    await setInput('Descrição do fato', 'Descrição válida')
    await click('Adicionar à linha do tempo')

    expect(text()).toContain('Novo fato válido')
    expect(text()).toContain('Item adicionado à linha do tempo.')
    await click('Atualizar')
    expect(text()).toContain('Fato atualizado')
    expect(api.createCaseTimelineItem).toHaveBeenCalledOnce()
    expect(api.listCaseTimeline).toHaveBeenCalledTimes(2)
  })
})
