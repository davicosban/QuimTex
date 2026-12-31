# QuimTex · compilação e química

## Iniciar ou transferir o QuimTex

Abra **QuimTex.exe**. Em outro computador, extraia o ZIP inteiro em uma pasta com permissão de escrita, como Documentos. Mantenha juntos o executável, os scripts e as pastas runtime, web, dicionario e quimica. Não é preciso instalar Python, Java ou MiKTeX para usar os modelos incluídos.

A versão portátil é para Windows x64 com .NET Framework 4.8 e Microsoft Edge WebView2 Runtime. O pacote não inclui esses dois componentes do Windows. As bibliotecas do Python ficam em runtime\python, com a biblioteca padrão já compilada em stdlib.zip, o Java Temurin em runtime\java e o MiKTeX Portable em runtime\tex. O arquivo runtime\python\pacotes.txt lista as versões Python usadas. A distribuição TeX contém os pacotes locais usados nos testes, não o acervo inteiro do CTAN. Não instala pacotes automaticamente. O Perl é opcional para latexmk.

O ZIP opcional **Complementos-TeX.zip** reúne ferramentas extras do MiKTeX, arquivos de documentação e recursos de conversão para HTML. Para usá-los, extraia-o na mesma pasta em que extraiu **QuimTex-portatil.zip**, unindo as pastas QuimTex.

Os projetos continuam nas pastas que você escolheu. Copie esses projetos separadamente e use **Abrir pasta** no computador de destino. A lista de recentes, as opções e o cache de química são locais a cada usuário do Windows.

## Ferramentas

Abra **Ferramentas** junto ao seletor de documento ou use **Ctrl+Shift+L**. Os recursos científicos ficam no editor e funcionam sem internet. Para experimentar, abra a pasta **Exemplo-Ciencia** como projeto. Ela já inclui um PDF de duas páginas, as fontes, os dados simulados e uma referência ao guia local. Faça uma cópia da pasta se quiser preservar o original.

### Navegação e matemática

Use **Ctrl+Shift+O** ou o ícone de lista ao lado do arquivo para abrir o sumário. Filtre pelo título ou pelo arquivo e clique na seção desejada. O painel segue inclusões literais com \input e \include em ordem de leitura, inclusive com ciclos, visitando cada arquivo uma vez. Fixe o documento principal em Opções se houver mais de um. A lista mostra a estrutura das fontes, incluindo capítulos omitidos de uma compilação parcial. A análise é textual e não expande macros nem condicionais.

Passe o mouse sobre uma fórmula entre cifrões, \(...\), \[...\] ou nos ambientes equation, align e gather. A prévia usa KaTeX 0.19.6 local, carregado sob demanda. A janela de leitura vai até 12 linhas antes e depois do ponteiro e a expressão até 2.500 caracteres. Pacotes e comandos personalizados podem depender da compilação real. O PDF é a referência final.

### Reações

No arquivo .tex, o contador ao lado de Ferramentas assinala reações com diferenças ou espécies não reconhecidas. O editor acompanha as primeiras 80 ocorrências simples de \ce e \reacao com setas e argumentos sem chaves internas. Para conferir outra expressão, cole-a em **Reações**. Use uma equação por vez e escreva cargas como Fe^3+ e Cl-. Separe as espécies com espaços em torno de +. A conferência aceita coeficientes inteiros positivos, fórmulas, hidratos, elétrons e nomes do catálogo. Os nomes de gases diatômicos seguem a convenção de \reacao.

O painel compara contagens por elemento e carga em cada etapa. **Usar sugestão** altera o campo de conferência. **Atualizar equação** aplica o resultado ao trecho original. A sugestão requer uma etapa e solução positiva única. **Inserir tabela** envia a contagem ao texto. Use \ce para fórmulas com mhchem, ou \reacao com o modelo de química para estruturas por nome. A conservação não determina viabilidade, condições ou rendimento.

### Moléculas 3D

Deixe o cursor em um comando de molécula ou busque por nome ou fórmula em **Moléculas 3D**. Fórmulas podem corresponder a vários isômeros. Escolha o nome desejado. Arraste ou use as setas, role para ampliar e alterne os hidrogênios. Use **Inserir estrutura** ou **Inserir fórmula** para escrever no LaTeX. Quando o cursor já está em um comando de molécula, a inserção substitui esse comando. A rotação é interativa no editor. O PDF recebe fórmulas ou desenhos 2D.

O pacote inclui 163 modelos acessíveis por 230 nomes e fórmulas em web/modelos.json. Os confôrmeros foram calculados com RDKit 2026.09.3, ETKDGv3, semente 47, com hidrogênios explícitos. Houve otimização MMFF94 em 159 modelos e UFF em quatro. As coordenadas estão em ångströms. A massa exata calculada, em Da, é diferente da massa molar média mostrada por \massa. Um modelo é uma conformação ilustrativa. Uma estereoquímica sem especificação pode ter uma configuração escolhida pelo cálculo. O catálogo 3D é fechado nesta versão. O visualizador não inicia o RDKit nem requer sua instalação.

### Referências

Abra um .tex e selecione **Referências** para pesquisar por chave, autor, título, ano ou DOI nos arquivos BibTeX do projeto. **Nova referência** cadastra livros, artigos ou outros itens no arquivo escolhido. Se ainda não houver um .bib, o editor cria referencias.bib junto ao principal. Use **Editar** para abrir a entrada na linha correta. **Citar** insere \cite{chave}. Também há sugestões ao digitar \cite e \ref.

No principal, **Inserir bibliografia** adiciona os comandos do BibTeX clássico antes do fim do documento. Recompile para atualizar o PDF. Se o texto já indicar uma bibliografia, o painel evita duplicar comandos. Verifique se cada .bib usado nas citações faz parte dessa bibliografia. Chaves repetidas ou ausentes são indicadas. Campos com macros, concatenação de strings ou estilos avançados de biblatex podem exigir edição direta. O índice lê até 24 MiB nos arquivos auxiliares do projeto, em UTF-8.

### Tabelas e gráficos

Em **Tabelas e gráficos**, substitua os dados simulados por uma planilha copiada ou CSV com cabeçalhos. Para números como 0,25, separe colunas por tabulações ou ponto e vírgula. Escolha tabela, linhas e pontos ou dispersão. Para gráficos, selecione duas colunas numéricas. A ordem das linhas define como os pontos são ligados. O editor gera tabular ou picture em LaTeX editável, sem um serviço externo. Cada bloco é independente. Após alterar os dados, gere novamente os blocos desejados. Limites de 500 linhas de dados, 20 colunas e 150 mil caracteres. Confira rótulos extensos, escalas pequenas e quebras de página no PDF.

### Capas e desempenho

A lista de projetos usa a primeira página do PDF completo. Sem PDF válido, mantém o símbolo do projeto. PDFs antigos de até 6 MiB podem receber uma capa já na página inicial. Para documentos maiores, abra o projeto no visor. As miniaturas ficam no cache local QuimTex-capas junto às configurações do usuário, fora dos projetos e das exportações. Elas podem conter o texto da primeira página.

O QuimTex carrega o leitor de PDF, os modelos 3D, o renderizador matemático e o gerador químico quando necessários. O visor limita a reserva de páginas fora da tela a duas folhas ou 3,6 milhões de pixels. O arquivo de dados da entrega explica os testes e suas limitações.


## Projetos, cópias e recuperação

Use a estrela para manter um projeto entre os primeiros. O menu de três pontos permite duplicar ou renomear. Renomear altera também o nome da pasta no Windows. Duplicar cria uma pasta ao lado da original.

**Opções → Exportar projeto em ZIP** salva os arquivos de trabalho, incluindo imagens, bibliografia e o arquivo gerado quimica.tex, quando houver. Compile o documento completo antes de exportar para atualizar esse arquivo. A duplicação e o ZIP deixam de fora o histórico, pastas ocultas, links, arquivos ZIP, caches, auxiliares de compilação e PDFs de saída. Confira o conteúdo da pasta antes de compartilhar. O botão de salvar PDF usa a mesma versão exibida no visor, inclusive se uma compilação posterior falhar.

O editor mantém cópias dos rascunhos em .historico/.pendentes dentro do projeto. Se a escrita for interrompida após o envio de um rascunho ao aplicativo, o QuimTex oferece a recuperação ao reabrir. A versão não escolhida fica no **Histórico**. Selecione **Comparar com a atual** para ver quais linhas saíram e quais entraram. O intervalo entre uma tecla e o registro local ainda pode ocasionar perda em caso de interrupção abrupta. O histórico local não protege contra a perda da pasta inteira.

## Modelos

Em **Novo projeto**, escolha **Em branco**, **Apostila**, **Lista de exercícios**, **Prova**, **Relatório de laboratório** ou **Química orgânica**. Os textos e dados são exemplos para substituir.

Todo modelo começa com título, autor e data (`\title`, `\author` e `\date`) e já traz os pacotes de matemática, imagens, cores, tabelas, listas, unidades, química e links. Na **Prova**, esses três campos preenchem o cabeçalho. **Novo arquivo** cria um .tex completo quando o projeto ainda não tem um documento principal. Se já tiver, o arquivo nasce vazio, para servir de capítulo.

- **Lista de exercícios:** comece cada item com `\exercicio` e escreva `\resposta{...}` logo depois dele. O comando `\gabarito`, no fim, imprime todas as respostas numeradas. Ponha `%` antes dele para entregar a lista sem respostas.
- **Prova:** `\questao{2,0 pontos}` numera a questão, e `\resposta[4]{...}` deixa quatro linhas para o aluno. Troque `\gabaritofalse` por `\gabaritotrue` para gerar a mesma prova com as respostas.
- **Relatório de laboratório:** traz resumo, reagentes, procedimento, cálculo de rendimento e referências.

## Tutorial e versão nova

Na primeira abertura, cartões apontam para as partes da tela. Para vê-los de novo, use **Opções → Ver tutorial**.

Ao abrir, o QuimTex consulta uma vez o `versao.json` do repositório `github.com/davicosban/QuimTex`. Se houver uma versão mais nova, a tela inicial mostra o botão **Baixar**. Nada seu é enviado e, sem internet, nada muda. Para lançar uma versão, mude `VERSAO` em `versao.py`, refaça o zip, publique-o em Releases e só então atualize o número em `versao.json`. Para desligar o aviso, deixe `ENDERECO` vazio em `versao.py`.

## Aparência

O botão **Cor**, na tela inicial e no topo do editor, muda a cor de destaque e o tema. O tema pode ser claro, escuro ou seguir o Windows. A escolha fica salva. Cada projeto tem uma célula com duas letras do nome e uma cor. No topo do editor essa célula mostra a compilação: a cor sobe enquanto compila, fica cheia quando o PDF sai e, se houver erro, fica vermelha com o número de erros.

Em **Opções**, ajuste a fonte, o tamanho e a entrelinha ou inverta os painéis. **F8** abre o modo foco e **Esc** volta. No modo de PDF, o foco mantém a leitura em tela inteira. Abra outro documento no seletor para usar abas. O QuimTex lembra as abas, a posição no código, a página e o zoom por projeto.

## Atalhos de símbolos

A barra acima do código oferece atalhos diretos. Abra **Símbolos** para ver todas as opções de fórmulas, conjuntos, setas, letras gregas e química. Passe o mouse sobre um item para ver o comando. Clique para inserir no cursor. Use **Ctrl+Z** para desfazer.

- Selecione uma expressão e clique em **√x** para envolvê-la ou em **a⁄b** para usá-la como numerador. **Tab** avança entre chaves.
- Na lista de sugestões, **Tab** ou um clique aceita. **Enter** só quebra a linha.
- Ao digitar `$`, o editor já abre o segundo e deixa o cursor no meio. Digite `$` de novo com o par vazio para obter `$$ $$`. Com um trecho selecionado, `$` o envolve. `\$` continua sendo só o símbolo.
- Em texto comum, o editor envolve os símbolos matemáticos em `\(...\)`. Dentro de uma fórmula, insere o comando diretamente.
- **H₂O** insere `\ce{}` do pacote mhchem. Dentro de `\ce{}`, as setas **→** e **⇌** usam a sintaxe química. Para os comandos de moléculas, use o modelo **Química orgânica**.

Pesquise um símbolo por nome ou comando. Clique em **Favoritos**, marque os símbolos desejados e clique em **Concluir**. Eles aparecem no começo do painel.

## Escrever e revisar

- **Auto** fica ao lado de **Recompilar**. O QuimTex ajusta a pausa antes de compilar entre 0,8 e 1,8 segundo conforme o ritmo de digitação. A escolha fica salva entre sessões. Se editar durante a compilação, o QuimTex agenda a próxima.
- **Ctrl+Enter** ou **Ctrl+S** compila manualmente. **Parar** cancela a tarefa. O botão **Erros** leva à linha do problema e, para um nome com erro de digitação, oferece a troca. Enquanto você edita, dois processos do LaTeX esperam com os pacotes já lidos, e por isso recompilar é mais rápido. Eles se encerram após um minuto e meio sem uso ou ao fechar o projeto. A primeira compilação e as mudanças no meio da lista de pacotes demoram mais. Se um título ou rótulo novo mudar a numeração, o PDF aparece primeiro e as referências se acertam em seguida. O QuimTex mantém a última prévia na tela se o LaTeX falhar.
- **Ctrl+Espaço** sugere comandos e compostos. Digitar “acido” também encontra “ácido”. O editor oferece os arquivos locais em `\input` e `\include`.
- O botão **Salvar PNG**, na barra do código, salva em PNG a estrutura em que o cursor está, para usar no Word ou no PowerPoint. Funciona com `\quimica`, `\estrutura`, `\newman`, `\fischer`, `\cadeira`, `\reacao`, `\mecanismo`, `\lewis`, `\chemfig`, `\ce` e `\schemestart ... \schemestop`. O fundo é branco e a resolução é de 600 dpi.
- **Ctrl+J** localiza a linha no PDF. Clique duas vezes no PDF para ir ao código. O **Histórico** guarda versões locais e preserva o texto atual antes de restaurar uma versão antiga.

Enquanto você escreve, o indicador de sintaxe sugere como fechar delimitadores e ambientes. Clique para ir à linha indicada. É uma verificação de texto, sujeita a falsos avisos em macros e em expressões com delimitadores intencionalmente assimétricos.

No PDF, clique na lupa ou pressione **Ctrl+F** com o visor em foco. Use Enter e Shift+Enter para percorrer os resultados. Você pode selecionar e copiar texto, navegar pelas miniaturas e ativar a lua para leitura noturna. A cor do arquivo salvo permanece inalterada. Busca e seleção dependem de texto extraível no PDF. O realce temporário indica trechos de texto novos nas páginas que estavam carregadas antes da recompilação.

## Documentos grandes

Se houver vários documentos, fixe o **Documento principal** em **Opções**. Faça uma compilação completa para criar as referências dos capítulos. Se o documento usa `\include{capitulo1}` e `\include{capitulo2}`, use `\includeonly{capitulo2}` no preâmbulo para gerar uma prévia só desse capítulo. Remova a seleção antes de gerar o PDF completo. Arquivos carregados com `\input` continuam ativos.

**Opções → Compilar capítulo** usa uma cópia temporária com inclusão seletiva e mantém intacto o PDF completo. O seletor reconhece chamadas literais de `\include` no principal. Páginas comuns, como a capa, podem aparecer na prévia. Use **Recompilar tudo** para voltar ao modo normal e ao SyncTeX. Uma nova compilação automática também volta ao modo normal.

O visor desenha as páginas próximas à leitura e mantém a posição ao recompilar. O histórico combina versões completas com diferenças comprimidas. Ao copiar o histórico, preserve a pasta .historico inteira.

## Exemplo

Escolha o modelo **Química orgânica** ou coloque `\input{quimica}` no preâmbulo, antes de `\begin{document}`. O QuimTex pode inserir os pacotes e a inclusão ao encontrar um comando desconhecido. O arquivo quimica.tex é gerado ao lado do documento principal e deve acompanhar o projeto ao exportar.

```latex
\documentclass{article}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\input{quimica}
\begin{document}
\quimica[3cm]{benzeno}\par
Fórmula: \formula{benzeno}. Massa molar: \massa{benzeno}.\par
\iupac{acetona} é uma \funcao{acetona}.\par
\condensada{etanol}\par
\balancear{Ca(OH)2 + HCl -> CaCl2 + H2O}\par
\quimica{(R)-butan-2-ol}\quad\quimica{(S)-butan-2-ol}
\end{document}
```

A largura opcional é o limite do desenho. Por padrão ele só encolhe se ultrapassar a linha. Desenhos na mesma linha se alinham pelo meio e, com um espaço entre os comandos, ficam separados; para mais distância, use `\quad`. Para pôr um texto embaixo, escreva-o entre colchetes logo depois da chave, sem espaço: `\quimica{benzeno}[Benzeno]`. Use `\\` para quebrar a linha do texto. No mesmo parágrafo ou na mesma linha de uma tabela, os textos ficam todos na mesma altura. Vale também para `\estrutura`, `\newman`, `\fischer` e `\cadeira`. Para estereoquímica informe descritores como (R), (S), (E) ou (Z) no nome.

O OPSIN interpreta nomes em inglês e traduções brasileiras. O Indigo calcula fórmula, massa molar média em g/mol e identifica grupos funcionais por padrões. A lista de grupos é parcial. `\massa` e `\formula` também aceitam elementos e fórmulas neutras, como `\massa{Ferro}`, `\massa{Fe}` e `\massa{Ca(OH)2}`. O nome de um elemento vale um átomo: `\massa{cloro}` é Cl, e o gás é `\massa{Cl2}`. IUPAC e condensada consultam 102 fichas com sinônimos. Para adicionar uma ficha, edite quimica/compostos.json, seguindo a ordem nome sistemático em português, nome em inglês, fórmula condensada e sinônimos opcionais. Reinicie o QuimTex após editar os dados.

A tabela periódica é acessível pela tela inicial ou pelo menu **Opções**. Clique em uma célula para consultar o nome, o número atômico e a massa de referência da biblioteca local Indigo. Os valores para elementos radioativos podem representar um isótopo, em vez de uma média natural. É possível inserir o símbolo no código. Passe o mouse sobre o nome em \quimica{benzeno} para consultar um diagrama 2D simplificado, a fórmula e a massa molar. Confira a estereoquímica no PDF.

O comando `\reacao` desenha uma reação inteira, com as estruturas alinhadas à seta.

~~~latex
\reacao{etanol + ácido etanoico <=>[H2SO4][calor] etanoato de etila + água}
\reacao{benzeno + Br2 ->[FeBr3] bromobenzeno + HBr}
\reacao[10cm]{eteno ->[H2O, H+] etanol ->[KMnO4] ácido etanoico}
~~~

Nomes viram estruturas, e fórmulas como `Br2` ficam como texto. Deixe um espaço de cada lado do sinal +. As setas são `->`, `<=>` e `<->`. O primeiro colchete vai acima da seta e o segundo, abaixo. Coeficientes vêm antes do nome, com espaço: `2 etanol`. Uma reação mais larga que a linha, ou que o limite entre colchetes, continua na linha de baixo, de preferência a partir da seta. Nomes como cloro e oxigênio indicam os gases Cl2 e O2. O painel Ferramentas confere a conservação nas reações reconhecidas. O desenho não altera os coeficientes e não prevê se a reação ocorre.

O comando `\mecanismo` desenha a reação com as setas curvas dos elétrons. Escreva `@1` logo depois do átomo ou da ligação de onde a seta 1 sai e `!1` logo depois de onde ela chega. As outras setas usam 2, 3 e assim por diante.

~~~latex
\mecanismo{HO^-@1 + H3C!1-@2Br!2 -> HO-CH3 + Br^-}
\mecanismo{HO^-@1 + R-C!1(=@2O!2)-H -> R-C(-O^-)(-OH)-H}
\mecanismo{CH2=@1CH2 + H!1-@2Br!2 -> CH3-CH2^+!3 + Br^-@3 -> CH3-CH2-Br}
~~~

Quando a seta sai de um átomo, o par de elétrons aparece como dois pontos. As estruturas são digitadas como no `\estrutura{}`, e todos os átomos aparecem. Quem não recebe seta também pode ir pelo nome, em bastão. Anéis com setas ainda não funcionam. A faixa **Símbolos** traz modelos prontos: Sₙ2, E2, adição a alceno e adição à carbonila. O QuimTex desenha o que você escrever e não verifica se o mecanismo está correto.

O balanceamento aceita parênteses, estados (s), (l), (g), (aq), cargas e elétrons. Use ^2+ para uma carga dupla. Sem o circunflexo, o número pertence à fórmula. A solução deve ter uma única proporção positiva. O cálculo conserva átomos e carga e não verifica se a reação ocorre.

~~~latex
\balancear{Ag+(aq) + Cl-(aq) -> AgCl(s)}
\balancear{Fe^3+ + e^- -> Fe^2+}
\formula{CuSO4·5H2O}
\massa{CuSO4·5H2O}
\percentual{H2O}
\percentual{benzeno}
\lewis{H2O}
\lewis{amônia}
~~~

O `\quimica{}` também aceita a estrutura digitada, desenhada em bastão. Use R para uma ramificação qualquer: `\quimica{R-C(-R)-R}`. Cada C vira um vértice, com os hidrogênios escondidos; os outros átomos aparecem. As ligações são as mesmas do `\estrutura{}`: `-`, `=` e `=-`. Para diferenciar os grupos, escreva `R1`, `R2` ou `R'`. Um asterisco depois do C, como em `\quimica{R-C*-R}`, marca aquele carbono com um ponto vermelho. 

Para pôr grupos em um anel, escreva o nome do anel e, entre parênteses, a posição, a ligação e o grupo: `\quimica{benzeno(1-R)(4-OH)}`. A posição 1 fica no alto e a contagem segue o relógio. Nos anéis com N, O ou S, ele ocupa a posição 1.

~~~latex
\quimica{benzeno(1-OCH3)(4-NO2)}
\quimica{ciclo-hexano(1=O)(3-R)}
\quimica{ciclo-hexano(1-CH3)(1-CH3)(4-CH2-OH)}
\reacao{benzeno(1-R) + Br2 ->[FeBr3] benzeno(1-R)(4-Br) + HBr}
~~~

Os anéis são benzeno, piridina, piperidina, pirrol, furano, tiofeno, ciclopentadieno e os de ciclopropano a ciclo-octano, também com uma dupla (ciclo-hexeno, entre as posições 1 e 2). O grupo da ponta aparece como foi escrito, e um C sozinho vira só um traço. Ligações demais em uma posição dão erro. Anéis fundidos, como o naftaleno, só pelo nome.

Três comandos desenham projeções:

~~~latex
\newman{CH3 H H / CH3 H H / gauche}
\fischer{CHO, H-OH, HO-H, H-OH, H-OH, CH2OH}
\cadeira{1-OH eq, 4-CH3 ax}
~~~

- **Newman:** os três grupos da frente, uma barra e os três de trás, em sentido horário. O primeiro da frente fica no alto. Depois de outra barra vai o ângulo entre os primeiros grupos: um número ou anti, gauche ou eclipsada. Sem ele, o desenho sai em anti. Na eclipsada, os grupos de trás saem um pouco do lugar para aparecer.
- **Fischer:** de cima para baixo, separado por vírgulas. Nas linhas do meio vão os grupos da esquerda e da direita.
- **Cadeira:** a posição, de 1 a 6, o grupo e `ax` ou `eq`. A posição 1 é a ponta direita, a 4 é a esquerda, e a 2 e a 3 ficam na frente. Os axiais apontam para cima em 2, 4 e 6 e para baixo em 1, 3 e 5. Posições sem grupo ficam sem desenho.

O QuimTex desenha o que você escrever e não confere se a projeção corresponde ao composto pretendido.

`\distribuicao{ferro}` escreve a distribuição eletrônica em subníveis, na ordem de energia do diagrama de Linus Pauling. Aceita nome, símbolo e íons, como `\distribuicao{Fe^2+}` e `\distribuicao{Cl^-}`. Nos cátions, os elétrons saem primeiro da camada mais externa. Cromo, cobre, prata, ouro e outras exceções seguem a distribuição observada, e não o diagrama.

`\estrutura{etino}` desenha a molécula pelo nome, com todos os átomos e hidrogênios: H–C≡C–H. Cadeias abertas usam ângulos retos; anéis mantêm o formato do anel. O limite é de 40 átomos, contando hidrogênios. Para a versão em bastão, use `\quimica{}`.

O mesmo comando aceita a estrutura digitada. O traço `-` é a ligação simples, `=` a dupla e `=-` a tripla, como em `\estrutura{H-C=-C-H}`. Ramos vão entre parênteses: em `\estrutura{H-C(-H)(-H)-O-H}`, o primeiro sobe e o segundo desce. Só o primeiro átomo aceita um terceiro ramo, à esquerda, e um ramo não pode ter outro dentro dele. Cargas usam `^`, como em `NH4^+`. A estrutura digitada sai como foi escrita, sem conferir se cada átomo tem o número certo de ligações.

O comando \percentual calcula percentuais em massa. \lewis usa ligações e pares de elétrons em moléculas pequenas, de até 40 átomos contando hidrogênios. Use o nome do composto ou uma fórmula simples reconhecida. Cargas formais, radicais, ligações não determinadas e espécies desconectadas ficam fora desse modelo. O desenho é uma representação plana, sem indicar a geometria espacial nem todas as formas de ressonância.

O leitor segue caminhos literais a partir da pasta do principal. Arquivos soltos, comentários e exemplos em verbatim ficam fora da busca. Use argumentos simples. Macros que constroem nomes ou caminhos dinamicamente e condicionais do TeX não são interpretadas pelo leitor.

## Funcionamento local

O QuimTex reutiliza o PDF se as entradas registradas continuam iguais. Chama pdfLaTeX, repete a passada só quando sumário, referências ou citações mudam e chama o BibTeX só quando as citações ou os arquivos .bib mudam. Para biblatex e índice remissivo usa latexmk, quando há Perl disponível. No Windows ele também procura o Perl do Git. A saída permanece junto do arquivo principal para manter a navegação SyncTeX.

Os 211 nomes do catálogo usam estruturas locais verificadas com o OPSIN. Para outros nomes, o QuimTex inicia o Java sob demanda. Consultas novas reutilizam a sessão durante cinco minutos após o último uso do interpretador. Depois desse intervalo o processo é encerrado e uma nova consulta pode iniciá-lo novamente. O limite de 192 MiB aplica-se ao heap Java. A memória total do processo também inclui bibliotecas, classes e pilhas.

O Java distribuído em runtime/java é uma imagem compacta do Temurin 21.0.13.1+2 (Windows x64) criada por jlink para o OPSIN. As estruturas de quimica/estruturas.json correspondem ao py2opsin 1.3.0. Se a versão mudar, o QuimTex volta a interpretar esses nomes dinamicamente. Ao editar a biblioteca, nomes sem entrada na tabela continuam funcionando pelo OPSIN.

O cache local folha-quimica.sqlite3 fica ao lado de folha.json nos dados do aplicativo. Ele guarda nomes, inclusive os não reconhecidos. Mudanças no código químico, no catálogo ou nas versões das bibliotecas renovam o cache na próxima abertura.

Para conferir o pacote, execute no PowerShell na pasta do QuimTex.

~~~powershell
.\runtime\python\python.exe -X utf8 -m unittest test_quimica test_desempenho test_recursos test_ciencia test_compilar test_versao
.\runtime\python\python.exe -X utf8 quimica\teste_nomes.py
.\runtime\python\python.exe -X utf8 teste.py
~~~
