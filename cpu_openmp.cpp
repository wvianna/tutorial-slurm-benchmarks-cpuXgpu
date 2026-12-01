#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <chrono>
#include <omp.h>

using Clock = std::chrono::steady_clock;

int main(int argc, char **argv) {
    int N = (argc > 1) ? std::atoi(argv[1]) : 1024;

    if (N <= 0) {
        std::fprintf(stderr, "Dimensao invalida\n");
        return EXIT_FAILURE;
    }

    size_t total = static_cast<size_t>(N) * N;

    std::vector<float> A(total, 1.0f);
    std::vector<float> B(total, 2.0f);
    std::vector<float> C(total, 0.0f);

    printf("CPU - OpenMP\n");
    printf("Matrizes: %d x %d\n", N, N);
    printf("Threads: %d\n", omp_get_max_threads());

    auto start = Clock::now();

    #pragma omp parallel for schedule(static)
    for (int i = 0; i < N; i++) {
        for (int j = 0; j < N; j++) {
            float sum = 0.0f;

            for (int k = 0; k < N; k++) {
                sum += A[static_cast<size_t>(i) * N + k] *
                       B[static_cast<size_t>(k) * N + j];
            }

            C[static_cast<size_t>(i) * N + j] = sum;
        }
    }

    auto end = Clock::now();

    double elapsed =
        std::chrono::duration<double, std::milli>(
            end - start).count();

    // Como A=1 e B=2, cada elemento de C deve ser 2*N.
    float expected = 2.0f * N;
    float max_error = 0.0f;

    for (size_t i = 0; i < total; i++) {
        float error = std::abs(C[i] - expected);
        if (error > max_error)
            max_error = error;
    }

    double operations = 2.0 * N * N * N;
    double gflops = operations / (elapsed * 1.0e6);

    printf("Tempo CPU: %.3f ms\n", elapsed);
    printf("Resultado esperado: %.1f\n", expected);
    printf("C[0]: %.1f\n", C[0]);
    printf("Erro maximo: %.6f\n", max_error);
    printf("GFLOP/s: %.2f\n", gflops);
    printf("Validacao: %s\n",
           max_error < 0.01f ? "OK" : "FALHOU");

    return max_error < 0.01f ? EXIT_SUCCESS : EXIT_FAILURE;
}

