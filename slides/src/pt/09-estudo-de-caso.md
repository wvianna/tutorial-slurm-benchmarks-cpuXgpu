<!-- .slide: class="center" -->

## Capítulo 9

# Estudo de caso

## Benchmark CPU × GPU no nó GPU com SLURM

*Mesma matemática, duas arquiteturas, um job reproduzível.*

---

## Sua missão

Executar no nó GPU, **via SLURM**, o benchmark de multiplicação de matrizes
`cpu_openmp.cpp` × `gpu_cuda.cu` e produzir evidências comparáveis.

&nbsp;

**Entregáveis**

- Script de submissão versionado
- Arquivo `.out` do job com host, GPU e Job ID
- CSVs e gráficos consolidados
- Relatório curto com método, resultados e limitações

&nbsp;

> Não basta "rodou": é preciso provar **onde**, **com quais recursos** e **com qual resultado**.

---

## O experimento

Multiplicação de duas matrizes densas $N \times N$ em `float` (FP32):

$$
C_{ij} = \sum_{k=0}^{N-1} A_{ik} \, B_{kj}
\qquad
\text{FLOPs} = 2N^3
$$

| Item | CPU | GPU |
|---|---|---|
| Arquivo | `cpu_openmp.cpp` | `gpu_cuda.cu` |
| Paralelismo | OpenMP, 1 thread por linha | CUDA, 1 thread por elemento |
| Threads | 8 | $N^2$ threads lógicas |
| Medição | laço de cálculo | kernel + total (transferências) |

&nbsp;

> A comparação é justa porque ambos usam o **mesmo algoritmo ingênuo** e a **mesma validação**.

---

## O que já existe no repositório

| Arquivo | Papel |
|---|---|
| `cpu_openmp.cpp` | benchmark CPU com OpenMP |
| `gpu_cuda.cu` | benchmark GPU com CUDA |
| `slurm/comparativo_cpu_gpu.slurm` | job que compila e executa $N=1024, 2048, 3072$ |
| `slurm/consolidar_resultados.sh` | consolida os `.out` |
| `slurm/analisar_cpu_gpu.py` | extrai métricas, gera CSV/PNG/relatório |
| `relatorio_comparativo_cpu_gpu.md` | análise de referência |

&nbsp;

> Leia o script antes de submeter: ele **compila e executa** dentro do job.

---

## Ambiente de referência

| Item | Valor |
|---|---|
| Cluster | partições `cpu` e `gpu` |
| Host do job | `pedro-alvares-cabral` |
| CPUs | 8 |
| GPU | 1× NVIDIA A2 (Ampere, `sm_86`) |
| CUDA | 12.4 |
| Driver | 550.54.14 |
| Diretório | raiz do repositório |

&nbsp;

> Registre o ambiente no relatório: resultado sem contexto não é evidência.

---

## Passo 0 — prepare o workspace

```bash
ssh sagres

cd ~/benchmarks/hpc-ia      # ou clone o repositório
pwd
ls -l cpu_openmp.cpp gpu_cuda.cu slurm/

sinfo -p gpu
sinfo -p gpu -N -l
```

- Confirme que os fontes estão na raiz
- Confirme que a partição `gpu` está `idle` ou `alloc`
- Anote o nó e os recursos disponíveis

---

## Passo 1 — leia antes de rodar

- `cpu_openmp.cpp`: laços `i-j-k`, `#pragma omp parallel for`
- `gpu_cuda.cu`: kernel `16×16`, `cudaMalloc`, eventos CUDA
- `comparativo_cpu_gpu.slurm`: recursos, flags e loop de dimensões
- Validação: como $A=1$ e $B=2$, espera-se $C_{ij}=2N$
- Métrica: GFLOP/s = $2N^3 / (t \cdot 10^6)$

&nbsp;

**Antes de medir, escreva sua hipótese**

> "Espero que a GPU seja mais rápida; a dúvida é **quanto** e **por quê**."

---

## Passo 2 — recursos do job

```bash
#!/bin/bash
#SBATCH --job-name=cpu-vs-gpu
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:1
#SBATCH --mem=12G
#SBATCH --time=00:20:00
#SBATCH --output=cpu-gpu-%j.out
```

- 1 nó, 1 processo, 8 CPUs e 1 GPU
- 12 GB de memória no host
- 20 minutos: suficiente para $N \le 3072$
- Saída nomeada com o Job ID

---

## Passo 2 — ambiente do job

```bash
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"

export CUDA_HOME=/usr/local/cuda-12.4
export PATH="$CUDA_HOME/bin:$PATH"
export LD_LIBRARY_PATH="$CUDA_HOME/lib64:${LD_LIBRARY_PATH:-}"

export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export OMP_DYNAMIC=FALSE
export OMP_PROC_BIND=close
export OMP_PLACES=cores
```

- `CUDA_HOME` garante o `nvcc` correto
- `OMP_*` alinha o OpenMP às 8 CPUs alocadas

---

## Passo 2 — compilação e execução

```bash
g++ -O3 -march=native -fopenmp cpu_openmp.cpp -o cpu_openmp
nvcc -O3 -arch=sm_86 gpu_cuda.cu -o gpu_cuda

for N in 1024 2048 3072; do
    ./cpu_openmp "$N"
    ./gpu_cuda "$N"
done
```

- Compilar dentro do job garante binário compatível com o nó
- `-arch=sm_86` é a arquitetura da NVIDIA A2
- O loop cobre três dimensões no mesmo job

---

## Passo 3 — submeta da raiz

```bash
cd ~/benchmarks/hpc-ia
sbatch slurm/comparativo_cpu_gpu.slurm
# Submitted batch job 26514
```

&nbsp;

> **Cuidado:** submeter de `slurm/` faz o `cd "$SLURM_SUBMIT_DIR"` apontar para o
> diretório errado. Foi exatamente o que derrubou o job **26527**:
> `g++: error: cpu_openmp.cpp: No such file or directory`.

---

## Passo 4 — monitore

```bash
squeue -u "$USER"

tail -f cpu-gpu-26514.out
tail -f cpu-gpu-26514.err

sacct -j 26514 --format=JobID,State,ExitCode,Elapsed,MaxRSS,AllocCPUS
```

- O `.out` mostra o progresso por dimensão
- O `.err` guarda erros de compilação e execução
- `sacct` confirma estado, tempo e memória

---

## Passo 4 — saída da CPU

```text
----- CPU: OpenMP -----
CPU - OpenMP
Matrizes: 1024 x 1024
Threads: 8
Tempo CPU: 699.040 ms
Resultado esperado: 2048.0
C[0]: 2048.0
Erro maximo: 0.000000
GFLOP/s: 3.07
Validacao: OK
```

&nbsp;

- `Threads: 8` confirma que o OpenMP usou os 8 núcleos
- `Validacao: OK` é pré-requisito para aceitar o tempo

---

## Passo 4 — saída da GPU

```text
----- GPU: CUDA -----
GPU - CUDA
Dispositivo: NVIDIA A2
Matrizes: 1024 x 1024
Tempo kernel CUDA: 7.754 ms
Tempo GPU total: 8.895 ms
Resultado esperado: 2048.0
C[0]: 2048.0
Erro maximo: 0.000000
GFLOP/s (kernel): 276.95
Validacao: OK
```

&nbsp;

- `kernel` mede só o cálculo; `total` inclui as transferências
- O GFLOP/s reportado usa o tempo de **kernel**

---

## Passo 5 — consolide

```bash
# A partir da raiz do repositório
./slurm/consolidar_resultados.sh --dir . --saida resultados_cpu_gpu

# Alternativa: analisador direto
python3 slurm/analisar_cpu_gpu.py --saida resultados_cpu_gpu cpu-gpu-*.out
```

&nbsp;

O consolidador procura `cpu-gpu-*.out`, extrai as métricas e gera os artefatos
na pasta de saída.

---

## Passo 5 — o que é gerado

| Arquivo | Conteúdo |
|---|---|
| `execucoes.csv` | metadados por job (host, CPUs, GPU) |
| `resultados_detalhados.csv` | uma linha por dimensão |
| `01_tempos_execucao.png` | CPU × kernel × total |
| `02_gflops.png` | GFLOP/s por plataforma |
| `03_speedup.png` | speedup total e de kernel |
| `04_composicao_gpu.png` | kernel × transferências |
| `relatorio.md` | síntese automática |

&nbsp;

> Gráfico sem CSV por trás é opinião. Preserve os dois.

---

## Passo 6 — relate

| Seção | Conteúdo mínimo |
|---|---|
| Ambiente | host, CPUs, GPU, CUDA, driver |
| Método | job, script, flags, dimensões |
| Resultados | tabela de tempos, GFLOP/s e speedup |
| Leitura | por que o speedup cresce ou estabiliza |
| Limitações | uma execução, validação fraca, sem contadores |
| Conclusão | quando a GPU compensa |

&nbsp;

> Relatório de 1 a 2 páginas, com **evidência anexa**: `.out`, CSV e PNG.

---

## Resultados de referência — job 26514

| N | CPU (ms) | Kernel GPU (ms) | GPU total (ms) | CPU GFLOP/s | GPU GFLOP/s | Speedup total |
|---:|---:|---:|---:|---:|---:|---:|
| 1024 | 699,04 | 7,75 | 8,89 | 3,07 | 276,95 | **78,59×** |
| 2048 | 6.465,32 | 61,49 | 65,53 | 2,66 | 279,38 | **98,65×** |
| 3072 | 21.628,65 | 206,97 | 215,82 | 2,68 | 280,15 | **100,22×** |

&nbsp;

*Ambiente: `pedro-alvares-cabral`, 8 CPUs, 1 NVIDIA A2, CUDA 12.4.*

---

## Como ler os números

- O speedup cresce de **78,6×** para **100,2×** e satura perto de 100×
- A GPU fica **estável** (276,95 → 280,15 GFLOP/s)
- A CPU **degrada** (3,07 → 2,68 GFLOP/s): o acesso `B[k*N+j]` penaliza a memória
- O peso das transferências cai de **12,8%** para **4,1%** quando $N$ cresce
- Ambos os códigos são ingênuos: ~6% do pico FP32 da A2

&nbsp;

> O ganho vem do paralelismo massivo e do padrão de acesso, não de "a GPU ser 100× mais rápida".

---

## Cuidados de interpretação

- **Kernel ≠ total**: o GFLOP/s da GPU ignora as transferências
- **Mesmo algoritmo ingênuo** nas duas plataformas: justo, mas longe do potencial
- **Validação tautológica**: com $A=1$ e $B=2$, todos os elementos valem $2N$
- **Uma execução por N**: não há desvio-padrão nem intervalo de confiança
- **Sem contadores de hardware**: as explicações de gargalo são hipóteses

&nbsp;

> Um resultado honesto declara o que **não** foi medido.

---

## Desafios de extensão

| Desafio | O que fazer | Aprendizado |
|---|---|---|
| Repetir medições | 10 execuções por N | dispersão e mediana |
| Validação robusta | $A$, $B$ aleatórios + referência `double` | correção real |
| CPU `i-k-j` | reordenar laços | localidade de cache |
| GPU tiling | `__shared__` no kernel | reuso de dados |
| Pinned memory | `cudaMallocHost` + async | custo de PCIe |
| Comparar com BLAS | `cuBLAS` / `OpenBLAS` | teto prático |
| Varrer N | array job | escalabilidade |

---

## Roteiro sugerido — 2 horas

| Tempo | Atividade |
|---:|---|
| 0–10 min | SSH, `sinfo`, inspeção do nó GPU |
| 10–25 min | Leitura do código e hipóteses |
| 25–45 min | Submissão e monitoramento |
| 45–60 min | Coleta e consolidação |
| 60–80 min | Análise e relatório |
| 80–100 min | Desafio de extensão |
| 100–120 min | Apresentação dos grupos |

---

## Critérios de avaliação

| Critério | Peso | Evidência |
|---|---:|---|
| Job executado no nó GPU | 20% | `.out` com host, GPU e Job ID |
| Reprodutibilidade | 20% | script versionado + comandos |
| Coleta e consolidação | 20% | CSV e PNG gerados |
| Análise crítica | 30% | relatório com leitura e limitações |
| Postura experimental | 10% | hipótese, repetição, validação |

&nbsp;

> A nota máxima exige **evidência**, não apenas conclusão.

---

## Perguntas para discussão

- Por que o speedup é ~100× e não ~1000×?
- Por que a GPU é estável e a CPU piora com $N$?
- Em que tamanho a GPU deixa de compensar o custo de transferência?
- O que mudaria com *tiling* e com `cuBLAS`?
- Por que validar com matrizes constantes é insuficiente?
- Como reportar desempenho sem inflar o resultado?

&nbsp;

> Discuta com números: cada afirmação deve apontar para uma linha da tabela ou do CSV.

---

<!-- .slide: class="center" -->

## Mãos à obra

### Submeta seu primeiro job

```bash
cd ~/benchmarks/hpc-ia
sbatch slurm/comparativo_cpu_gpu.slurm
squeue -u "$USER"
```

&nbsp;

*O cluster está esperando. O resultado, também.*
