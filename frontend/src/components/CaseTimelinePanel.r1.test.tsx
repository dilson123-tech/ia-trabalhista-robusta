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

const roots: Root[] = []
const hosts: HTMLDivElement[] = []

async function mount(caseId = 7, token = 'T1') {
  const host = document.createElement('div')
  document.body.append(host)
  const root = createRoot(host)
  roots.push(root)
  hosts.push(host)
  await act(async () => {
    root.render(<CaseTimelinePanel token={token} caseId={caseId} />)
    await Promise.resolve()
    await Promise.resolve()
  })
  return root
}

async function rerender(root: Root, caseId: number, token: string) {
  await act(async () => {
    root.render(<CaseTimelinePanel token={token} caseId={caseId} />)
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

function text(host = document.body) {
  return host.textContent ?? ''
}

function button(label: string, host = document.body) {
  const match = [...host.querySelectorAll('button')].find((item) => item.textContent?.trim() === label)
  if (!match) throw new Error(`Button not found: ${label}`)
  return match
}

async function click(label: string, host = document.body) {
  await act(async () => {
    button(label, host).click()
    await Promise.resolve()
  })
}

async function setInput(label: string, value: string, host = document.body) {
  const fieldLabel = [...host.querySelectorAll('label')]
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

async function enterItem(title: string, host = document.body) {
  await setInput('Título do fato', title, host)
  await setInput('Descrição do fato', `${title} descrição`, host)
}

beforeEach(() => {
  Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true })
  window.confirm = vi.fn(() => true)
  api.listCaseTimeline.mockResolvedValue([])
  api.createCaseTimelineItem.mockImplementation((_token: string, caseId: number, payload: CaseTimelineCreatePayload) =>
    Promise.resolve(timelineItem(80, payload.title, caseId)),
  )
  api.updateCaseTimelineItem.mockImplementation((_token: string, caseId: number, itemId: number, payload: CaseTimelineCreatePayload) =>
    Promise.resolve(timelineItem(itemId, payload.title, caseId)),
  )
  api.deleteCaseTimelineItem.mockResolvedValue(undefined)
})

afterEach(async () => {
  for (const root of roots.splice(0)) {
    await act(async () => root.unmount())
  }
  hosts.splice(0)
  document.body.replaceChildren()
  vi.clearAllMocks()
})

describe('CaseTimelinePanel — H6-T01-R1 RED complementar', () => {
  it('preserva a leitura mais recente diante de resposta atrasada de edição concorrente', async () => {
    const olderEdit = deferred<CaseTimelineItem>()
    const newerEdit = deferred<CaseTimelineItem>()
    const latestRead = deferred<CaseTimelineItem[]>()
    api.listCaseTimeline.mockResolvedValueOnce([timelineItem(1, 'Original')])
      .mockResolvedValueOnce([timelineItem(1, 'Original')])
      .mockReturnValueOnce(latestRead.promise)
    api.updateCaseTimelineItem.mockReturnValueOnce(olderEdit.promise).mockReturnValueOnce(newerEdit.promise)

    const firstPanel = await mount()
    const secondPanel = await mount()
    const secondHost = hosts[1]

    await click('Editar', hosts[0])
    await enterItem('Edicao antiga', hosts[0])
    await click('Salvar edição', hosts[0])
    await click('Editar', secondHost)
    await enterItem('Edicao recente', secondHost)
    await click('Salvar edição', secondHost)

    expect(api.updateCaseTimelineItem).toHaveBeenCalledTimes(2)
    expect(api.updateCaseTimelineItem.mock.calls[0][2]).toBe(1)
    expect(api.updateCaseTimelineItem.mock.calls[1][2]).toBe(1)

    await settle(newerEdit, timelineItem(1, 'Versao persistida mais recente'))
    await click('Atualizar', hosts[0])
    await settle(latestRead, [timelineItem(1, 'Versao persistida mais recente')])
    expect(text()).toContain('Versao persistida mais recente')

    await settle(olderEdit, timelineItem(1, 'Resposta antiga atrasada'))

    expect(text(hosts[0])).toContain('Versao persistida mais recente')
    expect(text(hosts[0])).not.toContain('Resposta antiga atrasada')
    expect(firstPanel).toBeTruthy()
    expect(secondPanel).toBeTruthy()
  })

  it('reaplica criação concluída durante leitura pendente sem duplicar o item', async () => {
    const pendingRead = deferred<CaseTimelineItem[]>()
    const pendingCreate = deferred<CaseTimelineItem>()
    api.listCaseTimeline.mockResolvedValueOnce([timelineItem(1, 'Versao inicial')])
      .mockReturnValueOnce(pendingRead.promise)
    api.createCaseTimelineItem.mockReturnValueOnce(pendingCreate.promise)

    await mount()
    await click('Atualizar')
    await enterItem('Criado durante leitura')
    await click('Adicionar à linha do tempo')
    await settle(pendingCreate, timelineItem(80, 'Criado durante leitura'))
    await settle(pendingRead, [timelineItem(1, 'Item anterior')])

    expect(text()).toContain('Criado durante leitura')
    expect(document.body.textContent?.match(/Criado durante leitura/g)).toHaveLength(2)
  })

  it('preserva snapshot mais recente quando edição concorrente termina durante leitura', async () => {
    const pendingRead = deferred<CaseTimelineItem[]>()
    const pendingEdit = deferred<CaseTimelineItem>()
    api.listCaseTimeline.mockResolvedValueOnce([timelineItem(1, 'Versao inicial')])
      .mockReturnValueOnce(pendingRead.promise)
    api.updateCaseTimelineItem.mockReturnValueOnce(pendingEdit.promise)

    await mount()
    await click('Atualizar')
    await click('Editar')
    await enterItem('Resposta da edicao')
    await click('Salvar edição')
    await settle(pendingEdit, timelineItem(1, 'Resposta da edicao'))
    await settle(pendingRead, [timelineItem(1, 'Snapshot mais novo')])

    expect.soft(text()).toContain('Snapshot mais novo')
    expect.soft(text()).not.toContain('Resposta da edicao')
  })

  it('reaplica exclusão concluída durante leitura e impede ressurreição do item', async () => {
    const pendingRead = deferred<CaseTimelineItem[]>()
    const pendingDelete = deferred<void>()
    api.listCaseTimeline.mockResolvedValueOnce([timelineItem(1, 'Item a excluir')])
      .mockReturnValueOnce(pendingRead.promise)
    api.deleteCaseTimelineItem.mockReturnValueOnce(pendingDelete.promise)

    await mount()
    await click('Atualizar')
    await click('Excluir')
    await settle(pendingDelete, undefined)
    await settle(pendingRead, [timelineItem(1, 'Snapshot anterior a exclusao')])

    expect(text()).not.toContain('Item a excluir')
    expect(text()).not.toContain('Snapshot anterior a exclusao')
  })

  it('isola lista, mensagem e replay ao trocar de T1 para T2 durante gravação pendente', async () => {
    const oldWrite = deferred<CaseTimelineItem>()
    const newContextRead = deferred<CaseTimelineItem[]>()
    api.listCaseTimeline.mockResolvedValueOnce([timelineItem(1, 'Item original')])
      .mockReturnValueOnce(newContextRead.promise)
    api.updateCaseTimelineItem.mockReturnValueOnce(oldWrite.promise)

    const panel = await mount(7, 'T1')
    await click('Editar')
    await enterItem('Gravacao iniciada em T1')
    await click('Salvar edição')

    await rerender(panel, 9, 'T2')
    expect(api.listCaseTimeline).toHaveBeenLastCalledWith('T2', 9)

    await settle(oldWrite, timelineItem(1, 'Resposta antiga de T1', 7))
    await settle(newContextRead, [timelineItem(1, 'Item de T2', 9)])
    expect.soft(text()).toContain('Item de T2')
    expect.soft(text()).not.toContain('Resposta antiga de T1')
    expect.soft(text()).not.toContain('Item da linha do tempo atualizado.')
  })

  it('não propaga gravação pendente da instância desmontada para a nova instância', async () => {
    const oldWrite = deferred<CaseTimelineItem>()
    api.listCaseTimeline.mockResolvedValueOnce([timelineItem(1, 'Item de T1')])
      .mockResolvedValueOnce([timelineItem(1, 'Item de T2', 9)])
    api.updateCaseTimelineItem.mockReturnValueOnce(oldWrite.promise)

    const oldPanel = await mount(7, 'T1')
    await click('Editar', hosts[0])
    await enterItem('Gravacao de T1', hosts[0])
    await click('Salvar edição', hosts[0])

    await act(async () => oldPanel.unmount())
    roots.splice(roots.indexOf(oldPanel), 1)
    await mount(9, 'T2')
    await settle(oldWrite, timelineItem(1, 'Resposta tardia de T1'))

    expect(text()).toContain('Item de T2')
    expect(text()).not.toContain('Resposta tardia de T1')
    expect(text()).not.toContain('Item da linha do tempo atualizado.')
  })

  it('ignora resposta de leitura anterior após troca de caseId (controle positivo)', async () => {
    const oldRead = deferred<CaseTimelineItem[]>()
    const currentRead = deferred<CaseTimelineItem[]>()
    api.listCaseTimeline.mockReturnValueOnce(oldRead.promise).mockReturnValueOnce(currentRead.promise)

    const panel = await mount(7, 'T1')
    await rerender(panel, 9, 'T1')
    expect(api.listCaseTimeline).toHaveBeenCalledTimes(2)
    expect(api.listCaseTimeline).toHaveBeenNthCalledWith(2, 'T1', 9)
    await settle(currentRead, [timelineItem(9, 'Item do case atual', 9)])
    expect(text()).toContain('Item do case atual')
    await settle(oldRead, [timelineItem(7, 'Resposta do case anterior', 7)])

    expect(text()).toContain('Item do case atual')
    expect(text()).not.toContain('Resposta do case anterior')
  })
})
