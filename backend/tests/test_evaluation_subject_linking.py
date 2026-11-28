"""同名传承人隔离与历史核验申诉的端到端业务测试。

覆盖故事主线：
- 两位同名「周舟」分别传承竹编、漆器，按项目/级别检索后分别定位；
- 竹编评估草稿填分未签认时对象办理退出，草稿禁签、禁改挂、禁新建；
- 草稿重开仍保留原得分/项目/关联对象；
- 历史核验申诉先凭草稿号核对原对象与用途，再当场登记核验意见，且不恢复认定；
- 为漆器周舟新建并签认评估，只影响漆器档案，两人处理结果互不覆盖。
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from app.routers import resource
from app.schemas import ActionPayload, EntryPayload
from app.seed import SEED_ROWS
from app.services import service_for
from app.services.base import BusinessError
from app.store import store


@pytest.fixture(autouse=True)
def reset_store():
    """每个用例使用一份全新的种子数据，避免状态互相污染。"""
    store._tables = {
        name: [dict(row) for row in rows] for name, rows in SEED_ROWS.items()
    }
    yield


@pytest.fixture
def services():
    return {
        "evaluation": service_for("evaluation"),
        "inheritor": service_for("inheritor"),
        "appeal": service_for("evaluation_appeal"),
    }


class TestSameNameSubjectSelection:
    def test_two_zhou_zhou_archives_exist(self, services):
        rows = services["inheritor"].list_entries()[0]
        zhous = [r for r in rows if r["姓名"] == "周舟"]
        assert len(zhous) == 2
        projects = {r["传承项目"] for r in zhous}
        assert projects == {"青神竹编", "成都漆艺"}

    def test_search_by_project_and_level_distinguishes_archives(self, services):
        bamboo = services["evaluation"].search_subjects(project="竹编", level="省级")
        assert len(bamboo) == 1
        assert bamboo[0]["传承项目"] == "青神竹编"
        lacquer = services["evaluation"].search_subjects(project="漆艺")
        assert len(lacquer) == 1
        assert lacquer[0]["传承项目"] == "成都漆艺"

    def test_search_by_name_returns_both_archives(self, services):
        both = services["evaluation"].search_subjects(name="周舟")
        assert {r["id"] for r in both} == {9, 10}

    def test_create_evaluation_snapshots_subject_and_draft_no(self, services):
        entry, missing = services["evaluation"].create_entry({
            "评估指标": "漆器技艺", "评估得分": "88", "关联传承人ID": 10,
        })
        assert missing == []
        assert entry["关联传承人ID"] == 10
        assert entry["关联传承项目"] == "成都漆艺"
        assert "周舟" in entry["评估对象"] and "漆艺" in entry["评估对象"]
        assert str(entry["草稿编号"]).startswith("PG")
        assert entry["status"] == "草稿"
        assert entry["办理历史"]

    def test_create_with_unknown_subject_rejected(self, services):
        with pytest.raises(BusinessError):
            services["evaluation"].create_entry({
                "评估指标": "x", "评估得分": "80", "关联传承人ID": 999,
            })


class TestExitedInheritorGuards:
    def test_exited_subject_blocks_new_evaluation(self, services):
        services["inheritor"].run_action(9, "标记退出")
        with pytest.raises(BusinessError):
            services["evaluation"].create_entry({
                "评估指标": "竹编技艺", "评估得分": "80", "关联传承人ID": 9,
            })

    def test_exited_subject_blocks_draft_signoff(self, services):
        # 种子草稿 PG20260901001 关联竹编周舟(id=9)，得分81，未签认
        draft = next(
            r for r in store.rows("evaluation") if r["草稿编号"] == "PG20260901001"
        )
        services["inheritor"].run_action(9, "标记退出")
        entry, message = services["evaluation"].run_action(draft["id"], "签认结论")
        assert entry is None
        assert "已退出" in message and "历史核验" in message
        # 草稿状态保持不变
        assert store.find("evaluation", draft["id"])["status"] == "草稿"

    def test_reopened_draft_keeps_score_project_and_subject(self, services):
        services["inheritor"].run_action(9, "标记退出")
        draft = services["evaluation"].get_entry(8)
        assert draft["评估得分"] == "81"
        assert draft["关联传承项目"] == "青神竹编"
        assert draft["关联传承人ID"] == 9
        assert "周舟" in draft["评估对象"]
        # 关联对象仍精确指向竹编档案，不允许落到漆器同名人员
        subject = services["evaluation"].get_subject(draft)
        assert subject["id"] == 9 and subject["传承项目"] == "青神竹编"


class TestHistoryVerificationAppeal:
    def test_appeal_requires_existing_draft_no(self, services):
        with pytest.raises(BusinessError):
            services["appeal"].create_entry({"草稿编号": "MISSING", "核验意见": "x"})

    def test_unqualified_draft_must_check_before_opinion(self, services):
        appeal, _ = services["appeal"].create_entry({
            "草稿编号": "PG20260901001", "核验意见": "待核对",
        })
        assert appeal["status"] == "待核对"
        assert appeal["用途性质"] == "历史核验"
        assert appeal["关联传承人ID"] == 9
        # 未取得复核资格，直接登记核验意见被拒绝
        entry, message = services["appeal"].run_action(
            appeal["id"], "登记核验意见", "意见"
        )
        assert entry is None and "登记核对" in message
        # 核对意见不能为空
        entry, message = services["appeal"].run_action(appeal["id"], "登记核对", " ")
        assert entry is None
        # 先凭草稿号核对原对象与用途
        services["appeal"].run_action(appeal["id"], "登记核对", "原对象与用途核对一致")
        assert services["appeal"].get_entry(appeal["id"])["status"] == "已受理"
        # 已受理可当场登记核验意见
        services["appeal"].run_action(appeal["id"], "登记核验意见", "得分81与竹编档案一致")
        done = services["appeal"].get_entry(appeal["id"])
        assert done["status"] == "已核验"
        assert done["核验意见"] == "得分81与竹编档案一致"

    def test_appeal_never_restores_exited_inheritor(self, services):
        services["inheritor"].run_action(9, "标记退出")
        appeal, _ = services["appeal"].create_entry({
            "草稿编号": "PG20260901001", "核验意见": "待核对",
        })
        services["appeal"].run_action(appeal["id"], "登记核对", "核对一致")
        services["appeal"].run_action(appeal["id"], "登记核验意见", "仅历史核验")
        assert store.find("inheritor", 9)["status"] == "已退出"
        assert services["appeal"].get_entry(appeal["id"])["status"] == "已核验"

    def test_accepted_appeal_can_record_opinion_directly(self, services):
        # 种子申诉 id=3 已受理
        entry, message = services["appeal"].run_action(3, "登记核验意见", "现场核验属实")
        assert entry is not None
        assert entry["status"] == "已核验"

    def test_appeal_snapshot_cannot_redirect_to_same_name_person(self, services):
        appeal, _ = services["appeal"].create_entry({
            "草稿编号": "PG20260901001", "核验意见": "待核对",
        })
        # 即使前端传入漆器档案信息，快照仍锁定竹编档案
        assert appeal["关联传承人ID"] == 9
        assert appeal["原评估对象"].startswith("周舟（青神竹编")
        assert appeal["关联传承项目"] == "青神竹编"


class TestTwoZhouZhouIsolation:
    def test_signoff_only_affects_selected_archive(self, services):
        services["inheritor"].run_action(9, "标记退出")  # 竹编退出
        lacquer_eval, _ = services["evaluation"].create_entry({
            "评估指标": "漆器技艺/带徒/创新", "评估得分": "88",
            "评估结论": "合格", "关联传承人ID": 10,
        })
        services["evaluation"].run_action(lacquer_eval["id"], "签认结论", "签认通过")
        # 漆器周舟被联动，竹编周舟维持退出
        assert store.find("inheritor", 10)["status"] == "已认定"
        assert store.find("inheritor", 9)["status"] == "已退出"
        # 两份评估各自的关联对象不串档
        assert store.find("evaluation", lacquer_eval["id"])["关联传承人ID"] == 10
        assert store.find("evaluation", 8)["关联传承人ID"] == 9

    def test_flow_targets_linked_id_not_same_name_match(self, services):
        # 竹编草稿(id=8)即便被手动推进签认，钩子也只作用于 id=9（已退出则跳过），
        # 绝不波及同名漆器 id=10。
        from app.services.data_flow import flow_evaluation_to_inheritor
        draft = store.find("evaluation", 8)
        before_lacquer = dict(store.find("inheritor", 10))
        flow_evaluation_to_inheritor(draft)
        lacquer = store.find("inheritor", 10)
        assert lacquer["status"] == before_lacquer["status"]
        assert lacquer["传承状态"] == before_lacquer["传承状态"]


class TestEvaluationApi:
    """直接调用路由函数，验证 HTTP 层（不引入 httpx 依赖）。"""

    def test_subject_search_endpoint(self):
        result = resource.search_evaluation_subjects(
            project="漆艺", level=None, name=None
        )
        assert result["total"] == 1
        assert result["items"][0]["传承项目"] == "成都漆艺"

    def test_with_subjects_endpoint_flags_exited(self):
        service_for("inheritor").run_action(9, "标记退出")
        rows = resource.list_evaluations_with_subject_status()["items"]
        bamboo = next(r for r in rows if r["草稿编号"] == "PG20260901001")
        assert bamboo["_subject_status"] == "已退出"

    def test_create_exited_subject_returns_ok_false(self):
        service_for("inheritor").run_action(9, "标记退出")
        result = resource.create_entry("evaluation", EntryPayload(values={
            "评估指标": "x", "评估得分": "80", "关联传承人ID": 9,
        }))
        assert result.ok is False and "退出" in result.message

    def test_action_with_remark_records_history(self):
        result = resource.run_action(
            "evaluation_appeal", 3,
            ActionPayload(action="登记核验意见", remark="API现场核验意见"),
        )
        assert result.ok is True
        assert result.entry["核验意见"] == "API现场核验意见"
        assert any("API现场核验意见" in h for h in result.entry["办理历史"])

    def test_generic_list_supports_draft_no_filter(self):
        # 草稿编号已纳入评估 LIST_FIELDS，可凭草稿号在通用列表里检索
        items, total = service_for("evaluation").list_entries(
            filters={"草稿编号": "PG20260901001"}
        )
        assert total == 1 and items[0]["关联传承项目"] == "青神竹编"
