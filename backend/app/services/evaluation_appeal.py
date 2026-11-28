"""历史核验申诉领域服务。

适用于评估对象已退出、评估草稿无法继续签认的历史核查场景：
- 凭「草稿号」发起，登记时核对原评估对象与用途（仅作历史核验），快照固化，
  申诉全程不修改任何传承人档案，更不能用来恢复退出人员的当前认定。
- 草稿尚未取得正式复核资格的，必须先办理「原对象与用途核对」；已受理的申诉
  可以当场登记核验意见。
"""
from __future__ import annotations

import datetime
from typing import Any

from app.services.base import BaseModuleService, BusinessError
from app.store import store

# 历史核验是本模块唯一允许的用途，不允许借申诉恢复认定或挪作他用。
HISTORY_PURPOSE = "历史核验"


class EvaluationAppealService(BaseModuleService):
    MODULE = "evaluation_appeal"
    ENTITY = "历史核验申诉"
    OPERATION_TERM = "历史核验"
    LIST_FIELDS = [
        "申诉编号", "草稿编号", "原评估对象", "关联传承项目", "关联传承人ID",
        "用途性质", "核验意见", "受理状态", "备注说明",
    ]
    REQUIRED_FIELDS = ["草稿编号", "核验意见"]
    STATUS_ORDER = ["待核对", "已受理", "已核验", "已归档"]
    # 状态流转只在本模块内闭环，任何动作都不会回写传承人状态。
    ACTION_RULES = {
        "登记核对": "已受理",
        "登记核验意见": "已核验",
        "归档备查": "已归档",
    }
    NEGATIVE_ACTIONS = []

    def create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        missing = [
            field for field in self.REQUIRED_FIELDS
            if not str(values.get(field) or "").strip()
        ]
        if missing:
            return None, missing

        draft_no = str(values["草稿编号"]).strip()
        evaluation = self._find_draft(draft_no)
        if evaluation is None:
            raise BusinessError(
                f"草稿号 {draft_no} 不存在或不属于传承评估草稿，无法凭号核对"
            )

        subject_id = evaluation.get("关联传承人ID")
        subject = (
            store.find("inheritor", int(subject_id))
            if subject_id not in (None, "") else None
        )

        rows = store.rows(self.MODULE)
        new_id = max((int(row.get("id", 0)) for row in rows), default=0) + 1
        appeal_no = self._next_appeal_no(rows, new_id)
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

        entry: dict[str, Any] = {"id": new_id}
        entry.update({field: values.get(field) for field in self.LIST_FIELDS})
        # 以下字段一律取自原评估草稿快照，不接受前端改写，杜绝把申诉转给同名在册人员。
        entry["申诉编号"] = appeal_no
        entry["草稿编号"] = draft_no
        entry["原评估对象"] = evaluation.get("评估对象", "")
        entry["关联传承项目"] = evaluation.get("关联传承项目", "")
        entry["关联传承人ID"] = subject_id
        entry["用途性质"] = HISTORY_PURPOSE
        entry["受理状态"] = "待复核资格确认" if evaluation.get("status") in ("草稿", "待签认") else "已具备复核资格"
        entry["status"] = self.STATUS_ORDER[0]
        entry["pending"] = True
        entry["abnormal"] = False
        subject_state = subject.get("status", "未知") if subject else "档案未关联"
        entry["办理历史"] = [
            f"[{stamp}] 凭草稿号 {draft_no} 发起申诉（编号 {appeal_no}），"
            f"原对象={evaluation.get('评估对象', '')}，用途={HISTORY_PURPOSE}，"
            f"对象当前状态={subject_state}；仅作历史核验，不恢复认定",
        ]
        rows.append(entry)
        return entry, []

    def run_action(
        self,
        entry_id: int,
        action: str,
        remark: str | None = None,
    ) -> tuple[dict[str, Any] | None, str]:
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action not in self.ACTION_RULES:
            return None, f"动作「{action}」不属于{self.MODULE}可执行范围"

        if action == "登记核验意见":
            # 未取得正式复核资格（仍处于待核对）的申诉，必须先凭草稿号完成原对象与用途核对。
            if entry.get("status") == "待核对":
                return (
                    None,
                    f"申诉 {entry.get('申诉编号')} 尚未取得正式复核资格，"
                    f"请先凭草稿号 {entry.get('草稿编号')} 办理「登记核对」（原对象与用途核对）",
                )
            if not (remark and str(remark).strip()):
                return None, "登记核验意见时必须当场填写核验意见"
            entry["核验意见"] = str(remark).strip()

        if action == "登记核对":
            if not (remark and str(remark).strip()):
                return None, "办理原对象与用途核对时必须填写核对意见"
            entry["受理状态"] = "已受理（历史核验专用，不恢复认定）"

        result_entry, message = super().run_action(entry_id, action, remark)
        if result_entry is not None:
            self.append_history(result_entry, action, remark)
        return result_entry, message

    # ── 辅助 ─────────────────────────────────────────────────────

    @staticmethod
    def _find_draft(draft_no: str) -> dict[str, Any] | None:
        for row in store.rows("evaluation"):
            if str(row.get("草稿编号", "")).strip() == draft_no:
                return row
        return None

    @staticmethod
    def _next_appeal_no(rows: list[dict[str, Any]], new_id: int) -> str:
        today = datetime.date.today().strftime("%Y%m%d")
        prefix = f"SS{today}"
        same_day = [
            int(str(row.get("申诉编号", "")).replace(prefix, ""))
            for row in rows
            if str(row.get("申诉编号", "")).startswith(prefix)
            and str(row.get("申诉编号", "")).replace(prefix, "").isdigit()
        ]
        seq = max(same_day, default=0) + 1
        return f"{prefix}{seq:03d}"
