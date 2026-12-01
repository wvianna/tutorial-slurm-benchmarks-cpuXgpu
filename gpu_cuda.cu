#include <cstdio>
#include <cstdlib>
#include <vector>
#include <chrono>
#include <cmath>
#include <cuda_runtime.h>

#define CUDA_CHECK(call) do { \
    cudaError_t e = call; \
    if (e != cudaSuccess) { \
        fprintf(stderr, "CUDA: %s\n", cudaGetErrorString(e)); \
        return EXIT_FAILURE; \
    } \
} while (0)

using Clock = std::chrono::steady_clock;

__global__ void matmul(const float *A, const float *B,
                       float *C, int N) {

    int col = blockIdx.x * blockDim.x + threadIdx.x;
    int row = blockIdx.y * blockDim.y + threadIdx.y;

    if (row < N && col < N) {
        float sum = 0.0f;

        for (int k = 0; k < N; k++) {
            sum += A[row * N + k] * B[k * N + col];
        }

        C[row * N + col] = sum;
    }
}

int main(int argc, char **argv) {
    int N = (argc > 1) ? std::atoi(argv[1]) : 1024;

    if (N <= 0) {
        fprintf(stderr, "Dimensao invalida\n");
        return EXIT_FAILURE;
    }

    size_t total = static_cast<size_t>(N) * N;
    size_t bytes = total * sizeof(float);

    std::vector<float> A(total, 1.0f);
    std::vector<float> B(total, 2.0f);
    std::vector<float> C(total, 0.0f);

    int device = 0;
    cudaDeviceProp prop;

    CUDA_CHECK(cudaGetDevice(&device));
    CUDA_CHECK(cudaGetDeviceProperties(&prop, device));

    printf("GPU - CUDA\n");
    printf("Dispositivo: %s\n", prop.name);
    printf("Matrizes: %d x %d\n", N, N);

    float *dA, *dB, *dC;

    CUDA_CHECK(cudaMalloc((void**)&dA, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dB, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dC, bytes));

    dim3 threads(16, 16);
    dim3 blocks((N + 15) / 16, (N + 15) / 16);

    // Medicao total: transferencias + kernel.
    auto total_start = Clock::now();

    CUDA_CHECK(cudaMemcpy(dA, A.data(), bytes,
                          cudaMemcpyHostToDevice));

    CUDA_CHECK(cudaMemcpy(dB, B.data(), bytes,
                          cudaMemcpyHostToDevice));

    // Eventos CUDA para medir somente o kernel.
    cudaEvent_t start, stop;

    CUDA_CHECK(cudaEventCreate(&start));
    CUDA_CHECK(cudaEventCreate(&stop));

    CUDA_CHECK(cudaEventRecord(start));

    matmul<<<blocks, threads>>>(dA, dB, dC, N);

    CUDA_CHECK(cudaGetLastError());
    CUDA_CHECK(cudaEventRecord(stop));
    CUDA_CHECK(cudaEventSynchronize(stop));

    float kernel_ms = 0.0f;
    CUDA_CHECK(cudaEventElapsedTime(&kernel_ms, start, stop));

    CUDA_CHECK(cudaMemcpy(C.data(), dC, bytes,
                          cudaMemcpyDeviceToHost));

    auto total_end = Clock::now();

    double total_ms =
        std::chrono::duration<double, std::milli>(
            total_end - total_start).count();

    float expected = 2.0f * N;
    float max_error = 0.0f;

    for (size_t i = 0; i < total; i++) {
        float error = std::abs(C[i] - expected);
        if (error > max_error)
            max_error = error;
    }

    double operations = 2.0 * N * N * N;
    double gflops = operations / (kernel_ms * 1.0e6);

    printf("Tempo kernel CUDA: %.3f ms\n", kernel_ms);
    printf("Tempo GPU total: %.3f ms\n", total_ms);
    printf("Resultado esperado: %.1f\n", expected);
    printf("C[0]: %.1f\n", C[0]);
    printf("Erro maximo: %.6f\n", max_error);
    printf("GFLOP/s (kernel): %.2f\n", gflops);
    printf("Validacao: %s\n",
           max_error < 0.01f ? "OK" : "FALHOU");

    CUDA_CHECK(cudaEventDestroy(start));
    CUDA_CHECK(cudaEventDestroy(stop));

    CUDA_CHECK(cudaFree(dA));
    CUDA_CHECK(cudaFree(dB));
    CUDA_CHECK(cudaFree(dC));

    return max_error < 0.01f ? EXIT_SUCCESS : EXIT_FAILURE;
}

