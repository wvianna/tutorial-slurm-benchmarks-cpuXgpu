# Artigo — CPU (OpenMP) vs GPU (CUDA)

Projeto LaTeX do artigo científico comparativo. Todo número, tabela e
figura deriva de `slurm/resultados_cpu_gpu26514/resultados_detalhados.csv`
(produzido a partir do `job` SLURM 26514).

## Estrutura

```text
artigo/
├── main.tex                 preâmbulo, título, resumo, \input das seções
├── references.bib           BibTeX (campos [VALIDAR] ainda não conferidos)
├── sections/
│   ├── 01_introducao.tex
│   ├── 02_fundamentacao.tex
│   ├── 03_metodologia.tex
│   ├── 04_resultados.tex
│   ├── 05_discussao.tex
│   └── 06_conclusao.tex
├── figures/                 geradas por ../scripts/gerar_figuras.py
│   ├── fig01_tempos.pdf/.png
│   ├── fig02_gflops.pdf/.png
│   ├── fig03_speedup.pdf/.png
│   ├── fig04_composicao.pdf/.png
│   ├── fig05_escalabilidade.pdf/.png
│   ├── fig06_eficiencia.pdf/.png
│   ├── fig07_roofline.pdf/.png
│   └── fig08_paralelismo.pdf/.png
└── build/                   saída da compilação (ignorada pelo git)
```

## 1. Gerar as figuras

```bash
python3 scripts/gerar_figuras.py
```

O script lê o CSV consolidado e grava `.pdf` (vetorial, usado pelo
LaTeX) e `.png` (usado no README) em `artigo/figures/`.

## 2. Compilar

```bash
cd artigo
latexmk -pdf -interaction=nonstopmode main.tex
```

Sem `latexmk`:

```bash
cd artigo
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

O PDF resultante é `artigo/main.pdf`.

> **Estado da compilação:** o ambiente onde este projeto foi gerado
> **não possui distribuição TeX instalada** (`pdflatex`, `latexmk` e
> `biber` ausentes). O PDF **não foi gerado nem inspecionado** ainda.
> Antes de qualquer submissão, compile e revise o PDF conforme a lista
> abaixo. No Rocky Linux 8, use `sudo scripts/instalar_texlive_rocky.sh
> --teste` para instalar e compilar em um passo.

## 3. Checklist antes de submeter

- [ ] Compilar sem erros (0 `!` no log).
- [ ] Sem `??` no PDF (referências cruzadas e citações resolvidas).
- [ ] Preencher autor, instituição e e-mail em `main.tex`.
- [ ] Conferir os campos marcados `[VALIDAR]` em `references.bib`.
- [ ] Validar os valores de *datasheet* da NVIDIA A2 usados nas
      figuras 6 e 7 (`PEAK_FP32_GFLOPS`, `PEAK_BW_GBS` em
      `scripts/gerar_figuras.py`).
- [ ] Verificar se as 8 figuras estão legíveis em tamanho de impressão.
- [ ] Conferir a numeração de tabelas no texto (a primeira tabela é
      rotulada `tab:ambiente`).

## 4. Dependências LaTeX

Pacotes usados: `inputenc`, `fontenc`, `babel` (brazil), `lmodern`,
`amsmath`, `amssymb`, `graphicx`, `booktabs`, `float`, `caption`,
`xcolor`, `url`, `tikz` (biblioteca `decorations.pathreplacing`),
`hyperref`, `microtype`. As referências cruzadas usam `\cref`, que neste
projeto é um alias de `\autoref` (ver seção 5).

### Rocky Linux 8 / RHEL 8 (ambiente atual)

Use o instalador do projeto, que já resolve as particularidades do
repositório:

```bash
sudo scripts/instalar_texlive_rocky.sh          # instala e verifica
sudo scripts/instalar_texlive_rocky.sh --teste  # instala, verifica e compila
```

Em seguida, os complementos que não existem no repositório (sem root):

```bash
scripts/instalar_texlive_extras.sh
```

Pacotes instalados (AppStream `texlive` 20180414 + EPEL `latexmk`):

```text
texlive-latex        pdflatex, fontenc, inputenc
texlive-bibtex       bibtex
texlive-tools        multirow, varioref
texlive-amsmath      amsmath
texlive-amsfonts     amssymb
texlive-babel        babel + locale pt/babel-portuguese
texlive-lm           lmodern
texlive-microtype    microtype
texlive-graphics     graphicx
texlive-xcolor       xcolor
texlive-url          url
texlive-hyperref     hyperref + autoref
texlive-booktabs     booktabs
texlive-float        float environment
texlive-caption      caption
texlive-pgf          tikz + decorations.pathreplacing
latexmk              orquestrador (EPEL)
```

> [!IMPORTANT]
> Dois itens **não existem** nos repositórios do Rocky 8 e são
> instalados na árvore do usuário (`~/texmf`), **sem root**:
>
> ```bash
> sudo ../scripts/instalar_texlive_rocky.sh   # base (root)
> ../scripts/instalar_texlive_extras.sh     # complementos (sem root)
> ```
>
> | Item | Situação | Solução aplicada |
> |---|---|---|
> | `cleveref` | ausente no AppStream/EPEL; `tlmgr` recusa instalar porque o TeX Live do RHEL é gerenciado por RPM | obtido do CTAN, `cleveref.ins` compilado, `.sty` em `~/texmf/tex/latex/cleveref/` |
> | `babel` pt-BR | `texlive-babel` traz só o locale genérico; `\usepackage[brazil]{babel}` falha | `.ldf` de `babel/contrib/portuges` em `~/texmf/tex/generic/babel-portuges/` |
> | `pdftex.map` | nenhum mapa de fontes existe (o `%post` do RPM não rodou `updmap`); fontes Type1 não resolvem | `updmap-user --cnffile` com um `updmap.cfg` sem as entradas inexistentes (`morisawa.map`) |
>
> Para `biber` nativo seria preciso TeX Live completo via `tlmgr` ou
> `spack install texlive` — fora do escopo do repositório do SO. O
> artigo usa BibTeX clássico, que já está disponível.

### Ordem obrigatória dos pacotes de fonte

No Rocky 8 não há fontes **EC** (`ecrm1095`), apenas Latin Modern.
Por isso `main.tex` usa esta ordem, que **não** é a convencional:

```latex
\usepackage{lmodern}
\rmfamily              % aplica \rmdefault=lmr ANTES do selectfont
\usepackage[T1]{fontenc}
```

O `fontenc` termina com `\fontencoding\encodingdefault\selectfont`, que
reeseleciona a família **corrente** — não a padrão. Se a família ainda
for `cmr`, o LaTeX pede `ecrm1095`, que não existe. O `\rmfamily`
explícito resolve. Inverter para `fontenc` antes de `lmodern` **quebra**
a compilação neste ambiente.

### Debian/Ubuntu

```bash
sudo apt install texlive-latex-base texlive-latex-recommended \
     texlive-latex-extra texlive-fonts-recommended texlive-lang-portuguese \
     texlive-pictures latexmk
```

## 5. Sobre o estilo de citação e as referências cruzadas

O projeto usa BibTeX clássico com `\bibliographystyle{plain}` — escolha
deliberada para funcionar sem `biber`. Para o padrão ABNT com `biblatex`,
substitua em `main.tex`:

```latex
% remover:
\bibliographystyle{plain}
\bibliography{references}

% adicionar no preâmbulo:
\usepackage[backend=biber,style=abnt]{biblatex}
\addbibresource{references.bib}

% e no final do documento:
\printbibliography
```

Requer o pacote `biblatex-abnt` (Debian: `texlive-bibtex-extra`),
**indisponível no Rocky 8**.

Quanto às referências cruzadas, `main.tex` contém:

```latex
\providecommand{\cref}{\autoref}
\providecommand{\Cref}{\Autoref}
```

Isso mantém os 35 usos de `\cref{...}` no texto funcionando sem
`cleveref`. Em uma distribuição com TeX Live completo, troque esse bloco
por `\usepackage{cleveref}` — a saída é equivalente para chaves únicas.

## 6. Integridade dos dados

- Nenhum valor numérico do artigo foi digitado manualmente: todos vêm
  do CSV consolidado ou de derivação explícita a partir dele
  (equações `\ref{eq:ftransf}` e `\ref{eq:befetiva}`).
- Valores de *datasheet* do hardware (pico FP32, banda) estão marcados
  com `[VALIDAR]` no código gerador de figuras e citados como
  referência de escala, nunca como medição.
- O modelo da CPU não consta no log do `job`; nenhuma conclusão
  depende dele.
