#!/usr/bin/env bash
# ==========================================================
# Instala o toolchain LaTeX mínimo do artigo — Rocky Linux 8
#
# Executar com privilégios de root:
#   sudo scripts/instalar_texlive_rocky.sh
#   sudo scripts/instalar_texlive_rocky.sh --teste
#
# O script é idempotente: pacotes já instalados são ignorados.
#
# NOTAS SOBRE O REPOSITÓRIO
# -------------------------
# Os pacotes TeX vêm do AppStream (texlive 20180414) e o `latexmk` do
# EPEL. Dois itens NÃO existem nesses repositórios:
#   - cleveref  -> substituído por \autoref (ver artigo/main.tex)
#   - biber     -> o artigo usa BibTeX clássico (bibtex, texlive-bibtex)
# Se precisar de biber, instale TeX Live completo via `tlmgr` ou spack.
# ==========================================================

set -Eeuo pipefail

# ----------------------------------------------------------
# Pacotes mínimos, derivados de:
#   grep '\\usepackage' artigo/main.tex
#   dnf repoquery --whatprovides '*/<arquivo>.sty'
# ----------------------------------------------------------
PACOTES=(
    # motor e binários
    texlive-latex        # pdflatex, fontenc, inputenc
    texlive-bibtex       # bibtex
    texlive-tools        # multirow, varioref, etc.
    # estrutura e matemática
    texlive-amsmath
    texlive-amsfonts     # amssymb
    # idioma e tipografia
    texlive-babel        # inclui locale pt/babel-portuguese
    texlive-lm           # lmodern
    texlive-microtype
    # figuras, tabelas e links
    texlive-graphics     # graphicx
    texlive-xcolor
    texlive-url
    texlive-hyperref     # hyperref + autoref
    texlive-booktabs
    texlive-float
    texlive-caption
    texlive-pgf          # tikz + decorations.pathreplacing
    # orquestrador (EPEL)
    latexmk
)

TESTE=0
[[ "${1:-}" == "--teste" ]] && TESTE=1

# ----------------------------------------------------------
# Pré-condições
# ----------------------------------------------------------
if [[ $EUID -ne 0 ]]; then
    echo "ERRO: execute com sudo (root)." >&2
    echo "  sudo $0 $*" >&2
    exit 1
fi

if ! command -v dnf >/dev/null 2>&1; then
    echo "ERRO: dnf não encontrado. Este script é para Rocky/RHEL 8." >&2
    exit 1
fi

RAIZ="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

# EPEL é necessário para o latexmk
if ! dnf repolist --enabled 2>/dev/null | grep -qi '^epel'; then
    echo "AVISO: repositório EPEL não habilitado — 'latexmk' pode faltar."
    echo "       Habilite com: dnf install -y epel-release"
    echo
fi

# ----------------------------------------------------------
# Instalação
# ----------------------------------------------------------
echo "=========================================="
echo "INSTALANDO TOOLCHAIN LATEX — Rocky 8"
echo "=========================================="
echo "Pacotes: ${#PACOTES[@]}"
echo

dnf install -y --setopt=install_weak_deps=False "${PACOTES[@]}"

echo
echo "=========================================="
echo "VERIFICAÇÃO"
echo "=========================================="

FALHAS=0

for bin in pdflatex bibtex latexmk; do
    if caminho="$(command -v "$bin")"; then
        printf "  [ok]   %-10s %s\n" "$bin" "$caminho"
    else
        printf "  [FALHA] %-10s não encontrado\n" "$bin"
        FALHAS=$((FALHAS + 1))
    fi
done

# Estilos exigidos pelo preâmbulo do artigo
for sty in inputenc fontenc babel lmodern amsmath amssymb graphicx \
           booktabs float caption xcolor url tikz hyperref microtype; do
    if kpsewhich "$sty.sty" >/dev/null 2>&1; then
        printf "  [ok]   %-10s %s\n" "$sty" "$(kpsewhich "$sty.sty")"
    else
        printf "  [FALHA] %-10s não encontrado\n" "$sty"
        FALHAS=$((FALHAS + 1))
    fi
done

# Aviso explícito sobre o que não existe no repositório
if ! kpsewhich cleveref.sty >/dev/null 2>&1; then
    echo
    echo "  [info] cleveref ausente no repositório (esperado)."
    echo "         artigo/main.tex define \\cref como alias de \\autoref."
fi

echo
if (( FALHAS > 0 )); then
    echo "RESULTADO: $FALHAS verificação(ões) falharam." >&2
    exit 1
fi
echo "RESULTADO: toolchain completo."

# ----------------------------------------------------------
# Teste opcional de compilação
# ----------------------------------------------------------
if (( TESTE )); then
    echo
    echo "=========================================="
    echo "COMPILANDO O ARTIGO"
    echo "=========================================="
    if [[ ! -f "$RAIZ/artigo/main.tex" ]]; then
        echo "ERRO: $RAIZ/artigo/main.tex não encontrado." >&2
        exit 1
    fi
    cd "$RAIZ/artigo"
    latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
    echo
    echo "PDF: $RAIZ/artigo/main.pdf"
    grep -cE '^!' main.log 2>/dev/null | xargs -I{} echo "Erros no log: {}"
    grep -E 'Warning.*(undefined|Citation)' main.log 2>/dev/null | sort -u || true
fi
