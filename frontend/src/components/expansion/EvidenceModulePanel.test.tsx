// @vitest-environment jsdom
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { CaseAttachmentItem, CaseEvidenceChecklistItem } from '../../services/api'

const api = vi.hoisted(() => ({
  listCaseAttachments: vi.fn(),
  listCaseEvidenceChecklist: vi.fn(),
  uploadCaseAttachment: vi.fn(),
  deleteCaseAttachment: vi.fn(),
  downloadCaseAttachment: vi.fn(),
  createCaseEvidenceChecklistItem: vi.fn(),
  updateCaseEvidenceChecklistItem: vi.fn(),
  deleteCaseEvidenceChecklistItem: vi.fn(),
}))

vi.mock('../../services/api', () => api)

import { EvidenceModulePanel } from './EvidenceModulePanel'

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

function attachment(id: number, caseId: number, filename: string): CaseAttachmentItem {
  return {
    id,
    tenant_id: 1,
    case_id: caseId,
    original_filename: filename,
    mime_type: 'application/pdf',
    file_size_bytes: 100,
    category: 'pdf',
    description: null,
    event_date: null,
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
  }
}

function checklistItem(id: number, caseId: number, title: string, status = 'pending'): CaseEvidenceChecklistItem {
  return {
    id,
    tenant_id: 1,
    case_id: caseId,
    item_key: `item-${id}`,
    title,
    category: 'documento',
    status,
    priority: 'normal',
    checklist_metadata: {},
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
  }
}

let root: Root | undefined
let host: HTMLDivElement

async function mount(caseId: number | null, token = 'T1') {
  host = document.createElement('div')
  document.body.append(host)
  root = createRoot(host)
  await act(async () => {
    root?.render(<EvidenceModulePanel token={token} selectedCaseId={caseId} />)
  })
}

async function update(caseId: number | null, token = 'T1') {
  await act(async () => {
    root?.render(<EvidenceModulePanel token={token} selectedCaseId={caseId} />)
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

function field(label: string) {
  const match = [...document.querySelectorAll('label')].find((item) => item.querySelector('span')?.textContent === label)
  const control = match?.querySelector('input, textarea, select')
  if (!(control instanceof HTMLInputElement || control instanceof HTMLTextAreaElement || control instanceof HTMLSelectElement)) {
    throw new Error(`Field not found: ${label}`)
  }
  return control
}

async function setValue(control: HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement, value: string) {
  const prototype = control instanceof HTMLTextAreaElement
    ? HTMLTextAreaElement.prototype
    : control instanceof HTMLSelectElement
      ? HTMLSelectElement.prototype
      : HTMLInputElement.prototype
  const setter = Object.getOwnPropertyDescriptor(prototype, 'value')?.set
  await act(async () => {
    setter?.call(control, value)
    control.dispatchEvent(new Event('input', { bubbles: true }))
    control.dispatchEvent(new Event('change', { bubbles: true }))
  })
}

async function click(label: string) {
  await act(async () => {
    button(label).click()
    await Promise.resolve()
  })
}

async function clickInCard(contains: string, label: string) {
  const card = [...document.querySelectorAll('article.case-card')]
    .find((item) => item.textContent?.includes(contains))
  const target = [...(card?.querySelectorAll('button') ?? [])]
    .find((item) => item.textContent?.trim() === label)
  if (!target) throw new Error(`Button ${label} not found in card containing: ${contains}`)
  await act(async () => {
    target.click()
    await Promise.resolve()
  })
}

beforeEach(() => {
  Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true })
  api.listCaseAttachments.mockResolvedValue([])
  api.listCaseEvidenceChecklist.mockResolvedValue([])
  api.uploadCaseAttachment.mockResolvedValue(attachment(80, 1, 'uploaded.pdf'))
  api.deleteCaseAttachment.mockResolvedValue(undefined)
  api.downloadCaseAttachment.mockResolvedValue(new Blob(['file']))
  api.createCaseEvidenceChecklistItem.mockResolvedValue(checklistItem(80, 1, 'Criado'))
  api.updateCaseEvidenceChecklistItem.mockResolvedValue(checklistItem(1, 1, 'Checklist atualizada', 'received'))
  api.deleteCaseEvidenceChecklistItem.mockResolvedValue(undefined)
})

afterEach(async () => {
  if (root) {
    await act(async () => root?.unmount())
    root = undefined
  }
  document.body.replaceChildren()
  vi.clearAllMocks()
})

describe('EvidenceModulePanel — isolamento por contexto (H4)', () => {
  it('H4.1 aplica respostas atuais de B e ignora a resposta atrasada de A', async () => {
    const caseA = deferred<CaseAttachmentItem[]>()
    const caseB = deferred<CaseAttachmentItem[]>()
    api.listCaseAttachments.mockImplementation((_token: string, caseId: number) => caseId === 1 ? caseA.promise : caseB.promise)

    await mount(1)
    await update(2)
    await settle(caseB, [attachment(2, 2, 'B.pdf')])
    await settle(caseA, [attachment(1, 1, 'A-obsoleta.pdf')])

    expect(text()).toContain('B.pdf')
    expect(text()).not.toContain('A-obsoleta.pdf')
  })

  it('H4.2 distingue A₁ de A₂ numa sequência A → B → A', async () => {
    const a1 = deferred<CaseAttachmentItem[]>()
    const a2 = deferred<CaseAttachmentItem[]>()
    let aCalls = 0
    api.listCaseAttachments.mockImplementation((_token: string, caseId: number) => {
      if (caseId === 1) return ++aCalls === 1 ? a1.promise : a2.promise
      return Promise.resolve([attachment(2, 2, 'B.pdf')])
    })

    await mount(1)
    await update(2)
    await update(1)
    await settle(a2, [attachment(12, 1, 'A2-atual.pdf')])
    await settle(a1, [attachment(11, 1, 'A1-obsoleta.pdf')])

    expect(text()).toContain('A2-atual.pdf')
    expect(text()).not.toContain('A1-obsoleta.pdf')
  })

  it('H4.3 ignora respostas do token T1 após a troca para T2 no mesmo caso', async () => {
    const t1 = deferred<CaseAttachmentItem[]>()
    const t2 = deferred<CaseAttachmentItem[]>()
    api.listCaseAttachments.mockImplementation((token: string) => token === 'T1' ? t1.promise : t2.promise)

    await mount(7, 'T1')
    await update(7, 'T2')
    await settle(t2, [attachment(2, 7, 'T2-atual.pdf')])
    await settle(t1, [attachment(1, 7, 'T1-obsoleto.pdf')])

    expect(text()).toContain('T2-atual.pdf')
    expect(text()).not.toContain('T1-obsoleto.pdf')
  })

  it('H4.4 mantém loading da requisição atual quando a requisição antiga termina', async () => {
    const oldRequest = deferred<CaseAttachmentItem[]>()
    const currentRequest = deferred<CaseAttachmentItem[]>()
    api.listCaseAttachments.mockImplementation((_token: string, caseId: number) => caseId === 1 ? oldRequest.promise : currentRequest.promise)

    await mount(1)
    await update(2)
    await settle(oldRequest, [])

    expect(text()).toContain('Carregando provas/anexos...')
    await settle(currentRequest, [])
  })

  it('H4.4 não apresenta erro de uma requisição obsoleta sobre o contexto atual', async () => {
    const oldRequest = deferred<CaseAttachmentItem[]>()
    api.listCaseAttachments.mockImplementation((_token: string, caseId: number) => caseId === 1 ? oldRequest.promise : Promise.resolve([]))

    await mount(1)
    await update(2)
    await reject(oldRequest, new Error('falha obsoleta de A'))

    expect(text()).not.toContain('falha obsoleta de A')
  })

  it('H4.4 mantém visíveis resultados e sucesso de operações válidas', async () => {
    api.listCaseAttachments.mockResolvedValue([attachment(3, 3, 'Atual.pdf')])
    api.listCaseEvidenceChecklist.mockResolvedValue([checklistItem(4, 3, 'Atualizar checklist')])
    await mount(3)

    expect(text()).toContain('Atual.pdf')
    expect(text()).toContain('Atualizar checklist')

    await click('Validar')
    expect(text()).toContain('Status do checklist atualizado.')
  })

  it('H4.5 não incorpora upload concluído no caso que substituiu o contexto original', async () => {
    const upload = deferred<CaseAttachmentItem>()
    api.uploadCaseAttachment.mockReturnValue(upload.promise)
    await mount(1)
    const file = new File(['evidence'], 'A.pdf', { type: 'application/pdf' })
    const input = field('Arquivo') as HTMLInputElement
    Object.defineProperty(input, 'files', { configurable: true, value: [file] })
    await act(async () => input.dispatchEvent(new Event('change', { bubbles: true })))
    await click('Anexar prova')
    await update(2)
    await settle(upload, attachment(20, 1, 'Upload-de-A.pdf'))

    expect(text()).not.toContain('Upload-de-A.pdf')
    expect(text()).not.toContain('Prova/anexo enviado com sucesso.')
  })

  it('H4.5 não exibe conclusão de exclusão de anexo obsoleta no caso atual', async () => {
    const deletion = deferred<void>()
    api.listCaseAttachments.mockResolvedValue([attachment(5, 1, 'Anexo-A.pdf')])
    api.deleteCaseAttachment.mockReturnValue(deletion.promise)
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    await mount(1)
    await click('Excluir')
    await update(2)
    await settle(deletion, undefined)

    expect(text()).not.toContain('Prova/anexo excluído com sucesso.')
  })

  it('H4.5 ignora criação de checklist que termina após a troca de caso', async () => {
    const creation = deferred<CaseEvidenceChecklistItem>()
    api.createCaseEvidenceChecklistItem.mockReturnValue(creation.promise)
    await mount(1)
    await setValue(field('Item pendente'), 'Pendência do caso A')
    await click('Adicionar pendência')
    await update(2)
    await settle(creation, checklistItem(21, 1, 'Criado para A'))

    expect(text()).not.toContain('Criado para A')
    expect(text()).not.toContain('Item do checklist criado com sucesso.')
  })

  it('H4.5 ignora atualização de checklist obsoleta após a troca de token', async () => {
    const updateChecklist = deferred<CaseEvidenceChecklistItem>()
    api.listCaseEvidenceChecklist.mockResolvedValue([checklistItem(6, 6, 'Checklist A')])
    api.updateCaseEvidenceChecklistItem.mockReturnValue(updateChecklist.promise)
    await mount(6, 'T1')
    await click('Marcar recebido')
    await update(6, 'T2')
    await settle(updateChecklist, checklistItem(6, 6, 'Checklist A', 'received'))

    expect(text()).not.toContain('Status do checklist atualizado.')
  })

  it('H4.5 ignora exclusão de checklist obsoleta após a troca de caso', async () => {
    const deletion = deferred<void>()
    api.listCaseEvidenceChecklist.mockResolvedValue([checklistItem(7, 1, 'Checklist do caso A')])
    api.deleteCaseEvidenceChecklistItem.mockReturnValue(deletion.promise)
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    await mount(1)
    await click('Excluir')
    await update(2)
    await settle(deletion, undefined)

    expect(text()).not.toContain('Item do checklist excluído com sucesso.')
  })

  it.each([
    ['troca de caso', async () => update(2, 'T1')],
    ['troca de token', async () => update(1, 'T2')],
  ])('H4.6 invalida download pendente após %s sem efeitos do navegador', async (_change, changeContext) => {
    const download = deferred<Blob>()
    api.listCaseAttachments.mockResolvedValue([attachment(8, 1, 'Prova.pdf')])
    api.downloadCaseAttachment.mockReturnValue(download.promise)
    const createUrl = vi.spyOn(URL, 'createObjectURL').mockReturnValue('blob:stale')
    const clickAnchor = vi.spyOn(HTMLAnchorElement.prototype, 'click')
    await mount(1)
    await click('Baixar')
    await changeContext()
    await settle(download, new Blob(['stale']))

    expect(createUrl).not.toHaveBeenCalled()
    expect(clickAnchor).not.toHaveBeenCalled()
    expect(text()).not.toContain('Download concluído: Prova.pdf')
  })

  it('H4.6 invalida download pendente ao desmontar o componente', async () => {
    const download = deferred<Blob>()
    api.listCaseAttachments.mockResolvedValue([attachment(9, 1, 'Ao-desmontar.pdf')])
    api.downloadCaseAttachment.mockReturnValue(download.promise)
    const createUrl = vi.spyOn(URL, 'createObjectURL').mockReturnValue('blob:stale')
    const clickAnchor = vi.spyOn(HTMLAnchorElement.prototype, 'click')
    await mount(1)
    await click('Baixar')
    await act(async () => root?.unmount())
    root = undefined
    await settle(download, new Blob(['stale']))

    expect(createUrl).not.toHaveBeenCalled()
    expect(clickAnchor).not.toHaveBeenCalled()
  })

  it('H4.6 permite efeitos observáveis quando o download ainda pertence ao contexto atual', async () => {
    api.listCaseAttachments.mockResolvedValue([attachment(10, 1, 'Atual.pdf')])
    vi.spyOn(URL, 'createObjectURL').mockReturnValue('blob:current')
    const clickAnchor = vi.spyOn(HTMLAnchorElement.prototype, 'click')
    await mount(1)
    await click('Baixar')

    expect(api.downloadCaseAttachment).toHaveBeenCalledWith('T1', 1, 10)
    expect(URL.createObjectURL).toHaveBeenCalledTimes(1)
    expect(clickAnchor).toHaveBeenCalledTimes(1)
    expect(text()).toContain('Download concluído: Atual.pdf')
  })

  it.each([
    ['troca de caso', async () => update(2, 'T1')],
    ['troca de token', async () => update(1, 'T2')],
  ])('H4.7 limpa o formulário de upload e bloqueia envio após %s', async (_change, changeContext) => {
    await mount(1, 'T1')
    const file = new File(['secret'], 'A.pdf', { type: 'application/pdf' })
    const input = field('Arquivo') as HTMLInputElement
    Object.defineProperty(input, 'files', { configurable: true, value: [file] })
    await act(async () => input.dispatchEvent(new Event('change', { bubbles: true })))
    await setValue(field('Descrição'), 'Descrição de A')
    await changeContext()

    const description = (field('Descrição') as HTMLTextAreaElement).value
    const uploadButtonDisabled = button('Anexar prova').disabled
    expect.soft(description).toBe('')
    expect.soft(text()).not.toContain('Arquivo selecionado: A.pdf')
    expect.soft(uploadButtonDisabled).toBe(true)
    if (!uploadButtonDisabled) await click('Anexar prova')
    expect(api.uploadCaseAttachment).not.toHaveBeenCalled()
  })

  it.each([
    ['troca de caso', async () => update(2, 'T1')],
    ['troca de token', async () => update(1, 'T2')],
  ])('H4.7 limpa o formulário de checklist e bloqueia envio após %s', async (_change, changeContext) => {
    await mount(1, 'T1')
    await setValue(field('Item pendente'), 'Pendência preparada em T1')
    await setValue(field('Observação'), 'Observação de T1')
    await changeContext()

    const title = (field('Item pendente') as HTMLInputElement).value
    const notes = (field('Observação') as HTMLTextAreaElement).value
    const createButtonDisabled = button('Adicionar pendência').disabled
    expect.soft(title).toBe('')
    expect.soft(notes).toBe('')
    expect.soft(createButtonDisabled).toBe(true)
    if (!createButtonDisabled) await click('Adicionar pendência')
    expect(api.createCaseEvidenceChecklistItem).not.toHaveBeenCalled()
  })

  it('mantém válidas operações iniciadas e concluídas no contexto atual', async () => {
    const uploaded = attachment(30, 1, 'Envio-atual.pdf')
    const created = checklistItem(31, 1, 'Checklist atual')
    api.uploadCaseAttachment.mockResolvedValue(uploaded)
    api.createCaseEvidenceChecklistItem.mockResolvedValue(created)
    await mount(1)

    const input = field('Arquivo') as HTMLInputElement
    Object.defineProperty(input, 'files', { configurable: true, value: [new File(['ok'], 'Atual.pdf')] })
    await act(async () => input.dispatchEvent(new Event('change', { bubbles: true })))
    await click('Anexar prova')
    expect(text()).toContain('Envio-atual.pdf')
    expect(text()).toContain('Prova/anexo enviado com sucesso.')

    await setValue(field('Item pendente'), 'Checklist atual')
    await click('Adicionar pendência')
    expect(text()).toContain('Checklist atual')
    expect(text()).toContain('Item do checklist criado com sucesso.')
  })

  it('permite excluir anexo e checklist quando as operações pertencem ao contexto atual', async () => {
    api.listCaseAttachments.mockResolvedValue([attachment(40, 1, 'Excluir-atual.pdf')])
    api.listCaseEvidenceChecklist.mockResolvedValue([checklistItem(41, 1, 'Checklist excluir atual')])
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    await mount(1)

    await clickInCard('Excluir-atual.pdf', 'Excluir')
    expect(api.deleteCaseAttachment).toHaveBeenCalledWith('T1', 1, 40)
    expect(text()).toContain('Prova/anexo excluído com sucesso.')
    expect(text()).not.toContain('Excluir-atual.pdf')

    await clickInCard('Checklist excluir atual', 'Excluir')
    expect(api.deleteCaseEvidenceChecklistItem).toHaveBeenCalledWith('T1', 1, 41)
    expect(text()).toContain('Item do checklist excluído com sucesso.')
    expect(text()).not.toContain('Checklist excluir atual')
  })
})
