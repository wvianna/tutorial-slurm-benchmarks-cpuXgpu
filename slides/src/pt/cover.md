<!-- .slide: class="center" -->

# SLURM na Prática

### Do primeiro job ao benchmark CPU × GPU no nó GPU

&nbsp;

William Vianna | Minicurso HPC | 2026

&nbsp;

*Partições `cpu` e `gpu` · NVIDIA A2 · CUDA 12.4*

---

<!-- .slide: class="center" -->

## Agenda

*5 blocos · exposição curta + prática guiada*

| # | Bloco | Tempo |
|---|---|---:|
| 1 | Por que SLURM e como o cluster funciona | 20 min |
| 2 | Conceitos, comandos e submissão de jobs | 40 min |
| 3 | Monitoramento, troubleshooting e boas práticas | 30 min |
| 4 | Estudo de caso: benchmark CPU × GPU | 60 min |
| 5 | Discussão dos resultados e extensões | 20 min |

---

<!-- .slide: class="center" -->

## Pré-requisitos

### O que você precisa saber

&nbsp;

- Acessar o cluster por SSH
- Navegar no terminal Linux (`cd`, `ls`, `cat`, `grep`)
- Noções básicas de compilação C/C++
- OpenMP e CUDA em nível introdutório

&nbsp;

> O foco é o **SLURM**: como pedir recursos, executar, monitorar e provar o resultado.
