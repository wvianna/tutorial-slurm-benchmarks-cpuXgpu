# Relatório — Benchmark CPU x GPU

## 1. Resumo das execuções

- Arquivos de saída analisados: **2**
- Registros de benchmark: **3**
- Dimensões avaliadas: **1024, 2048, 3072**

## 2. Ambiente de execução

| Arquivo | Job SLURM | Host | CPUs | GPUs | Dispositivo GPU |
|---|---:|---|---:|---:|---|
| cpu-gpu-26514.out | 26514 | pedro-alvares-cabral | 8.0 | 1.0 | NVIDIA A2 |
| cpu-gpu-26527.out | 26527 | pedro-alvares-cabral | 8.0 | - | - |

## 3. Resultados consolidados

Os valores abaixo representam a mediana das execuções para cada N.

| N | CPU (ms) | GPU kernel (ms) | GPU total (ms) | CPU GFLOP/s | GPU GFLOP/s | Speedup total |
|---:|---:|---:|---:|---:|---:|---:|
| 1024 | 699.04 | 7.75 | 8.89 | 3.07 | 276.95 | 78.59x |
| 2048 | 6465.32 | 61.49 | 65.53 | 2.66 | 279.38 | 98.65x |
| 3072 | 21628.65 | 206.97 | 215.82 | 2.68 | 280.15 | 100.22x |

## 4. Gráficos

### Tempos de execução

![Tempos de execução](01_tempos_execucao.png)

### Desempenho computacional

![GFLOP/s](02_gflops.png)

### Speedup

![Speedup](03_speedup.png)

### Composição do tempo GPU

![Composição GPU](04_composicao_gpu.png)

## 5. Considerações para interpretação

1. O tempo de kernel representa apenas a execução do código na GPU.
2. O tempo total da GPU inclui as operações medidas de transferência e execução, conforme a implementação do benchmark.
3. O speedup total é calculado dividindo o tempo CPU pelo tempo GPU total.
4. O speedup de kernel compara o tempo CPU com o tempo de kernel, não incluindo o custo total da utilização da GPU.
5. A comparação deve considerar que a implementação CPU e a GPU podem ter diferentes níveis de otimização.
6. Os resultados deste experimento são didáticos e não representam necessariamente o desempenho máximo dos equipamentos.

## 6. Validação

Não foram identificadas falhas de validação nos registros em que o resultado foi informado.

---

Relatório gerado automaticamente a partir dos arquivos `.out`.