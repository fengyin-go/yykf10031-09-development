<template>
  <section class="page">
    <header class="page-head">
      <div>
        <h2>运营概览</h2>
        <p class="page-desc">汇总各业务模块的关键指标，先看总量再看异常。</p>
      </div>
    </header>
    <div class="stat-row">
      <article v-for="card in cards" :key="card.label" class="stat-card">
        <span class="stat-label">{{ card.label }}</span>
        <strong class="stat-value">{{ card.value }}</strong>
      </article>
    </div>
    <table class="data-table">
      <thead>
        <tr><th>业务模块</th><th>今日新增</th><th>待处理</th><th>异常量</th></tr>
      </thead>
      <tbody>
        <tr v-for="row in moduleRows" :key="row.name">
          <td>{{ row.name }}</td>
          <td>{{ row.created }}</td>
          <td>{{ row.pending }}</td>
          <td>{{ row.abnormal }}</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { fetchJson } from '@/api/client'

type Overview = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}

const cards = ref<Overview['cards']>([])
const moduleRows = ref<Overview['modules']>([])

onMounted(async () => {
  try {
    const payload = await fetchJson<Overview>('/api/overview')
    cards.value = payload.cards
    moduleRows.value = payload.modules
  } catch {
    cards.value = [{"label": "业务模块", "value": 0}, {"label": "今日新增", "value": 0}]
    moduleRows.value = [{"name": "项目登记", "created": 0, "pending": 0, "abnormal": 0}, {"name": "传承人管理", "created": 0, "pending": 0, "abnormal": 0}, {"name": "传习活动", "created": 0, "pending": 0, "abnormal": 0}, {"name": "展演组织", "created": 0, "pending": 0, "abnormal": 0}, {"name": "传承评估", "created": 0, "pending": 0, "abnormal": 0}, {"name": "历史核验申诉", "created": 0, "pending": 0, "abnormal": 0}, {"name": "技艺建档", "created": 0, "pending": 0, "abnormal": 0}, {"name": "传习基地", "created": 0, "pending": 0, "abnormal": 0}, {"name": "扶持申报", "created": 0, "pending": 0, "abnormal": 0}, {"name": "突发应对", "created": 0, "pending": 0, "abnormal": 0}, {"name": "宣传报道", "created": 0, "pending": 0, "abnormal": 0}, {"name": "交流访问", "created": 0, "pending": 0, "abnormal": 0}, {"name": "文创开发", "created": 0, "pending": 0, "abnormal": 0}, {"name": "学术研究", "created": 0, "pending": 0, "abnormal": 0}, {"name": "数字化采集", "created": 0, "pending": 0, "abnormal": 0}, {"name": "民俗节庆", "created": 0, "pending": 0, "abnormal": 0}, {"name": "青年培养", "created": 0, "pending": 0, "abnormal": 0}, {"name": "保护区域", "created": 0, "pending": 0, "abnormal": 0}, {"name": "国际合作", "created": 0, "pending": 0, "abnormal": 0}, {"name": "社会捐赠", "created": 0, "pending": 0, "abnormal": 0}, {"name": "巡查记录", "created": 0, "pending": 0, "abnormal": 0}]
  }
})
</script>
