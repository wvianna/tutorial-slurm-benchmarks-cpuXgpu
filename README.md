# Benchmark HPC — CPU (OpenMP) vs GPU (CUDA)

Comparação experimental de desempenho entre **CPU multicore com OpenMP** e
**GPU com CUDA** na multiplicação de matrizes densas, executada em um
cluster gerenciado por **SLURM**. O repositório inclui os códigos, o
`job` de submissão, o pipeline de consolidação de resultados, as figuras
reproduzíveis e o **artigo científico** derivado dos dados.

![C++17](https://img.shields.io/badge/C%2B%2B-17-blue)
![OpenMP](https://img.shields.io/badge/OpenMP-4.5-green)
![CUDA](https://img.shields.io/badge/CUDA-12.4-76b900)
![SLURM](https://img.shields.io/badge/SLURM-ready-4a6fa5)
![Python](https://img.shields.io/badge/Python-3.x-3776ab)

---

## Resultados em destaque

Ambiente: 8 CPUs + 1 GPU **NVIDIA A2**, CUDA 12.4, driver 550.54.14.
Matrizes FP32 de ordem $N \in \{1024, 2048, 3072\}$.

| $N$ | CPU (ms) | Kernel GPU (ms) | GPU total (ms) | CPU GFLOP/s | GPU GFLOP/s | Speedup total |
|---:|---:|---:|---:|---:|---:|---:|
| 1024 | 699,04 | 7,75 | 8,90 | 3,07 | 276,95 | **78,59×** |
| 2048 | 6 465,32 | 61,49 | 65,54 | 2,66 | 279,38 | **98,65×** |
| 3072 | 21 628,65 | 206,97 | 215,82 | 2,68 | 280,15 | **100,22×** |

![Tempos de execução](artigo/figures/fig01_tempos.png)

<p align="center"><em>
Tempo em escala logarítmica. A CPU paga o cálculo integral; a GPU o divide
entre kernel e transferências PCIe.
</em></p>

![Speedup](artigo/figures/fig03_speedup.png)

<p align="center"><em>
Speedup de kernel (generoso) vs speedup total (conservador). A diferença
Δ é o custo de mover os dados — que a CPU não paga.
</em></p>

> [!IMPORTANT]
> O ganho de ~100× **não** significa que "a GPU é 100× mais rápida". As duas
> implementações são ingênuas (sem *blocking*/*tiling*) e entregam menos de
> **7% do pico teórico** de seu hardware. O speedup mede a razão entre duas
> ineficiências, não a qualidade de cada implementação.

---

## Como funciona

```mermaid
flowchart LR
    A["cpu_openmp.cpp<br/>8 threads"] --> C["cpu-gpu-JOB.out"]
    B["gpu_cuda.cu<br/>grades 16x16"] --> C
    C --> D["slurm/consolidar_resultados.sh"]
    D --> E["slurm/analisar_cpu_gpu.py<br/>regex + mediana"]
    E --> F["resultados_detalhados.csv"]
    F --> G["gerar_figuras.py"]
    G --> H["artigo/figures/*.pdf|png"]
    F --> I["relatorio.md"]

    style A fill:#e6f4ea,stroke:#2e7d32
    style B fill:#fdecea,stroke:#c62828
    style H fill:#fff4e5,stroke:#ef6c00
```

Todo o fluxo é automatizado: a única entrada é o `stdout` do `job` SLURM.
Nenhum valor é transcrito à mão nas figuras nem no artigo.

### O que os dois códigos medem

```mermaid
sequenceDiagram
    autonumber
    participant H as Host
    participant D as GPU
    H->>H: total_start = steady_clock::now()
    H->>D: cudaMemcpy H2D (A, B)
    H->>H: cudaEventRecord(start)
    H->>D: matmul<<<blocks, threads>>>
    H->>H: cudaEventRecord(stop) → sync
    Note over H,D: kernel_ms = elapsed(start, stop)
    D->>H: cudaMemcpy D2H (C)
    H->>H: total_end = steady_clock::now()
    Note over H: total_ms inclui as transferências
```

A CPU mede **um** intervalo (só o laço de cálculo). A GPU mede **dois** —
porque lançamentos CUDA são assíncronos e um relógio de host mediria apenas
o enfileiramento.

---

## Estrutura do repositório

```text
.
├── cpu_openmp.cpp                  implementação CPU (OpenMP, schedule static)
├── gpu_cuda.cu                     kernel CUDA (16x16 threads, CUDA_CHECK)
├── slurm/
│   ├── comparativo_cpu_gpu.slurm   job que compila e executa ambos
│   ├── consolidar_resultados.sh    orquestra a consolidação
│   ├── analisar_cpu_gpu.py         parser dos logs → CSV + gráficos
│   ├── cpu-gpu-26514.out           log bruto do job válido
│   ├── cpu-gpu-26527.out           job inválido (fontes não encontradas)
│   └── resultados_cpu_gpu26514/    CSV consolidado + gráficos do pipeline
├── scripts/
│   └── gerar_figuras.py            figuras do artigo (PDF + PNG) a partir do CSV
├── artigo/                         artigo científico em LaTeX (ver artigo/README.md)
└── docs/                           protocolo agêntico e workflow do projeto
```

---

## Execução

> [!WARNING]
> Submeta o `job` **a partir da raiz do repositório**. O script faz
> `cd "$SLURM_SUBMIT_DIR"` e compila `cpu_openmp.cpp`/`gpu_cuda.cu` por
> caminho relativo — submeter de dentro de `slurm/` faz a compilação falhar
> com `No such file or directory`. Foi exatamente o que ocorreu no job
> `26527`, cujos resultados são inválidos.

### 1. Submeter o job no cluster

```bash
cd /caminho/do/repositorio        # raiz, onde estão os .cpp/.cu
sbatch slurm/comparativo_cpu_gpu.slurm
```

O script compila e executa as duas implementações para cada dimensão, no
mesmo nó, gravando `cpu-gpu-<JOBID>.out`.

### 2. Consolidar os resultados

```bash
slurm/consolidar_resultados.sh --dir slurm --saida slurm/resultados_cpu_gpu26514
```

Gera `resultados_detalhados.csv`, `execucoes.csv`, `relatorio.md` e quatro
gráficos.

### 3. Gerar as figuras do artigo

```bash
python3 scripts/gerar_figuras.py
```

O script localiza automaticamente o CSV consolidado em `slurm/` e
desconsidera consolidações cujo `job_id` não corresponda à pasta.

### 4. Compilar o artigo

```bash
cd artigo && latexmk -pdf -interaction=nonstopmode main.tex
```

Detalhes, dependências e checklist de submissão em [`artigo/README.md`](artigo/README.md).

### Execução manual (fora do SLURM)

```bash
g++ -O3 -march=native -fopenmp cpu_openmp.cpp -o cpu_openmp
nvcc -O3 -arch=sm_86 gpu_cuda.cu -o gpu_cuda

./cpu_openmp 2048
./gpu_cuda 2048
```

---

## Análise

### Escalabilidade segue $O(N^3)$

![Escalabilidade](artigo/figures/fig05_escalabilidade.png)

| Transição | Ideal | CPU | GPU (kernel) |
|---|---:|---:|---:|
| 1024 → 2048 (2×) | 8,000 | 9,249 (+15,6%) | 7,930 (−0,9%) |
| 2048 → 3072 (1,5×) | 3,375 | 3,345 (−0,9%) | 3,366 (−0,3%) |

O desvio da CPU aparece **só na primeira transição**: assinatura de um
limiar de cache (a matriz $B$ passa de ~4 MB para ~16 MB), não de
degradação contínua.

### Onde o tempo da GPU vai

![Composição](artigo/figures/fig04_composicao.png)

A fração de transferência cai de **12,8%** ($N=1024$) para **4,1%**
($N=3072$): o cálculo é $O(N^3)$, a transferência é $O(N^2)$. A banda
efetiva derivada converge para **~12,8 GB/s** nos três tamanhos, indicando
um limitante de barramento estável.

### Eficiência contra o pico

![Eficiência](artigo/figures/fig06_eficiencia.png)

O kernel ingênuo atinge **~6,2% do pico FP32** da A2 (valor de datasheet,
marcado para validação). Como a eficiência *cresce* levemente com $N$ e o
desempenho é constante, o limitante é o próprio kernel — um único
acumulador por thread e duas leituras globais por FMA — e não a banda de
memória.

---

## Limitações conhecidas

| Limitação | Consequência |
|---|---|
| Validação com $A=1$, $B=2$ | Todo elemento de $C$ vale $2N$; uma transposição de índices passaria no teste |
| Uma execução por ponto | Sem desvio padrão, IC ou coeficiente de variação |
| Sem contadores de hardware | Explicações de cache/ILP são inferências, não medições |
| Modelo da CPU não registrado | Não há cálculo de eficiência da CPU contra pico |
| Sem cuBLAS/OpenBLAS | Não há referência de teto prático |

O artigo detalha cada item na seção *Ameaças à validade* e propõe oito
melhorias priorizadas.

---

## Documentação

| Documento | Conteúdo |
|---|---|
| [`artigo/main.tex`](artigo/main.tex) | Artigo científico completo (LaTeX) |
| [`relatorio_comparativo_cpu_gpu.md`](relatorio_comparativo_cpu_gpu.md) | Relatório comparativo em Markdown, com diagramas Mermaid |
| [`slurm/resultados_cpu_gpu26514/relatorio.md`](slurm/resultados_cpu_gpu26514/relatorio.md) | Relatório gerado automaticamente pelo pipeline |
| [`AGENTS.md`](AGENTS.md) | Regras permanentes do projeto |
| [`docs/agentic/`](docs/agentic/) | Protocolo de contexto, workflow e rastreabilidade |

---

## Licença

Apache License 2.0 — Copyright 2026 William. Consulte [`README-AGENTIC.md`](README-AGENTIC.md)
para os detalhes de governança do projeto.
