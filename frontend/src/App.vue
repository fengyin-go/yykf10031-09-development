<template>
  <div class="app-shell">
    <aside class="app-side">
      <h1 class="app-title">非遗传承协作台</h1>
      <nav class="nav-list">
        <RouterLink v-for="item in navItems" :key="item.path" :to="item.path" class="nav-item">
          {{ item.label }}
        </RouterLink>
      </nav>
    </aside>
    <main class="app-main">
      <header class="app-head">
        <span class="head-desc">传承人、保护单位和文旅主管协同登记非遗项目、跟踪传承活动、组织展演评估并管理传习基地。</span>
        <span class="head-user">当前值班：应用开发组</span>
      </header>
      <RouterView />
    </main>
  </div>
</template>

<script setup lang="ts">
const navItems = [{ label: "运营概览", path: "/" }, { label: "项目登记", path: "/item_registry" }, { label: "传承人管理", path: "/inheritor" }, { label: "传习活动", path: "/teaching_activity" }, { label: "展演组织", path: "/exhibition" }, { label: "传承评估", path: "/evaluation" }, { label: "历史核验申诉", path: "/evaluation_appeal" }, { label: "技艺建档", path: "/skill_archive" }, { label: "传习基地", path: "/workshop" }, { label: "扶持申报", path: "/grant_apply" }, { label: "突发应对", path: "/event_emergency" }, { label: "宣传报道", path: "/media_coverage" }, { label: "交流访问", path: "/exchange_visit" }, { label: "文创开发", path: "/product_dev" }, { label: "学术研究", path: "/research" }, { label: "数字化采集", path: "/digitization" }, { label: "民俗节庆", path: "/festival" }, { label: "青年培养", path: "/young_talent" }, { label: "保护区域", path: "/site_protection" }, { label: "国际合作", path: "/internation" }, { label: "社会捐赠", path: "/donation" }, { label: "巡查记录", path: "/patrol_log" }]
</script>
