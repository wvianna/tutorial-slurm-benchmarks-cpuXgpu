#!/usr/bin/env python3
"""
Gera as figuras do artigo científico: CPU (OpenMP) vs GPU (CUDA).

Entrada
-------
resultados_cpu_gpu/resultados_detalhados.csv
    Consolidado produzido por analisar_cpu_gpu.py a partir dos arquivos
    cpu-gpu-*.out gerados pelo job SLURM.

Saída
-----
artigo/figures/*.pdf   versões vetoriais usadas pelo LaTeX
artigo/figures/*.png   versões raster usadas no README

Uso
---
    python3 scripts/gerar_figuras.py
    python3 scripts/gerar_figuras.py --csv outro.csv --saida artigo/figures

Notas de integridade
--------------------
* Todo valor plotado vem do CSV. Nenhum resultado é inventado.
* As constantes de pico teórico do hardware (PEAK_*_GFLOPS / PEAK_BW_GBS)
  são valores de *datasheet*, usados apenas como referência de escala e
  marcados com [VALIDAR] no código e na legenda do artigo.
* O modelo da CPU não é registrado pelo job SLURM; por isso não há figura
  de eficiência da CPU contra um pico teórico.
"""

import argparse
import csv
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# ----------------------------------------------------------------------
# Constantes de referência de hardware (datasheet) — NÃO são medições.
# Ajuste/valide antes de publicar. Ver seção "Ameaças à validade".
# ----------------------------------------------------------------------
PEAK_FP32_GFLOPS = 4500.0   # [VALIDAR] NVIDIA A2, ~4,5 TFLOP/s FP32
PEAK_BW_GBS = 200.0         # [VALIDAR] NVIDIA A2, GDDR6 ~200 GB/s
CPU_THREADS = 8             # SLURM --cpus-per-task=8 (registrado no log)

COR_CPU = "#2e7d32"
COR_GPU_KERNEL = "#c62828"
COR_GPU_TOTAL = "#ef6c00"
COR_TRANSFER = "#7e57c2"

plt.rcParams.update({
    "figure.dpi": 130,
    "savefig.dpi": 200,
    "font.size": 11,
    "axes.grid": True,
    "grid.alpha": 0.30,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
})


# ----------------------------------------------------------------------
# Leitura dos dados
# ----------------------------------------------------------------------
def ler_csv(caminho: Path):
    """Lê o CSV consolidado (delimitador ';', BOM opcional)."""
    if not caminho.is_file():
        raise SystemExit(f"ERRO: CSV não encontrado: {caminho}")

    registros = []
    with caminho.open(encoding="utf-8-sig", newline="") as fh:
        for linha in csv.DictReader(fh, delimiter=";"):
            try:
                registros.append({
                    "n": int(float(linha["n"])),
                    "cpu_ms": float(linha["cpu_ms"]),
                    "gpu_kernel_ms": float(linha["gpu_kernel_ms"]),
                    "gpu_total_ms": float(linha["gpu_total_ms"]),
                    "cpu_gflops": float(linha["cpu_gflops"]),
                    "gpu_gflops": float(linha["gpu_gflops"]),
                    "gpu": linha.get("gpu", ""),
                    "host": linha.get("host", ""),
                    "cuda": linha.get("cuda", ""),
                })
            except (KeyError, TypeError, ValueError):
                continue

    if not registros:
        raise SystemExit("ERRO: nenhum registro válido no CSV.")

    return registros


def agrupar(registros):
    """Agrupa por N agregando com mediana (uma linha por N no CSV atual)."""
    ns = sorted({r["n"] for r in registros})
    campos = ("cpu_ms", "gpu_kernel_ms", "gpu_total_ms",
              "cpu_gflops", "gpu_gflops")
    dados = {}
    for n in ns:
        grupo = [r for r in registros if r["n"] == n]
        dados[n] = {
            c: statistics.median([r[c] for r in grupo]) for c in campos
        }
    return ns, dados


# ----------------------------------------------------------------------
# Utilidades de salvamento
# ----------------------------------------------------------------------
def salvar(fig, saida: Path, nome: str):
    fig.tight_layout()
    fig.savefig(saida / f"{nome}.pdf", bbox_inches="tight")
    fig.savefig(saida / f"{nome}.png", bbox_inches="tight")
    plt.close(fig)
    print(f"  [ok] {nome}.pdf / {nome}.png")


def anotar_barras(ax, barras, fmt="{:.0f}", dy=0.02, log=False):
    """Escreve o valor acima (ou abaixo, em log) de cada barra."""
    for b in barras:
        altura = b.get_height()
        if altura <= 0:
            continue
        if log:
            y = altura * (1 + dy * 4)
            va, off = "bottom", 0
        else:
            y = altura
            va, off = "bottom", 3
        ax.annotate(fmt.format(altura), (b.get_x() + b.get_width() / 2, y),
                    textcoords="offset points", xytext=(0, off),
                    ha="center", va=va, fontsize=8.5)


# ----------------------------------------------------------------------
# Figuras
# ----------------------------------------------------------------------
def fig_tempos(ns, d, saida):
    """Barras agrupadas em escala logarítmica: CPU vs GPU total vs GPU kernel."""
    x = np.arange(len(ns))
    larg = 0.26

    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    b1 = ax.bar(x - larg, [d[n]["cpu_ms"] for n in ns], larg,
                label="CPU — OpenMP (8 threads)", color=COR_CPU)
    b2 = ax.bar(x, [d[n]["gpu_total_ms"] for n in ns], larg,
                label="GPU — tempo total (H2D + kernel + D2H)",
                color=COR_GPU_TOTAL)
    b3 = ax.bar(x + larg, [d[n]["gpu_kernel_ms"] for n in ns], larg,
                label="GPU — somente kernel", color=COR_GPU_KERNEL)

    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([f"N = {n}" for n in ns])
    ax.set_ylabel("Tempo de execução (ms, escala log)")
    ax.set_title("Tempos de execução por dimensão da matriz")
    ax.legend(fontsize=9)
    for b in (b1, b2, b3):
        anotar_barras(ax, b, fmt="{:.2f}" if b is b3 else "{:.0f}", log=True)
    ax.margins(y=0.18)
    salvar(fig, saida, "fig01_tempos")


def fig_gflops(ns, d, saida):
    """Dois painéis: o desempenho da CPU e o da GPU diferem em ~100x."""
    x = np.arange(len(ns))
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.8))

    ax = axes[0]
    b = ax.bar(x, [d[n]["cpu_gflops"] for n in ns], 0.5, color=COR_CPU)
    ax.set_xticks(x)
    ax.set_xticklabels([str(n) for n in ns])
    ax.set_xlabel("Dimensão N")
    ax.set_ylabel("GFLOP/s")
    ax.set_title("CPU — OpenMP")
    ax.set_ylim(0, max(d[n]["cpu_gflops"] for n in ns) * 1.25)
    anotar_barras(ax, b, fmt="{:.2f}")

    ax = axes[1]
    b = ax.bar(x, [d[n]["gpu_gflops"] for n in ns], 0.5,
               color=COR_GPU_KERNEL)
    ax.set_xticks(x)
    ax.set_xticklabels([str(n) for n in ns])
    ax.set_xlabel("Dimensão N")
    ax.set_ylabel("GFLOP/s")
    ax.set_title("GPU — kernel CUDA")
    ax.set_ylim(0, max(d[n]["gpu_gflops"] for n in ns) * 1.25)
    anotar_barras(ax, b, fmt="{:.1f}")

    fig.suptitle("Desempenho computacional: escalas diferentes para o mesmo problema",
                 fontweight="bold", fontsize=12)
    salvar(fig, saida, "fig02_gflops")


def fig_speedup(ns, d, saida):
    """Speedup total (justo) vs speedup de kernel (generoso)."""
    x = np.arange(len(ns))
    sp_kernel = [d[n]["cpu_ms"] / d[n]["gpu_kernel_ms"] for n in ns]
    sp_total = [d[n]["cpu_ms"] / d[n]["gpu_total_ms"] for n in ns]
    larg = 0.34

    fig, ax = plt.subplots(figsize=(8.8, 5.0))
    b1 = ax.bar(x - larg / 2, sp_kernel, larg,
                label="Speedup de kernel (T_cpu / T_kernel)",
                color=COR_GPU_KERNEL)
    b2 = ax.bar(x + larg / 2, sp_total, larg,
                label="Speedup total (T_cpu / T_total)",
                color=COR_GPU_TOTAL)

    ax.axhline(1.0, color="#455a64", ls="--", lw=1)
    ax.annotate("paridade CPU = GPU", (len(ns) - 0.5, 1.0),
                textcoords="offset points", xytext=(0, 5),
                ha="right", fontsize=8.5, color="#455a64")

    for i, n in enumerate(ns):
        delta = sp_kernel[i] - sp_total[i]
        ax.annotate(f"Δ = {delta:.1f}x", (i, max(sp_kernel[i], sp_total[i])),
                    textcoords="offset points", xytext=(0, 14),
                    ha="center", fontsize=8, color=COR_TRANSFER)

    ax.set_xticks(x)
    ax.set_xticklabels([f"N = {n}" for n in ns])
    ax.set_ylabel("Speedup sobre a CPU (×)")
    ax.set_title("Speedup da GPU: o preço das transferências")
    ax.set_ylim(0, max(sp_kernel) * 1.22)
    ax.legend(fontsize=9, loc="lower right")
    anotar_barras(ax, b1, fmt="{:.1f}x")
    anotar_barras(ax, b2, fmt="{:.1f}x")
    salvar(fig, saida, "fig03_speedup")


def fig_composicao(ns, d, saida):
    """Composição do tempo de GPU: kernel vs transferências."""
    x = np.arange(len(ns))
    kernel = [d[n]["gpu_kernel_ms"] for n in ns]
    trans = [d[n]["gpu_total_ms"] - d[n]["gpu_kernel_ms"] for n in ns]
    frac = [100.0 * t / (k + t) for k, t in zip(kernel, trans)]

    fig, ax = plt.subplots(figsize=(8.6, 4.9))
    ax.bar(x, kernel, 0.5, label="Kernel CUDA", color=COR_GPU_KERNEL)
    ax.bar(x, trans, 0.5, bottom=kernel,
           label="Transferências H2D + D2H", color=COR_TRANSFER)

    for i, n in enumerate(ns):
        total = kernel[i] + trans[i]
        ax.text(i, total * 1.02, f"{total:.2f} ms\n({frac[i]:.1f}% transfer.)",
                ha="center", va="bottom", fontsize=9)

    ax.set_xticks(x)
    ax.set_xticklabels([f"N = {n}" for n in ns])
    ax.set_ylabel("Tempo (ms)")
    ax.set_title("Composição do tempo de GPU: quanto custa mover os dados")
    ax.set_ylim(0, max(np.array(kernel) + np.array(trans)) * 1.22)
    ax.legend(fontsize=9, loc="upper left")
    salvar(fig, saida, "fig04_composicao")


def fig_escalabilidade(ns, d, saida):
    """Tempo vs N em log-log, com guia de inclinação 3 (O(N^3))."""
    ns_arr = np.array(ns, dtype=float)
    cpu = np.array([d[n]["cpu_ms"] for n in ns])
    ker = np.array([d[n]["gpu_kernel_ms"] for n in ns])

    fig, ax = plt.subplots(figsize=(8.6, 5.2))
    ax.loglog(ns_arr, cpu, "o-", color=COR_CPU, lw=2, ms=7,
              label="CPU — OpenMP")
    ax.loglog(ns_arr, ker, "s-", color=COR_GPU_KERNEL, lw=2, ms=7,
              label="GPU — kernel")

    ref = cpu[0] * (ns_arr / ns_arr[0]) ** 3
    ax.loglog(ns_arr, ref, "k--", lw=1.2, alpha=0.65,
              label="Referência O(N³), ancorada em N = 1024")

    for i, n in enumerate(ns):
        ax.annotate(f"{cpu[i]:.1f}", (ns_arr[i], cpu[i]),
                    textcoords="offset points", xytext=(6, 8), fontsize=8.5,
                    color=COR_CPU)
        ax.annotate(f"{ker[i]:.2f}", (ns_arr[i], ker[i]),
                    textcoords="offset points", xytext=(6, -14), fontsize=8.5,
                    color=COR_GPU_KERNEL)

    ax.set_xlabel("Dimensão N")
    ax.set_ylabel("Tempo (ms, log)")
    ax.set_title("Escalabilidade: as duas curvas seguem O(N³)")
    ax.legend(fontsize=9)
    ax.set_xticks(ns)
    ax.set_xticklabels([str(n) for n in ns])
    ax.minorticks_off()
    salvar(fig, saida, "fig05_escalabilidade")


def fig_eficiencia(ns, d, saida):
    """Eficiência da GPU contra o pico teórico FP32 (valor de datasheet)."""
    x = np.arange(len(ns))
    efic = [100.0 * d[n]["gpu_gflops"] / PEAK_FP32_GFLOPS for n in ns]

    fig, ax = plt.subplots(figsize=(8.4, 4.8))
    b = ax.bar(x, efic, 0.5, color=COR_GPU_KERNEL)
    ax.axhline(100, color="#455a64", ls="--", lw=1)
    ax.annotate(f"pico teórico FP32 ≈ {PEAK_FP32_GFLOPS/1000:.1f} TFLOP/s "
                "(datasheet, a validar)",
                (len(ns) - 0.5, 100), textcoords="offset points",
                xytext=(0, 5), ha="right", fontsize=8.5, color="#455a64")

    for i, n in enumerate(ns):
        ax.annotate(f"{d[n]['gpu_gflops']:.0f} GFLOP/s\n({efic[i]:.1f}% do pico)",
                    (i, efic[i]), textcoords="offset points", xytext=(0, 6),
                    ha="center", fontsize=8.5)

    ax.set_xticks(x)
    ax.set_xticklabels([f"N = {n}" for n in ns])
    ax.set_ylabel("% do pico teórico FP32")
    ax.set_title("Eficiência do kernel ingênuo contra o pico do hardware")
    ax.set_ylim(0, 115)
    salvar(fig, saida, "fig06_eficiencia")


def fig_roofline(ns, d, saida):
    """Roofline esquemático com os pontos medidos (kernel ingênuo)."""
    i_min, i_max = 0.05, 200.0
    ii = np.logspace(np.log10(i_min), np.log10(i_max), 400)
    ridge = PEAK_FP32_GFLOPS / PEAK_BW_GBS
    rl = np.minimum(PEAK_BW_GBS * ii, PEAK_FP32_GFLOPS)

    fig, ax = plt.subplots(figsize=(8.8, 5.4))
    ax.loglog(ii, rl, color="#37474f", lw=2,
              label="Roofline do dispositivo (datasheet)")
    ax.axvline(ridge, color="#90a4ae", ls=":", lw=1.2)
    ax.annotate(f"joelho ≈ {ridge:.1f} FLOP/byte", (ridge, 60),
                textcoords="offset points", xytext=(6, 0), fontsize=8.5,
                color="#546e7a")

    for n in ns:
        gf = d[n]["gpu_gflops"]
        intens = n / 6.0  # intensidade aritmética ideal (FLOP/byte)
        ax.plot(intens, gf, "o", ms=8, color=COR_GPU_KERNEL)
        ax.annotate(f"N={n}", (intens, gf), textcoords="offset points",
                    xytext=(7, -4), fontsize=8.5, color=COR_GPU_KERNEL)

    ax.set_xlabel("Intensidade aritmética ideal (FLOP/byte)")
    ax.set_ylabel("Desempenho (GFLOP/s)")
    ax.set_title("Roofline: o kernel medido fica muito abaixo do teto")
    ax.set_xlim(i_min, i_max)
    ax.set_ylim(1, PEAK_FP32_GFLOPS * 1.4)
    ax.legend(fontsize=9, loc="lower right")
    ax.minorticks_off()
    salvar(fig, saida, "fig07_roofline")


def fig_paralelismo(ns, d, saida):
    """Número de trabalhadores: 8 threads de CPU vs N^2 threads lógicas."""
    x = np.arange(len(ns))
    gpu_threads = [n * n for n in ns]
    larg = 0.34

    fig, ax = plt.subplots(figsize=(8.8, 4.9))
    b1 = ax.bar(x - larg / 2, [CPU_THREADS] * len(ns), larg,
                label="CPU — threads OpenMP", color=COR_CPU)
    b2 = ax.bar(x + larg / 2, gpu_threads, larg,
                label="GPU — threads lógicas do kernel (N²)",
                color=COR_GPU_KERNEL)

    ax.set_yscale("log")
    for i, n in enumerate(ns):
        razao = gpu_threads[i] / CPU_THREADS
        ax.annotate(f"{razao/1000:.0f} mil ×", (i + larg / 2, gpu_threads[i]),
                    textcoords="offset points", xytext=(0, 5),
                    ha="center", fontsize=8.5, color=COR_GPU_KERNEL)

    ax.set_xticks(x)
    ax.set_xticklabels([f"N = {n}" for n in ns])
    ax.set_ylabel("Trabalhadores paralelos (log)")
    ax.set_title("Origem do ganho: paralelismo massivo, não clock")
    ax.legend(fontsize=9)
    ax.set_ylim(1, max(gpu_threads) * 20)
    salvar(fig, saida, "fig08_paralelismo")


# ----------------------------------------------------------------------
# Localização do CSV
# ----------------------------------------------------------------------
def localizar_csv(raiz: Path) -> Path:
    """Procura o CSV consolidado nos layouts conhecidos do repositório.

    O consolidado pode estar em `resultados_cpu_gpu/` (layout antigo) ou
    em `slurm/resultados_cpu_gpu<JOBID>/` (layout atual). Quando houver
    mais de um, escolhe o que tiver mais registros de benchmark.
    """
    candidatos = []
    candidatos += list((raiz / "slurm").glob("resultados_cpu_gpu*/"
                                               "resultados_detalhados.csv"))
    legado = raiz / "resultados_cpu_gpu" / "resultados_detalhados.csv"
    if legado.is_file():
        candidatos.append(legado)

    candidatos = [c for c in candidatos if c.is_file()]
    if not candidatos:
        raise SystemExit(
            "ERRO: nenhum resultados_detalhados.csv encontrado.\n"
            "Rode antes: slurm/consolidar_resultados.sh"
        )

    def registros(caminho: Path) -> int:
        with caminho.open(encoding="utf-8-sig") as fh:
            return max(sum(1 for _ in fh) - 1, 0)

    def job_ids(caminho: Path):
        """Job IDs presentes no CSV (para descartar consolidações cruzadas)."""
        with caminho.open(encoding="utf-8-sig", newline="") as fh:
            return {linha.get("job_id") for linha in csv.DictReader(fh, delimiter=";")}

    def pontuacao(caminho: Path):
        """Maior é melhor: registros, coerência diretório/job, mtime.

        O segundo critério evita o caso em que um CSV foi consolidado a
        partir do log de outro job (ex.: pasta 26527 com dados do 26514).
        """
        pasta = caminho.parent.name
        coerente = any(j and pasta.endswith(str(j)) for j in job_ids(caminho))
        return (registros(caminho), coerente, caminho.stat().st_mtime)

    if len(candidatos) > 1:
        print("AVISO: múltiplos CSVs encontrados; escolhendo o mais confiável:")
        for c in sorted(candidatos, key=pontuacao, reverse=True):
            pasta = c.parent.name
            coerente = any(j and pasta.endswith(str(j)) for j in job_ids(c))
            marca = "OK" if coerente else "job_id NÃO corresponde à pasta"
            print(f"  - {c.relative_to(raiz)} ({registros(c)} registros; {marca})")

    return max(candidatos, key=pontuacao)


# ----------------------------------------------------------------------
def main():
    raiz = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=None,
                        help="CSV consolidado (default: busca em slurm/)")
    parser.add_argument("--saida", type=Path, default=raiz / "artigo" / "figures")
    args = parser.parse_args()

    if args.csv is None:
        args.csv = localizar_csv(raiz)

    args.saida.mkdir(parents=True, exist_ok=True)
    registros = ler_csv(args.csv)
    ns, dados = agrupar(registros)

    print(f"CSV: {args.csv}")
    print(f"Dimensões: {ns}")
    print(f"Saída: {args.saida}\n")

    fig_tempos(ns, dados, args.saida)
    fig_gflops(ns, dados, args.saida)
    fig_speedup(ns, dados, args.saida)
    fig_composicao(ns, dados, args.saida)
    fig_escalabilidade(ns, dados, args.saida)
    fig_eficiencia(ns, dados, args.saida)
    fig_roofline(ns, dados, args.saida)
    fig_paralelismo(ns, dados, args.saida)

    print("\nConcluído.")


if __name__ == "__main__":
    main()
