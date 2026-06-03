"""
pod.py — Definição dos PODs com seus requisitos computacionais.
Cada POD possui requisitos de CPU (cores), RAM (GB), Disco (GB) e
uma sensibilidade à latência (0.0 a 1.0, onde 1.0 = muito sensível).
"""

import uuid
from dataclasses import dataclass, field
from enum import Enum


class PodStatus(Enum):
    PENDING   = "PENDING"
    RUNNING   = "RUNNING"
    FAILED    = "FAILED"


@dataclass
class Pod:
    name:              str
    cpu_request:       float   # cores
    ram_request:       float   # GB
    disk_request:      float   # GB
    latency_sensitive: float   # 0.0 (não sensível) → 1.0 (muito sensível)
    priority:          int     = 1       # 1 (baixa) → 3 (alta)
    status:            PodStatus = field(default=PodStatus.PENDING)
    assigned_worker:   str     = None
    pod_id:            str     = field(default_factory=lambda: str(uuid.uuid4())[:8])

    def __str__(self):
        return (
            f"Pod({self.name} | CPU:{self.cpu_request} | RAM:{self.ram_request}GB | "
            f"Disk:{self.disk_request}GB | Latency:{self.latency_sensitive:.1f} | "
            f"Prio:{self.priority} | Status:{self.status.value})"
        )


def create_pod_workload() -> list[Pod]:
    """
    Cria uma carga de trabalho com 18 PODs variados,
    simulando diferentes tipos de aplicações.
    """
    pods = [
        # ── Web / APIs leves ──────────────────────────────────────────────
        Pod("nginx-frontend-1",    cpu_request=0.5, ram_request=0.5, disk_request=2,  latency_sensitive=0.9, priority=2),
        Pod("nginx-frontend-2",    cpu_request=0.5, ram_request=0.5, disk_request=2,  latency_sensitive=0.9, priority=2),
        Pod("api-gateway",         cpu_request=1.0, ram_request=1.0, disk_request=5,  latency_sensitive=0.8, priority=3),
        Pod("auth-service",        cpu_request=0.5, ram_request=0.5, disk_request=1,  latency_sensitive=0.7, priority=3),

        # ── Bancos de dados ───────────────────────────────────────────────
        Pod("postgres-primary",    cpu_request=2.0, ram_request=4.0, disk_request=50, latency_sensitive=0.6, priority=3),
        Pod("postgres-replica",    cpu_request=1.5, ram_request=3.0, disk_request=50, latency_sensitive=0.5, priority=2),
        Pod("redis-cache",         cpu_request=0.5, ram_request=2.0, disk_request=5,  latency_sensitive=0.8, priority=2),
        Pod("mongodb",             cpu_request=2.0, ram_request=4.0, disk_request=80, latency_sensitive=0.4, priority=2),

        # ── Processamento em batch / ML ───────────────────────────────────
        Pod("ml-training-job",     cpu_request=4.0, ram_request=8.0, disk_request=20, latency_sensitive=0.1, priority=1),
        Pod("data-pipeline",       cpu_request=2.0, ram_request=4.0, disk_request=30, latency_sensitive=0.2, priority=1),
        Pod("log-aggregator",      cpu_request=1.0, ram_request=2.0, disk_request=40, latency_sensitive=0.2, priority=1),
        Pod("etl-worker",          cpu_request=2.0, ram_request=3.0, disk_request=25, latency_sensitive=0.1, priority=1),

        # ── Monitoramento / Infra ─────────────────────────────────────────
        Pod("prometheus",          cpu_request=1.0, ram_request=2.0, disk_request=15, latency_sensitive=0.3, priority=2),
        Pod("grafana",             cpu_request=0.5, ram_request=1.0, disk_request=5,  latency_sensitive=0.5, priority=2),
        Pod("alertmanager",        cpu_request=0.3, ram_request=0.5, disk_request=2,  latency_sensitive=0.6, priority=2),

        # ── Microserviços de negócio ──────────────────────────────────────
        Pod("order-service",       cpu_request=1.0, ram_request=1.5, disk_request=5,  latency_sensitive=0.7, priority=3),
        Pod("payment-service",     cpu_request=1.0, ram_request=1.5, disk_request=5,  latency_sensitive=0.9, priority=3),
        Pod("notification-worker", cpu_request=0.5, ram_request=0.5, disk_request=3,  latency_sensitive=0.3, priority=1),
    ]
    return pods
