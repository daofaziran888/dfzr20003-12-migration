<template>
  <section class="rights-panel" data-testid="rights-publication-panel">
    <header class="rights-panel-head">
      <div>
        <h3>权属迁移与图录用印核验</h3>
        <p>权属归属不等同复制许可；授权只对明确登记的作品生效，已付印图录继续按原登记编号核对。</p>
      </div>
      <button class="btn" type="button" data-testid="refresh-rights-workflow" @click="loadState">刷新状态</button>
    </header>

    <div class="rights-context">
      <article>
        <span>迁移批次</span>
        <strong>{{ pendingBatch?.id ?? '—' }}</strong>
        <em :data-state="String(pendingBatch?.status ?? '')">{{ pendingBatch?.status ?? '—' }}</em>
      </article>
      <article>
        <span>已录入作品</span>
        <strong>{{ formatIds(pendingBatch?.completed_work_ids) }}</strong>
      </article>
      <article>
        <span>未核清作品</span>
        <strong>{{ formatIds(pendingBatch?.pending_work_ids) }}</strong>
      </article>
      <article>
        <span>旧图录凭证</span>
        <strong>{{ voucher?.voucher_no ?? '—' }}</strong>
        <em>{{ voucher?.original_registration_no ?? '' }}</em>
      </article>
    </div>

    <div class="rights-form-grid">
      <label>
        <span>作品ID</span>
        <input v-model="form.workId" data-testid="reprint-work-id" inputmode="numeric" />
      </label>
      <label>
        <span>用途</span>
        <input v-model="form.purpose" data-testid="reprint-purpose" placeholder="出版再版图录复制" />
      </label>
      <label>
        <span>许可期限截止</span>
        <input v-model="form.termEnd" data-testid="reprint-term-end" placeholder="2026-12-31" />
      </label>
      <label>
        <span>当日付印日期</span>
        <input v-model="form.printDate" data-testid="reprint-print-date" placeholder="2026-11-28" />
      </label>
    </div>

    <div class="rights-actions">
      <button class="btn primary" type="button" data-testid="submit-valid-reprint" @click="submitValid">
        提交木雕再版请求
      </button>
      <button class="btn" type="button" data-testid="submit-missing-purpose" @click="submitMissingPurpose">
        提交用途缺失申请（不出片）
      </button>
      <button class="btn" type="button" data-testid="submit-wrong-work" @click="submitWrongWork">
        提交作品写错申请（不出片）
      </button>
      <button class="btn" type="button" data-testid="verify-printed-voucher" @click="verifyVoucher">
        验证已付印图录凭证
      </button>
      <button class="btn" type="button" data-testid="reopen-old-catalog" @click="reopenVoucher">
        从旧登记号重开图录
      </button>
    </div>

    <div v-if="loading" class="rights-feedback muted" data-testid="rights-loading">处理中…</div>
    <div v-if="error" class="rights-feedback error" data-testid="rights-error">{{ error }}</div>

    <div v-if="result" class="rights-result" :data-ok="result.ok" data-testid="rights-result">
      <h4>{{ result.ok ? '核验通过' : '暂不能付印 / 不出片' }}</h4>
      <p>{{ result.message }}</p>
      <dl>
        <template v-if="result.request_id">
          <dt>回执</dt>
          <dd>{{ result.request_id }}</dd>
        </template>
        <template v-if="result.production_state">
          <dt>出片状态</dt>
          <dd>{{ result.film_released ? '可出片' : '不出片' }}（{{ result.production_state }}）</dd>
        </template>
        <template v-if="result.resume_from_receipt_no">
          <dt>续办回执</dt>
          <dd>{{ result.resume_from_receipt_no }}</dd>
        </template>
        <template v-if="result.original_registration_no">
          <dt>原登记编号</dt>
          <dd>{{ result.original_registration_no }}</dd>
        </template>
        <template v-if="result.used_scope">
          <dt>实际用图范围</dt>
          <dd>{{ result.used_scope }}</dd>
        </template>
      </dl>
    </div>

    <div class="rights-records">
      <h4>权利与凭证记录</h4>
      <table>
        <thead>
          <tr>
            <th>作品</th>
            <th>权利/许可</th>
            <th>复制许可</th>
            <th>用途与期限</th>
            <th>迁移状态</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="record in rightsRecords" :key="String(record.id)">
            <td>{{ record.work_id }} {{ record.work_name }}</td>
            <td>{{ record.registration_no }}<br /><small>{{ record.scope }}</small></td>
            <td :data-issued="Boolean(record.reproduction_issued)">
              {{ record.reproduction_issued ? `已签发 ${record.license_no}` : '未签发' }}
            </td>
            <td>
              <template v-if="record.purpose">{{ record.purpose }}<br />{{ record.term_start }} 至 {{ record.term_end }}</template>
              <template v-else>仅证明权属归属</template>
            </td>
            <td>{{ record.status }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import {
  getRightsWorkflowState,
  reopenCatalogVoucher,
  submitReprintRequest,
  verifyCatalogPrint,
  type ReprintPayload,
  type WorkflowResult,
} from '@/api/rights-publication'

type Batch = Record<string, unknown> & {
  id?: string
  status?: string
  completed_work_ids?: number[]
  pending_work_ids?: number[]
}

const loading = ref(false)
const error = ref('')
const result = ref<WorkflowResult | null>(null)
const rightsRecords = ref<Record<string, unknown>[]>([])
const pendingBatch = ref<Batch | null>(null)
const voucher = ref<Record<string, unknown> | null>(null)

const form = reactive({
  workId: '201',
  purpose: '出版再版图录复制',
  termEnd: '2026-12-31',
  printDate: '2026-11-28',
})

function formatIds(value: unknown): string {
  return Array.isArray(value) ? value.join('、') : '—'
}

async function loadState() {
  loading.value = true
  error.value = ''
  try {
    const state = await getRightsWorkflowState()
    rightsRecords.value = (state.rights_records ?? []) as Record<string, unknown>[]
    pendingBatch.value = (state.pending_batch ?? null) as Batch | null
    voucher.value = ((state.catalog_vouchers ?? []) as Record<string, unknown>[])[0] ?? null
  } catch (caught) {
    error.value = caught instanceof Error ? caught.message : '权属工作流读取失败'
  } finally {
    loading.value = false
  }
}

async function runRequest(payload: ReprintPayload) {
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await submitReprintRequest(payload)
    await loadState()
  } catch (caught) {
    error.value = caught instanceof Error ? caught.message : '再版请求提交失败'
  } finally {
    loading.value = false
  }
}

function basePayload(): ReprintPayload {
  return {
    work_id: Number(form.workId),
    purpose: form.purpose,
    term_end: form.termEnd,
    print_date: form.printDate,
  }
}

function submitValid() {
  return runRequest(basePayload())
}

function submitMissingPurpose() {
  return runRequest({ ...basePayload(), work_id: 201, purpose: '' })
}

function submitWrongWork() {
  return runRequest({ ...basePayload(), work_id: 202 })
}

async function verifyVoucher() {
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await verifyCatalogPrint('CAT-PRINT-001', form.printDate)
  } catch (caught) {
    error.value = caught instanceof Error ? caught.message : '图录凭证验证失败'
  } finally {
    loading.value = false
  }
}

async function reopenVoucher() {
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await reopenCatalogVoucher('IP_R-OLD-001')
  } catch (caught) {
    error.value = caught instanceof Error ? caught.message : '旧图录打开失败'
  } finally {
    loading.value = false
  }
}

onMounted(loadState)
</script>
