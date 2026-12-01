#!/usr/bin/env bash

# ==========================================================
# CONSOLIDADOR DE RESULTADOS - HPC
# Comparativo CPU (OpenMP) vs GPU (CUDA)
#
# Uso:
#   ./consolidar_resultados.sh
#   ./consolidar_resultados.sh cpu-gpu-26514.out
#   ./consolidar_resultados.sh cpu-gpu-*.out
#
# Opcoes:
#   --dir DIRETORIO     Diretorio dos arquivos .out
#   --saida DIRETORIO   Diretorio dos resultados
#   --python EXECUTAVEL Interpretador Python
#   --help              Exibe ajuda
# ==========================================================

set -Eeuo pipefail

# Diretorio onde o script esta localizado
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

# Configuracoes padrao
INPUT_DIR="."
OUTPUT_DIR="./resultados_cpu_gpu"
PYTHON="${PYTHON:-python3}"

INPUT_FILES=()

# ----------------------------------------------------------
# Interpretacao dos argumentos
# ----------------------------------------------------------

while (($#)); do

    case "$1" in

        --dir)
            INPUT_DIR="${2:?Informe o diretorio dos logs}"
            shift 2
            ;;

        --saida)
            OUTPUT_DIR="${2:?Informe o diretorio de saida}"
            shift 2
            ;;

        --python)
            PYTHON="${2:?Informe o interpretador Python}"
            shift 2
            ;;

        -h|--help)
            echo "Uso:"
            echo "  $0 [opcoes] [arquivos.out]"
            echo
            echo "Opcoes:"
            echo "  --dir DIRETORIO"
            echo "  --saida DIRETORIO"
            echo "  --python EXECUTAVEL"
            echo "  --help"
            exit 0
            ;;

        *)
            INPUT_FILES+=("$1")
            shift
            ;;

    esac

done

# ----------------------------------------------------------
# Criacao do diretorio de saida
# ----------------------------------------------------------

mkdir -p "$OUTPUT_DIR"

# ----------------------------------------------------------
# Localizacao dos arquivos de entrada
# ----------------------------------------------------------

if ((${#INPUT_FILES[@]} == 0)); then

    shopt -s nullglob

    INPUT_FILES=("$INPUT_DIR"/cpu-gpu-*.out)

    shopt -u nullglob

fi

if ((${#INPUT_FILES[@]} == 0)); then

    echo "ERRO: nenhum arquivo cpu-gpu-*.out encontrado."
    echo "Diretorio pesquisado: $INPUT_DIR"

    exit 1

fi

# ----------------------------------------------------------
# Validacao dos arquivos
# ----------------------------------------------------------

VALID_FILES=()

for file in "${INPUT_FILES[@]}"; do

    if [[ -f "$file" ]]; then

        VALID_FILES+=("$file")

    else

        echo "AVISO: arquivo nao encontrado: $file"

    fi

done

if ((${#VALID_FILES[@]} == 0)); then

    echo "ERRO: nenhum arquivo valido para processamento."

    exit 1

fi

# ----------------------------------------------------------
# Verificacao do Python
# ----------------------------------------------------------

if ! command -v "$PYTHON" >/dev/null 2>&1; then

    echo "ERRO: interpretador Python nao encontrado: $PYTHON"

    exit 1

fi

# ----------------------------------------------------------
# Verificacao do analisador
# ----------------------------------------------------------

PARSER="$SCRIPT_DIR/analisar_cpu_gpu.py"

if [[ ! -f "$PARSER" ]]; then

    echo "ERRO: analisador Python nao encontrado:"
    echo "$PARSER"

    exit 1

fi

# ----------------------------------------------------------
# Verificacao do Matplotlib
# ----------------------------------------------------------

if ! "$PYTHON" -c "import matplotlib" >/dev/null 2>&1; then

    echo "Matplotlib nao encontrado."
    echo "Criando ambiente virtual local..."

    VENV_DIR="$OUTPUT_DIR/.venv"

    "$PYTHON" -m venv "$VENV_DIR"

    source "$VENV_DIR/bin/activate"

    python -m pip install --upgrade pip

    python -m pip install matplotlib

    PYTHON="python"

fi

# ----------------------------------------------------------
# Informacoes da execucao
# ----------------------------------------------------------

echo
echo "=================================================="
echo " CONSOLIDADOR DE RESULTADOS HPC"
echo "=================================================="

echo "Data: $(date)"
echo "Host: $(hostname)"
echo "Arquivos encontrados: ${#VALID_FILES[@]}"
echo "Python: $PYTHON"
echo "Saida: $OUTPUT_DIR"

echo
echo "Arquivos de entrada:"

for file in "${VALID_FILES[@]}"; do
    echo "  - $file"
done

# ----------------------------------------------------------
# Execucao do analisador
# ----------------------------------------------------------

echo
echo "=================================================="
echo " ANALISANDO RESULTADOS"
echo "=================================================="

"$PYTHON" "$PARSER" \
    --saida "$OUTPUT_DIR" \
    "${VALID_FILES[@]}"

# ----------------------------------------------------------
# Resultado
# ----------------------------------------------------------

echo
echo "=================================================="
echo " PROCESSAMENTO CONCLUIDO"
echo "=================================================="

echo
echo "Artefatos gerados:"

find "$OUTPUT_DIR" \
    -maxdepth 1 \
    -type f \
    -printf "%f\n" | sort

echo
echo "Diretorio de resultados:"
echo "$OUTPUT_DIR"

echo
echo "Relatorio principal:"
echo "$OUTPUT_DIR/relatorio.md"

echo
echo "=================================================="

