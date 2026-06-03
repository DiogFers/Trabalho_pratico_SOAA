"""
scheduler.py — Algoritmo de escalonamento customizado (Master Scheduler).

Métricas usadas no score (4 dimensões):
  1. CPU disponível        — quanto CPU livre o worker tem
  2. RAM disponível        — quanto RAM livre o worker tem
  3. Espaço em disco livre — quanto disco livre o worker tem
  4. Latência de rede      — menor latência = melhor para PODs sensíveis

O score final é uma média ponderada normalizada.
Os pesos são ajustados dinamicamente pelo perfil do POD:
  • PODs sensíveis à latência → peso da latência aumenta
  • PODs com alta prioridade  → mais restritivos na CPU/RAM
  • PODs de batch             → latência tem peso mínimo

Também implementa o escalonador padrão do Kubernetes (apenas CPU + RAM)
para fins de comparação.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from pod import Pod, PodStatus
from worker import Worker


# ─────────────────────────────────────────────────────────────────────────────
# Escalonador Customizado (3 métricas além do padrão = 4 no total)
# ─────────────────────────────────────────────────────────────────────────────

def _normalize(value: float, min_v: float, max_v: float) -> float:
    """Normaliza um valor para [0, 1]. Retorna 0.5 se todos iguais."""
    if max_v == min_v:
        return 0.5
    return (value - min_v) / (max_v - min_v)


@dataclass
class SchedulingDecision:
    pod:        Pod
    worker:     Optional[Worker]
    score:      float
    reason:     str
    scores_per_worker: dict  # {worker_name: score}


def score_worker(pod: Pod, worker: Worker, all_workers: list[Worker]) -> float:
    """
    Calcula o score de um Worker para um dado POD.
    Score ∈ [0, 1] — quanto maior, melhor o fit.
    """
    # ── Coleta valores brutos ─────────────────────────────────────────────
    cpu_frees   = [w.cpu_free   for w in all_workers]
    ram_frees   = [w.ram_free   for w in all_workers]
    disk_frees  = [w.disk_free  for w in all_workers]
    latencies   = [w.latency_ms for w in all_workers]

    # ── Normaliza (maior CPU/RAM/Disk = melhor; menor latência = melhor) ──
    s_cpu   = _normalize(worker.cpu_free,   min(cpu_frees),  max(cpu_frees))
    s_ram   = _normalize(worker.ram_free,   min(ram_frees),  max(ram_frees))
    s_disk  = _normalize(worker.disk_free,  min(disk_frees), max(disk_frees))
    s_lat   = _normalize(worker.latency_ms, min(latencies),  max(latencies))
    s_lat   = 1.0 - s_lat   # inverte: menor latência → score maior

    # ── Pesos dinâmicos baseados no perfil do POD ─────────────────────────
    # Base
    w_cpu  = 0.30
    w_ram  = 0.30
    w_disk = 0.20
    w_lat  = 0.20

    # Ajuste por sensibilidade à latência
    if pod.latency_sensitive >= 0.7:
        w_lat  = 0.40
        w_cpu  = 0.25
        w_ram  = 0.25
        w_disk = 0.10

    # Ajuste por uso intenso de disco (batch/ML)
    if pod.disk_request >= 30:
        w_disk = 0.35
        w_cpu  = 0.25
        w_ram  = 0.25
        w_lat  = 0.15

    # Ajuste para PODs de alta prioridade (prioriza CPU e RAM)
    if pod.priority == 3:
        w_cpu  = 0.35
        w_ram  = 0.35
        w_disk = 0.15
        w_lat  = 0.15

    score = w_cpu * s_cpu + w_ram * s_ram + w_disk * s_disk + w_lat * s_lat
    return round(score, 4)


class CustomScheduler:
    """
    Escalonador customizado com 4 métricas de alocação.
    Implementa o paradigma produtor/consumidor de forma simplificada:
      - Produtor: fila de PODs pendentes
      - Consumidor: loop de escalonamento que aloca PODs nos Workers
    """

    def __init__(self, workers: list[Worker]):
        self.workers    = workers
        self.queue:     list[Pod] = []     # fila de PODs pendentes
        self.decisions: list[SchedulingDecision] = []
        self.failed:    list[Pod] = []

    def enqueue(self, pods: list[Pod]):
        """Adiciona PODs à fila (produtor)."""
        # Ordena por prioridade decrescente
        self.queue = sorted(pods, key=lambda p: p.priority, reverse=True)

    def schedule_all(self) -> list[SchedulingDecision]:
        """
        Loop principal de escalonamento (consumidor).
        Processa cada POD da fila e tenta alocá-lo no melhor Worker.
        """
        while self.queue:
            pod = self.queue.pop(0)
            decision = self._schedule_one(pod)
            self.decisions.append(decision)

            if decision.worker is None:
                pod.status = PodStatus.FAILED
                self.failed.append(pod)

        return self.decisions

    def _schedule_one(self, pod: Pod) -> SchedulingDecision:
        """Escolhe o melhor Worker para um POD."""
        candidates = [w for w in self.workers if w.can_fit(pod)]

        if not candidates:
            return SchedulingDecision(
                pod=pod, worker=None, score=0.0,
                reason="Nenhum Worker com recursos suficientes",
                scores_per_worker={}
            )

        scores = {w.name: score_worker(pod, w, self.workers) for w in candidates}
        best   = max(candidates, key=lambda w: scores[w.name])
        best.assign(pod)

        return SchedulingDecision(
            pod=pod,
            worker=best,
            score=scores[best.name],
            reason=f"Melhor score ({scores[best.name]:.4f}) entre {len(candidates)} candidato(s)",
            scores_per_worker=scores
        )


# ─────────────────────────────────────────────────────────────────────────────
# Escalonador Padrão Kubernetes (apenas CPU + RAM) — para comparação
# ─────────────────────────────────────────────────────────────────────────────

class KubernetesDefaultScheduler:
    """
    Simula o escalonador padrão do Kubernetes:
    LeastRequestedPriority — escolhe o Worker com mais recursos livres
    ponderando apenas CPU (50%) e RAM (50%).
    """

    def __init__(self, workers: list[Worker]):
        # Deep copy dos workers para não interferir na simulação principal
        import copy
        self.workers    = copy.deepcopy(workers)
        self.decisions: list[SchedulingDecision] = []
        self.failed:    list[Pod] = []

    def _score_k8s(self, pod: Pod, worker: Worker) -> float:
        all_cpu  = [w.cpu_free  for w in self.workers]
        all_ram  = [w.ram_free  for w in self.workers]
        s_cpu = _normalize(worker.cpu_free, min(all_cpu), max(all_cpu))
        s_ram = _normalize(worker.ram_free, min(all_ram), max(all_ram))
        return round(0.5 * s_cpu + 0.5 * s_ram, 4)

    def schedule_all(self, pods: list[Pod]) -> list[SchedulingDecision]:
        import copy
        pod_copies = copy.deepcopy(sorted(pods, key=lambda p: p.priority, reverse=True))

        for pod in pod_copies:
            candidates = [w for w in self.workers if w.can_fit(pod)]
            if not candidates:
                pod.status = PodStatus.FAILED
                self.failed.append(pod)
                self.decisions.append(SchedulingDecision(
                    pod=pod, worker=None, score=0.0,
                    reason="Sem recursos",
                    scores_per_worker={}
                ))
                continue

            scores  = {w.name: self._score_k8s(pod, w) for w in candidates}
            best    = max(candidates, key=lambda w: scores[w.name])
            best.assign(pod)
            self.decisions.append(SchedulingDecision(
                pod=pod, worker=best, score=scores[best.name],
                reason=f"K8s padrão → {best.name}",
                scores_per_worker=scores
            ))

        return self.decisions
