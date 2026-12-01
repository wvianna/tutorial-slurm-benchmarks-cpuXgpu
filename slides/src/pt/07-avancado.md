<!-- .slide: class="center" -->

## Capítulo 7

# Tópicos avançados

*Automatizar a orquestração é o que separa um teste de um experimento.*

---

## Dependências entre jobs

```bash
# job2 só começa se job1 terminar com sucesso
sbatch --dependency=afterok:26514 job2.slurm

# Tipos úteis
# afterok   → sucesso
# afterany  → terminou de qualquer forma
# afternotok→ falhou
# afterok:1,2,3 → todos com sucesso
```

- Útil para pipelines: compilar → executar → consolidar
- Dependência de array: `afterok:26514_*`
- Se o job anterior falhar, o dependente não roda

---

## Checkpoint e requeue

```bash
#SBATCH --signal=SIGUSR1@120
#SBATCH --requeue

checkpoint() {
    echo "Salvando estado..."
    ./salvar_estado.sh
    exit 0
}
trap checkpoint SIGUSR1

./programa_longo --resume
```

- O sinal chega 120 s antes do fim do `--time`
- `--requeue` permite retomar após falha de nó
- O programa precisa saber continuar de onde parou

---

## Afinidade de CPU e GPU

```bash
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:1

srun --cpu-bind=cores ./programa
```

- `--cpu-bind=cores` amarra threads a núcleos físicos
- Evita migração e melhora localidade de cache
- Em OpenMP, combine com `OMP_PROC_BIND=close` e `OMP_PLACES=cores`
- GPU: uma tarefa por GPU; para múltiplos processos, use MPS com critério

---

## Boas práticas que evitam dor de cabeça

- Peça tempo realista; ajuste depois com `sacct`
- Peça memória específica, não o nó inteiro
- Sempre defina `--output` com `%j`
- Compile dentro do job quando o binário depende do ambiente
- Registre versões: compilador, CUDA, driver, host
- Preserve os `.out` e `.err` de todas as execuções
- Use arrays para varrer parâmetros
- Não rode cálculo no nó de login

&nbsp;

> Um job bem escrito é reproduzível por outra pessoa sem perguntas.
