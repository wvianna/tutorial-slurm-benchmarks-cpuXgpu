<!-- .slide: class="center" -->

## Capítulo 10

# Referências e cheatsheet

*O que levar para o próximo job.*

---

## Material do repositório

| Arquivo | Uso |
|---|---|
| `TUTORIAL-SLURM.md` | tutorial completo, do SSH ao troubleshooting |
| `TUTORIAL-SLURM-RESUMO.txt` | versão compacta para consulta |
| `slurm/comparativo_cpu_gpu.slurm` | job do estudo de caso |
| `slurm/consolidar_resultados.sh` | consolidação dos resultados |
| `slurm/analisar_cpu_gpu.py` | análise e gráficos |
| `relatorio_comparativo_cpu_gpu.md` | análise de referência |
| `cpu_openmp.cpp` / `gpu_cuda.cu` | códigos do benchmark |

---

## Documentação oficial

- SLURM Quick Start — `https://slurm.schedmd.com/quickstart.html`
- `sbatch` — `https://slurm.schedmd.com/sbatch.html`
- `squeue` — `https://slurm.schedmd.com/squeue.html`
- `sacct` — `https://slurm.schedmd.com/sacct.html`
- GRES e GPUs — `https://slurm.schedmd.com/gres.html`
- CUDA Toolkit — `https://docs.nvidia.com/cuda/`

&nbsp;

> Consulte a versão do SLURM do cluster: `sinfo --version` ou `scontrol --version`.

---

## Cheatsheet final

| Quero... | Comando |
|---|---|
| Ver partições | `sinfo -p gpu` |
| Ver minha fila | `squeue -u "$USER"` |
| Detalhar job | `scontrol show job <ID>` |
| Histórico | `sacct -j <ID> --format=JobID,State,ExitCode,Elapsed` |
| Cancelar | `scancel <ID>` |
| Submeter | `sbatch job.slurm` |
| Testar | `srun --partition=gpu --gres=gpu:1 --pty bash` |
| Consolidar | `./slurm/consolidar_resultados.sh --dir .` |

---

## Próximos passos

- Rodar o benchmark com **10 repetições** e reportar dispersão
- Implementar *tiling* na GPU e comparar com o kernel ingênuo
- Reordenar os laços da CPU para `i-k-j`
- Comparar com `cuBLAS` / `OpenBLAS`
- Usar array jobs para varrer $N$ e sementes
- Medir eficiência em % do pico teórico

&nbsp;

> A diferença entre um exercício e um experimento é a **repetibilidade**.

---

<!-- .slide: class="center" -->

# Obrigado!

### Perguntas?

&nbsp;

*`sbatch` no cluster, `squeue` na vida.*
