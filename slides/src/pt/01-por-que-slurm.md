<!-- .slide: class="center" -->

## Capítulo 1

# Por que usar SLURM?

*Um cluster não é um computador grande: é um recurso compartilhado.*

---

## O problema sem gerenciador

- "Preciso de 8 CPUs e 1 GPU por 20 minutos." Onde e quando?
- Dois usuários no mesmo nó competem por memória e cache
- Um processo travado bloqueia a máquina de todos
- Ninguém sabe quem está usando o quê
- Sem histórico, não há auditoria nem reprodutibilidade

&nbsp;

> Sem fila e sem alocação explícita, o cluster vira "cada um por si".

---

## O que é SLURM

**Simple Linux Utility for Resource Management**

- Gerenciador de recursos e filas para clusters Linux
- Código aberto, padrão em clusters e supercomputadores
- Aloca recursos, enfileira jobs, executa e isola processos
- Registra uso e histórico por job e por usuário

&nbsp;

> Ele responde quatro perguntas: **quem** roda, **quanto** pede, **quando** começa e **em qual nó**.

---

## Arquitetura

```text
Você ──ssh──▶ Nó de login ──sbatch / srun──▶ slurmctld
              (não executa jobs)                  │
                                     ┌────────────┼────────────┐
                                     ▼            ▼            ▼
                                 slurmd cpu1  slurmd cpu2  slurmd gpu1
                                     │            │            │
                                 job steps    job steps    job steps
```

- **Nó de login**: editar, compilar, submeter, consultar
- **Nó de computação**: executar o job sob o `slurmd`
- **slurmctld**: decide quem roda e onde

---

## Componentes principais

| Componente | Papel |
|---|---|
| `slurmctld` | Cérebro: fila, prioridade e alocação |
| `slurmd` | Agente em cada nó: executa e reporta |
| `sbatch` | Submete um script de job |
| `srun` | Executa etapa de job ou sessão interativa |
| `squeue` | Mostra fila e estados |
| `scancel` | Cancela jobs |
| `sacct` | Histórico e contabilidade |

---

## As partições do nosso cluster

| Partição | Nós | Recursos | Uso típico |
|---|---|---|---|
| `cpu` | `cpu1`, `cpu2` | 8 CPUs por nó | OpenMP, MPI, jobs sem GPU |
| `gpu` | `pedro-alvares-cabral` | 8 CPUs + 1 NVIDIA A2 | CUDA e cargas com GPU |

&nbsp;

- A partição padrão aparece com `*` no `sinfo` — neste ambiente, `gpu`
- **Sempre declare `--partition`** para não depender do padrão

---

## O nó GPU

| Item | Valor |
|---|---|
| Host | `pedro-alvares-cabral` |
| CPUs | 8 |
| GPU | 1× NVIDIA A2 (Ampere, `sm_86`) |
| CUDA | 12.4 |
| Driver | 550.54.14 |
| Como pedir | `--partition=gpu --gres=gpu:1` |

&nbsp;

> A GPU não é compartilhada por padrão: peça `--gres=gpu:1` e ela aparece em `CUDA_VISIBLE_DEVICES`.

---

## Etiqueta de uso

- **Nó de login**: editar, compilar pequeno, submeter, consultar fila
- **Processamento**: sempre via `sbatch` ou `srun`
- Não rode benchmark no nó de login
- Cancele jobs que não precisa mais
- Peça tempo e memória realistas

&nbsp;

> O login é compartilhado. Um `./benchmark` nele atrasa todo mundo.
