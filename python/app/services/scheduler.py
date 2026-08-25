from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import uuid

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import record_task
from app.models.database import Node, NodeTier
from app.models.schemas import TaskSubmission
from app.services.discovery import NodeRegistry

logger = structlog.get_logger(__name__)


@dataclass
class Candidate:
    node_id: str
    tier: int
    reputation: float
    bandwidth_mbps: float
    distance_score: float
    affinity_score: float
    total_score: float
    ram_mb: int
    gpu_available: bool
    region: str


class SchedulingError(Exception):
    pass


class IntelligentScheduler:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def select(self, task: TaskSubmission) -> Candidate | None:
        candidates_query = select(Node).where(Node.is_online.is_(True))
        if task.required_tier:
            candidates_query = candidates_query.where(Node.tier >= NodeTier(task.required_tier))
        if task.workload_type == "gpu":
            candidates_query = candidates_query.where(Node.gpu_available.is_(True))
        if task.preferred_regions:
            candidates_query = candidates_query.where(Node.region.in_(task.preferred_regions))

        result = await self.db.execute(candidates_query)
        nodes: Sequence[Node] = result.scalars().all()
        if not nodes:
            return None

        ranked: list[Candidate] = []
        for node in nodes:
            if node.reputation_score < 0:
                continue
            rep_score = node.reputation_score / 100.0 * 0.4
            latency_score = self._latency_to_score(node.latency_p95_ms or 5000) * 0.3
            resource_score = self._resource_affinity(node, task) * 0.2
            price_score = 0.05
            total = rep_score + latency_score + resource_score + price_score
            stored_tier = node.tier.value if isinstance(node.tier, NodeTier) else node.tier
            ranked.append(
                Candidate(
                    node_id=node.node_id,
                    tier=int(stored_tier),
                    reputation=node.reputation_score,
                    bandwidth_mbps=node.bandwidth_mbps,
                    distance_score=latency_score,
                    affinity_score=resource_score,
                    total_score=total,
                    ram_mb=node.ram_mb,
                    gpu_available=node.gpu_available,
                    region=node.region,
                )
            )

        ranked.sort(key=lambda candidate: candidate.total_score, reverse=True)
        return ranked[0] if ranked else None

    @staticmethod
    def _latency_to_score(latency_ms: float) -> float:
        return max(0.0, 1.0 - (latency_ms / 5000.0))

    @staticmethod
    def _resource_affinity(node: Node, task: TaskSubmission) -> float:
        requirements = task.compute_requirements
        cpu_score = min(1.0, node.cpu_vcpu / max(1, requirements.get("cpu_vcpu", 1)))
        memory_score = min(1.0, node.ram_mb / max(1, requirements.get("ram_mb", 512)))
        disk_score = min(1.0, node.disk_gb / max(1, requirements.get("disk_gb", 1)))
        return (cpu_score + memory_score + disk_score) / 3.0


class Orchestrator:
    def __init__(self, db: AsyncSession, registry: NodeRegistry) -> None:
        self.db = db
        self.registry = registry
        self.scheduler = IntelligentScheduler(db)

    async def submit_task(self, task: TaskSubmission) -> str:
        candidate = await self.scheduler.select(task)
        if candidate is None:
            raise SchedulingError("No suitable online node available")

        task_id = f"task-{task.app_type[:4]}-{uuid.uuid4().hex[:8]}"
        await record_task(app_type=task.app_type, tier=candidate.tier, status="queued")
        logger.info("task_submitted", task_id=task_id, node=candidate.node_id, app=task.app_type)
        return task_id
