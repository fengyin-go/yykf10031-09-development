"""传承评估领域服务。

业务要点（同名传承人隔离）：
- 评估对象不再手工填写，而是从「传承人管理」按传承项目/认定级别检索后选定，
  登记时固化 关联传承人ID、关联传承项目 与当时的评估对象快照，签认只作用于该 ID。
- 每条评估登记自动生成不可重复的草稿编号（草稿号），草稿重开时仍可查到原得分、
  所学项目和当时关联对象；草稿不得改挂到其他同名人员。
- 关联传承人已在传承人管理办理退出的，草稿禁止签认，只能转历史核验申诉流程。
"""
from __future__ import annotations

import datetime
from typing import Any

from app.services.base import BaseModuleService, BusinessError
from app.store import store


class EvaluationService(BaseModuleService):
    MODULE = "evaluation"
    ENTITY = "评估记录"
    OPERATION_TERM = "签认结论"
    # 关联传承人ID 为内部定位字段，随记录持久化但不在前端表单中手工编辑。
    LIST_FIELDS = [
        "评估对象", "评估指标", "评估得分", "评估结论", "评估日期", "评估人员",
        "整改要求", "备注说明", "草稿编号", "关联传承项目", "关联传承人ID",
    ]
    REQUIRED_FIELDS = ["评估指标", "评估得分", "关联传承人ID"]
    STATUS_ORDER = ["草稿", "待签认", "已签认", "已整改"]
    ACTION_RULES = {"签认结论": "已签认", "申诉反馈": "待签认", "提交整改": "已整改"}
    NEGATIVE_ACTIONS = []

    # ── 评估对象检索：从传承人管理筛选同名人员 ─────────────────────

    def search_subjects(
        self,
        *,
        project: str | None = None,
        level: str | None = None,
        name: str | None = None,
    ) -> list[dict[str, Any]]:
        """按传承项目、认定级别、姓名在传承人管理中检索可选评估对象。

        已退出人员照常返回（带当前状态），由登记环节拦截，避免误以为查无此人。
        """
        rows = store.rows("inheritor")
        result: list[dict[str, Any]] = []
        for row in rows:
            if project and project.casefold() not in str(row.get("传承项目", "")).casefold():
                continue
            if level and level.casefold() not in str(row.get("认定级别", "")).casefold():
                continue
            if name and name.casefold() not in str(row.get("姓名", "")).casefold():
                continue
            result.append(row)
        return result

    def get_subject(self, entry: dict[str, Any]) -> dict[str, Any] | None:
        """返回评估记录当前关联的传承人档案（按 ID 精确定位，不做同名兜底）。"""
        subject_id = entry.get("关联传承人ID")
        if subject_id in (None, ""):
            return None
        return store.find("inheritor", int(subject_id))

    def list_with_subject_status(self) -> list[dict[str, Any]]:
        """列表附带关联对象当前传承状态，便于核对「在册/已退出」。"""
        enriched: list[dict[str, Any]] = []
        for row in store.rows(self.MODULE):
            item = dict(row)
            subject = self.get_subject(row)
            if subject is None:
                item["_subject_status"] = "未关联在册档案"
                item["_subject_name"] = ""
            else:
                item["_subject_status"] = str(subject.get("status", ""))
                item["_subject_name"] = str(subject.get("姓名", ""))
            enriched.append(item)
        return enriched

    # ── 登记：固化关联对象与草稿编号 ─────────────────────────────

    def create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        missing = [
            field for field in self.REQUIRED_FIELDS
            if not str(values.get(field) or "").strip()
        ]
        if missing:
            return None, missing

        try:
            subject_id = int(values["关联传承人ID"])
        except (TypeError, ValueError):
            raise BusinessError("关联传承人ID无效，请从传承人检索结果中选定评估对象")

        subject = store.find("inheritor", subject_id)
        if subject is None:
            raise BusinessError("所选传承人档案不存在，请重新从传承人管理检索选定")
        if subject.get("status") == "已退出":
            raise BusinessError(
                f"传承人「{subject.get('姓名')}」（{subject.get('传承项目')}）已退出在册管理，"
                "不能新建或签认评估；如需核查旧档案请走历史核验申诉"
            )

        rows = store.rows(self.MODULE)
        new_id = max((int(row.get("id", 0)) for row in rows), default=0) + 1
        draft_no = self._next_draft_no(rows, new_id)
        snapshot_label = (
            f"{subject.get('姓名', '')}"
            f"（{subject.get('传承项目', '')}{subject.get('认定级别', '')}传承人）"
        )

        entry: dict[str, Any] = {"id": new_id}
        entry.update({field: values.get(field) for field in self.LIST_FIELDS})
        # 评估对象与关联项目以选定档案为准，忽略前端传入的同名文本，防止串档。
        entry["评估对象"] = snapshot_label
        entry["关联传承项目"] = subject.get("传承项目", "")
        entry["关联传承人ID"] = subject_id
        entry["草稿编号"] = draft_no
        entry["status"] = self.STATUS_ORDER[0]
        entry["pending"] = True
        entry["abnormal"] = False
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        entry["办理历史"] = [
            f"[{stamp}] 登记评估草稿（草稿号 {draft_no}，关联传承人ID={subject_id}，"
            f"项目={subject.get('传承项目', '')}）"
        ]
        rows.append(entry)
        return entry, []

    @staticmethod
    def _next_draft_no(rows: list[dict[str, Any]], new_id: int) -> str:
        today = datetime.date.today().strftime("%Y%m%d")
        prefix = f"PG{today}"
        same_day = [
            int(str(row.get("草稿编号", "")).replace(prefix, ""))
            for row in rows
            if str(row.get("草稿编号", "")).startswith(prefix)
            and str(row.get("草稿编号", "")).replace(prefix, "").isdigit()
        ]
        seq = max(same_day, default=0) + 1
        return f"{prefix}{seq:03d}"

    # ── 动作：退出人员禁签，办理全程留痕 ─────────────────────────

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

        if action == "签认结论":
            subject = self.get_subject(entry)
            if subject is not None and subject.get("status") == "已退出":
                return (
                    None,
                    f"草稿号 {entry.get('草稿编号')} 关联的传承人"
                    f"「{subject.get('姓名')}（{subject.get('传承项目')}）」已退出，"
                    "草稿不能签认，也不得改挂其他同名人员；请办理历史核验申诉",
                )

        result_entry, message = super().run_action(entry_id, action, remark)
        if result_entry is not None:
            self.append_history(result_entry, action, remark)
        return result_entry, message
