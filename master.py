"""
master.py — Nó Master do cluster simulado.

Responsabilidades:
  • Manter o registro de Workers e PODs
  • Delegar o escalonamento ao CustomScheduler
  • Expor métodos de monitoramento e estatísticas
"""

from worker import Worker
from pod import Pod, PodStatus
from scheduler import CustomScheduler, KubernetesDefaultScheduler, SchedulingDecision


class MasterNode:
    """
    Nó Master do cluster Kubernetes simulado.
    Coordena Workers, gerencia a fila de PODs e aciona o escalonador.
    """

    def __init__(self, workers: list[Worker]):
        self.workers   = workers
        self.scheduler = CustomScheduler(workers)
        self._all_pods: list[Pod] = []

    # ── API pública ───────────────────────────────────────────────────────

    def submit_pods(self, pods: list[Pod]):
        """Recebe PODs do 'usuário' e os enfileira para escalonamento."""
        self._all_pods = pods
        self.scheduler.enqueue(pods)

    def run_scheduler(self) -> list[SchedulingDecision]:
        """Executa o ciclo de escalonamento completo."""
        return self.scheduler.schedule_all()

    # ── Monitoramento ─────────────────────────────────────────────────────

    def cluster_status(self) -> str:
        lines = [
            "",
            "═" * 70,
            "  CLUSTER STATUS — NODO MASTER",
            "═" * 70,
            f"  Workers registrados : {len(self.workers)}",
            f"  PODs submetidos      : {len(self._all_pods)}",
            f"  PODs em execução     : {sum(1 for p in self._all_pods if p.status == PodStatus.RUNNING)}",
            f"  PODs com falha       : {sum(1 for p in self._all_pods if p.status == PodStatus.FAILED)}",
            f"  PODs pendentes       : {sum(1 for p in self._all_pods if p.status == PodStatus.PENDING)}",
            "═" * 70,
        ]
        return "\n".join(lines)

    def workers_status(self) -> str:
        lines = ["", "─" * 70, "  WORKERS — RECURSOS DISPONÍVEIS E OCUPADOS", "─" * 70]
        for w in self.workers:
            lines.append(w.summary())
        return "\n".join(lines)

    def statistics(self) -> dict:
        running = [p for p in self._all_pods if p.status == PodStatus.RUNNING]
        failed  = [p for p in self._all_pods if p.status == PodStatus.FAILED]

        worker_stats = []
        for w in self.workers:
            worker_stats.append({
                "name":      w.name,
                "pods":      len(w.pods),
                "cpu_pct":   w.cpu_pct,
                "ram_pct":   w.ram_pct,
                "disk_pct":  w.disk_pct,
                "latency":   w.latency_ms,
            })

        return {
            "total_pods":   len(self._all_pods),
            "running":      len(running),
            "failed":       len(failed),
            "workers":      worker_stats,
            "avg_cpu_util": round(sum(w["cpu_pct"]  for w in worker_stats) / len(worker_stats), 1),
            "avg_ram_util": round(sum(w["ram_pct"]  for w in worker_stats) / len(worker_stats), 1),
            "avg_disk_util":round(sum(w["disk_pct"] for w in worker_stats) / len(worker_stats), 1),
            "max_cpu_util": max(w["cpu_pct"]  for w in worker_stats),
            "max_ram_util": max(w["ram_pct"]  for w in worker_stats),
            "std_dev_pods": _std_dev([w["pods"] for w in worker_stats]),
        }

    def run_k8s_comparison(self, pods: list[Pod]) -> tuple[list[SchedulingDecision], list[Worker]]:
        """Roda o escalonador padrão do Kubernetes (para comparação)."""
        from worker import create_workers
        k8s_workers   = create_workers()
        k8s_scheduler = KubernetesDefaultScheduler(k8s_workers)
        decisions     = k8s_scheduler.schedule_all(pods)
        return decisions, k8s_scheduler.workers


def _std_dev(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return round(variance ** 0.5, 2)
