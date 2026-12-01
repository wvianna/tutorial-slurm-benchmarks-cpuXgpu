<!-- .slide: class="center" -->

## Capítulo 3

# Conceitos fundamentais

*Pedir recurso é declarar intenção. O SLURM transforma isso em alocação.*

---

## Vocabulário mínimo

| Termo | Significado |
|---|---|
| **Job** | Unidade de trabalho submetida ao cluster |
| **Node** | Máquina física do cluster |
| **Partition** | Grupo de nós com uma fila |
| **Task** | Processo do job (pode ser MPI) |
| **CPU** | Núcleo lógico alocado a uma task |
| **GRES** | Recurso genérico, como `gpu:1` |
| **Walltime** | Tempo máximo de execução |
| **Job step** | Etapa executada por `srun` dentro do job |

---

## Anatomia de um pedido de recursos

| Diretiva | Pergunta que responde |
|---|---|
| `--partition=cpu` | Em qual fila? |
| `--nodes=1` | Quantas máquinas? |
| `--ntasks=1` | Quantos processos? |
| `--cpus-per-task=8` | Quantos núcleos por processo? |
| `--mem=12G` | Quanta memória no total? |
| `--gres=gpu:1` | Quantas GPUs? |
| `--time=00:20:00` | Por quanto tempo? |

&nbsp;

> Regra de ouro: **peça o que vai usar**. Pedido superdimensionado atrasa a fila e desperdiça o cluster.

---

## Task, thread e CPU

```text
--ntasks=1 --cpus-per-task=8
└── 1 processo
    └── 8 núcleos disponíveis
        └── OpenMP: OMP_NUM_THREADS=8
```

- **OpenMP**: 1 task, N CPUs, N threads
- **MPI**: N tasks, 1 CPU por task (regra geral)
- **CUDA**: 1 task, N CPUs no host, 1 GPU
- `--cpus-per-task` não cria threads sozinho: o programa precisa usá-las

&nbsp;

> Sem `export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK`, o OpenMP pode usar menos núcleos do que você reservou.

---

## Ciclo de vida do job

```text
sbatch ──▶ PENDING ──▶ RUNNING ──▶ COMPLETING ──▶ COMPLETED
             │            │
             │            ├──▶ FAILED
             │            ├──▶ TIMEOUT
             │            └──▶ OUT_OF_MEMORY
             └──▶ CANCELLED (scancel)
```

| Estado | Leitura prática |
|---|---|
| `PENDING` | Aguardando recursos ou prioridade |
| `RUNNING` | Executando em nó alocado |
| `COMPLETED` | Terminou com código 0 |
| `FAILED` | Terminou com código diferente de 0 |
| `TIMEOUT` | Estourou o `--time` |
| `OUT_OF_MEMORY` | Estourou a memória pedida |

---

## Variáveis que o SLURM injeta

| Variável | Conteúdo |
|---|---|
| `SLURM_JOB_ID` | ID único do job |
| `SLURM_JOB_NAME` | Nome do job |
| `SLURM_SUBMIT_DIR` | Diretório de submissão |
| `SLURM_NODELIST` | Nós alocados |
| `SLURM_NTASKS` | Número de tasks |
| `SLURM_CPUS_PER_TASK` | CPUs por task |
| `CUDA_VISIBLE_DEVICES` | GPUs alocadas |
| `SLURM_MEM_PER_NODE` | Memória por nó (MB) |

&nbsp;

> Use essas variáveis no script: ele fica portátil entre partições e tamanhos de job.

---

## CPU e GPU: como o SLURM enxerga

| Recurso | Como pedir | Como o programa vê |
|---|---|---|
| CPUs | `--cpus-per-task=8` | Afinidade de CPU + `SLURM_CPUS_PER_TASK` |
| GPUs | `--gres=gpu:1` | `CUDA_VISIBLE_DEVICES=0` |
| Memória | `--mem=12G` | Limite do cgroup do job |

&nbsp;

- GPU não é uma "task": o processo continua sendo 1
- As 8 CPUs servem ao host: cópia de dados, validação, orquestração
- Sem `--gres`, a GPU pode estar instalada mas **não visível** ao job
