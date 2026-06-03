# Simulador de Orquestrador K8s Customizado
**UNISINOS — Laboratório de Sistemas Operacionais — 2026/01**

Simulação em Python de um orquestrador de PODs estilo Kubernetes, com algoritmo de escalonamento baseado em **4 métricas** (CPU, RAM, Disco e Latência de rede).

---

## Estrutura do Projeto

```
k8s_simulator/
├── pod.py         # Definição da classe POD e carga de trabalho (18 PODs)
├── worker.py      # Definição dos nós Workers com 4 métricas de capacidade
├── scheduler.py   # Algoritmo de escalonamento customizado + K8s padrão
├── master.py      # Nó Master: orquestra cluster, monitora e gera estatísticas
├── main.py        # Ponto de entrada — executa e imprime a simulação completa
└── README.md
```

---

## Como Executar

**Requisitos:** Python 3.10+, sem dependências externas.

```bash
python main.py
```

---

## Arquitetura

### Nó Master
- Mantém o registro de todos os Workers e PODs
- Recebe a carga de trabalho e a enfileira (fila de prioridade)
- Delega o escalonamento ao `CustomScheduler`
- Expõe métodos de monitoramento e estatísticas

### Nós Workers (4 Workers heterogêneos)

| Worker   | CPU (cores) | RAM (GB) | Disco (GB) | Latência (ms) |
|----------|:-----------:|:--------:|:----------:|:-------------:|
| worker-1 |      8      |    16    |    200     |       2       |
| worker-2 |      4      |     8    |    100     |       5       |
| worker-3 |     16      |    32    |    500     |       8       |
| worker-4 |      4      |     8    |    150     |      15       |

### PODs (18 PODs com perfis variados)

| Categoria          | Exemplos                                        |
|--------------------|--------------------------------------------------|
| Web / API leve     | nginx-frontend, api-gateway, auth-service        |
| Banco de dados     | postgres-primary, postgres-replica, mongodb      |
| Cache              | redis-cache                                      |
| ML / Batch         | ml-training-job, data-pipeline, etl-worker       |
| Monitoramento      | prometheus, grafana, alertmanager                |
| Microserviços      | order-service, payment-service, notification-... |

---

## Algoritmo de Escalonamento

### Escalonador Customizado (4 métricas)

O score de cada Worker é calculado como uma **média ponderada normalizada** de 4 dimensões:

```
score = w_cpu × S(cpu_livre)
      + w_ram × S(ram_livre)
      + w_disk × S(disco_livre)
      + w_lat  × S(1 - latência_normalizada)
```

Onde `S(x)` normaliza o valor para [0, 1] entre todos os Workers candidatos.

#### Pesos Dinâmicos por Perfil de POD

| Perfil do POD                       | CPU  | RAM  | Disco | Latência |
|-------------------------------------|:----:|:----:|:-----:|:--------:|
| Padrão (base)                       | 30%  | 30%  |  20%  |   20%    |
| Sensível à latência (≥ 0.7)         | 25%  | 25%  |  10%  |   40%    |
| Alta prioridade (prio = 3)          | 35%  | 35%  |  15%  |   15%    |
| Intensivo em disco (≥ 30 GB)        | 25%  | 25%  |  35%  |   15%    |

### Fluxo de Escalonamento (paradigma produtor/consumidor simplificado)

```
Usuário → submit_pods() → fila ordenada por prioridade (Produtor)
                                    ↓
              loop schedule_all() → _schedule_one() (Consumidor)
                                    ↓
               Filtra Workers com recursos suficientes (can_fit)
                                    ↓
               Calcula score para cada candidato
                                    ↓
               Aloca no Worker com maior score → assign()
```

### Comparação com K8s Padrão

O escalonador padrão do Kubernetes (`LeastRequestedPriority`) usa apenas CPU (50%) e RAM (50%), ignorando disco e latência.

| Dimensão                     | Customizado | K8s Padrão |
|------------------------------|:-----------:|:----------:|
| Métricas consideradas        |      4      |      2     |
| Considera disco              |     ✓ Sim  |    ✗ Não  |
| Considera latência de rede   |     ✓ Sim  |    ✗ Não  |
| Pesos por perfil de POD      |   Dinâmico  |   Fixo     |
| Fila por prioridade de POD   |     ✓ Sim  |    ✓ Sim  |

---

## Saída do Programa

A execução imprime:
1. Inicialização do cluster (Workers e capacidades)
2. Carga de trabalho submetida (18 PODs)
3. Decisões do escalonador customizado com scores detalhados
4. Status do cluster (PODs em execução / falha / pendentes)
5. Recursos disponíveis e ocupados por Worker (tabela + gráfico de barras ASCII)
6. Análise estatística (média de utilização, desvio padrão de balanceamento)
7. Comparação quantitativa com o escalonador padrão do K8s
8. Conclusão com análise das diferenças

---

## Referência de Projeto no GitHub

Exemplo de projeto para referência de estrutura de repositório:
[https://github.com/luciorp/multi-lora](https://github.com/luciorp/multi-lora)
