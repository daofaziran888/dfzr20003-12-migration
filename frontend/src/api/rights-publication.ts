import { request } from './client'

export type ReprintPayload = {
  work_id: number
  purpose?: string
  term_end?: string
  print_date?: string
  voucher_no?: string
}

export type WorkflowResult = {
  ok: boolean
  message: string
  can_print_today?: boolean
  film_released?: boolean
  production_state?: string
  request_id?: string
  resume_from_receipt_no?: string
  resume_hint?: string
  original_registration_no?: string
  used_work_ids?: number[]
  used_scope?: string
  print_date?: string
  entry?: Record<string, unknown>
  voucher?: Record<string, unknown>
  original_rights_record?: Record<string, unknown> | null
  rights_records?: Record<string, unknown>[]
  migration_batches?: Record<string, unknown>[]
  catalog_vouchers?: Record<string, unknown>[]
  reprint_requests?: Record<string, unknown>[]
  pending_batch?: Record<string, unknown> | null
  today?: string
}

async function postJson(path: string, payload: unknown): Promise<WorkflowResult> {
  const response = await request(path, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
  if (!response.ok) throw new Error(`接口返回 ${response.status}，业务操作未完成`)
  return (await response.json()) as WorkflowResult
}

async function getJson(path: string): Promise<WorkflowResult> {
  const response = await request(path)
  if (!response.ok) throw new Error(`接口返回 ${response.status}，业务数据读取失败`)
  return (await response.json()) as WorkflowResult
}

export function getRightsWorkflowState(): Promise<WorkflowResult> {
  return getJson('/api/rights-publication/state')
}

export function submitReprintRequest(payload: ReprintPayload): Promise<WorkflowResult> {
  return postJson('/api/rights-publication/reprint-requests', payload)
}

export function verifyCatalogPrint(voucherNo: string, printDate = '2026-11-28'): Promise<WorkflowResult> {
  return postJson('/api/rights-publication/print-verification', {
    voucher_no: voucherNo,
    print_date: printDate,
  })
}

export function reopenCatalogVoucher(originalRegistrationNo: string): Promise<WorkflowResult> {
  return getJson(
    `/api/rights-publication/catalog-vouchers?original_registration_no=${encodeURIComponent(originalRegistrationNo)}`,
  )
}
