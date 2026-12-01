#!/usr/bin/env bash
# ==========================================================
# Complementos do TeX Live que NÃO existem nos repositórios do
# Rocky Linux 8 — instalados na árvore do usuário (~/texmf),
# SEM necessidade de root.
#
#   ./scripts/instalar_texlive_extras.sh
#
# O que é instalado e por quê
# ---------------------------
# 1) cleveref  — pacote de macros puro, ausente no AppStream/EPEL.
#                `tlmgr` não pode ser usado: o TeX Live do RHEL é
#                gerenciado por RPM e o próprio tlmgr avisa que a
#                instalação seria destruída.
# 2) babel-portuges — os arquivos .ldf de pt-BR/pt-PT não são
#                empacotados; o `texlive-babel` traz apenas o locale
#                genérico, então `\usepackage[brazil]{babel}` falha
#                com "Unknown option `brazil'".
# 3) pdftex.map — o pacote `texlive-base` não executa `updmap` no
#                pós-instalação deste nó, de modo que NENHUM mapa de
#                fontes existe. Sem ele, as fontes Type1 não são
#                encontradas (`ec-lmr10`, `rm-lmr8` não resolvem).
#
# Pré-requisito: `sudo scripts/instalar_texlive_rocky.sh`.
# ==========================================================

set -Eeuo pipefail

CTAN="${CTAN:-https://mirror.ctan.org}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

TEXMFHOME="$(kpsewhich -var-value TEXMFHOME)"
TEXMFCONFIG="$(kpsewhich -var-value TEXMFCONFIG)"
TEXMFVAR="$(kpsewhich -var-value TEXMFVAR)"

echo "=========================================="
echo "COMPLEMENTOS DO TEX LIVE (usuário)"
echo "=========================================="
echo "TEXMFHOME   : $TEXMFHOME"
echo "TEXMFCONFIG : $TEXMFCONFIG"
echo "TEXMFVAR    : $TEXMFVAR"
echo

falhou=0

# ----------------------------------------------------------
# 1. cleveref
# ----------------------------------------------------------
echo "--- cleveref -------------------------------------------------"
if kpsewhich cleveref.sty >/dev/null 2>&1; then
    echo "  [ok] já instalado: $(kpsewhich cleveref.sty)"
else
    mkdir -p "$TMP/cv" && cd "$TMP/cv"
    if curl -fsSL -o cv.zip "$CTAN/macros/latex/contrib/cleveref.zip" \
       && unzip -q cv.zip; then
        ( cd cleveref && latex -interaction=nonstopmode cleveref.ins \
            > /dev/null 2>&1 ) || true
        if [[ -f cleveref/cleveref.sty ]]; then
            mkdir -p "$TEXMFHOME/tex/latex/cleveref"
            cp cleveref/cleveref.sty "$TEXMFHOME/tex/latex/cleveref/"
            cp cleveref/cleveref.pdf "$TEXMFHOME/tex/latex/cleveref/" 2>/dev/null || true
            echo "  [ok] instalado em $TEXMFHOME/tex/latex/cleveref/"
        else
            echo "  [FALHA] cleveref.sty não foi gerado" >&2
            falhou=$((falhou + 1))
        fi
    else
        echo "  [FALHA] download do CTAN" >&2
        falhou=$((falhou + 1))
    fi
fi

# ----------------------------------------------------------
# 2. babel-portuguese (.ldf)
# ----------------------------------------------------------
echo "--- babel português ------------------------------------------"
if kpsewhich portuguese.ldf >/dev/null 2>&1; then
    echo "  [ok] já instalado: $(kpsewhich portuguese.ldf)"
else
    mkdir -p "$TMP/pt" && cd "$TMP/pt"
    base="$CTAN/macros/latex/required/babel/contrib/portuges"
    if curl -fsSL -O "$base/portuges.dtx" && curl -fsSL -O "$base/portuges.ins"; then
        latex -interaction=nonstopmode portuges.ins > /dev/null 2>&1 || true
        if compgen -G "*.ldf" > /dev/null; then
            mkdir -p "$TEXMFHOME/tex/generic/babel-portuges"
            cp ./*.ldf "$TEXMFHOME/tex/generic/babel-portuges/"
            echo "  [ok] instalado em $TEXMFHOME/tex/generic/babel-portuges/"
        else
            echo "  [FALHA] nenhum .ldf gerado" >&2
            falhou=$((falhou + 1))
        fi
    else
        echo "  [FALHA] download do CTAN" >&2
        falhou=$((falhou + 1))
    fi
fi

# ----------------------------------------------------------
# 3. mapa de fontes do pdftex (updmap-user)
# ----------------------------------------------------------
echo "--- mapa de fontes (pdftex.map) ------------------------------"
if kpsewhich pdftex.map >/dev/null 2>&1; then
    echo "  [ok] já existe: $(kpsewhich pdftex.map)"
else
    SYS_CFG="$(kpsewhich updmap.cfg)"
    if [[ -z "$SYS_CFG" || ! -f "$SYS_CFG" ]]; then
        echo "  [FALHA] updmap.cfg não encontrado" >&2
        falhou=$((falhou + 1))
    else
        mkdir -p "$TEXMFCONFIG/web2c"
        USER_CFG="$TEXMFCONFIG/web2c/updmap.cfg"
        # Remove entradas de mapas que este sistema não possui
        # (morisawa.map é de fontes japonesas e não vem nos RPMs).
        grep -v 'morisawa\.map' "$SYS_CFG" > "$USER_CFG"
        echo "  cfg do usuário: $USER_CFG"
        if updmap-user --cnffile "$USER_CFG" > /dev/null 2>&1; then
            echo "  [ok] mapa gerado: $(kpsewhich pdftex.map)"
        else
            echo "  [FALHA] updmap-user" >&2
            falhou=$((falhou + 1))
        fi
    fi
fi

# ----------------------------------------------------------
# 4. Atualiza o banco de nomes de arquivos
# ----------------------------------------------------------
echo "--- banco de arquivos ----------------------------------------"
if mktexlsr "$TEXMFHOME" > /dev/null 2>&1; then
    echo "  [ok] ls-R atualizado em $TEXMFHOME"
else
    echo "  [aviso] mktexlsr falhou (o kpathsea ainda encontra por busca direta)"
fi

echo
echo "=========================================="
if (( falhou > 0 )); then
    echo "RESULTADO: $falhou item(ns) falharam."
    exit 1
fi
echo "RESULTADO: complementos instalados."
echo "Teste rápido:"
echo "  cd artigo && latexmk -pdf -interaction=nonstopmode main.tex"
echo "=========================================="
