# JARVIS Local · 0.9

Assistente pessoal para Windows. Conversa por texto, recebe ditado, lê respostas, busca arquivos e memórias, consulta a pesquisa do projeto e interage com controles acessíveis. O Qwen local escolhe ferramentas. Nenhum comando de terminal é fornecido ao modelo.

## Abrir

Abra o executável mais recente na pasta do projeto ou use **Iniciar JARVIS.cmd**. A barra flutuante é a interface padrão. Mantenha uma sessão aberta por vez. Se uma atualização tiver sido compilada enquanto a versão anterior estava em execução, o novo binário poderá ter a versão no nome.

![Barra flutuante](docs/barra-09.png)

- **Ctrl + Alt + J** inicia ou encerra a conversa por voz após o aquecimento. Também é possível usar o microfone. Fale e faça uma pausa. A transcrição é enviada automaticamente ao modelo local. O JARVIS lê a resposta e reabre o microfone após o áudio. A escuta termina quando não reconhecer fala, houver erro ou você interromper. Evite informações sensíveis em locais compartilhados.
- **Ctrl + Alt + Shift + J** traz a barra para digitação. **Enter** envia. **Esc**, com a barra em foco, interrompe. Clique no mascote para mostrar ou recolher o histórico. O menu **•••** permite desativar a leitura da janela em uso.
- O modelo pode pedir uma leitura da janela que estava em foco antes de você chamar a barra. Enquanto ocioso, o assistente acompanha apenas os identificadores da janela e do processo. O modo de leitura não autoriza alterações. A [avaliação de voz e percepção](docs/PRESENCA-09.md) descreve as limitações.
- Para abrir o chat completo com métricas, use o argumento `--chat` ou `python -m jarvis --chat`. Nesse modo, compartilhe a janela manualmente e revise o ditado antes de enviar.

## Chat completo

O chat inicia o motor local e, havendo margem, o projetor de visão. **Shift + Enter** quebra a linha. A seleção do modelo é automática.

O botão **Atividade** abre o painel à direita e mostra a atividade e as métricas do último pedido. Entrada e saída somam as gerações, inclusive o contexto repetido e as chamadas de ferramentas. A taxa usa o tempo de geração informado pelo motor. Primeiro texto é o primeiro fragmento legível, que pode vir depois de uma ação. Tempo total inclui a espera por confirmação após o pedido começar. A fila e a carga automática anterior ficam fora desse tempo. A linha de atividade mostra o aquecimento separado da carga. O gráfico conta caracteres recebidos por intervalo, sem estimar tokens.

- **Microfone** inicia até 8 s de áudio. Clique de novo para encerrar antes. Revise e pressione Enter para enviar. Esc descarta. O ditado pode errar nomes.
- **+** compartilha uma janela por um pedido. Escolha texto e controles, captura avulsa ou os dois juntos. Confira a prévia e evite dados privados. O modo de controles permite ler texto acessível, alternar opções, trocar abas, rolar ou acrescentar texto ao fim de um editor compatível. Um aplicativo pode expor conteúdo fora da área visível. Evite compartilhar janelas com dados confidenciais.
- O modelo também pode descobrir e abrir aplicativos ou solicitar acesso a uma janela pelo nome. Confira o programa, a janela e o conteúdo nas confirmações. Alterações pedem nova autorização. A edição só acrescenta texto, sem comando para enviar ou salvar. O aplicativo de destino pode implementar salvamento automático.
- **Enter durante a resposta** adiciona um pedido à fila. O quadrado ou **Esc** cancela o trabalho e limpa a fila. **Pausar** interrompe a tarefa, conserva a fila e devolve o pedido atual para revisão. **Retomar** reativa a fila. Reenvie o pedido interrompido se ainda fizer sentido. Parar não desfaz uma ação já executada.
- **Memória** permite conferir, adicionar, corrigir ou excluir registros. Correções mantêm versões antigas inativas até exclusão. **Nova conversa** ou **Limpar** encerra o motor e limpa conversa e fila. **×** fecha o aplicativo.
- **Repouso** descarrega o servidor próprio após 45, 75 ou 150 s sem tarefas na interface, conforme o perfil. Para jogar, use Pausar ou feche. Não há monitoramento de jogo ou garantia de FPS.

## Desempenho durante jogos

Na abertura, o JARVIS escolhe entre os pesos instalados conforme RAM, VRAM, atividade 3D e necessidade de visão. Se a GPU estiver ocupada e houver folga de CPU e RAM, inicia o Qwen 2B com duas threads de CPU em prioridade abaixo da normal. O chat continua disponível para texto e controles acessíveis. As imagens exigem folga para o projetor visual na GPU. O painel **Atividade** mostra o perfil escolhido. Se faltar margem, o motor aguarda nova solicitação.

O modo econômico prioriza a resposta rápida após o aquecimento. Confira cálculos e decisões importantes. Os ensaios revelaram erros do 2B, inclusive com operações simples. A [avaliação de recursos](docs/RECURSOS-08.md) detalha os resultados.

## Interfaces e planos

Ao compartilhar os controles de uma janela, o JARVIS pode reconhecer o que apareceu após mudar uma opção, alternar uma aba ou rolar. As pistas de navegação valem na sessão e dependem da acessibilidade fornecida pelo aplicativo. Se o alvo mudar antes da execução, o assistente pode examinar a tela de novo e pedir outra autorização. Confira qualquer resultado incerto antes de repetir uma ação.

Nos planos aprovados, o JARVIS pode propor um novo caminho para as etapas restantes. Confira o motivo e a substituição antes de aceitar. A revisão não desfaz ações no computador. Para retomar, peça que consulte o plano salvo e continue da primeira etapa pendente. Consulte [escopo e ensaios da versão 0.7](docs/ADAPTACAO-07.md).

## Memória e rotinas

Abra o ícone de memória no topo do chat. Em **Revisar pares**, confira a origem, a data e o texto das duas memórias. Ajuste a versão final e confirme **Unir e salvar**, ou escolha **Manter separadas**. A união arquiva as versões anteriores. Use **Desfazer união** enquanto as duas origens existirem e a nova memória estiver ativa.

Em **Rotinas**, examine as combinações de leituras observadas duas vezes em tarefas concluídas. O ensaio usa dados fictícios. A aprovação disponibiliza a combinação como uma ferramenta para os próximos pedidos. Os parâmetros são novos a cada chamada. É possível desativar uma rotina. Os detalhes e as restrições estão em [Aprendizado e testes](docs/APRENDIZADO-06.md).

![Tela inicial do chat](docs/chat-06.png)

## Para experimentar

- “Abra o Bloco de Notas e escreva exatamente ‘Reunião das oito’. Não salve.”
- “Leia o texto do WordPad e me diga o número da ficha.”

- “Quanto espaço tenho no C e quanta RAM está disponível?”
- “Crie uma nota com o texto ‘O projeto se chama Aurora’.” Revise a confirmação. Depois pergunte “Procure na pasta qual é o nome do projeto”.
- “Consulte a pesquisa do Skydive sobre a lentidão do Qwen. Cite o arquivo e a linha.”
- “Que aplicativos você encontrou?” Para iniciar ou trazer um à frente, confira o alvo na confirmação. Alguns programas podem não ser descobertos ou recusar foco.
- Com uma janela compartilhada no modo de controles, “O que está marcado nesta janela?” ou “Ative as legendas”. A disponibilidade depende do aplicativo. Não há clique genérico por coordenadas nem envio automático.

## Dados e limites

Os dados do produto são locais. O motor escuta somente em 127.0.0.1 com chave temporária e modo offline. O servidor do projeto usa diretamente os blobs do Ollama. Nenhum peso é alterado ou baixado durante o uso. Se faltar margem de memória ou outro motor estiver ativo, a inicialização pode ser adiada.

A pasta autorizada é `state/workspace`. Leituras de TXT, MD, CSV e JSON até 8 KiB. Notas novas têm nome único. A busca de pesquisa consulta apenas os 14 TXT cadastrados em state/fontes.json e ainda idênticos à versão fornecida. Referências permanecem somente leitura. As respostas do modelo podem ser incorretas. Confira a evidência de execução.

O diagnóstico numérico em state/diagnostico.jsonl registra horários, estado, nomes de ferramentas, duração e contagens, sem conteúdo de mensagens ou capturas. Para de gravar perto de 2 MB. O SQLite em state/memory.db contém memórias explícitas e até 100 estados de tarefas sem texto da conversa. Sem criptografia própria. A conversa e a fila ficam em RAM. Após falha, tarefas interrompidas são sinalizadas e não repetidas. Não há escuta contínua, início automático com o Windows ou acesso remoto. O programa não controla a rede de aplicativos que você autorizar abrir.

## Terminal e manutenção

Na pasta do projeto, os comandos abaixo usam o Python local. O terminal oferece um subconjunto de leitura, hora, memória e o painel opcional com --panel.

```powershell
python -m jarvis --chat
python -m jarvis --gui
python -m jarvis --once "Que horas são?"
python -m jarvis --remember personal "Prefiro respostas diretas"
python -m jarvis --export-memory
python -m unittest discover -s tests -v
```

O executável é destinado a esta instalação. Empacota o cliente Python, a interface Qt e o worker de acessibilidade. Mantenha o executável na raiz, com runtime e state. Os pesos existentes de Qwen, o motor Vulkan e o ditado continuam separados. Para reconstruir na mesma instalação use python scripts/build.py com PyInstaller 6.22.3, SDK do .NET Framework do Windows e dependências já presentes. O build usa work/build e valida a identificação do executável antes de substituir. O binário não é assinado.

Ambiente validado com Python 3.14.10 x64, PySide6 6.12.1 e Pillow 13.0.0 já presentes. Componentes de inferência em runtime. Para reconstruir uma instalação ausente nesta máquina, os scripts manuais python scripts/runtime.py e python scripts/voice_setup.py verificam hashes e recusam substituir a instalação existente. Para o benchmark de CPU use python scripts/runtime.py cpu. Essas operações requerem internet. Não reinstalam Qwen.

## Reverter ou remover

Feche o JARVIS. Confira git status e preserve mudanças locais antes de trocar de versão. A versão 0.3 está no commit a2904dc, com a barra. O Git não altera o EXE local ignorado. Para desativar, basta manter o programa fechado. Para remoção, salve as notas e memórias que desejar e remova apenas a pasta deste projeto. Ollama, pesos originais, documentos do Skydive e Python são independentes.

Veja docs/STATUS.md, docs/BENCHMARK.md, docs/ROADMAP.md e docs/DECISOES.md.


## Planejamento e retomada de tarefas

Para objetivos com várias ações, o agente pode propor um plano persistente de até 12 etapas. A criação pede confirmação. O progresso é guardado no SQLite local e pode ser retomado com `list_active_plans` e `get_plan`. As etapas só devem ser marcadas como concluídas após evidência verificável. A descoberta de capacidades consulta as ferramentas realmente disponíveis; ela não executa essas ferramentas.

Quando uma ferramenta falha, o agente pode escolher outra estratégia. Uma repetição idêntica com os mesmos argumentos é bloqueada na mesma tarefa para evitar ciclos sem progresso. Essa proteção não substitui a verificação de efeitos externos.


## Histórico de benchmarks

Os resultados brutos históricos ficam em `results/`. Para preservar uma linha de base sem executar modelos, use `python -m benchmarks.archive --label nome-unico`. O arquivo contém manifesto SHA-256 e cópias verificadas em `evidence/benchmarks/`; nunca reutilize um rótulo existente.

## Memoria hibrida experimental

A busca BM25 continua sendo o padrao. O indice opcional em RAM combina ranking lexical e vetorial por fusao de rankings, sem alterar o banco existente. Por enquanto, Nomic e avaliado exclusivamente em base ficticia, com CPU e dois threads, servidor local efemero e sem downloads. Nao inicia no chat normal. O ensaio recusa jogos conhecidos em execucao e outro motor ativo. Para avaliar em sessao isolada: `python -m benchmarks.memory_semantic --run --label nomic-isolated-01`. Veja `docs/ROADMAP-COGNITIVO.md`.
