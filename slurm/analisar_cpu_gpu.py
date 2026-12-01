#!/usr/bin/env python3
"""
Consolida resultados de benchmarks CPU x GPU executados via SLURM.

Entrada:
    Arquivos cpu-gpu-*.out

Saídas:
    resultados_detalhados.csv
    execucoes.csv
    01_tempos_execucao.png
    02_gflops.png
    03_speedup.png
    04_composicao_gpu.png
    relatorio.md
"""

import argparse
import csv
import re
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def numero(texto):
    """Converte número com ponto ou vírgula decimal."""
    if texto is None:
        return None
    try:
        return float(texto.strip().replace(",", "."))
    except (ValueError, AttributeError):
        return None


def extrair(padrao, texto, flags=re.IGNORECASE):
    """Retorna o primeiro grupo de uma expressão regular."""
    resultado = re.search(padrao, texto, flags)
    return resultado.group(1).strip() if resultado else None


def extrair_numero(padroes, texto):
    """Tenta vários padrões até encontrar um valor numérico."""
    for padrao in padroes:
        valor = extrair(padrao, texto)
        if valor is not None:
            return numero(valor)
    return None


def ler_metadados(texto, arquivo):
    """Extrai informações gerais do job e do ambiente."""
    return {
        "arquivo": arquivo.name,
        "job_id": extrair(r"Job\s*ID\s*:\s*(\S+)", texto),
        "host": extrair(r"Host\s*:\s*(\S+)", texto),
        "cpus": extrair_numero([
            r"CPUs?\s*(?:alocadas|utilizadas|dispon[ií]veis)?\s*:\s*(\d+)",
            r"CPUS\s*:\s*(\d+)",
        ], texto),
        "gpus": extrair_numero([
            r"GPUs?\s*alocadas\s*:\s*(\d+)",
            r"GPUS\s*:\s*(\d+)",
        ], texto),
        "gpu": extrair(r"Dispositivo\s*:\s*(.+)", texto),
        "cuda": extrair(r"CUDA\s*(?:Version|vers[aã]o)?\s*[:=]\s*([\d.]+)", texto),
        "driver": extrair(r"Driver\s*(?:Version|vers[aã]o)?\s*[:=]\s*([\d.]+)", texto),
        "finalizado": bool(re.search(
            r"LABORAT[ÓO]RIO\s+FINALIZADO", texto, re.IGNORECASE
        )),
    }


def interpretar_bloco(bloco, metadados):
    """Extrai as métricas de uma dimensão de matriz."""
    n = extrair_numero([
        r"DIMENS[AÃ]O\s*:\s*(\d+)\s*x\s*\d+",
        r"N\s*=\s*(\d+)",
    ], bloco)

    if n is None:
        return None

    cpu_ms = extrair_numero([
        r"Tempo\s+(?:de\s+)?CPU\s*:\s*([\d.,]+)\s*ms",
        r"CPU.*?Tempo\s*:\s*([\d.,]+)\s*ms",
    ], bloco)

    gpu_kernel_ms = extrair_numero([
        r"Tempo\s+(?:do\s+)?kernel\s+CUDA\s*:\s*([\d.,]+)\s*ms",
        r"Tempo\s+kernel\s*:\s*([\d.,]+)\s*ms",
    ], bloco)

    gpu_total_ms = extrair_numero([
        r"Tempo\s+(?:GPU\s+)?total\s*:\s*([\d.,]+)\s*ms",
        r"Tempo\s+total\s+GPU\s*:\s*([\d.,]+)\s*ms",
    ], bloco)

    cpu_gflops = extrair_numero([
        r"GFLOP/s\s*(?:CPU)?\s*:\s*([\d.,]+)",
        r"Desempenho\s+CPU\s*:\s*([\d.,]+)",
    ], bloco)

    gpu_gflops = extrair_numero([
        r"GFLOP/s\s*\(kernel\)\s*:\s*([\d.,]+)",
        r"GFLOP/s\s*GPU\s*:\s*([\d.,]+)",
        r"Desempenho\s+GPU\s*:\s*([\d.,]+)",
    ], bloco)

    validacoes = re.findall(
        r"Valida[cç][aã]o\s*:\s*(OK|FALHA|ERRO)",
        bloco,
        re.IGNORECASE
    )

    cpu_validacao = validacoes[0] if len(validacoes) > 0 else ""
    gpu_validacao = validacoes[1] if len(validacoes) > 1 else ""

    speedup_kernel = (
        cpu_ms / gpu_kernel_ms
        if cpu_ms and gpu_kernel_ms and gpu_kernel_ms > 0
        else None
    )

    speedup_total = (
        cpu_ms / gpu_total_ms
        if cpu_ms and gpu_total_ms and gpu_total_ms > 0
        else None
    )

    return {
        **metadados,
        "n": int(n),
        "cpu_ms": cpu_ms,
        "gpu_kernel_ms": gpu_kernel_ms,
        "gpu_total_ms": gpu_total_ms,
        "cpu_gflops": cpu_gflops,
        "gpu_gflops": gpu_gflops,
        "speedup_kernel": speedup_kernel,
        "speedup_total": speedup_total,
        "cpu_validacao": cpu_validacao,
        "gpu_validacao": gpu_validacao,
    }


def processar_arquivo(arquivo):
    texto = arquivo.read_text(encoding="utf-8", errors="replace")
    metadados = ler_metadados(texto, arquivo)

    blocos = re.split(
        r"(?=DIMENS[AÃ]O\s*:\s*\d+\s*x\s*\d+)",
        texto,
        flags=re.IGNORECASE
    )

    resultados = []

    for bloco in blocos:
        if re.search(r"DIMENS[AÃ]O\s*:", bloco, re.IGNORECASE):
            registro = interpretar_bloco(bloco, metadados)
            if registro:
                resultados.append(registro)

    return metadados, resultados


def salvar_csv(caminho, registros, campos):
    with caminho.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=campos,
            delimiter=";",
            extrasaction="ignore"
        )
        escritor.writeheader()
        escritor.writerows(registros)


def mediana_por_n(registros, campo):
    """Calcula a mediana de cada métrica para cada dimensão."""
    resultado = {}

    for n in sorted({r["n"] for r in registros}):
        valores = [
            r[campo] for r in registros
            if r["n"] == n and r.get(campo) is not None
        ]
        resultado[n] = statistics.median(valores) if valores else None

    return resultado


def valores_plot(dados, ns):
    return [dados.get(n) if dados.get(n) is not None else 0 for n in ns]


def gerar_graficos(registros, saida):
    ns = sorted({r["n"] for r in registros})

    if not ns:
        raise ValueError("Nenhuma dimensão válida encontrada.")

    cpu = mediana_por_n(registros, "cpu_ms")
    kernel = mediana_por_n(registros, "gpu_kernel_ms")
    total = mediana_por_n(registros, "gpu_total_ms")
    cpu_gf = mediana_por_n(registros, "cpu_gflops")
    gpu_gf = mediana_por_n(registros, "gpu_gflops")
    speed_kernel = mediana_por_n(registros, "speedup_kernel")
    speed_total = mediana_por_n(registros, "speedup_total")

    x = list(range(len(ns)))
    largura = 0.25

    # 1. Tempos de execução
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar([i - largura for i in x], valores_plot(cpu, ns),
           largura, label="CPU")
    ax.bar(x, valores_plot(total, ns),
           largura, label="GPU total")
    ax.bar([i + largura for i in x], valores_plot(kernel, ns),
           largura, label="GPU kernel")

    ax.set_xticks(x)
    ax.set_xticklabels(ns)
    ax.set_xlabel("Dimensão da matriz (N)")
    ax.set_ylabel("Tempo (ms)")
    ax.set_title("Comparação dos tempos de execução")
    ax.set_yscale("log")
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(saida / "01_tempos_execucao.png", dpi=160)
    plt.close(fig)

    # 2. Desempenho em GFLOP/s
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar([i - largura / 2 for i in x], valores_plot(cpu_gf, ns),
           largura, label="CPU")
    ax.bar([i + largura / 2 for i in x], valores_plot(gpu_gf, ns),
           largura, label="GPU (kernel)")

    ax.set_xticks(x)
    ax.set_xticklabels(ns)
    ax.set_xlabel("Dimensão da matriz (N)")
    ax.set_ylabel("GFLOP/s")
    ax.set_title("Desempenho computacional")
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(saida / "02_gflops.png", dpi=160)
    plt.close(fig)

    # 3. Speedup
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar([i - largura / 2 for i in x],
           valores_plot(speed_kernel, ns), largura,
           label="CPU / GPU kernel")
    ax.bar([i + largura / 2 for i in x],
           valores_plot(speed_total, ns), largura,
           label="CPU / GPU total")

    ax.set_xticks(x)
    ax.set_xticklabels(ns)
    ax.set_xlabel("Dimensão da matriz (N)")
    ax.set_ylabel("Speedup (vezes)")
    ax.set_title("Aceleração da GPU em relação à CPU")
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(saida / "03_speedup.png", dpi=160)
    plt.close(fig)

    # 4. Composição do tempo GPU
    fig, ax = plt.subplots(figsize=(10, 6))
    kernel_values = valores_plot(kernel, ns)
    overhead_values = [
        max(0, (total.get(n) or 0) - (kernel.get(n) or 0))
        for n in ns
    ]

    ax.bar(x, kernel_values, label="Kernel CUDA")
    ax.bar(x, overhead_values, bottom=kernel_values,
           label="Transferências e demais custos medidos")

    ax.set_xticks(x)
    ax.set_xticklabels(ns)
    ax.set_xlabel("Dimensão da matriz (N)")
    ax.set_ylabel("Tempo (ms)")
    ax.set_title("Composição do tempo total da GPU")
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(saida / "04_composicao_gpu.png", dpi=160)
    plt.close(fig)


def gerar_relatorio(registros, execucoes, saida):
    ns = sorted({r["n"] for r in registros})

    linhas = [
        "# Relatório — Benchmark CPU x GPU",
        "",
        "## 1. Resumo das execuções",
        "",
        f"- Arquivos de saída analisados: **{len(execucoes)}**",
        f"- Registros de benchmark: **{len(registros)}**",
        f"- Dimensões avaliadas: **{', '.join(map(str, ns))}**",
        "",
        "## 2. Ambiente de execução",
        "",
        "| Arquivo | Job SLURM | Host | CPUs | GPUs | Dispositivo GPU |",
        "|---|---:|---|---:|---:|---|",
    ]

    for e in execucoes:
        linhas.append(
            f"| {e['arquivo']} | {e.get('job_id') or '-'} "
            f"| {e.get('host') or '-'} "
            f"| {e.get('cpus') or '-'} "
            f"| {e.get('gpus') or '-'} "
            f"| {e.get('gpu') or '-'} |"
        )

    linhas += [
        "",
        "## 3. Resultados consolidados",
        "",
        "Os valores abaixo representam a mediana das execuções para cada N.",
        "",
        "| N | CPU (ms) | GPU kernel (ms) | GPU total (ms) | CPU GFLOP/s | GPU GFLOP/s | Speedup total |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ]

    campos = [
        ("cpu_ms", "CPU"),
        ("gpu_kernel_ms", "Kernel"),
        ("gpu_total_ms", "Total"),
        ("cpu_gflops", "CPU GFLOP/s"),
        ("gpu_gflops", "GPU GFLOP/s"),
        ("speedup_total", "Speedup"),
    ]

    for n in ns:
        valores = {}
        for campo, _ in campos:
            itens = [
                r[campo] for r in registros
                if r["n"] == n and r.get(campo) is not None
            ]
            valores[campo] = statistics.median(itens) if itens else None

        def fmt(valor):
            return f"{valor:.2f}" if valor is not None else "-"

        linhas.append(
            f"| {n} | {fmt(valores['cpu_ms'])} "
            f"| {fmt(valores['gpu_kernel_ms'])} "
            f"| {fmt(valores['gpu_total_ms'])} "
            f"| {fmt(valores['cpu_gflops'])} "
            f"| {fmt(valores['gpu_gflops'])} "
            f"| {fmt(valores['speedup_total'])}x |"
        )

    linhas += [
        "",
        "## 4. Gráficos",
        "",
        "### Tempos de execução",
        "",
        "![Tempos de execução](01_tempos_execucao.png)",
        "",
        "### Desempenho computacional",
        "",
        "![GFLOP/s](02_gflops.png)",
        "",
        "### Speedup",
        "",
        "![Speedup](03_speedup.png)",
        "",
        "### Composição do tempo GPU",
        "",
        "![Composição GPU](04_composicao_gpu.png)",
        "",
        "## 5. Considerações para interpretação",
        "",
        "1. O tempo de kernel representa apenas a execução do código na GPU.",
        "2. O tempo total da GPU inclui as operações medidas de transferência "
        "e execução, conforme a implementação do benchmark.",
        "3. O speedup total é calculado dividindo o tempo CPU pelo tempo GPU total.",
        "4. O speedup de kernel compara o tempo CPU com o tempo de kernel, "
        "não incluindo o custo total da utilização da GPU.",
        "5. A comparação deve considerar que a implementação CPU e a GPU "
        "podem ter diferentes níveis de otimização.",
        "6. Os resultados deste experimento são didáticos e não representam "
        "necessariamente o desempenho máximo dos equipamentos.",
        "",
        "## 6. Validação",
        "",
    ]

    falhas = [
        r for r in registros
        if str(r.get("cpu_validacao", "")).upper() not in ("OK", "")
        or str(r.get("gpu_validacao", "")).upper() not in ("OK", "")
    ]

    if falhas:
        linhas.append(f"**Atenção:** foram encontrados {len(falhas)} registros "
                      "com validação diferente de OK.")
    else:
        linhas.append(
            "Não foram identificadas falhas de validação nos registros "
            "em que o resultado foi informado."
        )

    linhas += [
        "",
        "---",
        "",
        "Relatório gerado automaticamente a partir dos arquivos `.out`.",
    ]

    (saida / "relatorio.md").write_text(
        "\n".join(linhas), encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Consolida benchmarks CPU x GPU dos arquivos SLURM .out"
    )
    parser.add_argument(
        "--saida", default="resultados_cpu_gpu",
        help="Diretório de saída dos CSVs, gráficos e relatório"
    )
    parser.add_argument(
        "arquivos", nargs="+",
        help="Arquivos .out a serem analisados"
    )
    args = parser.parse_args()

    saida = Path(args.saida)
    saida.mkdir(parents=True, exist_ok=True)

    registros = []
    execucoes = []

    for nome in args.arquivos:
        arquivo = Path(nome)

        if not arquivo.is_file():
            print(f"AVISO: arquivo não encontrado: {arquivo}", file=sys.stderr)
            continue

        metadados, resultados = processar_arquivo(arquivo)
        execucoes.append(metadados)
        registros.extend(resultados)

        print(
            f"{arquivo.name}: {len(resultados)} dimensões identificadas"
        )

    if not registros:
        print(
            "ERRO: nenhum bloco DIMENSAO encontrado nos arquivos.",
            file=sys.stderr
        )
        print(
            "Confira se os logs contêm linhas no formato "
            "'DIMENSAO: N x N'.",
            file=sys.stderr
        )
        return 1

    campos = [
        "arquivo", "job_id", "host", "cpus", "gpus", "gpu",
        "cuda", "driver", "n", "cpu_ms", "gpu_kernel_ms",
        "gpu_total_ms", "cpu_gflops", "gpu_gflops",
        "speedup_kernel", "speedup_total",
        "cpu_validacao", "gpu_validacao",
    ]

    salvar_csv(saida / "resultados_detalhados.csv", registros, campos)

    salvar_csv(
        saida / "execucoes.csv",
        execucoes,
        [
            "arquivo", "job_id", "host", "cpus",
            "gpus", "gpu", "cuda", "driver", "finalizado"
        ]
    )

    gerar_graficos(registros, saida)
    gerar_relatorio(registros, execucoes, saida)

    print("\nConsolidação concluída.")
    print(f"Registros analisados: {len(registros)}")
    print(f"Resultados disponíveis em: {saida.resolve()}")

    return 0


if __name__ == "__main__":
    sys.exit(main())

