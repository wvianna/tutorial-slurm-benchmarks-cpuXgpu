<!-- .slide: class="center" -->

## Capítulo 5

# Submissão de jobs

*Um script de job é um contrato: recursos no cabeçalho, execução no corpo.*

---

## Anatomia de um script `sbatch`

```text
#!/bin/bash
#SBATCH ...   ← cabeçalho: recursos e política
              (o SLURM lê antes de executar)

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
...           ← corpo: ambiente, compilação, execução
```

- Linhas `#SBATCH` precisam vir antes de qualquer comando
- O corpo é um script Bash comum
- O job roda no nó alocado, não no login

---

## Cabeçalho: declarando recursos

```bash
#!/bin/bash
#SBATCH --job-name=meu-job
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=8G
#SBATCH --time=00:15:00
#SBATCH --output=meu-job-%j.out
#SBATCH --error=meu-job-%j.err
```

&nbsp;

- `%j` vira o ID do job: evita sobrescrever resultados
- `--time` é um **limite rígido**, não uma estimativa
- `--mem` é por nó; `--mem-per-cpu` é alternativa

---

## Corpo: ambiente e execução

```bash
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"

# Se o cluster usar módulos, carregue aqui
# module load gcc cuda

export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"

echo "Job $SLURM_JOB_ID em $(hostname)"
./meu_programa --entrada dados.txt
```

- `set -euo pipefail` interrompe o job no primeiro erro
- `cd "$SLURM_SUBMIT_DIR"` garante caminhos relativos previsíveis
- O `echo` com host e ID é evidência de execução

---

## Job 1: olá, cluster

```bash
#!/bin/bash
#SBATCH --job-name=ola
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --time=00:02:00
#SBATCH --output=ola-%j.out

set -euo pipefail
echo "Job: $SLURM_JOB_ID"
echo "Host: $(hostname)"
echo "Nos: $SLURM_NODELIST"
echo "CPUs: $SLURM_CPUS_PER_TASK"
```

```bash
sbatch ola.slurm
```

---

## Job OpenMP

```bash
#!/bin/bash
#SBATCH --job-name=openmp
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=4G
#SBATCH --time=00:10:00
#SBATCH --output=openmp-%j.out

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export OMP_PROC_BIND=close
export OMP_PLACES=cores

g++ -O3 -march=native -fopenmp cpu_openmp.cpp -o cpu_openmp
./cpu_openmp 1024
```

> O paralelismo só acontece se o programa criar threads: `OMP_NUM_THREADS` é o gatilho.

---

## Job GPU

```bash
#!/bin/bash
#SBATCH --job-name=gpu
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:1
#SBATCH --mem=12G
#SBATCH --time=00:20:00
#SBATCH --output=gpu-%j.out

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
echo "CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES"
nvidia-smi

nvcc -O3 -arch=sm_86 gpu_cuda.cu -o gpu_cuda
./gpu_cuda 1024
```

> Compile **dentro** do job: o binário nasce na mesma arquitetura e com o mesmo driver da execução.

---

## `srun`: direto e interativo

```bash
# Executa um comando dentro da alocação
srun -n 4 --cpus-per-task=1 ./programa

# Abre um shell no nó GPU
srun --partition=gpu --gres=gpu:1 --cpus-per-task=8 \
     --time=00:30:00 --pty bash

# Dentro do shell
nvidia-smi
./gpu_cuda 1024
exit
```

- Bom para inspecionar o ambiente e testar rapidamente
- A alocação termina quando você sai do shell
- Para reprodutibilidade, registre tudo em um script `sbatch`

---

## Array jobs

```bash
#!/bin/bash
#SBATCH --job-name=varredura
#SBATCH --partition=cpu
#SBATCH --array=0-9
#SBATCH --cpus-per-task=2
#SBATCH --time=00:10:00
#SBATCH --output=varredura-%A_%a.out

echo "Job $SLURM_ARRAY_JOB_ID, task $SLURM_ARRAY_TASK_ID"
./programa --config "cfg_${SLURM_ARRAY_TASK_ID}.txt"
```

- `%A` = ID do array; `%a` = índice da task
- Um array de 10 tasks entra na fila como um único job
- Ideal para varrer tamanhos de problema ou sementes

---

## Checklist antes de submeter

- [ ] `--partition` explícita
- [ ] `--time` realista e suficiente
- [ ] `--mem` coerente com o problema
- [ ] `--gres=gpu:1` em jobs CUDA
- [ ] `--output` com `%j` ou `%A_%a`
- [ ] `cd "$SLURM_SUBMIT_DIR"` no corpo
- [ ] `set -euo pipefail`
- [ ] Validação do resultado no final

&nbsp;

> `sbatch --test-only job.slurm` valida a submissão sem executar.
