# Relatório Comparativo — `cpu_openmp.cpp` vs `gpu_cuda.cu`

**Projeto:** benchmark educacional de HPC — CPU (OpenMP) vs GPU (CUDA)
**Alvo de execução:** cluster SLURM, nó `pedro-alvares-cabral`, 8 CPUs + 1 NVIDIA A2
**Arquivos analisados:** `cpu_openmp.cpp`, `gpu_cuda.cu`
**Contexto de apoio:** `slurm/comparativo_cpu_gpu.slurm`, `slurm/consolidar_resultados.sh`, `slurm/analisar_cpu_gpu.py`, `slurm/resultados_cpu_gpu26514/*.csv`

---

## 1. Finalidade do experimento

Os dois arquivos implementam **exatamente o mesmo experimento numérico** — a multiplicação de duas matrizes densas $N \times N$ em `float` (FP32) — usando **duas tecnologias de paralelismo diferentes**:

| Arquivo | Backend | Modelo de paralelismo | Unidade de trabalho |
|---|---|---|---|
| `cpu_openmp.cpp` | GCC + `-fopenmp` | Memória compartilhada, *fork-join* | 1 linha da matriz por thread |
| `gpu_cuda.cu` | NVCC + CUDA Runtime | SIMT, *grid* de blocos e threads | 1 elemento $C_{ij}$ por thread |

O objetivo declarado no código é **medir tempo de execução e calcular GFLOP/s**, de modo a quantificar o *speedup* da GPU em relação à CPU. O experimento é deliberadamente **simétrico**:

- ambos recebem $N$ por linha de comando (`argv[1]`, padrão 1024);
- ambos preenchem $A$ com `1.0f` e $B$ com `2.0f`;
- ambos partem do princípio de que **todo** elemento de $C$ deve valer $2N$ e validam com `max_error < 0.01f`;
- ambos calculam GFLOP/s com a mesma fórmula $2N^3 / (t \cdot 10^6)$;
- ambos retornam código de saída diferente de zero em caso de falha de validação.

Essa simetria é o que torna a comparação legítima: **mesma matemática, mesmo critério de acerto, mesma métrica de desempenho**. A diferença está no *hardware alvo* e, consequentemente, na forma de expressar o paralelismo.

### Escopo real do benchmark

O experimento mede uma multiplicação de matrizes **ingênua (sem tiling, sem BLAS)**. Portanto ele não mede o pico do hardware, e sim:

1. a eficácia do **paralelismo trivial** (paralelizar laços sem otimizar memória);
2. o **impacto da hierarquia de memória** em cada arquitetura;
3. o **custo de orquestração** (transferências PCIe no caso da GPU).

---

## 2. Visão geral do pipeline

```mermaid
flowchart TD
    A["slurm/comparativo_cpu_gpu.slurm<br/>#SBATCH: 8 CPUs, 1 GPU, 12G"] --> B["Compilação<br/>g++ -O3 -march=native -fopenmp<br/>nvcc -O3 -arch=sm_86"]
    B --> C{"Loop de dimensões<br/>N = 1024, 2048, 3072"}
    C --> D["cpu_openmp N"]
    C --> E["gpu_cuda N"]
    D --> F["stdout: tempo, GFLOP/s, validação"]
    E --> F
    F --> G["cpu-gpu-JOBID.out"]
    G --> H["slurm/consolidar_resultados.sh"]
    H --> I["slurm/analisar_cpu_gpu.py<br/>regex + mediana"]
    I --> J["resultados_detalhados.csv<br/>execucoes.csv<br/>4 gráficos PNG<br/>relatorio.md"]

    style A fill:#e8eefc,stroke:#4a6fa5
    style B fill:#e8eefc,stroke:#4a6fa5
    style D fill:#e6f4ea,stroke:#2e7d32
    style E fill:#fdecea,stroke:#c62828
    style J fill:#fff4e5,stroke:#ef6c00
```

Observação importante sobre o pipeline: o mesmo script compila **e** executa. Logo, o artefato medido é sempre o binário gerado naquele job — não há risco de comparar binários de builds diferentes.

---

## 3. Comparação estrutural, linha a linha

```mermaid
flowchart LR
    subgraph CPU["cpu_openmp.cpp"]
        C1["main(argc, argv)"] --> C2["N = atoi(argv[1]) ou 1024"]
        C2 --> C3["std::vector&lt;float&gt; A, B, C<br/>(heap do host)"]
        C3 --> C4["steady_clock :: start"]
        C4 --> C5["#pragma omp parallel for<br/>schedule(static)<br/>for i in 0..N"]
        C5 --> C6["for j / for k<br/>sum += A[i][k] * B[k][j]"]
        C6 --> C7["steady_clock :: end"]
        C7 --> C8["validação 2N + GFLOP/s"]
    end

    subgraph GPU["gpu_cuda.cu"]
        G1["main(argc, argv)"] --> G2["N = atoi(argv[1]) ou 1024"]
        G2 --> G3["cudaGetDeviceProperties"]
        G3 --> G4["std::vector host A, B, C<br/>cudaMalloc dA, dB, dC"]
        G4 --> G5["steady_clock :: total_start"]
        G5 --> G6["cudaMemcpy H2D (A, B)"]
        G6 --> G7["cudaEventRecord start"]
        G7 --> G8["matmul&lt;&lt;&lt;blocks, threads&gt;&gt;&gt;<br/>16x16 threads"]
        G8 --> G9["cudaEventRecord stop + sync"]
        G9 --> G10["cudaMemcpy D2H (C)"]
        G10 --> G11["steady_clock :: total_end"]
        G11 --> G12["validação 2N + GFLOP/s<br/>kernel e total"]
    end

    style CPU fill:#e6f4ea,stroke:#2e7d32
    style GPU fill:#fdecea,stroke:#c62828
```

### 3.1 Tabela comparativa

| Aspecto | `cpu_openmp.cpp` | `gpu_cuda.cu` |
|---|---|---|
| Cabeçalho específico | `<omp.h>` | `<cuda_runtime.h>` |
| Tratamento de erro | Ausente (assume sucesso) | Macro `CUDA_CHECK` em **toda** chamada da API |
| Identificação do hardware | `omp_get_max_threads()` | `cudaGetDeviceProperties()` → nome da GPU |
| Memória | Apenas `std::vector` no host | `std::vector` no host **+** `cudaMalloc` no device |
| Expressão do paralelismo | `#pragma omp parallel for schedule(static)` | `dim3 threads(16,16)`, `dim3 blocks(⌈N/16⌉, ⌈N/16⌉)` |
| Granularidade | 1 thread = 1 linha completa ($N^2$ FLOPs) | 1 thread = 1 elemento ($2N$ FLOPs) |
| Trabalhadores paralelos | 8 (definido por `OMP_NUM_THREADS`) | $N^2$ threads lógicas (1.048.576 em $N=1024$; 9.437.184 em $N=3072$) |
| Linha do tempo medida | **1** intervalo (`steady_clock`) | **2** intervalos: kernel (eventos CUDA) + total (`steady_clock`) |
| Métricas de tempo impressas | `Tempo CPU` | `Tempo kernel CUDA` **e** `Tempo GPU total` |
| GFLOP/s reportado | 1 valor | 1 valor (calculado sobre o **tempo de kernel**) |
| Liberação de recursos | Automática (RAII) | Explícita: `cudaEventDestroy` + `cudaFree` |
| Sensibilidade a `-arch` | `-march=native` | `-arch=sm_86` (correto para a A2, que é GA10x/Ampere) |

---

## 4. Mapeamento do paralelismo — por que o desempenho muda tanto

### 4.1 CPU: paralelismo sobre linhas

```mermaid
flowchart TB
    subgraph T0["Thread 0"]
        R0["linha i = 0<br/>C[0][*]"]
    end
    subgraph T1["Thread 1"]
        R1["linha i = 1<br/>C[1][*]"]
    end
    subgraph TN["Thread 7"]
        RN["linha i = N-1<br/>C[N-1][*]"]
    end
    A["A (N x N)<br/>leitura sequencial<br/>por linha ✔"] --> R0
    A --> R1
    A --> RN
    B["B (N x N)<br/>leitura em COLUNA<br/>stride = N*4 bytes ✘"] --> R0
    B --> R1
    B --> RN

    style B fill:#ffebee,stroke:#c62828
    style A fill:#e6f4ea,stroke:#2e7d32
```

O laço interno é `sum += A[i*N+k] * B[k*N+j]`. Com `i` fixo e `j` variando no laço do meio, o acesso a `B` **salta de N em N elementos** (`B[k*N+j]`), ou seja, a cada iteração do laço `k` o programa toca uma **linha de cache diferente** (para $N \ge 16$ em FP32, 64 bytes = 16 floats). O resultado é:

- **péssima localidade espacial** em `B` — 1 float útil por linha de cache carregada;
- pressão sobre L2/L3 e sobre a **TLB** quando $B = 4N^2$ bytes excede o cache;
- reuso apenas temporário: `B` inteiro ($4N^2$ B) precisa caber no cache para que as repetições sejam baratas.

Para $N=1024$, $B$ = 4 MB (provavelmente residente em L3); para $N=3072$, $B$ = 36 MB (já não cabe). Isso é consistente com a **queda de 3,07 → 2,66 GFLOP/s** observada entre $N=1024$ e $N=2048$ e com sua estabilização em ~2,68 em $N=3072$.

> **Nota:** essa é uma hipótese explicativa forte e coerente com os números, mas **não foi confirmada por contadores de hardware** (`perf`, PAPI). O experimento não coleta eventos de cache miss.

### 4.2 GPU: paralelismo sobre elementos, com padrão de acesso cooperativo

```mermaid
flowchart TB
    subgraph GRID["Grade de blocos: ceil(N/16) x ceil(N/16)"]
        direction TB
        subgraph BLK["Bloco (bx, by) — 16 x 16 threads"]
            direction LR
            W0["thread(0,0)<br/>C[r][c]"]
            W1["thread(1,0)<br/>C[r][c+1]"]
            W15["thread(15,0)<br/>C[r][c+15]"]
        end
    end
    W0 --> K1["for k in 0..N<br/>A[row*N+k] &nbsp;→ broadcast<br/>B[k*N+col] &nbsp;→ coalesced"]
    W1 --> K1
    W15 --> K1
    K1 --> OUT["C[row*N+col] = sum"]

    style W0 fill:#fdecea,stroke:#c62828
    style W1 fill:#fdecea,stroke:#c62828
    style W15 fill:#fdecea,stroke:#c62828
```

Aqui o padrão de acesso é **acidentalmente bom**:

- `col = blockIdx.x * 16 + threadIdx.x` — threads consecutivas em `x` acessam `col` consecutivos, logo `B[k*N+col]` é **coalesced** (um warp cobre 32 floats contíguos = 128 bytes);
- `row` é constante dentro de uma linha do bloco, logo `A[row*N+k]` é **broadcast** para os 16 threads — um único acesso servido pelo cache;
- a GPU tem latência escondida por hardware: enquanto um warp espera memória, dezenas de outros avançam. Isso absorve a falta de *blocking*/tiling que penaliza a CPU.

O que **limita** este kernel:

1. **Cadeia de dependência serial em `sum`** — há apenas 1 acumulador por thread, e cada FMA depende do anterior. A latência de FMA (~4 ciclos) não é preenchida com ILP suficiente.
2. **2 leituras de memória global por 1 FMA** — sem *shared memory tiling*, a razão FLOP/byte efetiva é baixa.
3. **Nenhum `__restrict__`, nenhum `#pragma unroll`**, sem *double buffering*.
4. `16x16 = 256` threads por bloco é uma escolha razoável de ocupação, mas `matmul` não usa `__launch_bounds__`.

O resultado medido — **~280 GFLOP/s estáveis** em todos os $N$ — corresponde a cerca de **6% do pico FP32** de uma A2 (~4,5 TFLOP/s teóricos). A estabilidade do valor entre $N=1024$ e $N=3072$ é um bom indicador de que o kernel é limitado por **instruções/latência por thread**, e não pelo tamanho do problema.

---

## 5. Metodologia de medição — a diferença mais importante do relatório

```mermaid
sequenceDiagram
    autonumber
    participant H as Host (CPU do nó)
    participant D as Device (NVIDIA A2)

    Note over H: cudaMalloc (fora de qualquer cronômetro)
    H->>H: total_start = steady_clock::now()
    H->>D: cudaMemcpy H2D — A (síncrono, página não-fixada)
    H->>D: cudaMemcpy H2D — B (síncrono, página não-fixada)
    H->>H: cudaEventRecord(start)
    H->>D: matmul<<<blocks, threads>>>(dA, dB, dC, N)
    D-->>D: executa o kernel
    H->>H: cudaEventRecord(stop)
    H->>H: cudaEventSynchronize(stop)
    Note over H,D: kernel_ms = cudaEventElapsedTime(start, stop)
    D->>H: cudaMemcpy D2H — C (síncrono)
    H->>H: total_end = steady_clock::now()
    Note over H: total_ms = total_end - total_start
```

| Intervalo | CPU (`cpu_openmp.cpp`) | GPU (`gpu_cuda.cu`) |
|---|---|---|
| O que entra no tempo reportado | Somente o laço de cálculo | `kernel`: só o kernel<br/>`total`: H2D(A) + H2D(B) + kernel + D2H(C) |
| Alocação de memória | Fora (construtor de `std::vector`) | Fora (`cudaMalloc` antes de `total_start`) |
| Inicialização de dados | Fora | Fora |
| Validação (`max_error`) | Fora | Fora |
| Relógio | `std::chrono::steady_clock` (monotônico) | `steady_clock` + `cudaEvent` (precisão de GPU) |
| Sincronização | Implícita (barreira do `parallel for`) | Explícita (`cudaEventSynchronize`) |

### Assimetrias que afetam a interpretação

1. **O GFLOP/s da GPU usa o tempo de kernel, não o total.** É a métrica "generosa", que isola a capacidade de cálculo pura.
2. **O `speedup_total` é conservador para a GPU** — ele paga as transferências, algo que a CPU não precisa fazer porque os dados já estão na memória que ela usa.
3. **`cudaMalloc` + `cudaMemcpy` paginado** é o caminho mais lento de transferência. O driver copia primeiro para um *staging buffer* fixado. *Pinned memory* (`cudaMallocHost`) + `cudaMemcpyAsync` com *streams* reduziria bastante essa parcela — que é justamente a diferença entre `speedup_kernel` e `speedup_total`.
4. Ambos os tempos usam a **mesma implementação algorítmica ingênua**. Isso é bom para justiça de comparação, mas significa que **nenhum dos dois está otimizado**: o número final reflete a *arquitetura com código ingênuo*, não o potencial de cada plataforma.

### Composição do tempo da GPU

```mermaid
pie showData
    title N = 1024 — 8,895 ms no total (medido)
    "Kernel CUDA" : 7.754
    "Transferências H2D + D2H" : 1.141
```

```mermaid
pie showData
    title N = 3072 — 215,822 ms no total (medido)
    "Kernel CUDA" : 206.965
    "Transferências H2D + D2H" : 8.857
```

O peso das transferências cai de **12,8%** ($N=1024$) para **4,1%** ($N=3072$) — comportamento esperado: o custo de transferência cresce com $O(N^2)$, enquanto o custo de cálculo cresce com $O(N^3)$. **Quanto maior o problema, menos relevante é a transferência** — a lei de Amdahl aplicada ao PCIe.

---

## 6. Análise assintótica e intensidade aritmética

| Grandeza | Complexidade | CPU | GPU |
|---|---|---|---|
| Operações de ponto flutuante | $O(N^3)$, exatamente $2N^3$ | idêntico | idêntico |
| Memória dos dados | $O(N^2)$, $3 \times 4N^2$ bytes | idêntico | idêntico |
| Tráfego de rede/PCIe | — | nenhum | $O(N^2)$, $2 \times 4N^2$ B |
| Intensidade aritmética *ideal* | $2N^3 / 12N^2 = N/6$ FLOP/byte | 171 (N=1024) → 512 (N=3072) | idem |
| Intensidade *efetiva* do código ingênuo | ~$1/8$ FLOP/byte | muito abaixo do ideal | muito abaixo do ideal |

Com intensidade aritmética ideal acima de 100 FLOP/byte, o problema **deveria ser limitado por cálculo** (compute-bound) nas duas plataformas. O fato de ambos entregarem ~5% do pico mostra que o código ingênuo **transforma um problema compute-bound em memory-bound** — conclusão central do experimento.

```mermaid
quadrantChart
    title Perfil das duas implementações
    x-axis "Baixo reuso de cache" --> "Alto reuso de cache"
    y-axis "Baixa ocupação de unidades de cálculo" --> "Alta ocupação de unidades de cálculo"
    quadrant-1 "Otimizado"
    quadrant-2 "Limitado por latência"
    quadrant-3 "Limitado por memória"
    quadrant-4 "Limitado por paralelismo"
    "CPU OpenMP (i-j-k)": [0.15, 0.28]
    "GPU CUDA (ingênuo, 16x16)": [0.62, 0.22]
```

---

## 7. Resultados medidos (job SLURM 26514)

Ambiente: host `pedro-alvares-cabral`, 8 CPUs, 1 GPU **NVIDIA A2**, CUDA 12.4, driver 550.54.14.

| N | CPU (ms) | Kernel GPU (ms) | GPU total (ms) | CPU GFLOP/s | GPU GFLOP/s | Speedup total | Speedup kernel |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1024 | 699,04 | 7,75 | 8,89 | 3,07 | 276,95 | **78,59×** | 90,15× |
| 2048 | 6.465,32 | 61,49 | 65,53 | 2,66 | 279,38 | **98,65×** | 105,14× |
| 3072 | 21.628,65 | 206,97 | 215,82 | 2,68 | 280,15 | **100,22×** | 104,50× |

Todas as seis execuções passaram na validação (`OK`).

```mermaid
xychart-beta
    title "Speedup total da GPU sobre a CPU (tempos medidos)"
    x-axis ["N=1024", "N=2048", "N=3072"]
    y-axis "Speedup (x)" 0 --> 120
    bar [78.59, 98.65, 100.22]
```

```mermaid
xychart-beta
    title "GPU: GFLOP/s estável com o crescimento de N"
    x-axis ["N=1024", "N=2048", "N=3072"]
    y-axis "GFLOP/s" 250 --> 290
    line [276.95, 279.38, 280.15]
```

```mermaid
xychart-beta
    title "CPU: GFLOP/s degrada com o crescimento de N"
    x-axis ["N=1024", "N=2048", "N=3072"]
    y-axis "GFLOP/s" 2 --> 4
    line [3.07, 2.66, 2.68]
```

### Leitura dos números

- **O speedup cresce com $N$ e satura em ~100×.** O ganho adicional vem menos da GPU ficando melhor e mais da **CPU ficando proporcionalmente pior** (GFLOP/s cai 13% de 1024 → 2048) e da **amortização das transferências**.
- **A GPU tem desempenho praticamente constante** (277 → 280 GFLOP/s, +1,2% em 3× o tamanho). Isso indica ausência de gargalo de memória no device — o kernel é limitado por ILP/latência por thread.
- **A CPU perde eficiência ao crescer $N$**, o que é a assinatura clássica de *cache thrashing* no acesso `B[k*N+j]`.
- Escalabilidade cúbica conferida: dobrando $N$ espera-se **8×**.
  - CPU 1024→2048: **9,25×** (14% pior que o ideal — penalidade de memória);
  - GPU 1024→2048: **7,93×** (≈ ideal);
  - CPU 2048→3072: **3,35×**; GPU 2048→3072: **3,37×** (ideal seria 3,375×).
- O `speedup_kernel` é maior que o `speedup_total` em $N=1024$ (90,15× vs 78,59×), o que quantifica **exatamente o preço das transferências** naquele tamanho.

---

## 8. Diagnóstico por arquivo

### 8.1 `cpu_openmp.cpp`

**Pontos fortes**
- Código mínimo, legível, sem dependências além de OpenMP.
- `schedule(static)` é adequado: carga homogênea entre linhas.
- Medição limpa: apenas o laço de cálculo, sem ruído de inicialização.
- `std::vector` + RAII, sem vazamentos.

**Fragilidades**
- **Ordem de laços `i-j-k`**: péssima localidade em `B`. Trocar para `i-k-j` (com acumulação em `C[i][j]`) ou, melhor, *blocking*, mudaria o patamar de GFLOP/s significativamente.
- **Sem `collapse`/vetorização explícita**; `-O3 -march=native` provavelmente vetoriza o laço `k` parcialmente, mas o padrão de acesso impede ganhos maiores.
- **Lê `omp_get_max_threads()` apenas para imprimir** — não há verificação de que o paralelismo realmente ocorreu (seria útil registrar a largura de banda efetiva).
- Não verifica se `OMP_NUM_THREADS` foi respeitado nem mede variação entre execuções.

### 8.2 `gpu_cuda.cu`

**Pontos fortes**
- **Macro `CUDA_CHECK` em toda chamada** — robustez muito acima do padrão de código didático.
- Separa **kernel** de **total**: permite distinguir custo de cálculo de custo de movimentação de dados.
- Uso correto de `cudaEvent` para medir o kernel (a única forma precisa na GPU, já que lançamentos são assíncronos).
- Grade 2D com `ceil` na divisão (`(N+15)/16`) — trata corretamente $N$ não múltiplo de 16, e o `if (row < N && col < N)` previne escrita fora dos limites.
- `-arch=sm_86` correto para a A2.
- Liberação explícita de todos os recursos.

**Fragilidades**
- **Kernel ingênuo**: sem *shared memory tiling*, sem múltiplos acumuladores, sem `__restrict__`, sem `#pragma unroll`. Daí os ~6% do pico FP32.
- **`cudaMalloc`/`cudaMemcpy` síncronos com memória paginada** — a forma mais lenta de transferir.
- `cudaGetLastError()` verifica o lançamento, mas **não verifica erros assíncronos** após a sincronização do evento (uma falha dentro do kernel poderia passar se o `cudaMemcpy` posterior não falhasse).
- `dC` é alocado sem inicialização — seguro aqui porque o kernel escreve todos os elementos, mas é uma dependência implícita não documentada.
- O GFLOP/s reportado usa **apenas** o tempo de kernel; não há um GFLOP/s "ponta a ponta" para comparação com o total.

---

## 9. Limitações metodológicas do experimento (valem para os dois)

1. **A validação é quase tautológica.** Como $A$ e $B$ são constantes, **todos** os elementos de $C$ valem $2N$. Uma troca de índices (`row`↔`col`) ou um erro de transposição **não seria detectado**. Além disso, $2N \le 6144$ é exatamente representável em FP32 e a soma de `2.0f` repetida é exata, então `max_error = 0` é o resultado esperado por construção — não uma evidência de qualidade numérica.
   *Recomendação:* usar `A`/`B` pseudoaleatórios e comparar contra uma referência calculada em CPU com `double`.
2. **Uma execução por dimensão.** O código não faz *repetições* nem *warm-up*; o consolidador tira a mediana, mas com $n=1$ a mediana é o próprio valor. Não há **desvio-padrão, IC ou coeficiente de variação**.
3. **Sem controle de frequência/thermals.** Não há registro de *clock* real da CPU/GPU durante a execução.
4. **Sem contadores de hardware.** As explicações de gargalo (cache, TLB, ILP) são **inferências** a partir de tempos, não medições.
5. **Escopo limitado.** Até $N=3072$ e apenas FP32. Não há sweep de tamanhos de bloco, nem comparação com uma referência cuBLAS/OpenBLAS.
6. **Assimetria de instrumentação**: GPU tem duas métricas de tempo, CPU tem uma. Comparar `cpu_ms` com `gpu_kernel_ms` é legítimo; comparar com `gpu_total_ms` é mais justo do ponto de vista de "tempo até o resultado".

---

## 10. Recomendações de evolução

```mermaid
flowchart LR
    P["Código atual<br/>ingênuo"] --> A1["CPU: reordenar laços i-k-j<br/>+ blocking 64x64"]
    P --> A2["GPU: tiling em shared memory<br/>+ 4 acumuladores + unroll"]
    P --> A3["GPU: pinned memory<br/>+ cudaMemcpyAsync e streams"]
    P --> A4["Validação: dados aleatórios<br/>+ referência em double"]
    P --> A5["Metrologia: 10-30 repetições<br/>+ mediana, desvio, IC 95%"]
    A1 --> R["Curva de eficiência<br/>% do pico teórico"]
    A2 --> R
    A3 --> R
    A4 --> R
    A5 --> R
    R --> S["Comparação honesta<br/>CPU vs GPU vs cuBLAS/OpenBLAS"]

    style P fill:#e8eefc,stroke:#4a6fa5
    style S fill:#fff4e5,stroke:#ef6c00
```

| Prioridade | Ação | Ganho esperado |
|---|---|---|
| Alta | Reordenar laços da CPU para `i-k-j` | 3-10× em GFLOP/s só por localidade |
| Alta | *Tiling* em `__shared__` no kernel CUDA | 2-5× no kernel |
| Alta | Validação com dados aleatórios + referência `double` | corrige o teste, não o desempenho |
| Média | `cudaMallocHost` + `cudaMemcpyAsync` + 2 *streams* | reduz a parcela de 4-13% do tempo total |
| Média | Repetir cada medição $n \ge 10$ e reportar dispersão | confiabilidade estatística |
| Baixa | Comparar com `cuBLAS`/`OpenBLAS` | estabelece o teto prático |
| Baixa | Coletar `perf`/`ncu` na CPU/GPU | confirma as hipóteses de gargalo |

---

## 11. Conclusão

Os dois arquivos são **duas expressões do mesmo experimento** e devem ser lidos em conjunto:

1. **Mesma carga de trabalho** ($2N^3$ FLOPs, $3N^2$ floats) e **mesma validação** — o que diferencia é a plataforma e o modelo de paralelismo.
2. **Mesmo grau de ingenuidade algorítmica** — nenhum usa *blocking*/tiling. Isso é metodologicamente justo para comparar arquiteturas, mas significa que os dois números estão **muito abaixo do potencial** de cada hardware.
3. **A GPU venceu por ~80-100×** no ambiente medido (A2 de entrada, 8 núcleos de CPU), com desempenho **estável** e escalabilidade cúbica quase perfeita.
4. **A CPU degrada com $N$** (3,07 → 2,68 GFLOP/s), revelando que o laço `i-j-k` é limitado por memória, não por cálculo.
5. **O custo de transferência é relevante apenas para problemas pequenos** (12,8% em $N=1024$, 4,1% em $N=3072$) — a GPU só compensa quando há trabalho suficiente para amortizar o PCIe.

**Mensagem final para HPC/IA:** o ganho de ~100× não vem de "a GPU ser 100× mais rápida" — vem de **paralelismo massivo ($10^6$ threads contra 8) somado a um padrão de acesso que a arquitetura da GPU absorve bem**. Ao mesmo tempo, o teto de ~6% do pico em ambas as plataformas mostra que **a escolha do algoritmo de memória importa mais que a escolha do hardware** — exatamente a lição que o laboratório pretende ensinar e o motivo pelo qual, em produção, se usa cuBLAS/OpenBLAS em vez de laços ingênuos.

---

### Anexo — como reproduzir

```bash
sbatch slurm/comparativo_cpu_gpu.slurm     # submeter da RAIZ do repositório
slurm/consolidar_resultados.sh --dir slurm --saida slurm/resultados_cpu_gpu26514
```
