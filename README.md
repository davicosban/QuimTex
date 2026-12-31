# QuimTex

Editor LaTeX para Windows, em português, que funciona sem internet e entende química.

`\quimica{ácido etanoico}` desenha a molécula. Há comandos para fórmula, massa molar, nome IUPAC, balanceamento, estruturas de Lewis, reações, mecanismos com setas curvas e projeções de Newman, de Fischer e em cadeira.

```latex
\quimica{benzeno(1-R)(4-OH)}[Anel com grupos]
\reacao{etanol + ácido etanoico <=>[H2SO4] etanoato de etila + água}
\newman{CH3 H H / CH3 H H / gauche}
```

## Instalar

1. Baixe o `QuimTex-portatil.zip` em [Releases](https://github.com/davicosban/QuimTex/releases).
2. Extraia a pasta inteira.
3. Abra o `QuimTex.exe`.

O zip já traz o LaTeX, o Java e o Python. O código deste repositório não roda sozinho, porque a pasta `runtime`, com esses programas, vai só no zip.

O uso de cada comando está no [guia](GUIA-QuimTex.md).

## Componentes de terceiros

O editor usa CodeMirror, KaTeX, PDF.js, a fonte Archivo e o dicionário VERO. Cada um segue a própria licença; os textos que os acompanham estão em `web/vendor` e `dicionario`.
