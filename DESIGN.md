---
name: QuimTex
description: Editor LaTeX com identidade de tabela periódica de parede
colors:
  familia-1-laranja: "#f2a33a"
  familia-2-amarelo: "#e8d04a"
  familia-3-azul: "#6a9be0"
  familia-4-verde: "#3aa38f"
  familia-5-rosa: "#e0688a"
  familia-6-violeta: "#a78ade"
  tinta: "#14181f"
  cabecalho: "#0f1217"
  fundo: "light-dark(#ffffff, #171b22)"
  painel: "light-dark(#f3f5f8, #1c212a)"
  palco: "light-dark(#d9dee6, #2b313b)"
  texto: "light-dark(#14181f, #eceff4)"
  fraco: "light-dark(#535d6b, #a5afbc)"
  acao: "light-dark(#14181f, #e8d04a)"
  sobre-acao: "light-dark(#ffffff, #14181f)"
  erro: "light-dark(#b3261e, #ff958c)"
typography:
  display: { fontFamily: "Archivo, Segoe UI, sans-serif", fontSize: "44px", fontWeight: 750, lineHeight: 1.05, letterSpacing: "-0.03em" }
  title: { fontFamily: "Archivo, Segoe UI, sans-serif", fontSize: "20px", fontWeight: 650, lineHeight: 1.2 }
  body: { fontFamily: "Archivo, Segoe UI, sans-serif", fontSize: "14px", fontWeight: 400, lineHeight: 1.4 }
  code: { fontFamily: "Cascadia Code, Consolas, monospace", fontSize: "14px", lineHeight: 1.6 }
rounded:
  controle: "3px"
  flutuante: "5px"
spacing:
  fresta: "4px"
  controle: "8px"
  grupo: "24px"
components:
  button-primary: { backgroundColor: "{colors.acao}", textColor: "{colors.sobre-acao}", rounded: "{rounded.controle}", height: "30px" }
  celula: { backgroundColor: "{colors.familia-1-laranja}", textColor: "{colors.tinta}", rounded: "{rounded.controle}", size: "48px" }
---

# Design System: QuimTex

## Overview
Cada projeto é um elemento. A tabela periódica de sala de aula dá as cores, a fonte e a célula; a organização da tela continua a de um editor comum. Escolhida pelo usuário em 30/12/2026. As outras opções estão em `.impeccable/visuais-guardados/`.

## Colors
Seis cores de família, chapadas, com texto na cor `tinta`. Na tabela seguem os grupos: 1–2 laranja, 3–12 amarelo, 13–14 azul, 15–16 verde, 17 rosa, 18 violeta. Nos símbolos: fórmulas laranja, conjuntos rosa, setas azul, letras gregas violeta, química verde. O botão Cor troca `--destaque` por uma das seis famílias (0 mantém o original) e fixa o tema; sem escolha, o tema segue o Windows por `light-dark()`; o cabeçalho é escuro nos dois.

## Typography
Archivo para toda a interface, servida de `web/vendor/archivo` (licença OFL). Cascadia Code só para código. Cambria Math nos símbolos.

## Layout
Código à esquerda, PDF à direita, barras em cima, faixa de símbolos sempre visível. Janela mínima de 900 × 500. Abaixo de 1150 px a tabela perde duas colunas.

## Elevation & Depth
Só o que flutua tem sombra: menus, diálogos e a folha do PDF. O resto se separa por linha ou tom.

## Shapes
Cantos de 3 px em controles e células, 5 px em menus, 6 px em diálogos. Fresta de 4 px entre células.

## Components
- **Célula do projeto:** símbolo de duas letras tirado do nome e cor tirada do caminho. Na lista, o número é a ordem. No topo ela é o estado: a cor sobe enquanto compila, fica cheia ao terminar e, com erro, fica vermelha com o número de erros.
- **Botão principal:** um por tela, preto no claro e amarelo no escuro.
- **Símbolos de química:** estruturas, reações e projeções mostram o desenho acima do nome, na cor do texto (máscara em `web/miniaturas`, feita por `miniaturas.py`).
- **Modelos:** cartões com a primeira página de cada um.
- **Símbolos:** fundo com 30% da cor da família; cor cheia ao passar o mouse.

## Do's and Don'ts
- Use as cores de família para identificar grupos, nunca como enfeite.
- Mostre estado com texto e cor juntos.
- Mantenha as cores cheias da tabela só no tema claro; no escuro ela é atenuada para não ofuscar.
- Não carregue nada da internet.
- Não mude a posição dos painéis.
