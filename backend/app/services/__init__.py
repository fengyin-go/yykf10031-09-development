"""领域服务注册表：通用资源路由按模块 key 分派到独立业务服务。

导入 data_flow 会自动触发跨模块钩子注册。
"""
from __future__ import annotations

from app.services.base import BaseModuleService
from app.services import data_flow  # noqa: F401  触发跨模块钩子注册
from app.services.item_registry import ItemRegistryService
from app.services.inheritor import InheritorService
from app.services.teaching_activity import TeachingActivityService
from app.services.exhibition import ExhibitionService
from app.services.evaluation import EvaluationService
from app.services.evaluation_appeal import EvaluationAppealService
from app.services.skill_archive import SkillArchiveService
from app.services.workshop import WorkshopService
from app.services.grant_apply import GrantApplyService
from app.services.event_emergency import EventEmergencyService
from app.services.media_coverage import MediaCoverageService
from app.services.exchange_visit import ExchangeVisitService
from app.services.product_dev import ProductDevService
from app.services.research import ResearchService
from app.services.digitization import DigitizationService
from app.services.festival import FestivalService
from app.services.young_talent import YoungTalentService
from app.services.site_protection import SiteProtectionService
from app.services.internation import InternationService
from app.services.donation import DonationService
from app.services.patrol_log import PatrolLogService

SERVICES: dict[str, BaseModuleService] = {
    "item_registry": ItemRegistryService(),
    "inheritor": InheritorService(),
    "teaching_activity": TeachingActivityService(),
    "exhibition": ExhibitionService(),
    "evaluation": EvaluationService(),
    "evaluation_appeal": EvaluationAppealService(),
    "skill_archive": SkillArchiveService(),
    "workshop": WorkshopService(),
    "grant_apply": GrantApplyService(),
    "event_emergency": EventEmergencyService(),
    "media_coverage": MediaCoverageService(),
    "exchange_visit": ExchangeVisitService(),
    "product_dev": ProductDevService(),
    "research": ResearchService(),
    "digitization": DigitizationService(),
    "festival": FestivalService(),
    "young_talent": YoungTalentService(),
    "site_protection": SiteProtectionService(),
    "internation": InternationService(),
    "donation": DonationService(),
    "patrol_log": PatrolLogService(),
}


def service_for(module: str) -> BaseModuleService | None:
    return SERVICES.get(module)
