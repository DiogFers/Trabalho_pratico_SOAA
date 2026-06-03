"""
worker.py — Definição dos nós Workers do cluster.
Cada Worker expõe 4 métricas de capacidade:
  • CPU      (cores)
  • RAM      (GB)
  • Disk     (GB)
  • Latency  (ms) — latência de rede em relação ao Master
"""

from dataclasses import dataclass, field
from pod import Pod, PodStatus


@dataclass
class Worker:
    name:         str
    cpu_total:    float   # cores disponíveis
    ram_total:    float   # GB
    disk_total:   float   # GB
    latency_ms:   float   # ms (latência de rede ao Master)

    # Recursos ocupados (iniciam em 0)
    cpu_used:     float = 0.0
    ram_used:     float = 0.0
    disk_used:    float = 0.0

    pods:         list = field(default_factory=list)

    # ── Recursos disponíveis ──────────────────────────────────────────────
    @property
    def cpu_free(self)  -> float: return round(self.cpu_total  - self.cpu_used,  2)
    @property
    def ram_free(self)  -> float: return round(self.ram_total  - self.ram_used,  2)
    @property
    def disk_free(self) -> float: return round(self.disk_total - self.disk_used, 2)

    # ── Utilização percentual ─────────────────────────────────────────────
    @property
    def cpu_pct(self)  -> float: return round(self.cpu_used  / self.cpu_total  * 100, 1)
    @property
    def ram_pct(self)  -> float: return round(self.ram_used  / self.ram_total  * 100, 1)
    @property
    def disk_pct(self) -> float: return round(self.disk_used / self.disk_total * 100, 1)

    # ── Verificação de capacidade ─────────────────────────────────────────
    def can_fit(self, pod: Pod) -> bool:
        return (
            pod.cpu_request  <= self.cpu_free and
            pod.ram_request  <= self.ram_free and
            pod.disk_request <= self.disk_free
        )

    # ── Alocação de um POD ────────────────────────────────────────────────
    def assign(self, pod: Pod) -> bool:
        if not self.can_fit(pod):
            return False
        self.cpu_used  += pod.cpu_request
        self.ram_used  += pod.ram_request
        self.disk_used += pod.disk_request
        self.pods.append(pod)
        pod.status          = PodStatus.RUNNING
        pod.assigned_worker = self.name
        return True

    # ── Sumário textual ───────────────────────────────────────────────────
    def summary(self) -> str:
        lines = [
            f"  ┌─ {self.name} (latência: {self.latency_ms}ms)",
            f"  │  CPU  : {self.cpu_used:>5.1f}/{self.cpu_total} cores  ({self.cpu_pct:>5.1f}%)",
            f"  │  RAM  : {self.ram_used:>5.1f}/{self.ram_total} GB     ({self.ram_pct:>5.1f}%)",
            f"  │  Disco: {self.disk_used:>5.1f}/{self.disk_total} GB    ({self.disk_pct:>5.1f}%)",
            f"  │  PODs : {len(self.pods)}",
        ]
        for p in self.pods:
            lines.append(f"  │    • {p.name:<25} CPU:{p.cpu_request} RAM:{p.ram_request}GB Disk:{p.disk_request}GB")
        lines.append("  └" + "─" * 60)
        return "\n".join(lines)


def create_workers() -> list[Worker]:
    """
    Cria 4 Workers com capacidades heterogêneas,
    simulando um cluster realista.
    """
    return [
        Worker(name="worker-1", cpu_total=8,  ram_total=16,  disk_total=200, latency_ms=2),
        Worker(name="worker-2", cpu_total=4,  ram_total=8,   disk_total=100, latency_ms=5),
        Worker(name="worker-3", cpu_total=16, ram_total=32,  disk_total=500, latency_ms=8),
        Worker(name="worker-4", cpu_total=4,  ram_total=8,   disk_total=150, latency_ms=15),
    ]
