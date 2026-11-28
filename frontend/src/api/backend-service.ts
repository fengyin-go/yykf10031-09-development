import { request } from './client'
import { moduleMeta } from '@/data/modules'
import type { ActionResult, EntryRow, OverviewResult, PageResult } from '@/data/types'

export { moduleMeta }

export async function listEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<PageResult> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}?${query}`)
  if (!response.ok) throw new Error('业务数据读取失败')
  return await response.json()
}

export async function createEntry(
  key: string,
  values: Record<string, string>,
): Promise<ActionResult> {
  const response = await request(`/api/${key}`, {
    method: 'POST',
    body: JSON.stringify({ values }),
  })
  return await response.json()
}

export async function runAction(
  key: string,
  id: number,
  action: string,
  remark?: string,
): Promise<ActionResult> {
  const response = await request(`/api/${key}/${id}/actions`, {
    method: 'POST',
    body: JSON.stringify({ action, remark }),
  })
  return await response.json()
}

/** 传承评估：从传承人管理按传承项目、认定级别、姓名检索候选评估对象。 */
export async function searchEvaluationSubjects(
  filters: { project?: string; level?: string; name?: string },
): Promise<{ items: EntryRow[]; total: number }> {
  const params = new URLSearchParams()
  if (filters.project) params.set('project', filters.project)
  if (filters.level) params.set('level', filters.level)
  if (filters.name) params.set('name', filters.name)
  const response = await request(`/api/evaluation/subjects?${params.toString()}`)
  if (!response.ok) throw new Error('评估对象检索失败')
  return await response.json()
}

/** 传承评估：列表附带关联传承人当前在册/退出状态。 */
export async function listEvaluationsWithSubjects(): Promise<{
  items: (EntryRow & { _subject_status: string; _subject_name: string })[]
  total: number
}> {
  const response = await request('/api/evaluation/with-subjects')
  if (!response.ok) throw new Error('关联状态读取失败')
  return await response.json()
}

export async function downloadEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<void> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}/export?${query}`)
  if (!response.ok) throw new Error('业务数据导出失败')
  const url = URL.createObjectURL(await response.blob())
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${key}.csv`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

export async function loadOverview(): Promise<OverviewResult> {
  const response = await request('/api/overview')
  if (!response.ok) throw new Error('运营概览读取失败')
  return await response.json()
}
