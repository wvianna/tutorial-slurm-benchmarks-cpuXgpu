# TUTORIAL SLURM - DO BÁSICO AO AVANÇADO

## 📋 Sumário

1. [Introdução](#1-introdução)
2. [Conexão SSH](#2-conexão-ssh)
3. [Conceitos Fundamentais](#3-conceitos-fundamentais)
4. [Comandos Básicos](#4-comandos-básicos)
5. [Submissão de Jobs](#5-submissão-de-jobs)
6. [Monitoramento de Jobs](#6-monitoramento-de-jobs)
7. [Avançado](#7-tópicos-avançados)
8. [Troubleshooting](#8-troubleshooting)

---

## 1. Introdução

**SLURM** (Simple Linux Utility for Resource Management) é um gerenciador de recursos de código aberto para clusters HPC (High Performance Computing). Ele:

- Aloca recursos computacionais (CPU, GPU, memória) aos usuários
- Agenda a execução de jobs em nós de computação
- Gerencia filas de prioridade
- Fornece isolamento de tarefas
- Monitora o uso de recursos

```mermaid
graph TB
    Login["🖥️ Nó de Login<br/>(Frontend)"]
    Slurmctld["⚙️ Slurmctld<br/>(Nó Controle)"]
    DB["📊 Banco de Dados<br/>SLURM"]
    
    Node1["💻 Nó 1<br/>(CPU)<br/>Slurmd"]
    Node2["🎮 Nó 2<br/>(GPU)<br/>Slurmd"]
    Node3["🔀 Nó 3<br/>(CPU+GPU)<br/>Slurmd"]
    
    Login -->|Submissão de Jobs| Slurmctld
    Slurmctld <-->|Sincroniza| DB
    DB -->|Aloca Recursos| Node1
    DB -->|Aloca Recursos| Node2
    DB -->|Aloca Recursos| Node3
    
    style Login fill:#4a90e2,color:#000
    style Slurmctld fill:#f5a623,color:#000
    style DB fill:#7ed321,color:#000
    style Node1 fill:#50e3c2,color:#000
    style Node2 fill:#b8e986,color:#000
    style Node3 fill:#f8e71c,color:#000
```

**Componentes principais:**

| Componente | Função |
|-----------|---------|
| **Slurmctld** | Daemon central que gerencia o cluster |
| **Slurmd** | Daemon em cada nó que executa jobs |
| **Slurm API** | Interface para submissão e consulta de jobs |
| **Sbatch** | Submissão de jobs em modo batch |
| **Srun** | Execução direta de programas paralelos |
| **Squeue** | Visualização de jobs na fila |
| **Scancel** | Cancelamento de jobs |

---

## 2. Conexão SSH

Antes de usar SLURM, você precisa acessar o cluster via SSH.

### 2.1 Acesso Básico

```bash
ssh usuario@hostname
```

**Exemplo:**
```bash
ssh william.vianna@179.106.49.41
```

### 2.2 Acesso com Chave Privada (Recomendado)

```bash
ssh -i ~/.ssh/id_rsa usuario@hostname
```

### 2.3 Acesso com Porta Customizada

```bash
ssh -i ~/.ssh/id_rsa -p 5522 usuario@179.106.49.41
```

### 2.4 Converter Chave PuTTY para OpenSSH

Se você usa PuTTY e precisa converter a chave privada:

```bash
# Passo 1: Converter chave PuTTY para OpenSSH
puttygen /caminho/para/chave_putty.ppk -O private-openssh -o ~/.ssh/id_rsa

# Passo 2: Ajustar permissões
chmod 600 ~/.ssh/id_rsa
chmod 700 ~/.ssh

# Passo 3: Adicionar chave ao agente SSH (evita digitar senha repetidamente)
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_rsa
```

### 2.5 Tunelamento SSH (SSH Tunnel)

Útil para acessar serviços na rede interna do cluster:

```bash
# Túnel para acessar porta local
ssh -L porta_local:ip_interno:porta_remota usuario@hostname

# Exemplo: Acessar Ollama rodando no nó GPU
ssh -L 11435:172.31.251.1:11434 -i ~/.ssh/id_rsa -p 5522 william.vianna@179.106.49.41

# Depois, localmente:
export OLLAMA_HOST="localhost:11435"
ollama run gemma3:latest "Olá"
```

### 2.6 SOCKS Proxy

Para rotear todo o tráfego HTTP através do SSH:

```bash
ssh -D 10000 -i ~/.ssh/id_rsa usuario@179.106.49.41
# Configure seu navegador para usar proxy SOCKS em localhost:10000
```

### 2.7 Configuração Permanente (~/.ssh/config)

```bash
Host sagres
    HostName 179.106.49.41
    Port 5522
    User william.vianna
    IdentityFile ~/.ssh/privateKeySagres_openssh
    StrictHostKeyChecking accept-new

Host sagres-gpu
    HostName 172.31.251.1
    User william.vianna
    ProxyJump sagres
    IdentityFile ~/.ssh/privateKeySagres_openssh
```

**Uso simplificado:**
```bash
ssh sagres                # Conecta direto
ssh sagres-gpu            # Conecta via proxy jump (através de sagres)
```

**Diagrama de Acesso SSH:**

```mermaid
graph LR
    PC["💻 Seu PC<br/>127.0.0.1:22"]
    FW["🔥 Firewall<br/>Proxy"]
    SSH["🔐 SSH Port<br/>5522"]
    
    Login["🖥️ Nó Login<br/>mgt1<br/>179.106.49.41<br/>Slurmctld"]
    
    CPU["💻 Nó CPU<br/>Slurmd"]
    GPU["🎮 Nó GPU<br/>Slurmd"]
    Others["🔀 Outros..."]
    
    Config["📄 ~/.ssh/config<br/>~/.ssh/id_rsa"]
    
    NFS["💾 /home<br/>NFS Storage"]
    
    PC -->|SSH| SSH
    SSH -->|Through| FW
    FW -->|Internal| Login
    
    Config -.->|Autenticação| PC
    
    Login -->|Acesso| CPU
    Login -->|Acesso| GPU
    Login -->|Acesso| Others
    
    Login -->|Compartilhado| NFS
    CPU -->|Acesso| NFS
    GPU -->|Acesso| NFS
    
    style PC fill:#4a90e2,color:#fff
    style FW fill:#ff6b6b,color:#fff
    style SSH fill:#f5a623,color:#fff
    style Login fill:#50e3c2,color:#000
    style CPU fill:#b8e986,color:#000
    style GPU fill:#ffd93d,color:#000
    style NFS fill:#95e1d3,color:#000
    style Config fill:#a29bfe,color:#fff
```

---

## 3. Conceitos Fundamentais

### 3.1 Arquitetura SLURM

**Job (Tarefa):** Unidade de trabalho submetida ao cluster
- Contém comandos/aplicações a executar
- Especifica recursos necessários (CPU, GPU, memória, tempo)
- Pode ser um script ou comando direto

**Node (Nó):** Máquina física do cluster
```mermaid
graph TB
    Node["🖥️ NÓ COMPUTACIONAL"]
    
    Node --> CPU["<b>CPU</b><br/>8 cores"]
    Node --> GPU["<b>GPU</b><br/>1 unidade"]
    Node --> RAM["<b>Memória</b><br/>128 GB"]
    Node --> Daemon["<b>Slurmd</b><br/>Executa jobs"]
    
    style Node fill:#4a90e2,color:#fff
    style CPU fill:#50e3c2,color:#000
    style GPU fill:#b8e986,color:#000
    style RAM fill:#f5a623,color:#000
    style Daemon fill:#ff6b6b,color:#fff
```

**Partition (Partição):** Conjunto de nós agrupados
- Exemplo: `cpu` (nós com CPU), `gpu` (nós com GPU)
- Cada partição tem fila de jobs
- Usuários submetem a partições específicas

**Job State (Estado do Job):**

| Estado | Significado |
|--------|-----------|
| **PENDING** | Aguardando recursos |
| **RUNNING** | Executando |
| **COMPLETING** | Finalizando |
| **COMPLETED** | Concluído com sucesso |
| **CANCELLED** | Cancelado pelo usuário/admin |
| **FAILED** | Falha na execução |
| **TIMEOUT** | Tempo limite excedido |
| **OUT_OF_MEMORY** | Sem memória disponível |

### 3.2 Prioridade e Escalonamento

**Job Submission Timeline**

```mermaid
graph LR
    A["👤 sbatch job.slurm<br/>t=0s"] 
    B["⏳ PENDING<br/>Waiting"]
    C["▶️ RUNNING<br/>On GPU-1"]
    D["✅ COMPLETED<br/>Output saved"]
    
    A -->|Enqueue| B
    B -->|Resources available<br/>t=5m| C
    C -->|Time limit reached<br/>t=4h| D
    
    B -.->|Priority: 100<br/>User: william.vianna| B
    B -.->|Needs: 2 GPU, 64GB RAM| B
    C -.->|Allocated: nó GPU-1<br/>Elapsed: 00:00| C
    D -.->|Exit code: 0 ✓<br/>Output: job.out| D
    
    style A fill:#ff6b6b,color:#fff
    style B fill:#ffd93d,color:#000
    style C fill:#6bcf7f,color:#fff
    style D fill:#4a90e2,color:#fff
```

### 3.3 Variáveis de Ambiente SLURM

Automaticamente disponíveis em jobs:

```bash
# Identificação
$SLURM_JOB_ID              # ID único do job
$SLURM_JOB_NAME            # Nome do job
$SLURM_SUBMIT_DIR          # Diretório de submissão

# Nós e tarefas
$SLURM_NODELIST            # Lista de nós alocados
$SLURM_NTASKS              # Número de tarefas
$SLURM_CPUS_PER_TASK       # CPU por tarefa
$SLURM_NTASKS_PER_NODE     # Tarefas por nó

# GPU
$CUDA_VISIBLE_DEVICES      # GPUs alocadas (0,1,2...)

# Tempo
$SLURM_TIMELIMIT           # Tempo limite em minutos
$SLURM_TASK_PID            # PID da tarefa

# Memória
$SLURM_MEM_PER_NODE        # Memória total por nó (MB)
$SLURM_MEM_PER_CPU         # Memória por CPU (MB)
```

---

## 4. Comandos Básicos

### 4.1 Ver Informações do Cluster

```bash
# Listar todos os nós e suas partições
sinfo

# Output:
# PARTITION AVAIL  TIMELIMIT  NODES  STATE NODELIST
# cpu          up   infinite      2   idle cpu[1-2]
# gpu*         up   infinite      1   idle gpu1
# * = partição padrão

# Informações detalhadas de um nó específico
sinfo -N -l | grep cpu1

# Verificar status de um nó em tempo real
scontrol show node=cpu1

# Output:
# NodeName=cpu1 Arch=x86_64 CoresPerSocket=4 CPUAlloc=0 CPUEfct=N/A CPUTot=8 CPULoad=0.00
# RealMemory=65536 AllocMem=0 State=idle
```

### 4.2 Informações de Hardware

```bash
# CPU no nó local
lscpu

# GPU no nó local
nvidia-smi

# Memória disponível
free -h

# Topologia das GPUs
nvidia-smi topo -m
```

### 4.3 Controle de Jobs Básico

```bash
# Submeter job via script
sbatch meu_job.slurm

# Executar comando diretamente (srun)
srun -n 4 ./meu_programa

# Ver jobs na fila
squeue

# Ver apenas meus jobs
squeue -u william.vianna

# Cancelar job
scancel 12345

# Cancelar todos meus jobs
scancel -u william.vianna
```

---

## 5. Submissão de Jobs

### 5.1 Script SLURM (Sbatch)

Arquivo: `job_basico.slurm`

```bash
#!/bin/bash
#SBATCH --job-name=meu_job              # Nome do job
#SBATCH --partition=cpu                 # Partição (cpu/gpu)
#SBATCH --nodes=1                       # Número de nós
#SBATCH --cpus-per-task=4               # CPUs por tarefa
#SBATCH --time=00:10:00                 # Tempo máximo (HH:MM:SS)
#SBATCH --mem=8G                        # Memória total
#SBATCH --output=meu_job_%j.out         # Arquivo de saída
#SBATCH --error=meu_job_%j.err          # Arquivo de erro

# Código do job
echo "Iniciando job $SLURM_JOB_ID"
echo "Rodando em: $(hostname)"
echo "CPUs alocadas: $SLURM_CPUS_PER_TASK"

# Executar seu programa
./meu_programa --input data.txt --output result.txt

echo "Job finalizado com código $?"
```

**Submeter:**
```bash
sbatch job_basico.slurm
# Submitted batch job 12345
```

### 5.2 Job com GPU

Arquivo: `job_gpu.slurm`

```bash
#!/bin/bash
#SBATCH --job-name=gpu_job
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:2                    # Solicitar 2 GPUs
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=gpu_job_%j.out

echo "GPUs alocadas: $CUDA_VISIBLE_DEVICES"
nvidia-smi

# Código com CUDA
python meu_script_pytorch.py
```

### 5.3 Job Paralelo com MPI

Arquivo: `job_mpi.slurm`

```bash
#!/bin/bash
#SBATCH --job-name=mpi_job
#SBATCH --partition=cpu
#SBATCH --nodes=2                       # 2 nós
#SBATCH --ntasks-per-node=4             # 4 processos por nó
#SBATCH --cpus-per-task=1
#SBATCH --time=00:30:00
#SBATCH --output=mpi_job_%j.out

# Compilar (se necessário)
mpicc -o mpi_pi mpi_pi.c -lm

# Executar com MPI
# Vai usar 8 processos: 4 no nó1 + 4 no nó2
mpirun ./mpi_pi 1000000000
```

### 5.4 Job OpenMP (Shared Memory)

Arquivo: `job_openmp.slurm`

```bash
#!/bin/bash
#SBATCH --job-name=openmp_job
#SBATCH --partition=cpu
#SBATCH --nodes=1                       # 1 nó (shared memory)
#SBATCH --cpus-per-task=8               # 8 threads
#SBATCH --time=00:15:00
#SBATCH --output=openmp_job_%j.out

export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK

gcc -fopenmp -o pi_openmp pi_openmp.c -lm
./pi_openmp
```

### 5.5 Array Job (Múltiplos Jobs)

Arquivo: `job_array.slurm`

```bash
#!/bin/bash
#SBATCH --job-name=array_job
#SBATCH --partition=cpu
#SBATCH --array=0-9                     # 10 jobs (IDs 0 a 9)
#SBATCH --cpus-per-task=2
#SBATCH --time=00:05:00
#SBATCH --output=array_%A_%a.out        # %A=JobID, %a=arrayID

# Cada job recebe um índice diferente em $SLURM_ARRAY_TASK_ID
INPUT_FILE="data_${SLURM_ARRAY_TASK_ID}.txt"
OUTPUT_FILE="result_${SLURM_ARRAY_TASK_ID}.txt"

echo "Processando $INPUT_FILE..."
./processar.sh $INPUT_FILE $OUTPUT_FILE
```

**Submeter:**
```bash
sbatch job_array.slurm
# Submitted batch job 12345_[0-9]
```

### 5.6 Executar Diretamente (Srun)

```bash
# Executar um programa em tempo real
srun -n 4 --cpus-per-task=2 ./programa

# Rodando em nó específico
srun --nodelist=gpu1 --gres=gpu:1 python script.py

# Com limite de tempo
srun --time=00:10:00 ./programa

# Shell interativo em nó de computação
srun --partition=gpu --gres=gpu:1 --time=00:30:00 --pty bash
# Agora você está em um nó da GPU
gpu1 > python
gpu1 > exit
```

---

## 6. Monitoramento de Jobs

### 6.1 Ver Status dos Jobs

```bash
# Formato padrão
squeue

# Apenas jobs em execução
squeue --state=RUNNING

# Apenas jobs pendentes
squeue --state=PENDING

# Formato personalizado com mais informações
squeue --format="%.8A %.9P %.20j %.8u %.2t %.10M %.6D %R"

# Output:
#   JOBID PARTITION                 NAME     USER ST       TIME NODES NODELIST(REASON)
#   12345       gpu            gpu_job william.v  R       5:30     1 gpu1
#   12346       cpu         mpi_job william.v  PD       0:00     2 (Resources)
```

### 6.2 Detalhes do Job

```bash
# Informações completas de um job
scontrol show job 12345

# Especificamente nós alocados
scontrol show job 12345 | grep NodeList

# Ver tempo decorrido e tempo limite
scontrol show job 12345 | grep -E "StartTime|TimeLimit|EndTime"
```

### 6.3 Monitorar Job em Tempo Real

```bash
# Acompanhar a execução
watch -n 1 'squeue -u william.vianna'

# Monitorar GPUs durante execução
watch -n 2 'srun --jobid=12345 --overlap nvidia-smi'

# Ver arquivo de saída enquanto job roda
tail -f meu_job_12345.out

# Logs de erro
tail -f meu_job_12345.err
```

### 6.4 Histórico de Jobs

```bash
# Ver jobs completados/falhados (últimas 24h)
squeue --state=COMPLETED,FAILED,TIMEOUT --start

# Ver jobs de um usuário
sacct -u william.vianna

# Ver detalhes de um job já completado
sacct -j 12345 --format=JobID,JobName,State,ExitCode,Elapsed

# Output:
#   JobID      JobName  State ExitCode   Elapsed
#   12345      gpu_job  COMPLETED      0:0   00:05:30
#   12346     mpi_job   FAILED       1:0   00:30:00
```


---

## 7. Tópicos Avançados

### 7.1 Dependências Entre Jobs

Executar jobs em sequência ou em cascata:

```bash
#!/bin/bash
#SBATCH --job-name=job1

# Seu código
./etapa1.sh

# Submeter job2 que depende de job1
# job2 só começa quando job1 terminar com sucesso
sbatch --dependency=afterok:$SLURM_JOB_ID job2.slurm
```

**Tipos de dependência:**

```bash
# Job2 inicia quando job1 termina com sucesso
sbatch --dependency=afterok:12345 job2.slurm

# Job2 inicia quando job1 termina (sucesso ou falha)
sbatch --dependency=after:12345 job2.slurm

# Job2 inicia quando job1 falha
sbatch --dependency=afternotok:12345 job2.slurm

# Job2 inicia quando jobs 1,2,3 terminam
sbatch --dependency=afterok:12345,12346,12347 job2.slurm

# Job2 inicia quando qualquer job do array termina
sbatch --dependency=afterok:12345_* job2.slurm
```

### 7.2 Variáveis de Afinidade CPU/GPU

Controlar como processos são mapeados em CPUs e GPUs:

```bash
#!/bin/bash
#SBATCH --job-name=affinity_job
#SBATCH --nodes=1
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:4

# Mapear tarefa 0 para GPU 0, tarefa 1 para GPU 1, etc
export CUDA_VISIBLE_DEVICES=0,1,2,3

# Controlar binding de CPU (cada processo usa um core)
srun --cpu-bind=cores ./programa_paralelo
```

### 7.3 Restrições de Nós

Executar em nó específico ou com características específicas:

```bash
#!/bin/bash
#SBATCH --nodelist=gpu1,gpu2              # Executar em gpu1 ou gpu2
#SBATCH --exclude=cpu2                    # Não usar cpu2
#SBATCH --constraint=volta                # Apenas nós com GPU Volta
```

### 7.4 Prioridade e Nice Value

```bash
#!/bin/bash
#SBATCH --nice=10                 # Nice value (0=normal, 10=lower priority)

# No srun
srun --nice=10 ./programa
```

### 7.5 Checkpoint e Restart

Salvar estado do job para retomar depois:

```bash
#!/bin/bash
#SBATCH --job-name=checkpoint_job
#SBATCH --time=00:30:00
#SBATCH --signal=SIGUSR1@120         # Receber sinal 120s antes do timeout

# Função chamada ao receber sinal
checkpoint_handler() {
    echo "Salvando checkpoint..."
    ./save_state.sh
    exit 0
}

trap checkpoint_handler SIGUSR1

# Seu programa
./programa_longo --resume-from last_checkpoint
```

### 7.6 Lidar com Falhas de Nó (Node Failure)

```bash
#!/bin/bash
#SBATCH --job-name=fault_tolerant
#SBATCH --requeue                   # Reintentar se houver falha de nó

# Seu código com verificação de estado
if [ -f checkpoint.dat ]; then
    ./programa --resume-from checkpoint.dat
else
    ./programa --start-fresh
fi
```

### 7.7 Enviar E-mail

```bash
#!/bin/bash
#SBATCH --mail-type=BEGIN,END,FAIL           # Quando enviar email
#SBATCH --mail-user=william.vianna@example.com

echo "Job iniciado"
sleep 30
echo "Job finalizado"
```

### 7.8 Limitar CPU/Memória por Processo

```bash
#!/bin/bash
#SBATCH --mem-per-cpu=4G           # Memória máxima por CPU
#SBATCH --cpus-per-task=4
#SBATCH --memdelay=5               # Delay ao exceder memória

./programa
```

### 7.9 Multi-GPU com MPS (Multi-Process Service)

Permitir múltiplos processos por GPU:

```bash
#!/bin/bash
#SBATCH --gres=gpu:1
#SBATCH --ntasks=4

# Ativar MPS
nvidia-smi -i 0 -c DEFAULT
nvidia-cuda-mps-control -d

# Seus 4 processos compartilham 1 GPU
mpirun -n 4 ./gpu_program

# Desativar MPS
echo quit | nvidia-cuda-mps-control
```

---

## 8. Troubleshooting

### 8.1 Problemas Comuns

#### ❌ Job não inicia (PENDING por muito tempo)

```bash
# Verificar razão
squeue -j 12345

# Output pode mostrar:
# REASON: Resources           → Esperando recursos liberarem
# REASON: Priority            → Outros jobs têm prioridade maior
# REASON: ReqNodeNotAvail     → Nó solicitado indisponível
# REASON: Conflict            → Conflito de recursos

# Solução:
# 1. Reduzir requisitos
sbatch --cpus-per-task=2 --mem=4G job.slurm

# 2. Aumentar tempo limite
sbatch --time=01:00:00 job.slurm

# 3. Mudar partição
sbatch --partition=cpu job.slurm
```

#### ❌ Job falha com OUT_OF_MEMORY

```bash
# Verificar uso de memória
sacct -j 12345 --format=JobID,JobName,MaxRSS,MaxVMSize

# Output:
#   JobID      JobName MaxRSS MaxVMSize
#   12345      gpu_job   16G       20G

# Solução: Aumentar memória solicitada
sbatch --mem=32G job.slurm
```

#### ❌ GPU não está sendo usada

```bash
# Verificar se CUDA está disponível no job
sbatch --gres=gpu:1 meu_job.slurm

# No job, adicionar:
echo "GPUs: $CUDA_VISIBLE_DEVICES"
nvidia-smi

# Verificar se programa realmente usa GPU
# (adicionar debug no código)
```

#### ❌ Job é cancelado sem motivo evidente

```bash
# Ver log de erro
cat meu_job_12345.err

# Verificar timeout
sacct -j 12345 --format=State,ExitCode,Reason

# Estado TIMEOUT = tempo limite excedido
# Aumentar tempo: --time=02:00:00
```

#### ❌ Erro: "sbatch: command not found"

```bash
# SLURM não está no PATH
# Verificar instalação
which sbatch

# Se não encontrar, adicionar ao PATH:
export PATH=$PATH:/usr/bin:/opt/slurm/bin

# Verificar versão
sbatch --version
```

### 8.2 Comandos de Debug

```bash
# Ver configuração de um nó
scontrol show node=gpu1

# Ver todas as partições e limites
sinfo --format="%P %l %D %t %N"

# Ver jobs de todos os usuários
squeue --all

# Ver recursos totais do cluster
sinfo --summarize

# Output:
# PARTITION AVAIL  TIMELIMIT   NODES(A/I/O/T)  CPUS(A/I/O/T) STATE NODELIST
# cpu          up   infinite      2/0/0/2         16/0/0/16   idle cpu[1-2]
# gpu*         up   infinite      0/1/0/1          8/8/0/8   idle gpu1

# Ver eventos do cluster
sinfo --state=down

# Testar submissão sem realmente submeter
sbatch -d singleton --test-only job.slurm

# Ver job detalhado em formato legível
scontrol show job 12345 | grep -E "JobID|JobName|State|Reason"
```

### 8.3 Performance Profiling

```bash
#!/bin/bash
#SBATCH --job-name=profile
#SBATCH --output=profile_%j.out

echo "===== INFORMAÇÕES DE HARDWARE ====="
echo "Hostname: $(hostname)"
echo "CPUs: $(nproc)"
echo "Memória: $(free -h | grep Mem)"

echo ""
echo "===== VARIÁVEIS SLURM ====="
echo "Job ID: $SLURM_JOB_ID"
echo "CPUs alocadas: $SLURM_CPUS_PER_TASK"
echo "Memória: $SLURM_MEM_PER_NODE"
echo "Nós: $SLURM_NODELIST"

echo ""
echo "===== VERIFICANDO GPUs ====="
if command -v nvidia-smi &> /dev/null; then
    nvidia-smi --query-gpu=index,name,memory.total --format=csv,noheader
else
    echo "NVIDIA-SMI não encontrado"
fi

echo ""
echo "===== EXECUTANDO PROGRAMA ====="
time ./meu_programa

echo ""
echo "===== INFORMAÇÕES DE SAÍDA ====="
echo "Tempo final: $(date)"
```

### 8.4 Limpeza de Recursos

```bash
# Remover todos os meus jobs da fila
scancel -u william.vianna

# Remover job específico
scancel 12345

# Remover todos os jobs de uma partição (admin)
sinfo -p gpu | awk 'NR>1 {print $1}' | xargs -I {} scancel {}

# Ver status de cancelamento
squeue -j 12345
# State mudará para CANCELLED
```

---

## 9. Boas Práticas

### ✅ Otimizando Jobs

```bash
# 1. Sempre solicitar tempo realista
#SBATCH --time=00:30:00     # Bom: 30 minutos
#SBATCH --time=10:00:00     # Ruim: 10 horas para tarefa rápida

# 2. Usar memória apropriada
#SBATCH --mem=8G            # Bom: específico
#SBATCH --mem=0             # Ruim: toda a memória do nó

# 3. Validar antes de submeter
sbatch --test-only job.slurm

# 4. Usar array jobs para paralelização
#SBATCH --array=0-99        # Bom: 100 jobs em paralelo
# for i in {0..99}; do sbatch job.slurm; done  # Ruim: congestiona fila

# 5. Capturar saída eficientemente
#SBATCH --output=%x_%j.out  # Usar variáveis SLURM para nomes únicos

# 6. Sempre verificar recursos disponíveis antes
sinfo --summarize
```

### 📊 Exemplo Completo: Benchmark CPU/GPU

Arquivo: `benchmark.slurm`

```bash
#!/bin/bash
#SBATCH --job-name=benchmark_hpc_ia
#SBATCH --output=benchmark_%j.out
#SBATCH --error=benchmark_%j.err
#SBATCH --time=01:00:00
#SBATCH --nodes=1

# Benchmark CPU + GPU
python << 'PYTHON_EOF'
import os
import time
import torch
import numpy as np

print("="*60)
print("    BENCHMARK HPC-IA | CPU vs GPU")
print("="*60)

# CPU Benchmark
print("\n[CPU BENCHMARK]")
batch_size = 4096
features = 4096
threads = int(os.environ.get("SLURM_CPUS_PER_TASK", "8"))
torch.set_num_threads(threads)

x = torch.randn(batch_size, features)
model = torch.nn.Linear(features, features, bias=False)

start = time.time()
for _ in range(10):
    y = model(x)
cpu_time = time.time() - start
cpu_gflops = (2 * batch_size * features * features * 10) / cpu_time / 1e9

print(f"Tempo CPU: {cpu_time:.4f}s")
print(f"Performance: {cpu_gflops:.2f} GFLOP/s")

# GPU Benchmark
if torch.cuda.is_available():
    print("\n[GPU BENCHMARK]")
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    
    x_gpu = x.cuda()
    model_gpu = model.cuda()
    
    # Warmup
    for _ in range(5):
        _ = model_gpu(x_gpu)
    
    torch.cuda.synchronize()
    start = time.time()
    for _ in range(10):
        y = model_gpu(x_gpu)
    torch.cuda.synchronize()
    gpu_time = time.time() - start
    gpu_gflops = (2 * batch_size * features * features * 10) / gpu_time / 1e9
    
    print(f"Tempo GPU: {gpu_time:.4f}s")
    print(f"Performance: {gpu_gflops:.2f} GFLOP/s")
    print(f"Speedup: {cpu_time/gpu_time:.2f}x")
else:
    print("\nGPU não disponível")

print("\n" + "="*60)
PYTHON_EOF
```

**Submeter:**
```bash
sbatch --cpus-per-task=8 --gres=gpu:1 --mem=32G benchmark.slurm
```

---

## 10. Referência Rápida

| Comando | Função |
|---------|--------|
| `sbatch job.slurm` | Submeter job |
| `srun cmd` | Executar comando diretamente |
| `squeue` | Ver jobs |
| `scancel ID` | Cancelar job |
| `scontrol show job ID` | Ver detalhes |
| `sacct -j ID` | Histórico de job |
| `sinfo` | Ver nós/partições |
| `sinfo -N -l` | Info detalhada de nós |

---

## Conclusão

SLURM é poderoso e flexível para clusters HPC. Comece com exemplos simples (CPU básico), evolua para GPU e MPI, e use funcionalidades avançadas conforme necessário.

**Para mais informações:** `man sbatch`, `man srun`, `man slurm`



---

## 📌 APÊNDICE: Fluxo Visual de Uso Rápido

### Quick Start: 5 Minutos

```
1️⃣  CONECTAR ao cluster via SSH
    $ ssh -i ~/.ssh/id_rsa usuario@cluster.example.com

2️⃣  VERIFICAR recursos disponíveis
    $ sinfo
    $ sinfo --summarize

3️⃣  CRIAR script job_simples.slurm:
    #!/bin/bash
    #SBATCH --job-name=teste
    #SBATCH --time=00:10:00
    #SBATCH --cpus-per-task=4
    #SBATCH --mem=8G
    echo "Rodando em $(hostname)"
    ./meu_programa

4️⃣  SUBMETER job
    $ sbatch job_simples.slurm
    # Submitted batch job 12345

5️⃣  MONITORAR execução
    $ squeue -u seu_usuario
    $ tail -f slurm-12345.out

6️⃣  VER resultados
    $ cat slurm-12345.out
    $ sacct -j 12345
```

---

### Árvore de Decisão: Qual Job Usar?

```mermaid
graph TD
    A["<b>Qual tipo de job você quer executar?</b>"]
    
    A --> B["<b>Programa SIMPLES</b><br/>single-threaded?"]
    A --> C["<b>MÚLTIPLOS CORES</b><br/>mesma máquina?"]
    A --> D["<b>MÚLTIPLOS NÓS</b><br/>distribuído?"]
    A --> E["<b>Usar GPU?</b>"]
    A --> F["<b>VÁRIOS JOBS</b><br/>em paralelo?"]
    A --> G["<b>JOBS ENCADEADOS</b><br/>1→2→3?"]
    
    B --> B1["job_basico.slurm<br/>--cpus-per-task=1<br/>./programa"]
    
    C --> C1["job_openmp.slurm<br/>--cpus-per-task=8<br/>export OMP_NUM_THREADS"]
    
    D --> D1["job_mpi.slurm<br/>--nodes=4<br/>mpirun ./programa"]
    
    E --> E1["job_gpu.slurm<br/>--gres=gpu:1<br/>python script.py"]
    
    F --> F1["job_array.slurm<br/>--array=0-99<br/>./processar_${SLURM_ARRAY_TASK_ID}"]
    
    G --> G1["job_dependencies.slurm<br/>--dependency=afterok:12345<br/>sbatch next_job.slurm"]
    
    style A fill:#ff6b6b,color:#fff,stroke:#000,stroke-width:3px
    style B fill:#4a90e2,color:#fff
    style C fill:#4a90e2,color:#fff
    style D fill:#4a90e2,color:#fff
    style E fill:#4a90e2,color:#fff
    style F fill:#4a90e2,color:#fff
    style G fill:#4a90e2,color:#fff
    style B1 fill:#50e3c2,color:#000
    style C1 fill:#50e3c2,color:#000
    style D1 fill:#50e3c2,color:#000
    style E1 fill:#50e3c2,color:#000
    style F1 fill:#50e3c2,color:#000
    style G1 fill:#50e3c2,color:#000
```

---

### Checklist de Debug

```
❓ Meu job não inicia?
  ☐ squeue -j ID                    # Ver reason (motivo)
  ☐ sinfo                            # Recursos disponíveis?
  ☐ scontrol show node=X             # Estado do nó

❓ Job usa muita memória?
  ☐ sacct -j ID --format=MaxRSS     # Pico de memória
  ☐ Aumentar: #SBATCH --mem=16G

❓ GPU não funciona?
  ☐ #SBATCH --gres=gpu:1            # Adicionar esta linha
  ☐ nvidia-smi                       # Verificar no job

❓ Programa muito lento?
  ☐ time ./programa                 # Medir tempo
  ☐ Verificar se paralelo está funcionando
  ☐ Usar mais CPUs: --cpus-per-task=8

❓ Job é cancelado?
  ☐ cat slurm-*.err                 # Ver erro
  ☐ Aumentar tempo: --time=02:00:00
  ☐ Reduzir memória se OutOfMemory
```

---

### Tabela Rápida: Opções Importantes

| Opção | Exemplo | O que faz |
|-------|---------|----------|
| `--job-name` | `--job-name=meu_job` | Nome identificador |
| `--partition` | `--partition=gpu` | Qual fila usar |
| `--time` | `--time=00:30:00` | Tempo máximo (HH:MM:SS) |
| `--cpus-per-task` | `--cpus-per-task=8` | Cores paralelos (OpenMP) |
| `--nodes` | `--nodes=2` | Número de máquinas (MPI) |
| `--mem` | `--mem=16G` | Memória total |
| `--gres` | `--gres=gpu:2` | GPUs solicitadas |
| `--output` | `--output=job_%j.out` | Arquivo de saída |
| `--error` | `--error=job_%j.err` | Arquivo de erro |
| `--array` | `--array=0-99` | 100 jobs em paralelo |
| `--dependency` | `--dependency=afterok:123` | Executar após job 123 |

---

### Variáveis Úteis no Script

```bash
$SLURM_JOB_ID           # ID único do job (12345)
$SLURM_JOB_NAME         # Nome do job
$SLURM_CPUS_PER_TASK    # Cores alocadas (ex: 8)
$SLURM_MEM_PER_NODE     # Memória do nó (ex: 65536 MB)
$SLURM_NODELIST         # Nós alocados (ex: gpu[1-2])
$CUDA_VISIBLE_DEVICES   # GPUs (ex: 0,1,2)
$SLURM_ARRAY_TASK_ID    # ID do array job (0,1,2...)
```

---

## 🎓 Progressão de Aprendizado Recomendada

```
Nível 1 - INICIANTE (Semana 1)
├─ Ler seção: Introdução + Conexão SSH
├─ Praticar: sbatch job_basico.slurm
├─ Dominar: squeue, scontrol, scancel
└─ Exercício: submeter 5 jobs diferentes

Nível 2 - INTERMEDIÁRIO (Semana 2-3)
├─ Estudar: Job com GPU e MPI
├─ Implementar: job_gpu.slurm
├─ Usar: Array jobs para paralelização
├─ Dominar: Monitoramento em tempo real
└─ Exercício: Executar benchmark CPU vs GPU

Nível 3 - AVANÇADO (Semana 4+)
├─ Aprender: Dependências entre jobs
├─ Implementar: Pipeline com 5+ etapas
├─ Usar: Checkpoint e restart
├─ Dominar: Performance profiling
└─ Exercício: Otimizar throughput do cluster
```

---

