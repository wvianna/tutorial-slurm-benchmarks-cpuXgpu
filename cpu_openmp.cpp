// Note 1: Headers para computacao numerica em CPU com paralelismo.
#include <cmath>      // Funcoes matematicas (abs, sqrt, etc)
#include <cstdio>     // E/S com fprintf, printf
#include <cstdlib>    // Utilitarios (atoi, EXIT_FAILURE, etc)
#include <vector>     // Containers dinamicos tipo C++
#include <chrono>     // Medicoes de tempo de alta precisao
#include <omp.h>      // Note 2: OpenMP para paralelismo em CPU

// Note 3: Type alias para o relogio de medicao. std::chrono::steady_clock nao eh
// afetado por ajustes do sistema, ideal para benchmarks.
using Clock = std::chrono::steady_clock;

// Note 4: Funcao principal que implementa multiplicacao de matrizes NxN.
// Entrada: argv[1] = tamanho N (opcional, padrao 1024).
int main(int argc, char **argv) {
    // Note 5: Leitura do parametro de linha de comando. Valor padrao 1024x1024.
    // Maior N = mais computacao (otimo para observar speedup).
    int N = (argc > 1) ? std::atoi(argv[1]) : 1024;

    // Note 6: Validacao: evita divisoes por zero e comportamento indefinido
    // em loops posteriores.
    if (N <= 0) {
        std::fprintf(stderr, "Dimensao invalida\n");
        return EXIT_FAILURE;
    }

    // Note 7: Calcula total de elementos (N*N). static_cast evita overflow
    // implícito de int para size_t.
    size_t total = static_cast<size_t>(N) * N;

    // Note 8: Alocacao de 3 matrizes denses (NxN floats cada).
    // A e B sao inicializadas com valores 1.0 e 2.0 (casos de teste previsíveis).
    // C sera o resultado da multiplicacao: C = A * B.
    std::vector<float> A(total, 1.0f);
    std::vector<float> B(total, 2.0f);
    std::vector<float> C(total, 0.0f);

    printf("CPU - OpenMP\n");
    printf("Matrizes: %d x %d\n", N, N);
    // Note 9: omp_get_max_threads() retorna numero de threads disponiveis
    // no sistema (detectado automaticamente pelo runtime OpenMP).
    printf("Threads: %d\n", omp_get_max_threads());

    // Note 10: Marca inicio da medicao. Clock::now() captura tempo do relogio
    // do sistema em alta resolucao (nanosegundos).
    auto start = Clock::now();

    // Note 11: Diretiva OpenMP que paraleliza o loop externo (i).
    // schedule(static) divide iteracoes igualmente entre threads desde o comeco
    // (melhor para loops com carga uniforme).
    // Cada thread i computa uma linha da matriz C (linhas disjuntas).
    #pragma omp parallel for schedule(static)
    for (int i = 0; i < N; i++) {
        // Note 12: Loop j (colunas) e k (produto escalar) executam sequencialmente
        // em cada thread. A paralelizacao ocorre apenas no nivel de i.
        for (int j = 0; j < N; j++) {
            float sum = 0.0f;

            // Note 13: Calculo do produto escalar linha-coluna.
            // Essa eh a operacao FLOating-point: 2 FLOPs por iteracao (mult + add).
            // Total de FLOPs = 2 * N^3 (para toda a multiplicacao).
            for (int k = 0; k < N; k++) {
                // Note 14: Acesso à memoria em padrão row-major (C/C++).
                // A[i*N + k] = elemento linha i, coluna k da matriz A.
                // B[k*N + j] = elemento linha k, coluna j da matriz B.
                sum += A[static_cast<size_t>(i) * N + k] *
                       B[static_cast<size_t>(k) * N + j];
            }

            C[static_cast<size_t>(i) * N + j] = sum;
        }
    }

    // Note 15: Marca fim da medicao. A diferenca start-end inclui tempo de
    // sincronizacao implicita ao final da regiao paralela.

    auto end = Clock::now();

    // Note 16: Converte diferenca de tempo (chrono::duration) para milisegundos.
    // duration<double, std::milli> retorna double em ms.
    double elapsed =
        std::chrono::duration<double, std::milli>(
            end - start).count();

    // Note 17: Validacao dos resultados.
    // Como A[i,j] = 1 e B[i,j] = 2 para todo i,j, entao
    // C[i,j] = sum(A[i,k] * B[k,j]) = sum(1 * 2) = 2*N (para qualquer i,j).
    // Max_error rastreia desvio maximo da resposta esperada (2*N).
    float expected = 2.0f * N;
    float max_error = 0.0f;

    // Note 18: Loop de validacao em serie (nao paralelizado).
    // Calcula erro absoluto maximo. Importante para detectar erros numericos
    // ou problemas de sincronizacao em execucoes com threads.
    for (size_t i = 0; i < total; i++) {
        float error = std::abs(C[i] - expected);
        if (error > max_error)
            max_error = error;
    }

    // Note 19: Calculo de GFLOP/s (Gigaflops por segundo).
    // operations = 2 FLOPs/elemento * N^3 elementos totais.
    // elapsed em ms, entao divide por 1.0e6 para converter para segundos.
    // Resultado em Giga (1e9 FLOPs/s).
    double operations = 2.0 * N * N * N;
    double gflops = operations / (elapsed * 1.0e6);

    // Note 20: Saida de resultados e retorno de status.
    // Validacao OK se erro maximo < 0.01 (tolerancia para erros de ponto flutuante).
    printf("Tempo CPU: %.3f ms\n", elapsed);
    printf("Resultado esperado: %.1f\n", expected);
    printf("C[0]: %.1f\n", C[0]);
    printf("Erro maximo: %.6f\n", max_error);
    printf("GFLOP/s: %.2f\n", gflops);
    printf("Validacao: %s\n",
           max_error < 0.01f ? "OK" : "FALHOU");

    return max_error < 0.01f ? EXIT_SUCCESS : EXIT_FAILURE;
}

