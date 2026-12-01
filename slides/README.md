# Slides — Minicurso de SLURM

Apresentação em Reveal.js + Markdown usando o framework
[slides.johnsonlee.io](https://slides.johnsonlee.io).

## Estrutura

```text
slides/
  index.html          # configuração do deck
  src/pt/             # conteúdo em português
    cover.md
    01-por-que-slurm.md
    02-acesso.md
    03-conceitos.md
    04-comandos.md
    05-submissao.md
    06-monitoramento.md
    07-avancado.md
    08-troubleshooting.md
    09-estudo-de-caso.md
    10-referencias.md
```

## Como visualizar

O framework carrega Reveal.js e o CSS por CDN, então é necessário acesso à internet.
Por causa das restrições de `file://` para carregar os arquivos `.md`, sirva a pasta
por HTTP:

```bash
cd slides
python3 -m http.server 8000
```

Depois abra `http://localhost:8000` no navegador.

## Como editar

- Cada arquivo em `src/pt/` é um capítulo.
- `---` separa slides horizontais; `----` cria sub-slides verticais.
- Para adicionar um capítulo, crie o `.md` e inclua o nome em `chapters` no
  `index.html`.
- Blocos ```text são exibidos sem numeração de linha (usados para diagramas e
  saídas de terminal).

## Roteiro

| Capítulo | Tema |
|---|---|
| 1 | Por que usar SLURM |
| 2 | Acesso ao cluster |
| 3 | Conceitos fundamentais |
| 4 | Comandos básicos |
| 5 | Submissão de jobs |
| 6 | Monitoramento |
| 7 | Tópicos avançados e boas práticas |
| 8 | Troubleshooting |
| 9 | Estudo de caso: benchmark CPU x GPU no nó GPU |
| 10 | Referências e cheatsheet |
