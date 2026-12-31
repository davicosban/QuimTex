# QuimTex · integração científica

Entrega local de 30 de dezembro de 2026. Os oito recursos solicitados estão no editor. O guia descreve o uso e os limites. Abra a pasta Exemplo-Ciencia para trabalhar com o relatório e use o botão Ciência para alternar entre reações, estruturas, referências e dados.

## Desempenho em quatro execuções de cada versão

A tabela mostra medianas. A última coluna é a variação relativa ao valor anterior. Valores negativos indicam redução.

| Indicador | Anterior | Atual | Variação |
|---|---:|---:|---:|
| Inicialização até a tela de projetos (ms) | 8366,5 | 8166 | -2,4% |
| Navegação interna até a interface pronta (ms) | 790,5 | 951,5 | 20,37% |
| Memória residente do processo Python no início (MiB) | 103,89 | 102,475 | -1,36% |
| Heap JS no início (MiB) | 3,475 | 2,8 | -19,42% |
| Scripts locais carregados no início (KiB) | 1017,2 | 562,3 | -44,72% |
| Abertura do projeto (ms) | 199,5 | 202,5 | 1,5% |
| Memória residente do processo Python no editor (MiB) | 103,955 | 102,515 | -1,39% |
| Heap JS no editor (MiB) | 3,93 | 3,03 | -22,9% |
| Scripts locais carregados no editor (KiB) | 1017,2 | 562,3 | -44,72% |

## Como interpretar

O ganho mais claro está no carregamento inicial de scripts. O custo de PDF.js passou para a primeira leitura de PDF. As medianas do tempo total ficaram próximas e há grande variação entre execuções. A etapa interna da interface e a abertura do projeto ficaram mais lentas nesta amostra. Quatro execuções não estabelecem uma tendência de velocidade.

A medição ocorreu no mesmo computador Windows, com janela WebView2 oculta e perfil temporário, um projeto recente sem PDF, modelo Apostila, compilação automática e corretor desligados. Foram quatro execuções seguidas da versão anterior e quatro da nova. A cronometragem começou no início do script Python, antes da importação do editor, sem o lançador .exe. A abertura do projeto termina quando aparece o nome main.tex. O teste consulta a interface a cada 15 ms, além da latência da ponte. A diferença de poucos milissegundos na abertura fica abaixo desse intervalo. As amostras de memória foram tomadas após uma pausa de 550 ms em cada tela.

WorkingSet64 representa o processo Python, incluindo o hospedeiro .NET. O heap JavaScript é a estimativa usedJSHeapSize fornecida pelo WebView2. A soma dos dois não representa o consumo total do computador. Não foram medidos todos os subprocessos do WebView2, a GPU, o Java nem o compilador em execução. A quantidade de scripts soma decodedBodySize dos arquivos .js e .mjs servidos localmente. Os tempos de navegação interna já estão incluídos no tempo de inicialização.

## Validação

- 28 testes de Python, incluindo oito específicos do painel Ciência, e 10 verificações de dados em JavaScript passaram.
- 242 de 242 verificações de nomes químicos passaram.
- Na interface, foram exercitados o salto entre dois arquivos, a prévia de fração e raiz, a rotação e a ocultação de hidrogênios, o ajuste de uma equação, a geração de tabela e gráfico com cinco pontos, o cadastro de referência fictícia, a citação e a bibliografia. A miniatura gerada tinha 210 pixels de largura. A rodada final não registrou erros de interface.
- O teste com o modelo Química orgânica compilou em 19,94 s. O Babel avisou sobre a ausência de padrões de hifenização em português nesse modelo. A compilação foi concluída. O exemplo de duas páginas da entrega, sem Babel, compilou em 25,11 s sem erros ou avisos. São documentos diferentes, sem finalidade de comparação de desempenho.
- Todos os 163 modelos 3D foram verificados quanto a coordenadas finitas e limites de comprimento das ligações. São geometrias computacionais. Os dados da série do gráfico são simulados.

## Arquivos de dados

Em QuimTex-dados.zip estão as oito medições em CSV e JSONL, o resumo, os testes, o guia, o projeto completo e as estruturas. O arquivo moleculas.csv contém dados por estrutura e nomes alternativos. O JSON inclui átomos, ligações, fórmula, massa exata e método. Nos CSV de átomos e ligações, os índices começam em zero e são locais a cada molécula. As coordenadas são em ångströms. Os arquivos XYZ são independentes. Os CSV usam ponto e vírgula e vírgula decimal. Os scripts de reprodução usam a raiz da instalação como diretório de trabalho. A geração dos modelos usa RDKit 2026.09.3 e NumPy em Python separado. Nenhum deles é necessário para abrir os modelos no QuimTex.
