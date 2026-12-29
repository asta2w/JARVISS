# JARVIS Local - 0.12.9

[Barra compacta, fila e ensaio no Brave](docs/RELATORIO-0129.md). Em desenvolvimento. Clique no ícone da barra para ver a conversa. O navegador isolado existe somente no teste. M3 continua bloqueado.

## Histórico 0.12.8

[Retenção e isolamento de cenários](docs/RELATORIO-0128.md) em desenvolvimento. Use, por exemplo, `Restricao [tinta]: proibido usar violeta.` e `Revogar restricao [tinta]`. A regra orienta o modelo e não altera permissões do executor.

## Histórico 0.12.7

[Estado cognitivo persistente e testes com Qwen real](docs/RELATORIO-0127.md) - 0.12.7 em desenvolvimento.

O estado compartilhado registra fatos versionados por entidade, preserva cenarios nomeados entre sessoes e bloqueia ferramentas no modo teorico. Primeiro percurso Qwen real: 8/8. Veja limites e gates restantes no relatorio.


[Sessão integrada e testes com Qwen real](docs/RELATORIO-0126.md) · 0.12.6 em desenvolvimento.

**Acompanhamento ativo:** [Falhas, correções e pendências](docs/FALHAS-E-PENDENCIAS.md) — checklist vivo com causas, critérios de fechamento e resultados.

[Proposta de arquitetura integrada](docs/ARQUITETURA-COGNITIVA.md) · [Pesquisa técnica](docs/PESQUISA-COGNITIVA.md) · [Experimentos e migração](docs/EXPERIMENTOS-COGNITIVOS.md). Auditoria da versão 0.10.0, sem mudança no aplicativo.

Assistente pessoal para Windows. Conversa por texto, recebe ditado, lê respostas, busca arquivos e memórias, consulta a pesquisa do projeto e interage com controles acessíveis. O Qwen local escolhe ferramentas. Nenhum comando de terminal é fornecido ao modelo.

[M1 · Contratos de conclusão e esquecimento](docs/M1-CONTRATOS.md) · [M2 · Laboratório isolado e testes em português](docs/M2-LABORATORIO.md) · [M3 · Fidelidade da intenção](docs/M3-FIDELIDADE-INTENCAO.md) · [Modo Desktop Contínuo](docs/MODO-DESKTOP-CONTINUO.md)

A versão 0.12.5 evolui a experiência Desktop Contínuo: chat completo, mini overlay flutuante, conversa por voz contínua, prévia visual local de uma janela selecionada e observação pontual com o Qwen multimodal local quando disponível. A versão 0.12.0 iniciou a experiência com o overlay e a voz contínua. A barra Companion anterior permanece disponível em modo separado. Após corrigir ou excluir uma memória, a sessão limpa a conversa e a fila e descarrega o modelo para invalidar o contexto. O próximo pedido pode ter carga fria. Planos antigos sem critério verificável precisam de revisão antes de concluir. O laboratório M2 não roda junto com o aplicativo.

## Abrir

Abra o executável mais recente na pasta do projeto ou use **Iniciar JARVIS.cmd**. O chat completo é a interface padrão; use o botão de mini janela para recolher em overlay. A barra Companion antiga continua disponível com `python -m jarvis --gui`. Mantenha uma sessão aberta por vez. Se uma atualização tiver sido compilada enquanto a versão anterior estava em execução, o novo binário poderá ter a versão no nome.

### Barra Companion antiga (`--gui`)

![Barra flutuante](docs/barra-010.png)

- Diga **“Assistente, que horas são?”** ou digite e pressione Enter. A barra abre com microfone local ativo. Enquanto digita, a ativação por voz fica suspensa. Após uma resposta falada, você pode continuar sem repetir a chamada. O silêncio devolve a barra à espera.
- Clique no microfone ou use Esc na barra para silenciar. A próxima abertura volta a habilitar a escuta. Outras pessoas ou áudio ambiente também podem ativar a conversa. Consulte [voz e resultados](docs/CONVERSA-010.md).
- O modelo pode pedir uma leitura da janela que estava em foco antes de você chamar a barra. Enquanto ocioso, o assistente acompanha apenas os identificadores da janela e do processo. O modo de leitura não autoriza alterações. A [avaliação de voz e percepção](docs/PRESENCA-09.md) descreve as limitações.
- Para abrir a barra Companion antiga, use `python -m jarvis --gui`. O chat completo agora é o modo padrão do iniciador.

## Chat completo

[Relatório de testes reais e entrega 0.12.4](docs/RELATORIO-0124.md). O executável versionado foi testado; a versão final do roadmap ainda não foi certificada. O mini-overlay exibe a captura ativa e oferece parada imediata. Minimizar o chat sem overlay interrompe a captura. Whisper local refina a fala final e descarrega após ociosidade.

A leitura visual de janela no chat inicia desativada. Use + para escolher a janela, depois Prévia ao vivo e confirme a sessão visual. A janela selecionada pode ser analisada sob demanda pelo mesmo motor multimodal; quadros repetidos não atualizam a prévia. Parar, pausar, remover compartilhamento ou fechar revoga a observação e elimina a imagem da prévia. Não há captura de tela inteira pelo agente nem carregamento de um segundo motor de visão. Freefall permanece experimento manual de pesquisa.

O chat inicia o motor local e, havendo margem, o projetor de visão. **Shift + Enter** quebra a linha. A seleção do modelo é automática. O botão de mini janela recolhe o chat para um overlay flutuante sempre no topo; o overlay compartilha a mesma sessão, fila e motor. Reabrir restaura a conversa completa sem interromper o trabalho.

O aplicativo mantém métricas de tempo, tokens e ferramentas em arquivo local. O resumo técnico fica disponível com `python -m benchmarks.diagnostics`.

- **Microfone** inicia uma conversa contínua no chat completo: Vosk transcreve localmente, o JARVIS responde com voz SAPI local e volta a escutar até você clicar novamente para parar. A fala é segmentada por detecção de silêncio e limite por segmento; ainda não é full-duplex e não interrompe a fala do JARVIS por barge-in. O microfone físico ainda precisa de validação prolongada.
- **+** compartilha uma janela por um pedido. Escolha texto e controles, captura avulsa ou os dois juntos. Confira a prévia e evite dados privados. O modo de controles permite ler texto acessível, alternar opções, trocar abas, rolar ou acrescentar texto ao fim de um editor compatível. Um aplicativo pode expor conteúdo fora da área visível. Evite compartilhar janelas com dados confidenciais.
- O modelo também pode descobrir e abrir aplicativos ou solicitar acesso a uma janela pelo nome. Confira o programa, a janela e o conteúdo nas confirmações. Alterações pedem nova autorização. A edição só acrescenta texto, sem comando para enviar ou salvar. O aplicativo de destino pode implementar salvamento automático.
- **Enter durante a resposta** adiciona um pedido à fila. O quadrado ou **Esc** cancela o trabalho e limpa a fila. **Pausar** interrompe a tarefa, conserva a fila e devolve o pedido atual para revisão. **Retomar** reativa a fila. Reenvie o pedido interrompido se ainda fizer sentido. Parar não desfaz uma ação já executada.
- Peça para consultar, guardar, corrigir ou excluir uma memória pessoal. Confira o registro antes de autorizar. Correções mantêm versões antigas inativas até exclusão. **Nova conversa** ou **Limpar** encerra o motor e limpa conversa e fila. **×** fecha o aplicativo.
- **Repouso** descarrega o servidor próprio após 45, 75 ou 150 s sem tarefas na interface, conforme o perfil. Para jogar, use Pausar ou feche. Não há monitoramento de jogo ou garantia de FPS.

## Desempenho durante jogos

Na abertura, o JARVIS escolhe entre os pesos instalados conforme RAM, VRAM, atividade 3D e necessidade de visão. Se a GPU estiver ocupada e houver folga de CPU e RAM, inicia o Qwen 2B com duas threads de CPU em prioridade abaixo da normal. O chat continua disponível para texto e controles acessíveis. As imagens exigem folga para o projetor visual na GPU. O perfil fica no diagnóstico local. Se faltar margem, o motor aguarda nova solicitação.

O modo econômico prioriza a resposta rápida após o aquecimento. Confira cálculos e decisões importantes. Os ensaios revelaram erros do 2B, inclusive com operações simples. A [avaliação de recursos](docs/RECURSOS-08.md) detalha os resultados.

## Interfaces e planos

Ao compartilhar os controles de uma janela, o JARVIS pode reconhecer o que apareceu após mudar uma opção, alternar uma aba ou rolar. As pistas de navegação valem na sessão e dependem da acessibilidade fornecida pelo aplicativo. Se o alvo mudar antes da execução, o assistente pode examinar a tela de novo e pedir outra autorização. Confira qualquer resultado incerto antes de repetir uma ação.

Nos planos aprovados, o JARVIS pode propor um novo caminho para as etapas restantes. Confira o motivo e a substituição antes de aceitar. A revisão não desfaz ações no computador. Para retomar, peça que consulte o plano salvo e continue da primeira etapa pendente. Consulte [escopo e ensaios da versão 0.7](docs/ADAPTACAO-07.md).

## Memória e rotinas

A conversa substitui o editor de memórias no uso diário. As rotinas já aprovadas continuam disponíveis. A barra não oferece revisão manual de pares ou promoção de novas rotinas. Consulte [Aprendizado e testes](docs/APRENDIZADO-06.md) para o histórico.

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

O diagnóstico numérico em state/diagnostico.jsonl registra horários, estado, nomes de ferramentas, duração e contagens, sem conteúdo de mensagens ou capturas. Para de gravar perto de 2 MB. O SQLite em state/memory.db contém memórias explícitas e até 100 estados de tarefas sem texto da conversa. Sem criptografia própria. A conversa e a fila ficam em RAM. Após falha, tarefas interrompidas são sinalizadas e não repetidas. A barra mantém escuta local de ativação enquanto ociosa e habilitada. Não há início automático com o Windows ou acesso remoto. O programa não controla a rede de aplicativos que você autorizar abrir.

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


[Validacao 0.12.5: contrato de observacao](docs/RELATORIO-0125.md).
