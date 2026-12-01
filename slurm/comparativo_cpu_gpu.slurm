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

set -euo pipefail

cd "$SLURM_SUBMIT_DIR"

echo "=========================================="
echo "COMPARATIVO CPU vs GPU - HPC"
echo "=========================================="

echo "Host: $(hostname)"
echo "Job ID: $SLURM_JOB_ID"
echo "CPUs alocadas: $SLURM_CPUS_PER_TASK"
echo "GPUs alocadas: ${SLURM_JOB_GPUS:-não informado}"
echo "CUDA_VISIBLE_DEVICES: ${CUDA_VISIBLE_DEVICES:-não definido}"

echo
echo "Informacoes da GPU:"
nvidia-smi

# CUDA Toolkit instalado no no GPU
export CUDA_HOME=/usr/local/cuda-12.4
export PATH="$CUDA_HOME/bin:$PATH"
export LD_LIBRARY_PATH="$CUDA_HOME/lib64:${LD_LIBRARY_PATH:-}"

# OpenMP
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export OMP_DYNAMIC=FALSE
export OMP_PROC_BIND=close
export OMP_PLACES=cores

echo
echo "=========================================="
echo "COMPILACAO"
echo "=========================================="

echo "Compilando CPU com GCC + OpenMP..."
g++ -O3 -march=native -fopenmp \
    cpu_openmp.cpp \
    -o cpu_openmp

echo "Compilando GPU com NVCC..."
nvcc -O3 -arch=sm_86 \
    gpu_cuda.cu \
    -o gpu_cuda

echo
echo "=========================================="
echo "EXECUCAO E COMPARACAO"
echo "=========================================="

for N in 1024 2048 3072
do
    echo
    echo "##########################################"
    echo "DIMENSAO: ${N} x ${N}"
    echo "##########################################"

    echo
    echo "----- CPU: OpenMP -----"
    ./cpu_openmp "$N"

    echo
    echo "----- GPU: CUDA -----"
    ./gpu_cuda "$N"

done

echo
echo "=========================================="
echo "LABORATORIO FINALIZADO"
echo "=========================================="

