<!-- .slide: class="center" -->

## Capítulo 6

# Monitoramento

*Se não está registrado, não aconteceu.*

---

## Acompanhar em tempo real

```bash
# Fila do usuário
watch -n 2 'squeue -u "$USER"'

# Saída do job enquanto roda
tail -f cpu-gpu-26514.out

# Erros
tail -f cpu-gpu-26514.err

# GPU vista de dentro do job
srun --jobid=26514 --overlap nvidia-smi
```

- `tail -f` é a forma mais direta de ver progresso
- `--overlap` permite entrar em um job já em execução
- Evite polling agressivo: 2 s já é suficiente

---

## O que o `sacct` entrega

```bash
sacct -j 26514 --format=JobID,JobName,State,ExitCode,Elapsed,MaxRSS,AllocCPUS
```

| Campo | Uso |
|---|---|
| `State` | `COMPLETED`, `FAILED`, `TIMEOUT`, `OUT_OF_MEMORY` |
| `ExitCode` | Código de saída do programa |
| `Elapsed` | Tempo real de execução |
| `MaxRSS` | Pico de memória residente |
| `AllocCPUS` | CPUs efetivamente alocadas |
| `ReqTRES` | Recursos pedidos (CPU, GPU, memória) |

&nbsp;

> Compare `Elapsed` com `--time`: se chegou perto do limite, o próximo job precisa de mais tempo.

---

## O que registrar em um benchmark

| Grandeza | Exemplo |
|---|---|
| Job ID | `26514` |
| Host | `pedro-alvares-cabral` |
| CPUs alocadas | `8` |
| GPU alocada | `1` (NVIDIA A2) |
| `CUDA_VISIBLE_DEVICES` | `0` |
| Versão do CUDA | `12.4` |
| Tempo e GFLOP/s | saída do programa |
| Estado e código de saída | `COMPLETED`, `0:0` |

&nbsp;

> Sem esses metadados, dois resultados não são comparáveis.

---

## Case real: job 26527

```text
Host: pedro-alvares-cabral
Job ID: 26527
CPUs alocadas: 8
GPUs alocadas: 0
CUDA_VISIBLE_DEVICES: 0

Compilando CPU com GCC + OpenMP...
g++: error: cpu_openmp.cpp: No such file or directory
```

- O job **rodou**, mas não encontrou os fontes
- O script faz `cd "$SLURM_SUBMIT_DIR"`: o diretório de submissão não era a raiz do repositório
- `GPUs alocadas: 0` mostra que a contabilidade de GPU não foi a esperada

&nbsp;

> Duas lições: **submeta da raiz do projeto** e **valide os recursos** no início do job.

---

## O job terminou bem?

- [ ] `State=COMPLETED` e `ExitCode=0:0`
- [ ] A saída contém a linha de validação esperada
- [ ] `Elapsed` ficou abaixo do `--time`
- [ ] `MaxRSS` ficou abaixo do `--mem`
- [ ] O host e a GPU registrados são os esperados
- [ ] O arquivo `.out` foi preservado para análise

&nbsp;

> Se qualquer item falhar, o resultado não deve entrar no relatório.
