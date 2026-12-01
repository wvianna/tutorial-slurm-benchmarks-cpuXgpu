<!-- .slide: class="center" -->

## Capítulo 8

# Troubleshooting

*Todo job que falha deixa evidência. Leia a evidência.*

---

## `PENDING` por muito tempo

```bash
squeue -j 26514
squeue -j 26514 -o "%.10i %.9P %.8j %.8u %.2t %.10M %.6D %R"
```

| REASON | Significado | Ação |
|---|---|---|
| `Resources` | Esperando CPU/GPU/memória | Reduzir pedido ou aguardar |
| `Priority` | Outro job tem prioridade | Aguardar ou usar `--nice` |
| `ReqNodeNotAvail` | Nó pedido indisponível | Remover `--nodelist` |
| `AssocMaxJobsLimit` | Limite de jobs | Aguardar ou consolidar |

&nbsp;

> Reduzir `--time`, `--mem` ou `--cpus-per-task` costuma destravar a fila.

---

## `OUT_OF_MEMORY`

```bash
sacct -j 26514 --format=JobID,State,MaxRSS,MaxVMSize,ReqMem
```

```text
JobID  State          MaxRSS  MaxVMSize  ReqMem
26514  OUT_OF_MEMORY   16G      20G       8G
```

- `MaxRSS` acima do `ReqMem` confirma o estouro
- Aumente `--mem` ou reduza o problema
- `--mem=0` pega toda a memória do nó: evite

---

## `TIMEOUT`

- Estado `TIMEOUT` significa que o `--time` foi atingido
- Confira `Elapsed` no `sacct`
- Aumente o limite **e** otimize, se possível
- Para cargas longas, use checkpoint + `--requeue`

&nbsp;

> `--time` não é sugestão: o SLURM encerra o job no limite.

---

## GPU não utilizada

```bash
# No script
echo "CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES"
nvidia-smi
```

- Sem `--gres=gpu:1`, a GPU pode não aparecer
- `CUDA_VISIBLE_DEVICES` vazio ou estranho indica alocação ausente
- Se o programa não usa CUDA, a GPU fica ociosa
- Confirme a arquitetura: A2 exige `-arch=sm_86` no `nvcc`

&nbsp;

> O job 26527 mostrou `GPUs alocadas: 0`: a execução não tinha a GPU contabilizada como esperado.

---

## Receita de depuração

1. `squeue` — o job está pendente ou rodando?
2. `scontrol show job` — quais recursos foram alocados?
3. `cat job-<ID>.err` — qual foi a primeira mensagem de erro?
4. `sacct` — qual foi o estado e o código de saída?
5. `ls` — os arquivos esperados existem no diretório de submissão?
6. `nvidia-smi` — a GPU está visível?
7. Reproduza com `srun --pty bash` e investigue

&nbsp;

> Corrija a causa, não o sintoma: apagar a validação para "passar" não é solução.
