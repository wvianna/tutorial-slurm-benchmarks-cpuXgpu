// Note 1: Headers para computacao em GPU com CUDA (Compute Unified Device Architecture).
#include <cstdio>          // E/S padrão C
#include <cstdlib>         // Utilitarios (atoi, EXIT_FAILURE, etc)
#include <vector>          // Containers dinamicos para dados de host
#include <chrono>          // Medicoes de tempo
#include <cmath>           // Funcoes matematicas (abs, sqrt, etc)
#include <cuda_runtime.h>  // Note 2: API CUDA Runtime para alocacao, copia de memoria e lancamento de kernels

// Note 3: Macro para verificacao de erros CUDA.
// A maioria das chamadas CUDA retorna cudaError_t.
// Se nao for cudaSuccess, printa mensagem de erro e encerra.
// do-while(0) eh um truque C/C++ para evitar problemas de sintaxe em ;.
#define CUDA_CHECK(call) do { \
    cudaError_t e = call; \
    if (e != cudaSuccess) { \
        fprintf(stderr, "CUDA: %s\n", cudaGetErrorString(e)); \
        return EXIT_FAILURE; \
    } \
} while (0)

using Clock = std::chrono::steady_clock;

// Note 4: Kernel CUDA - funcao executada em paralelo na GPU.
// __global__ significa: pode ser lancada de host (CPU) e executa em device (GPU).
// Parametros: pointers para matrizes em device memory, tamanho N.
__global__ void matmul(const float *A, const float *B,
                       float *C, int N) {

    // Note 5: Indices de thread e bloco.
    // blockIdx = indice do bloco (2D: x=bloco coluna, y=bloco linha).
    // threadIdx = indice da thread dentro do bloco (2D: x=coluna, y=linha).
    // blockDim = tamanho do bloco (aqui 16x16 threads).
    // Resultado: col e row sao as coordenadas (x,y) globais no grid.
    int col = blockIdx.x * blockDim.x + threadIdx.x;
    int row = blockIdx.y * blockDim.y + threadIdx.y;

    // Note 6: Bounds checking. Se coordenada estiver fora da matriz NxN,
    // thread simplesmente retorna (evita acesso fora dos limites).
    // Necessario porque grid pode ter mais threads que elementos da matriz.
    if (row < N && col < N) {
        float sum = 0.0f;

        // Note 7: Calculo do produto escalar linha-coluna (mesma logica que CPU).
        // row = linha de C (e linha de A).
        // col = coluna de C (e coluna de B).
        // A[row*N + k] = elemento (row, k) de A.
        // B[k*N + col] = elemento (k, col) de B.
        for (int k = 0; k < N; k++) {
            sum += A[row * N + k] * B[k * N + col];
        }

        // Note 8: Escreve resultado em C. Acesso coalesced (otimizado) se threads
        // subsequentes em um warp acessam memoria contiguamente (como aqui).
        C[row * N + col] = sum;
    }
}

// Note 9: Funcao principal para multiplicacao de matrizes na GPU.
// Entrada: argv[1] = tamanho N (opcional, padrao 1024).
int main(int argc, char **argv) {
    // Note 10: Leitura do parametro de linha de comando.
    int N = (argc > 1) ? std::atoi(argv[1]) : 1024;

    // Note 11: Validacao do tamanho da matriz.
    if (N <= 0) {
        fprintf(stderr, "Dimensao invalida\n");
        return EXIT_FAILURE;
    }

    // Note 12: Calculo do tamanho em bytes.
    // total = numero de elementos (floats) em uma matriz NxN.
    // bytes = total * 4 (tamanho de cada float).
    size_t total = static_cast<size_t>(N) * N;
    size_t bytes = total * sizeof(float);

    // Note 13: Inicializacao de matrizes na memoria do host (CPU).
    // Mesmos valores que versao CPU: A=1, B=2, resultado esperado C = 2*N.
    std::vector<float> A(total, 1.0f);
    std::vector<float> B(total, 2.0f);
    std::vector<float> C(total, 0.0f);

    // Note 14: Consulta propriedades do device (GPU).
    // device = indice da GPU (0 = primeira GPU disponivel).
    // prop = estrutura com informacoes: nome, memoria, numero de cores, etc.
    int device = 0;
    cudaDeviceProp prop;

    CUDA_CHECK(cudaGetDevice(&device));
    CUDA_CHECK(cudaGetDeviceProperties(&prop, device));

    printf("GPU - CUDA\n");
    printf("Dispositivo: %s\n", prop.name);
    printf("Matrizes: %d x %d\n", N, N);

    // Note 15: Alocacao de memoria no device (GPU).
    // cudaMalloc eh como malloc, mas aloca em memoria da GPU.
    // dA, dB, dC sao pointers no espaco de enderecamento da GPU.
    // Note 16: (void**) faz casting para void** (tipo generico de ponteiro).
    // Necessario porque cudaMalloc precisa modificar o ponteiro passado por referencia.
    float *dA, *dB, *dC;

    CUDA_CHECK(cudaMalloc((void**)&dA, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dB, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dC, bytes));

    // Note 17: Configuracao do grid e dos blocos de threads.
    // threads = dim3(16, 16) = cada bloco tem 16x16 = 256 threads (maximo tipico).
    // blocks = dim3((N+15)/16, (N+15)/16) = numero de blocos em cada dimensao.
    // Divisao inteira com arredondamento para cima: (N + blockSize - 1) / blockSize.
    // Note 18: Essa configuracao cria um grid 2D que cobre toda a matriz NxN.
    dim3 threads(16, 16);
    dim3 blocks((N + 15) / 16, (N + 15) / 16);

    // Note 19: Marca inicio da medicao total (transferencias + kernel).
    // Note 20: Medicao total vs kernel sera usada para analise de overhead de transferencia.
    auto total_start = Clock::now();

    // Note 21: Copia matriz A do host (CPU) para device (GPU).
    // cudaMemcpyHostToDevice = direcao A->B (A eh host, B eh device).
    // cudaMemcpy eh bloqueante no host (host espera conclusao).
    CUDA_CHECK(cudaMemcpy(dA, A.data(), bytes,
                          cudaMemcpyHostToDevice));

    // Note 22: Copia matriz B do host para device (mesma logica).
    CUDA_CHECK(cudaMemcpy(dB, B.data(), bytes,
                          cudaMemcpyHostToDevice));

    // Note 23: Eventos CUDA para medir tempo de execucao do kernel.
    // cudaEvent_t eh um identificador de evento (ponto no tempo).
    // Mais preciso que relogio de host, especifico da GPU.
    cudaEvent_t start, stop;

    CUDA_CHECK(cudaEventCreate(&start));
    CUDA_CHECK(cudaEventCreate(&stop));

    // Note 24: Registra evento de inicio antes de lancar o kernel.
    CUDA_CHECK(cudaEventRecord(start));

    // Note 25: Lancamento do kernel (triplo angular <<<>>> eh sintaxe CUDA).
    // <<<blocks, threads>>> = grid/block config.
    // Parametros: dA, dB, dC = pointers no device, N = tamanho.
    // Note 26: Lancamento eh assincrono: retorna imediatamente.
    // O kernel executa asincronamente na GPU.
    matmul<<<blocks, threads>>>(dA, dB, dC, N);

    // Note 27: Verifica erro de lancamento do kernel (configuracao invalida, etc).
    // cudaGetLastError() retorna erro da ultima chamada CUDA.
    CUDA_CHECK(cudaGetLastError());
    // Note 28: Registra evento de fim, sincrono com a GPU.
    CUDA_CHECK(cudaEventRecord(stop));
    // Note 29: Aguarda conclusao do evento stop (bloqueia host ate GPU terminar).
    CUDA_CHECK(cudaEventSynchronize(stop));

    // Note 30: Calcula tempo decorrido entre eventos start e stop na GPU.
    // kernel_ms ja eh em milisegundos.
    float kernel_ms = 0.0f;
    CUDA_CHECK(cudaEventElapsedTime(&kernel_ms, start, stop));

    // Note 31: Copia resultado C do device (GPU) para host (CPU).
    // cudaMemcpyDeviceToHost = direcao B->A (B eh device, A eh host).
    // Necessario para visualizar e validar resultados no host.
    CUDA_CHECK(cudaMemcpy(C.data(), dC, bytes,
                          cudaMemcpyDeviceToHost));

    // Note 32: Marca fim da medicao total (inclui transferencias + kernel + sincronizacao).
    auto total_end = Clock::now();

    // Note 33: Calcula tempo total em milisegundos.
    double total_ms =
        std::chrono::duration<double, std::milli>(
            total_end - total_start).count();

    // Note 34: Validacao dos resultados (mesma logica que CPU).
    // Note 35: Resultado esperado = 2*N (pois A[i,j]=1, B[i,j]=2).
    float expected = 2.0f * N;
    float max_error = 0.0f;

    // Note 36: Loop de validacao em serie no host.
    // Verifica se cada elemento de C eh aproximadamente 2*N.
    for (size_t i = 0; i < total; i++) {
        float error = std::abs(C[i] - expected);
        if (error > max_error)
            max_error = error;
    }

    // Note 37: Calculo de GFLOP/s baseado APENAS no tempo do kernel.
    // Nao inclui transferencias de memoria (overhead de PCIe).
    // Note 38: operations = 2 FLOPs/elemento * N^3 elementos totais.
    // kernel_ms ja eh em ms, divide por 1.0e6 para converter em segundos.
    double operations = 2.0 * N * N * N;
    double gflops = operations / (kernel_ms * 1.0e6);

    // Note 39: Saida de resultados detalhados.
    // kernel_ms = tempo do kernel apenas.
    // total_ms = tempo total (transferencias + kernel + sincronizacao).
    printf("Tempo kernel CUDA: %.3f ms\n", kernel_ms);
    printf("Tempo GPU total: %.3f ms\n", total_ms);
    printf("Resultado esperado: %.1f\n", expected);
    printf("C[0]: %.1f\n", C[0]);
    printf("Erro maximo: %.6f\n", max_error);
    printf("GFLOP/s (kernel): %.2f\n", gflops);
    printf("Validacao: %s\n",
           max_error < 0.01f ? "OK" : "FALHOU");

    // Note 40: Limpeza de recursos alocados na GPU.
    // Importante para evitar memory leaks e liberar GPU para outras aplicacoes.
    CUDA_CHECK(cudaEventDestroy(start));
    CUDA_CHECK(cudaEventDestroy(stop));

    CUDA_CHECK(cudaFree(dA));
    CUDA_CHECK(cudaFree(dB));
    CUDA_CHECK(cudaFree(dC));

    return max_error < 0.01f ? EXIT_SUCCESS : EXIT_FAILURE;
}

