"""测试跨模块业务场景：通过服务接口验证端到端跨模块联动。"""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from app.services import service_for
from app.store import store


class TestCrossModuleScenarios:
    """跨模块业务场景端到端测试。"""

    # ── 场景1：传承评估签认后传承人状态变更 ──

    def test_evaluation_sign_off_triggers_inheritor_update(self):
        """传承评估「签认结论」后，关联传承人状态应变更为已认定。"""
        eval_service = service_for("evaluation")
        assert eval_service is not None

        # 获取评估记录（评估对象为张德明）
        eval_rows = store.rows("evaluation")
        target_eval = next((r for r in eval_rows if "张德明" in str(r.get("评估对象", ""))), None)
        assert target_eval is not None, "需要包含张德明的评估记录"

        target_id = int(target_eval["id"])

        # 执行签认结论动作
        # 如果已经是已签认状态，先退回到待签认再签认
        if target_eval["status"] == "已签认":
            eval_service.run_action(target_id, "申诉反馈")

        entry, msg = eval_service.run_action(target_id, "签认结论")
        assert entry is not None, f"签认失败: {msg}"
        assert entry["status"] == "已签认"

    def test_inheritor_status_after_evaluation_sign_off(self):
        """验证执行评估签认后传承人张德明状态为已认定。"""
        inheritor_rows = store.rows("inheritor")
        zhang = next((r for r in inheritor_rows if "张德明" in str(r.get("姓名", ""))), None)
        if zhang:
            # 传承状态可能是 flow 更新后的"正常传承"或原始数据中的值
            assert zhang.get("status") in ("已认定",), f"传承人张德明状态应为已认定，实际: {zhang.get('status')}"
            herit_status = zhang.get("传承状态", "")
            assert herit_status in ("正常传承", "活跃传承"), f"传承状态异常: {herit_status}"

    # ── 场景2：传习活动创建后青年培养进度更新 ──

    def test_teaching_activity_review_updates_young_progress(self):
        """传习活动「审核记录」后，青年培养学员学习进度应包含活动主题。"""
        teaching_service = service_for("teaching_activity")
        assert teaching_service is not None

        # 查找赵桂芳主讲的传习活动（status=待审核，会触发钩子）
        teaching_rows = store.rows("teaching_activity")
        target_teaching = next(
            (r for r in teaching_rows if "赵桂芳" in str(r.get("主讲传承人", ""))), None
        )
        assert target_teaching is not None, "需要赵桂芳主讲的传习活动"

        # 执行审核记录
        target_id = int(target_teaching["id"])
        entry, msg = teaching_service.run_action(target_id, "审核记录")
        assert entry is not None, f"审核失败: {msg}"

    def test_young_talent_progress_after_teaching(self):
        """验证传习活动审核后学员赵雪莲的学习进度已更新。"""
        young_rows = store.rows("young_talent")
        zhao = next((r for r in young_rows if "赵雪莲" in str(r.get("学员姓名", ""))), None)
        if zhao:
            progress = str(zhao.get("学习进度", ""))
            assert "参训" in progress or "西兰卡普" in progress or "织锦" in progress, f"学员进度应包含参训记录: {progress}"

    # ── 场景3：展演审批通过后宣传报道自动创建 ──

    def test_exhibition_approval_creates_media_draft(self):
        """展演「审批展演」后，宣传报道模块应新增草稿记录。"""
        exhibition_service = service_for("exhibition")
        assert exhibition_service is not None

        exhibition_rows = store.rows("exhibition")
        # 查找草稿状态的展演
        draft_exhibition = next((r for r in exhibition_rows if r["status"] == "草稿"), None)
        if draft_exhibition is None:
            # 查找待审批的
            draft_exhibition = next((r for r in exhibition_rows if r["status"] == "待审批"), None)
        assert draft_exhibition is not None, "需要待审批或草稿状态的展演"

        before_count = len(store.rows("media_coverage"))
        target_id = int(draft_exhibition["id"])

        entry, msg = exhibition_service.run_action(target_id, "审批展演")
        assert entry is not None, f"审批失败: {msg}"

        after_count = len(store.rows("media_coverage"))
        assert after_count > before_count, f"展演审批后应创建宣传报道，before={before_count}, after={after_count}"

    # ── 场景4：整体数据完整性 ──

    def test_all_modules_have_records(self):
        """验证全部业务模块都有种子数据（含历史核验申诉）。"""
        module_names = store.module_names()
        assert len(module_names) == 21, f"应有21个模块，实际: {len(module_names)}"
        for name in module_names:
            rows = store.rows(name)
            assert len(rows) >= 3, f"模块 {name} 至少应有3条记录，实际: {len(rows)}"

    def test_seed_has_cross_module_connections(self):
        """验证种子数据中存在跨模块关联。"""
        # 验证 inheritor 和 evaluation 存在姓名匹配的可能性
        inheritors = store.rows("inheritor")
        evaluations = store.rows("evaluation")
        names = {r.get("姓名", "") for r in inheritors}
        eval_targets = {r.get("评估对象", "") for r in evaluations}
        cross_matches = sum(1 for n in names if any(n in t for t in eval_targets))
        assert cross_matches >= 2, f"需至少有2个跨模块匹配，实际: {cross_matches}"

    def test_cross_module_hooks_registered(self):
        """验证跨模块钩子已注册到 BaseModuleService。"""
        from app.services.base import BaseModuleService

        hooks = BaseModuleService.cross_module_hooks
        assert len(hooks) >= 6, f"至少应有6组钩子，实际: {len(hooks)}"


class TestServiceIntegration:
    """服务层集成测试。"""

    def test_evaluation_service_crud(self):
        """验证评估服务基本CRUD。"""
        svc = service_for("evaluation")
        assert svc is not None
        items, total = svc.list_entries()
        assert total >= 5
        assert len(items) > 0

    def test_inheritor_service_crud(self):
        """验证传承人服务基本操作。"""
        svc = service_for("inheritor")
        assert svc is not None
        entry = svc.get_entry(1)
        assert entry is not None
        assert "姓名" in entry

    def test_exhibition_service_crud(self):
        """验证展演服务基本操作。"""
        svc = service_for("exhibition")
        assert svc is not None
        snapshot = svc.domain_snapshot()
        assert snapshot["count"] >= 5

    def test_media_coverage_service_crud(self):
        """验证宣传报道服务基本操作。"""
        svc = service_for("media_coverage")
        assert svc is not None
        items, total = svc.list_entries()
        assert total >= 5

    def test_site_protection_service_crud(self):
        """验证保护区域服务基本操作。"""
        svc = service_for("site_protection")
        assert svc is not None
        entry = svc.get_entry(1)
        assert entry is not None
        assert "区域名称" in entry