# Tutorial SLURM — do básico ao avançado

[![QR code do repositório no GitHub](images/qrcode.png)](https://github.com/wvianna/tutorial-slurm-benchmarks-cpuXgpu)

Guia prático de operação de um cluster HPC gerenciado por **SLURM**, escrito
a partir de um ambiente real HPC Escola de Sagres (Rocky Linux 8.9, partições `cpu` e `gpu`, exemplos comparativos em nós com 8 CPUs e uma **NVIDIA A2**). Vai da conexão SSH ao *troubleshooting*, com
scripts prontos para copiar.

O repositório é um **tutorial** — e traz um **estudo de caso completo** para
fechar o ciclo: um *job* que compila e executa duas implementações do mesmo
produto de matrizes (CPU com **OpenMP**, GPU com **CUDA**), consolida os logs
e gera as figuras de um artigo científico. O comparativo **não é o assunto
principal**: é o SLURM sendo usado de ponta a ponta.

![SLURM](https://img.shields.io/badge/SLURM-tutorial-4a6fa5)
![HPC](https://img.shields.io/badge/HPC-cluster-0b5394)
![CUDA](https://img.shields.io/badge/CUDA-12.4-76b900)
![OpenMP](https://img.shields.io/badge/OpenMP-4.5-green)
![C++17](https://img.shields.io/badge/C%2B%2B-17-blue)
![LaTeX](https://img.shields.io/badge/LaTeX-artigo-008080)

---

## Comece por aqui

| Arquivo | O que é | Quando usar |
|---|---|---|
| [`TUTORIAL-SLURM.md`](TUTORIAL-SLURM.md) | Tutorial completo — 10 seções + apêndice, ~1.200 linhas, 55 blocos de código | Referência principal |
| [`slides/index.html`](slides/index.html) | Slides do minicurso em Reveal.js — 10 capítulos, do primeiro job ao estudo de caso | Apresentação ou estudo guiado |
| [`TUTORIAL-SLURM-RESUMO.txt`](TUTORIAL-SLURM-RESUMO.txt) | Resumo executivo de uma página com a trilha de estudo | Antes de mergulhar no tutorial |
| [`slurm/comparativo_cpu_gpu.slurm`](slurm/comparativo_cpu_gpu.slurm) | *Job* real e comentado, com `#SBATCH` de CPU e GPU | Modelo para o seu próprio *job* |
| [`slurm/consolidar_resultados.sh`](slurm/consolidar_resultados.sh) | Orquestra a consolidação dos artefatos | Fechar o ciclo de medição |
| [`slurm/analisar_cpu_gpu.py`](slurm/analisar_cpu_gpu.py) | *Parser* dos logs → CSV + gráficos | Extrair métricas da saída |
| [`scripts/gerar_figuras.py`](scripts/gerar_figuras.py) | CSV → figuras PDF/PNG | Publicação |
| [`artigo/`](artigo/) | Artigo científico em LaTeX | Divulgação formal |

### Mapa do tutorial

```mermaid
flowchart TD
    A["1. Introdução<br/>o que é SLURM"] --> B["2. Conexão SSH<br/>chaves, túneis, ~/.ssh/config"]
    B --> C["3. Conceitos<br/>job · nó · partição · estado"]
    C --> D["4. Comandos básicos<br/>sinfo · scontrol · squeue · scancel"]
    D --> E["5. Submissão<br/>sbatch · srun · arrays · %j"]
    E --> F["6. Monitoramento<br/>squeue · sacct · perf"]
    F --> G["7. Avançado<br/>dependências · afinidade · MPS"]
    G --> H["8. Troubleshooting<br/>PENDING · OOM · GPU ausente"]
    H --> I["9. Boas práticas"]
    I --> J["Estudo de caso<br/>benchmark CPU vs GPU"]

    style J fill:#fff4e5,stroke:#ef6c00
```

### Conteúdo do tutorial

| Seção | Destaques |
|---|---|
| 1. Introdução | componentes (`slurmctld`, `slurmd`), diagrama do cluster |
| 2. Conexão SSH | 7 formas de acesso, conversão de chave PuTTY, túnel e SOCKS |
| 3. Conceitos | arquitetura, prioridade, 8 estados de *job*, 20+ variáveis |
| 4. Comandos básicos | `sinfo`, `scontrol`, `lscpu`, `nvidia-smi`, tabela rápida |
| 5. Submissão | *job* básico, GPU, MPI, OpenMP, *array*, `srun` interativo |
| 6. Monitoramento | formatos personalizados de `squeue`, histórico com `sacct` |
| 7. Avançado | `afterok`, afinidade CPU/GPU, *checkpoint*, notificações |
| 8. Troubleshooting | 5 problemas comuns, *checklist* de depuração, *profiling* |
| 9. Boas práticas | tempo/memória realistas, *array* vs laço, exemplo completo |
| 10. Referência rápida | tabela de comandos e opções mais usadas |
| Apêndice | *quick start* de 5 minutos, árvore de decisão, progressão |

### Primeiros cinco comandos

```bash
ssh usuario@mgt1.seu-cluster                      # 1. entrar no nó de login
sinfo -o "%20P %5a %10l %6D %10T %N"              # 2. ver partições e nós
srun -p gpu --gres=gpu:1 nvidia-smi               # 3. testar a GPU alocada
sbatch slurm/comparativo_cpu_gpu.slurm            # 4. submeter (da RAIZ do repo)
squeue --me && sacct -j <JOBID> --format=JobID,State,Elapsed,MaxRSS
```

> [!TIP]
> `sbatch --test-only` valida o *job* sem colocá-lo na fila. Use antes de
> submeter qualquer coisa que vá consumir GPU.

---

## Estudo de caso: comparativo CPU vs GPU

Até aqui, SLURM como ferramenta. A partir daqui, SLURM **em uso**: um único
*job* reserva 8 CPUs e 1 GPU, compila as duas implementações, executa três
tamanhos de matriz e grava um log do qual **tudo** o que aparece abaixo é
derivado — nenhum número é transcrito à mão.

Ambiente medido: 8 CPUs + 1 GPU **NVIDIA A2**, CUDA 12.4, driver 550.54.14.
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

### O que o job do caso faz

O *job* é a única entrada do sistema: ele compila, executa e grava um log.
Todo o resto do repositório é derivado desse log.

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

Três camadas, nesta ordem de prioridade: **documentação de SLURM**,
**laboratório do caso** e **publicação**.

```text
.
├── TUTORIAL-SLURM.md               tutorial completo (10 seções + apêndice)
├── TUTORIAL-SLURM-RESUMO.txt       resumo executivo e trilha de estudo
│
├── slurm/
│   ├── comparativo_cpu_gpu.slurm   job do estudo de caso (compila + executa)
│   ├── consolidar_resultados.sh    orquestra a consolidação
│   ├── analisar_cpu_gpu.py         parser dos logs → CSV + gráficos
│   ├── cpu-gpu-26514.out           log bruto do job válido
│   ├── cpu-gpu-26527.out           job inválido (fontes não encontradas)
│   └── resultados_cpu_gpu26514/    CSV consolidado + gráficos do pipeline
├── cpu_openmp.cpp                  implementação CPU (OpenMP, schedule static)
├── gpu_cuda.cu                     kernel CUDA (16x16 threads, CUDA_CHECK)
│
├── scripts/
│   ├── gerar_figuras.py            figuras do artigo (PDF + PNG) a partir do CSV
│   ├── instalar_texlive_rocky.sh   instalação do TeX Live (com root)
│   └── instalar_texlive_extras.sh  complementos sem root (cleveref, babel-pt)
├── artigo/                         artigo científico em LaTeX (ver artigo/README.md)
├── relatorio_comparativo_cpu_gpu.md  relatório em Markdown com diagramas Mermaid
└── docs/                           protocolo agêntico e workflow do projeto
```

---

## Executando o estudo de caso

Os quatro passos abaixo formam o pipeline completo. Cada um exercita um
recurso diferente do SLURM — submissão, alocação de GPU, coleta de artefatos
e pós-processamento fora do cluster.

| Passo | O que exercita | Seção do tutorial |
|---|---|---|
| 1. `sbatch` | submissão, `#SBATCH` de CPU e GPU, `--gres` | §5.1, §5.2 |
| 2. consolidar | coleta dos artefatos do *job* | §9 |
| 3. figuras | pós-processamento local | §9 |
| 4. artigo | publicação | — |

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

## O que os números ensinam

Medir no cluster é diferente de medir na estação de trabalho: o *job* roda em
um nó alocado, divide CPU e GPU com o sistema e a única evidência confiável é
o que ficou gravado no log. As três leituras abaixo saem diretamente de
`slurm/cpu-gpu-26514.out`.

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

## Limitações do estudo de caso

Nada aqui é limitação do SLURM: são limites do experimento usado como
exemplo. O tutorial permanece válido; o que precisa de ressalva é a medição.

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
| [`TUTORIAL-SLURM.md`](TUTORIAL-SLURM.md) | Tutorial SLURM completo, com diagramas, tabelas e scripts |
| [`TUTORIAL-SLURM-RESUMO.txt`](TUTORIAL-SLURM-RESUMO.txt) | Resumo executivo e progressão de aprendizado |
| [`slurm/comparativo_cpu_gpu.slurm`](slurm/comparativo_cpu_gpu.slurm) | *Job* comentado, pronto para adaptar |
| [`artigo/main.tex`](artigo/main.tex) | Artigo científico completo (LaTeX) |
| [`relatorio_comparativo_cpu_gpu.md`](relatorio_comparativo_cpu_gpu.md) | Relatório comparativo em Markdown, com diagramas Mermaid |
| [`slurm/resultados_cpu_gpu26514/relatorio.md`](slurm/resultados_cpu_gpu26514/relatorio.md) | Relatório gerado automaticamente pelo pipeline |
| [`AGENTS.md`](AGENTS.md) | Regras permanentes do projeto |
| [`docs/agentic/`](docs/agentic/) | Protocolo de contexto, workflow e rastreabilidade |

---

## Licença

Apache License 2.0 — Copyright 2026 William. Consulte [`README-AGENTIC.md`](README-AGENTIC.md)
para os detalhes de governança do projeto.
