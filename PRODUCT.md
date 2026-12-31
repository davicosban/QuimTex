# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
O autor do programa, estudante de química que escreve materiais em LaTeX, e colegas ou professores que recebem a versão portátil e podem nunca ter visto o programa. Escrevem por horas, de dia em lugar claro e à noite com pouca luz.

## Product Purpose
Editor LaTeX próprio, no estilo do Overleaf, que roda inteiro no computador: escrever à esquerda, ver o PDF à direita. Funciona bem quando a pessoa escreve, compila e corrige sem internet e sem configurar nada.

## Positioning
Entende química em português: `\quimica{ácido etanoico}` desenha a molécula, e há comandos para fórmula, massa molar, nome IUPAC, função orgânica e balanceamento.

## Operating Context
Janela do Windows feita com pywebview e WebView2, interface em HTML, CSS e JavaScript sem etapa de build. Projetos são pastas comuns do usuário. O LaTeX, o Java e o Python vêm na pasta `runtime`.

## Capabilities and Constraints
- Tudo funciona offline: nenhuma fonte, script ou imagem vem da internet. A única consulta é o aviso de versão nova (`versao.py`), uma vez por abertura; sem internet, nada muda.
- Nenhum programa fica rodando em segundo plano depois de fechar.
- Não tem modo visual, colaboração nem comentários. Foi decisão do usuário.
- Janela mínima de 900 × 500; costuma abrir maximizada.
- O menu de arquivos mostra só `.tex`, `.bib`, `.sty`, `.cls` e imagens.

## Brand Commitments
- Nome: QuimTex. Interface em português do Brasil.
- Posição dos painéis confirmada: código à esquerda, PDF à direita, barras em cima.
- A faixa de símbolos acima do código continua visível.
- Tema claro e tema escuro, seguindo o Windows.

## Product Principles
1. O texto e o PDF vêm primeiro; a interface ocupa o mínimo.
2. Quem abre pela primeira vez entende sem manual.
3. Nenhuma falha fica em silêncio, e nenhum texto digitado se perde.
4. A química é o que diferencia o programa e pode aparecer na identidade.
