import os
import time
import torch

# Configurações do experimento
BATCH = 4096
FEATURES = 4096
WARMUP = 5
ITERATIONS = 20

THREADS = int(os.environ.get("SLURM_CPUS_PER_TASK", "8"))

torch.set_num_threads(THREADS)
torch.set_float32_matmul_precision("highest")

def benchmark(device):

    # Modelo: uma camada neural totalmente conectada
    model = torch.nn.Linear(
        FEATURES,
        FEATURES,
        bias=False
    ).to(device)

    # Dados de entrada
    x = torch.randn(
        BATCH,
        FEATURES,
        device=device
    )

    # Inferência, sem cálculo de gradientes
    with torch.inference_mode():

        # Aquecimento
        for _ in range(WARMUP):
            y = model(x)

        if device == "cuda":
            torch.cuda.synchronize()

        # Medição
        start = time.perf_counter()

        for _ in range(ITERATIONS):
            y = model(x)

        if device == "cuda":
            torch.cuda.synchronize()

        elapsed = time.perf_counter() - start

    avg_time = elapsed / ITERATIONS

    # Operações aproximadas de uma multiplicação matricial
    operations = 2 * BATCH * FEATURES * FEATURES

    gflops = operations / avg_time / 1e9

    return avg_time, gflops


print("=" * 55)
print("      BENCHMARK DE INFERÊNCIA - HPC / IA")
print("=" * 55)

print(f"CPU threads: {THREADS}")
print(f"Batch: {BATCH}")
print(f"Features: {FEATURES}")
print(f"Iterações: {ITERATIONS}")

# CPU
print("\nExecutando na CPU...")

cpu_time, cpu_gflops = benchmark("cpu")

print(f"Tempo médio CPU: {cpu_time:.6f} segundos")
print(f"Desempenho CPU: {cpu_gflops:.2f} GFLOP/s")

# GPU
if not torch.cuda.is_available():
    raise RuntimeError("CUDA não está disponível no PyTorch!")

print("\nGPU detectada:", torch.cuda.get_device_name(0))

print("\nExecutando na GPU...")

gpu_time, gpu_gflops = benchmark("cuda")

print(f"Tempo médio GPU: {gpu_time:.6f} segundos")
print(f"Desempenho GPU: {gpu_gflops:.2f} GFLOP/s")

# Comparação
speedup = cpu_time / gpu_time

print("\n" + "=" * 55)
print("                 RESULTADOS")
print("=" * 55)

print(f"CPU: {cpu_time:.6f} s")
print(f"GPU: {gpu_time:.6f} s")

print(f"CPU: {cpu_gflops:.2f} GFLOP/s")
print(f"GPU: {gpu_gflops:.2f} GFLOP/s")

print(f"\nSpeedup da GPU: {speedup:.2f}x")

print("=" * 55)

