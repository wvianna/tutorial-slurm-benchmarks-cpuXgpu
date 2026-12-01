<!-- .slide: class="center" -->

## Capítulo 4

# Comandos básicos

*Cinco comandos resolvem 90% do dia a dia.*

---

## `sinfo` — o que existe no cluster

```bash
sinfo
sinfo -p gpu
sinfo -N -l
```

```text
PARTITION AVAIL  TIMELIMIT  NODES  STATE NODELIST
cpu          up   infinite      2   idle cpu[1-2]
gpu*         up   infinite      1   idle pedro-alvares-cabral
```

- `*` indica a partição padrão
- `STATE` mostra `idle`, `alloc`, `down`, `drain`
- `NODES` resume alocados / idle / outros / total

---

## `squeue` — o que está na fila

```bash
squeue
squeue -u "$USER"
squeue --state=RUNNING
squeue --format="%.8A %.9P %.20j %.8u %.2t %.10M %.6D %R"
```

```text
JOBID PARTITION     NAME     USER ST   TIME NODES NODELIST(REASON)
26514       gpu cpu-vs-g william  R   5:30     1 pedro-alvares-cabral
26515       cpu   openmp william PD   0:00     1 (Resources)
```

- `ST`: `PD` pendente, `R` rodando
- `NODELIST(REASON)`: onde roda ou por que espera

---

## `scontrol` — detalhes de nó e job

```bash
scontrol show node=pedro-alvares-cabral
scontrol show job 26514
```

```text
NodeName=pedro-alvares-cabral CoresPerSocket=4 CPUTot=8 CPUAlloc=8
RealMemory=65536 AllocMem=12288 State=alloc
```

- Confirme CPUs, memória e estado antes de culpar o código
- `scontrol show job` revela `TimeLimit`, `StartTime`, `NodeList`
- Útil para diagnosticar `PENDING` e `ReqNodeNotAvail`

---

## `sacct` — o histórico

```bash
sacct -u "$USER"
sacct -j 26514 --format=JobID,JobName,State,ExitCode,Elapsed
```

```text
JobID    JobName  State     ExitCode   Elapsed
26514    cpu-vs-g COMPLETED      0:0   00:05:30
26515    openmp   FAILED         1:0   00:00:12
```

- `State` e `ExitCode` contam a história do job
- `MaxRSS` mostra a memória realmente usada
- Use para provar o que aconteceu depois que o job sai da fila

---

## `scancel` e `srun`

```bash
# Cancelar
scancel 26514
scancel -u "$USER"

# Executar direto (sem script)
srun -n 4 --cpus-per-task=1 ./programa

# Sessão interativa no nó GPU
srun --partition=gpu --gres=gpu:1 --cpus-per-task=8 \
     --time=00:30:00 --pty bash
```

&nbsp;

> `srun` interativo é ótimo para testar; para produção, prefira `sbatch` com script versionado.

---

## Cheatsheet

| Quero... | Comando |
|---|---|
| Ver partições | `sinfo` |
| Ver minha fila | `squeue -u "$USER"` |
| Detalhar um job | `scontrol show job <ID>` |
| Ver histórico | `sacct -j <ID>` |
| Cancelar | `scancel <ID>` |
| Testar rápido | `srun ...` |
| Submeter script | `sbatch job.slurm` |
| Acompanhar saída | `tail -f job-<ID>.out` |

---

## Prática de 5 minutos

```bash
sinfo -p gpu
sinfo -p gpu -N -l
squeue -u "$USER"
scontrol show node="$(sinfo -p gpu -h -o '%N' | head -n1)"
sacct -u "$USER" --starttime today
```

&nbsp;

> Anote em um bloco de notas: nome do nó GPU, CPUs, memória e GPUs disponíveis.
