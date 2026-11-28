<template>
  <section class="page" :data-module="meta.key">
    <header class="page-head">
      <div>
        <h2>{{ meta.name }}</h2>
        <p class="page-desc">{{ meta.desc }}</p>
      </div>
      <div class="page-actions">
        <button class="btn primary" data-testid="open-create" type="button" @click="openCreate">
          登记{{ meta.entity }}
        </button>
        <button class="btn" data-testid="export" type="button" @click="exportRows">
          导出{{ meta.name }}清单
        </button>
      </div>
    </header>

    <div class="stat-row">
      <article v-for="item in stats" :key="item.label" class="stat-card">
        <span class="stat-label">{{ item.label }}</span>
        <strong class="stat-value">{{ item.value }}</strong>
      </article>
    </div>

    <p class="status-legend">
      <span v-for="item in statusSummary" :key="item.status" class="legend-item">
        {{ item.status }}：{{ item.count }}
      </span>
    </p>

    <form class="filter-bar" @submit.prevent="reload">
      <label v-for="field in filterFields" :key="field" class="filter-item">
        <span>{{ field }}</span>
        <input v-model="filters[field]" :data-testid="`filter-${field}`" :placeholder="`按${field}检索`" />
      </label>
      <button class="btn" data-testid="query" type="submit">查询</button>
      <button class="btn ghost" data-testid="reset" type="button" @click="resetFilters">重置条件</button>
    </form>

    <!-- 跨模块联动面板：按模块显示关联业务信息 -->
    <div v-if="crossModuleInfo.show" class="cross-module-panel">
      <h4>{{ crossModuleInfo.title }}</h4>
      <ul class="cross-module-list">
        <li v-for="item in crossModuleInfo.items" :key="item.key" class="cross-module-item">
          <span class="cm-label">{{ item.label }}：</span>
          <span :class="{ 'cm-warn': item.warning }">{{ item.value }}</span>
        </li>
      </ul>
    </div>

    <table class="data-table">
      <thead>
        <tr>
          <th v-for="column in visibleColumns" :key="column">{{ column }}</th>
          <th>当前状态</th>
          <th>可执行动作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="String(row.id)" :data-testid="`row-${row.id}`" :data-status="String(row.status)">
          <td v-for="column in visibleColumns" :key="column">
            {{ row[column] ?? '—' }}
            <span
              v-if="isEvaluation && column === '评估对象' && subjectStatus(row) === '已退出'"
              class="tag tag-exit"
              data-testid="subject-exited"
            >对象已退出</span>
          </td>
          <td>{{ row.status }}</td>
          <td class="row-actions">
            <button class="link" type="button" data-testid="view-detail" @click="openDetail(row)">查看</button>
            <button
              v-for="action in meta.actions"
              :key="action"
              class="link"
              type="button"
              :data-testid="`action-${row.id}-${action}`"
              @click="openAction(action, row)"
            >
              {{ action }}
            </button>
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td :colspan="visibleColumns.length + 2" class="empty-state">
            暂无{{ meta.name }}数据，可先登记{{ meta.entity }}
          </td>
        </tr>
      </tbody>
    </table>

    <!-- 登记弹窗 -->
    <div v-if="showCreate" class="modal-backdrop" data-testid="create-modal">
      <form class="modal" @submit.prevent="submitCreate">
        <h3>登记{{ meta.entity }}</h3>

        <!-- 传承评估：从传承人管理检索并选定评估对象，不手工填写 -->
        <template v-if="isEvaluation">
          <div class="subject-picker" data-testid="subject-picker">
            <p class="picker-tip">先按传承项目、认定级别（可叠加姓名）在传承人管理中检索，再选定唯一评估对象；签认只作用于该档案。</p>
            <div class="picker-filters">
              <label class="create-field">
                <span>传承项目</span>
                <input v-model="subjectQuery.project" data-testid="subject-project" placeholder="如 青神竹编 / 成都漆艺" />
              </label>
              <label class="create-field">
                <span>认定级别</span>
                <input v-model="subjectQuery.level" data-testid="subject-level" placeholder="如 省级 / 国家级" />
              </label>
              <label class="create-field">
                <span>姓名</span>
                <input v-model="subjectQuery.name" data-testid="subject-name" placeholder="同名人员请配合项目区分" />
              </label>
              <button class="btn" type="button" data-testid="subject-search" @click="searchSubjects">检索</button>
            </div>

            <table v-if="subjectResults.length" class="data-table subject-table">
              <thead>
                <tr><th>选择</th><th>姓名</th><th>传承项目</th><th>认定级别</th><th>当前状态</th></tr>
              </thead>
              <tbody>
                <tr v-for="candidate in subjectResults" :key="String(candidate.id)">
                  <td>
                    <input
                      type="radio"
                      name="subject"
                      :value="candidate.id"
                      :data-testid="`subject-option-${candidate.id}`"
                      :checked="createValues['关联传承人ID'] === String(candidate.id)"
                      @change="selectSubject(candidate)"
                    />
                  </td>
                  <td>{{ candidate['姓名'] }}</td>
                  <td>{{ candidate['传承项目'] }}</td>
                  <td>{{ candidate['认定级别'] }}</td>
                  <td>
                    {{ candidate.status }}
                    <span v-if="candidate.status === '已退出'" class="tag tag-exit">已退出·禁选</span>
                  </td>
                </tr>
              </tbody>
            </table>
            <p v-else-if="subjectSearched" class="empty-state">未检索到匹配的传承人，请调整条件</p>

            <label class="create-field">
              <span>评估对象（选定后自动带出，不可手工改名）</span>
              <input v-model="createValues['评估对象']" data-testid="create-评估对象" readonly placeholder="请在上方检索并选定" />
            </label>
          </div>
        </template>

        <!-- 历史核验申诉：凭草稿号发起，对象与用途由后端快照固化 -->
        <template v-else-if="isAppeal">
          <p class="picker-tip">凭评估草稿号发起；原评估对象、关联项目与用途（仅历史核验）由系统按草稿快照固化，不能改挂同名在册人员。</p>
          <label class="create-field">
            <span>草稿编号</span>
            <input v-model="createValues['草稿编号']" data-testid="create-草稿编号" required placeholder="如 PG20260901001" />
          </label>
          <label class="create-field">
            <span>核验意见（发起说明）</span>
            <input v-model="createValues['核验意见']" data-testid="create-核验意见" required placeholder="填写本次历史核验的发起说明" />
          </label>
        </template>

        <!-- 通用字段（隐藏内部定位字段与系统自动生成字段） -->
        <label v-for="field in editableFields" :key="field" class="create-field">
          <span>{{ field }}</span>
          <input v-model="createValues[field]" :data-testid="`create-${field}`" :required="isRequired(field)" />
        </label>

        <p v-if="subjectError" class="error-text">{{ subjectError }}</p>
        <div class="page-actions">
          <button class="btn" type="button" @click="showCreate = false">取消</button>
          <button class="btn primary" data-testid="submit-create" type="submit" :disabled="creating">
            {{ creating ? '提交中…' : '确认登记' }}
          </button>
        </div>
      </form>
    </div>

    <!-- 动作办理弹窗：需要现场登记意见的动作走这里 -->
    <div v-if="actionDialog.show" class="modal-backdrop" data-testid="action-modal">
      <form class="modal" @submit.prevent="confirmAction">
        <h3>{{ actionDialog.action }} · {{ actionDialog.row?.[meta.fields[0]] ?? '' }}</h3>
        <p v-if="isAppeal && actionDialog.action === '登记核对'" class="picker-tip">
          凭草稿号核对原评估对象与用途；该申诉仅作历史核验，不能用于恢复认定。
        </p>
        <p v-else-if="isAppeal && actionDialog.action === '登记核验意见'" class="picker-tip">
          当场登记核验意见；已受理申诉可直接登记，登记后仍不改变退出人员的认定状态。
        </p>
        <label class="create-field">
          <span>办理 / 核验意见{{ actionDialog.requireRemark ? '（必填）' : '（选填）' }}</span>
          <textarea
            v-model="actionDialog.remark"
            data-testid="action-remark"
            rows="4"
            :placeholder="actionDialog.requireRemark ? '请当场记录核验意见' : '可补充办理说明'"
          ></textarea>
        </label>
        <p v-if="actionDialog.error" class="error-text">{{ actionDialog.error }}</p>
        <div class="page-actions">
          <button class="btn" type="button" @click="actionDialog.show = false">取消</button>
          <button class="btn primary" data-testid="confirm-action" type="submit">确认办理</button>
        </div>
      </form>
    </div>

    <!-- 详情 / 办理历史弹窗 -->
    <div v-if="detailRow" class="modal-backdrop" data-testid="detail-modal">
      <div class="modal">
        <h3>{{ meta.name }}详情</h3>
        <dl class="detail-grid">
          <template v-for="field in visibleColumns" :key="field">
            <dt>{{ field }}</dt>
            <dd>{{ detailRow[field] ?? '—' }}</dd>
          </template>
          <template v-if="isEvaluation">
            <dt>关联对象当前状态</dt>
            <dd>
              {{ subjectStatus(detailRow) }}
              <span v-if="subjectStatus(detailRow) === '已退出'" class="tag tag-exit">草稿禁签/禁改挂</span>
            </dd>
          </template>
        </dl>
        <h4>办理历史</h4>
        <ul v-if="historyOf(detailRow).length" class="history-list" data-testid="history-list">
          <li v-for="(item, idx) in historyOf(detailRow)" :key="idx">{{ item }}</li>
        </ul>
        <p v-else class="empty-state">暂无办理历史</p>
        <div class="page-actions">
          <button class="btn primary" type="button" @click="detailRow = null">关闭</button>
        </div>
      </div>
    </div>

    <footer class="page-foot">
      <span>共 {{ total }} 条{{ meta.name }}记录</span>
      <span v-if="errorMessage" class="error-text">{{ errorMessage }}</span>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import {
  createEntry,
  downloadEntries,
  listEntries,
  listEvaluationsWithSubjects,
  moduleMeta,
  runAction as applyAction,
  searchEvaluationSubjects,
} from '@/api/backend-service'
import type { EntryRow } from '@/data/types'

const props = defineProps<{ moduleKey: string }>()
const meta = moduleMeta(props.moduleKey)
const isEvaluation = props.moduleKey === 'evaluation'
const isAppeal = props.moduleKey === 'evaluation_appeal'

// 系统自动生成或后端快照固化的字段：创建表单不展示，避免手工改名/改挂。
const SYSTEM_FIELDS = new Set(['草稿编号', '申诉编号', '评估对象', '原评估对象', '关联传承项目', '用途性质', '受理状态', '关联传承人ID'])
// 各模块在表单顶部单独渲染的字段，需从通用字段循环里排除，避免重复输入框。
const EXPLICIT_FIELDS: Record<string, Set<string>> = {
  evaluation: new Set(['评估对象']),
  evaluation_appeal: new Set(['草稿编号', '核验意见']),
}
// 需要现场登记意见的动作。
const REMARK_REQUIRED_ACTIONS = new Set(['登记核对', '登记核验意见'])

const rows = ref<EntryRow[]>([])
const total = ref(0)
const errorMessage = ref('')
const filters = ref<Record<string, string>>({})
const filterFields = meta.fields.slice(0, 3)
const showCreate = ref(false)
const creating = ref(false)
const createValues = ref<Record<string, string>>({})

const visibleColumns = computed(() =>
  meta.fields.filter((field) => !meta.hiddenFields?.includes(field)),
)
const editableFields = computed(() => {
  const explicit = EXPLICIT_FIELDS[props.moduleKey] ?? new Set<string>()
  return meta.fields.filter(
    (field) =>
      !meta.hiddenFields?.includes(field) &&
      !SYSTEM_FIELDS.has(field) &&
      !explicit.has(field),
  )
})

// ── 评估对象检索 ────────────────────────────────────────────────
const subjectQuery = ref({ project: '', level: '', name: '' })
const subjectResults = ref<EntryRow[]>([])
const subjectSearched = ref(false)
const subjectError = ref('')

// ── 动作办理弹窗 ────────────────────────────────────────────────
const actionDialog = ref<{
  show: boolean
  action: string
  row: EntryRow | null
  remark: string
  requireRemark: boolean
  error: string
}>({ show: false, action: '', row: null, remark: '', requireRemark: false, error: '' })

// ── 详情弹窗 ────────────────────────────────────────────────────
const detailRow = ref<EntryRow | null>(null)

const stats = computed(() => [
  { label: meta.metrics[0], value: total.value },
  { label: meta.metrics[1], value: rows.value.filter((row) => row.status === meta.statuses[1]).length },
  {
    label: meta.metrics[2],
    value: rows.value.filter((row) => row.status === meta.statuses[meta.statuses.length - 1]).length,
  },
])
const statusSummary = computed(() =>
  meta.statuses.map((status) => ({
    status,
    count: rows.value.filter((row) => String(row.status) === status).length,
  })),
)

// 跨模块联动数据
const crossInheritorRows = ref<EntryRow[]>([])
const crossMediaRows = ref<EntryRow[]>([])

const crossModuleInfo = computed(() => {
  // 评估模块：显示关联传承人审批状态（含同名两份档案的在册/退出区分）
  if (props.moduleKey === 'evaluation') {
    const inheritors = crossInheritorRows.value
    const items = inheritors.length > 0
      ? inheritors.map((r: EntryRow) => ({
          key: String(r.id),
          label: `档案#${r.id} ${r['姓名'] || '—'}（${r['传承项目'] || '—'}·${r['认定级别'] || '—'}）`,
          value: `${r.status || '—'} | ${r['传承状态'] || '—'}`,
          warning: String(r.status || '').includes('退出') || String(r.status || '').includes('待审核'),
        }))
      : [{ key: 'none', label: '关联传承人', value: '暂无数据', warning: false }]
    return { show: true, title: '关联传承人审批状态（按档案ID区分同名人员）', items }
  }

  // 展演模块：显示关联媒体报道统计
  if (props.moduleKey === 'exhibition') {
    const media = crossMediaRows.value
    const total = media.length
    const published = media.filter((r: EntryRow) => String(r.status) === '已收录').length
    const pending = media.filter((r: EntryRow) => String(r.status) === '待审核').length
    return {
      show: true,
      title: '关联媒体报道统计',
      items: [
        { key: 'total', label: '报道总数', value: String(total), warning: false },
        { key: 'published', label: '已收录', value: String(published), warning: false },
        { key: 'pending', label: '待审核', value: String(pending), warning: pending > 0 },
      ],
    }
  }

  return { show: false, title: '', items: [] }
})

// 监听模块切换，加载跨模块数据
watch(
  () => props.moduleKey,
  async (newKey: string) => {
    crossInheritorRows.value = []
    crossMediaRows.value = []
    if (newKey === 'evaluation') {
      try {
        const result = await listEntries('inheritor', {})
        crossInheritorRows.value = result.items
      } catch { /* 静默失败 */ }
    } else if (newKey === 'exhibition') {
      try {
        const result = await listEntries('media_coverage', {})
        crossMediaRows.value = result.items
      } catch { /* 静默失败 */ }
    }
  },
  { immediate: true },
)

function subjectStatus(row: EntryRow): string {
  const status = (row as EntryRow & { _subject_status?: string })._subject_status
  return status ?? ''
}

function historyOf(row: EntryRow): string[] {
  const history = (row as EntryRow & { 办理历史?: unknown }).办理历史
  return Array.isArray(history) ? (history as string[]) : []
}

function isRequired(field: string): boolean {
  if (isAppeal) return field === '核验意见'
  if (isEvaluation) return field === '评估指标' || field === '评估得分'
  return false
}

function resetFilters() {
  filters.value = {}
  void reload()
}

async function exportRows() {
  errorMessage.value = ''
  try {
    await downloadEntries(meta.key, filters.value)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '导出失败'
  }
}

function openCreate() {
  createValues.value = Object.fromEntries(meta.fields.map((field) => [field, '']))
  subjectQuery.value = { project: '', level: '', name: '' }
  subjectResults.value = []
  subjectSearched.value = false
  subjectError.value = ''
  errorMessage.value = ''
  showCreate.value = true
}

async function searchSubjects() {
  subjectError.value = ''
  try {
    const result = await searchEvaluationSubjects(subjectQuery.value)
    subjectResults.value = result.items
    subjectSearched.value = true
  } catch (error) {
    subjectError.value = error instanceof Error ? error.message : '检索失败'
  }
}

function selectSubject(candidate: EntryRow) {
  if (String(candidate.status) === '已退出') {
    subjectError.value = '该传承人已退出在册管理，不能选为新评估对象；旧档案请走历史核验申诉。'
    return
  }
  subjectError.value = ''
  createValues.value['关联传承人ID'] = String(candidate.id)
  createValues.value['评估对象'] =
    `${candidate['姓名']}（${candidate['传承项目']}${candidate['认定级别']}传承人）`
}

async function submitCreate() {
  // 评估登记必须先选定唯一档案
  if (isEvaluation && !createValues.value['关联传承人ID']) {
    subjectError.value = '请先检索并选定一位评估对象（同名人员请按项目/级别区分）'
    return
  }
  creating.value = true
  errorMessage.value = ''
  try {
    const result = await createEntry(meta.key, createValues.value)
    if (!result.ok) throw new Error(result.message)
    showCreate.value = false
    await reload()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '登记失败'
  } finally {
    creating.value = false
  }
}

function openAction(action: string, row: EntryRow) {
  actionDialog.value = {
    show: true,
    action,
    row,
    remark: '',
    requireRemark: REMARK_REQUIRED_ACTIONS.has(action),
    error: '',
  }
}

async function confirmAction() {
  const row = actionDialog.value.row
  if (!row) return
  if (actionDialog.value.requireRemark && !actionDialog.value.remark.trim()) {
    actionDialog.value.error = '该动作必须当场记录意见后才能办理'
    return
  }
  actionDialog.value.error = ''
  try {
    const result = await applyAction(
      meta.key,
      Number(row.id),
      actionDialog.value.action,
      actionDialog.value.remark.trim() || undefined,
    )
    if (!result.ok) throw new Error(result.message)
    actionDialog.value.show = false
    await reload()
  } catch (error) {
    actionDialog.value.error = error instanceof Error ? error.message : '操作失败'
  }
}

function openDetail(row: EntryRow) {
  detailRow.value = row
}

async function reload() {
  errorMessage.value = ''
  try {
    if (isEvaluation) {
      // 附带关联对象当前在册/退出状态，供草稿核对与禁签提示；
      // 列表筛选条件在本地按字段包含匹配，保持与通用查询一致的检索体验。
      const payload = await listEvaluationsWithSubjects()
      const active = Object.entries(filters.value).filter(([, v]) => v.trim())
      const items = active.length
        ? payload.items.filter((row) =>
            active.every(([field, value]) =>
              String(row[field] ?? '').toLowerCase().includes(value.trim().toLowerCase()),
            ),
          )
        : payload.items
      rows.value = items
      total.value = active.length ? items.length : payload.total
      return
    }
    const payload = await listEntries(meta.key, filters.value)
    rows.value = payload.items
    total.value = payload.total
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '业务列表读取失败'
  }
}

onMounted(reload)
</script>
