# 非遗传承协作台

传承人、保护单位和文旅主管协同登记非遗项目、跟踪传承活动、组织展演评估并管理传习基地。

这是一个前后端分离的管理平台：前端 Vue 3 + Vite + TypeScript，后端 FastAPI（Python）。
两边各自独立启动，前端 dev server 已关掉自动打开页面，启动后按终端打印的地址手工打开。

## 目录结构

```text
.
├── frontend/                 Vue 3 + Vite + TypeScript 前端
│   ├── src/views/WorkbenchView.vue|tsx  全部模块共享工作台
│   ├── src/data/modules.ts              18个业务模块配置
│   ├── src/api/              统一请求封装
│   └── vite.config.ts        dev server 配置（open: false）
├── backend/                  FastAPI（Python） 后端
│   ├── app/routers/resource.py  通用查询/导出/登记/动作接口
│   ├── app/services/<key>.py    每个模块独立领域逻辑
│   ├── app/services/base.py     共享服务骨架
│   └── app/store.py          内存数据仓库与示例数据
├── .gitignore
└── docker-compose.yml
```

## 启动

### 后端

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh
```

健康检查：`curl http://127.0.0.1:8000/api/health`

### 前端

```bash
cd frontend
npm ci
npm run dev
```

前端默认监听 `http://127.0.0.1:5173/`，dev server 不会自动打开浏览器，
需要自己访问。`/api` 由 vite 代理到后端 `http://127.0.0.1:8000`。

## 业务模块

| 模块 | 目录 | 业务对象 | 主要字段 |
| --- | --- | --- | --- |
| 项目登记 | `item_registry` | 非遗项目 | 项目名称、所属类别、保护级别 |
| 传承人管理 | `inheritor` | 传承人 | 姓名、传承项目、认定级别 |
| 传习活动 | `teaching_activity` | 活动记录 | 活动主题、主讲传承人、参训人数 |
| 展演组织 | `exhibition` | 展演计划 | 展演名称、参展项目、举办日期 |
| 传承评估 | `evaluation` | 评估记录 | 评估对象、草稿编号、关联传承人ID、评估指标、评估得分 |
| 历史核验申诉 | `evaluation_appeal` | 历史核验申诉 | 申诉编号、草稿编号、原评估对象、用途性质、核验意见 |
| 技艺建档 | `skill_archive` | 建档记录 | 技艺名称、所属项目、记录形式 |
| 传习基地 | `workshop` | 基地 | 基地名称、依托单位、传习项目 |
| 扶持申报 | `grant_apply` | 申报单 | 申报项目、申报主体、申请金额 |
| 突发应对 | `event_emergency` | 应对记录 | 涉及项目、突发事件、发生时间 |
| 宣传报道 | `media_coverage` | 报道记录 | 报道主题、媒体名称、报道类型 |
| 交流访问 | `exchange_visit` | 访问记录 | 来访单位、交流主题、来访日期 |
| 文创开发 | `product_dev` | 文创产品 | 产品名称、设计来源、开发单位 |
| 学术研究 | `research` | 研究成果 | 研究课题、研究对象、研究人员 |
| 数字化采集 | `digitization` | 采集单 | 采集对象、数据类型、采集设备 |
| 民俗节庆 | `festival` | 节庆记录 | 节庆名称、举办地区、举办时段 |
| 青年培养 | `young_talent` | 学员 | 学员姓名、学习项目、指导教师 |
| 保护区域 | `site_protection` | 区域记录 | 区域名称、覆盖村寨、核心技艺 |
| 国际合作 | `internation` | 合作记录 | 合作方、合作主题、合作形式 |
| 社会捐赠 | `donation` | 捐赠记录 | 捐赠方、捐赠内容、评估价值 |
| 巡查记录 | `patrol_log` | 巡查记录 | 巡查区域、巡查项目、巡查日期 |

## 约定

- 全部模块共享`frontend/src/views/WorkbenchView.vue|tsx`和一套资源路由。
- 每个模块仍保留独立`backend/app/services/<模块>.py`；纯前端保留
  `frontend/src/domain/<模块>.ts`，用于承载真实业务差异。
- 列表接口统一返回 `{ items, total, page, size }`，动作接口统一返回 `{ ok, message }`。
- 状态流转只允许在 `app/services` 里改，路由层不做业务判断。

## 传承评估：同名传承人隔离与历史核验

评估对象不再手工填写，办理流程如下：

1. **检索定位**：在传承评估登记弹窗按「传承项目 + 认定级别」（可叠加姓名）调用
   `GET /api/evaluation/subjects` 从传承人管理检索，同名人员按档案 ID 区分后单选确认。
   登记时固化 `关联传承人ID`、`关联传承项目` 与评估对象快照，并生成不可重复的
   `草稿编号`（草稿号，前缀 `PG`）。
2. **签认只作用于本次选中的档案**：签认联动（`eval-to-inheritor`）按关联 ID 精确定位，
   同名人员互不影响；关联对象已退出时草稿禁签、禁改挂，也不能为退出人员新建评估。
3. **草稿可重开核对**：`GET /api/evaluation/with-subjects` 附带关联对象当前在册/退出状态，
   重开草稿仍可查到原得分、所学项目和当时关联对象。
4. **历史核验申诉**（`evaluation_appeal`，申诉号前缀 `SS`）：凭草稿号发起，
   原对象与用途（仅「历史核验」）按草稿快照固化。草稿未取得正式复核资格的，
   必须先 `登记核对`（原对象与用途核对）；已受理的申诉可 `登记核验意见` 当场记录意见。
   申诉全程不回写传承人状态，不能用于恢复退出人员的认定。


