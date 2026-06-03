"""
main.py — Ponto de entrada da simulação do orquestrador K8s customizado.

Fluxo:
  1. Cria Workers (nós do cluster)
  2. Cria PODs com diferentes requisitos
  3. Instancia o Master Node
  4. Submete PODs ao Master → escalonador customizado os aloca
  5. Exibe status do cluster, decisões e estatísticas
  6. Executa o escalonador padrão K8s para comparação
  7. Análise comparativa final
"""

import sys
from pod import create_pod_workload, PodStatus
from worker import create_workers
from master import MasterNode


# ─────────────────────────────────────────────────────────────────────────────
# Helpers de formatação
# ─────────────────────────────────────────────────────────────────────────────

def header(title: str):
    print("\n" + "═" * 70)
    print(f"  {title}")
    print("═" * 70)


def section(title: str):
    print("\n" + "─" * 70)
    print(f"  {title}")
    print("─" * 70)


def bar(pct: float, width: int = 30) -> str:
    filled = int(pct / 100 * width)
    color  = "█" if pct < 70 else ("▓" if pct < 90 else "░")
    return "[" + color * filled + "·" * (width - filled) + f"] {pct:>5.1f}%"


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    header("SIMULADOR DE ORQUESTRADOR K8S — UNISINOS / LSO 2026")

    # ── 1. Inicialização do cluster ───────────────────────────────────────
    section("1. INICIALIZAÇÃO DO CLUSTER")
    workers = create_workers()
    master  = MasterNode(workers)

    print(f"\n  Cluster criado com {len(workers)} Workers:\n")
    for w in workers:
        print(f"    • {w.name:<12} CPU:{w.cpu_total:>3} cores | "
              f"RAM:{w.ram_total:>3} GB | Disco:{w.disk_total:>4} GB | "
              f"Latência:{w.latency_ms:>3} ms")

    # ── 2. Criação dos PODs ───────────────────────────────────────────────
    section("2. CARGA DE TRABALHO — PODs SUBMETIDOS")
    pods = create_pod_workload()
    master.submit_pods(pods)

    print(f"\n  {len(pods)} PODs submetidos ao Master (ordenados por prioridade):\n")
    print(f"  {'Nome':<25} {'CPU':>5} {'RAM':>6} {'Disco':>7} {'Latência':>10} {'Prio':>5}")
    print(f"  {'─'*25} {'─'*5} {'─'*6} {'─'*7} {'─'*10} {'─'*5}")
    for p in sorted(pods, key=lambda x: x.priority, reverse=True):
        print(f"  {p.name:<25} {p.cpu_request:>4.1f}c {p.ram_request:>5.1f}G "
              f"{p.disk_request:>6.0f}G {p.latency_sensitive:>10.1f} {p.priority:>5}")

    # ── 3. Escalonamento customizado ──────────────────────────────────────
    section("3. EXECUÇÃO DO ESCALONADOR CUSTOMIZADO (4 MÉTRICAS)")
    decisions = master.run_scheduler()

    print(f"\n  {'POD':<25} {'Worker':<14} {'Score':>7}  Razão")
    print(f"  {'─'*25} {'─'*14} {'─'*7}  {'─'*30}")
    for d in decisions:
        worker_name = d.worker.name if d.worker else "❌ SEM WORKER"
        status_icon = "✓" if d.worker else "✗"
        print(f"  {status_icon} {d.pod.name:<24} {worker_name:<14} {d.score:>7.4f}  {d.reason}")

        # Mostra scores de todos os candidatos
        if d.scores_per_worker:
            scores_str = "  ".join(f"{k}={v:.3f}" for k, v in d.scores_per_worker.items())
            print(f"    ↳ Scores: {scores_str}")

    # ── 4. Status dos Workers após alocação ───────────────────────────────
    print(master.cluster_status())
    print(master.workers_status())

    # ── 5. Visualização gráfica de utilização ────────────────────────────
    section("5. UTILIZAÇÃO DOS WORKERS — GRÁFICO DE BARRAS")
    for w in workers:
        print(f"\n  {w.name} (latência: {w.latency_ms}ms | {len(w.pods)} PODs):")
        print(f"    CPU  : {bar(w.cpu_pct)}")
        print(f"    RAM  : {bar(w.ram_pct)}")
        print(f"    Disco: {bar(w.disk_pct)}")

    # ── 6. Estatísticas ───────────────────────────────────────────────────
    section("6. ANÁLISE ESTATÍSTICA — ESCALONADOR CUSTOMIZADO")
    stats = master.statistics()
    print(f"""
  Total de PODs       : {stats['total_pods']}
  PODs em execução    : {stats['running']}
  PODs com falha      : {stats['failed']}

  Utilização média:
    CPU               : {stats['avg_cpu_util']}%
    RAM               : {stats['avg_ram_util']}%
    Disco             : {stats['avg_disk_util']}%

  Pico de utilização:
    CPU               : {stats['max_cpu_util']}%
    RAM               : {stats['max_ram_util']}%

  Desvio padrão (PODs/Worker): {stats['std_dev_pods']}
    → Mede o balanceamento: menor = mais equilibrado
    """)

    # ── 7. Comparação com K8s padrão ──────────────────────────────────────
    section("7. COMPARAÇÃO: ESCALONADOR CUSTOMIZADO vs K8s PADRÃO")
    k8s_decisions, k8s_workers = master.run_k8s_comparison(pods)

    k8s_failed  = sum(1 for d in k8s_decisions if d.worker is None)
    k8s_running = len(k8s_decisions) - k8s_failed

    print(f"\n  {'Métrica':<35} {'Customizado':>13} {'K8s Padrão':>12}")
    print(f"  {'─'*35} {'─'*13} {'─'*12}")

    # PODs alocados
    my_running = stats['running']
    print(f"  {'PODs alocados com sucesso':<35} {my_running:>13} {k8s_running:>12}")
    print(f"  {'PODs com falha':<35} {stats['failed']:>13} {k8s_failed:>12}")

    # Utilização média
    k8s_cpu_util  = round(sum(w.cpu_pct  for w in k8s_workers) / len(k8s_workers), 1)
    k8s_ram_util  = round(sum(w.ram_pct  for w in k8s_workers) / len(k8s_workers), 1)
    k8s_disk_util = round(sum(w.disk_pct for w in k8s_workers) / len(k8s_workers), 1)

    print(f"  {'Utilização média CPU':<35} {stats['avg_cpu_util']:>12}% {k8s_cpu_util:>11}%")
    print(f"  {'Utilização média RAM':<35} {stats['avg_ram_util']:>12}% {k8s_ram_util:>11}%")
    print(f"  {'Utilização média Disco':<35} {stats['avg_disk_util']:>12}% {k8s_disk_util:>11}%")

    # Desvio padrão de PODs por Worker (balanceamento)
    from master import _std_dev
    k8s_std = _std_dev([len(w.pods) for w in k8s_workers])
    print(f"  {'Desvio padrão (PODs/Worker)':<35} {stats['std_dev_pods']:>13} {k8s_std:>12}")

    # Distribuição por Worker
    print(f"\n  {'Worker':<14} {'Pods Custom':>12} {'Pods K8s':>10}")
    print(f"  {'─'*14} {'─'*12} {'─'*10}")
    for cw, kw in zip(workers, k8s_workers):
        print(f"  {cw.name:<14} {len(cw.pods):>12} {len(kw.pods):>10}")

    # ── 8. Conclusão ──────────────────────────────────────────────────────
    section("8. CONCLUSÃO")
    delta_pods  = my_running - k8s_running
    delta_std   = stats['std_dev_pods'] - k8s_std
    better_bal  = "MELHOR" if delta_std <= 0 else "PIOR"

    print(f"""
  O escalonador customizado considera 4 métricas de alocação:
    1. CPU disponível     (peso dinâmico: 25–35%)
    2. RAM disponível     (peso dinâmico: 25–35%)
    3. Espaço em disco    (peso dinâmico: 10–35%)
    4. Latência de rede   (peso dinâmico: 15–40%)

  Os pesos são ajustados dinamicamente pelo perfil de cada POD:
    • PODs sensíveis à latência → peso da latência sobe para 40%
    • PODs de alta prioridade   → CPU e RAM priorizadas (35% cada)
    • PODs batch/ML (disco alto)→ disco tem peso de 35%

  Resultado vs K8s padrão:
    • PODs alocados a mais  : {delta_pods:+d}
    • Balanceamento         : {better_bal} (Δstd={delta_std:+.2f})
    • Disco considerado     : Sim (K8s padrão ignora)
    • Latência considerada  : Sim (K8s padrão ignora)
    """)

    header("FIM DA SIMULAÇÃO")


if __name__ == "__main__":
    main()
