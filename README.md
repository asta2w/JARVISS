# JARVIS Local · 0.3

Assistente pessoal para Windows. Conversa por texto, recebe ditado, lê respostas, busca arquivos e memórias, consulta a pesquisa do projeto e interage com controles acessíveis. O Qwen local escolhe ferramentas. Nenhum comando de terminal é fornecido ao modelo.

## Abrir

Dê dois cliques em **Iniciar JARVIS.cmd**. A barra aparece no alto da tela. Digite e pressione **Enter**. Arraste pelo rosto para mover. Clique nele para abrir ou recolher a conversa. O menu **•••** alterna modelo, memória e leitura em voz alta. Para adiantar o carregamento, use **Preparar modelo agora**. O 4B é o padrão. O 2B é experimental.

- **Microfone** inicia até 8 s de áudio. Clique de novo para encerrar antes. Revise e pressione Enter para enviar. Esc descarta. O ditado pode errar nomes.
- **+** permite compartilhar uma janela por um pedido. Escolha controles acessíveis para ler, mudar uma caixa de seleção, trocar de aba ou rolar. A execução pede confirmação. Escolha imagem para analisar uma captura local, com prévia, sem ações nesse pedido. O modelo visual demora mais e pode errar. Evite compartilhar dados privados.
- **Enter durante a resposta** adiciona um pedido à fila. O quadrado ou **Esc** cancela o trabalho e limpa a fila. **Pausar** interrompe a tarefa, conserva a fila e devolve o pedido atual para revisão. **Retomar** reativa a fila. Reenvie o pedido interrompido se ainda fizer sentido. Parar não desfaz uma ação já executada.
- **Memória** permite conferir, adicionar, corrigir ou excluir registros. Correções mantêm versões antigas inativas até exclusão. **Limpar** encerra o motor e limpa conversa e fila. **×** fecha o aplicativo.
- **Repouso** descarrega o servidor próprio após 150 s sem tarefas na interface. Para jogar, use Pausar ou feche. Não há monitoramento de jogo ou garantia de FPS.

## Para experimentar

- “Quanto espaço tenho no C e quanta RAM está disponível?”
- “Crie uma nota com o texto ‘O projeto se chama Aurora’.” Revise a confirmação. Depois pergunte “Procure na pasta qual é o nome do projeto”.
- “Consulte a pesquisa do Skydive sobre a lentidão do Qwen. Cite o arquivo e a linha.”
- “Que aplicativos você encontrou?” Para iniciar ou trazer um à frente, confira o alvo na confirmação. Alguns programas podem não ser descobertos ou recusar foco.
- Com uma janela compartilhada no modo de controles, “O que está marcado nesta janela?” ou “Ative as legendas”. A disponibilidade depende do aplicativo. Não há clique genérico por coordenadas, digitação em terceiros nem envio automático.

## Dados e limites

Os dados do produto são locais. O motor escuta somente em 127.0.0.1 com chave temporária e modo offline. O servidor do projeto usa diretamente os blobs do Ollama. Nenhum peso é alterado ou baixado durante o uso. Se faltar margem de memória ou outro motor estiver ativo, a inicialização pode ser adiada.

A pasta autorizada é `state/workspace`. Leituras de TXT, MD, CSV e JSON até 8 KiB. Notas novas têm nome único. A busca de pesquisa consulta apenas os 14 TXT cadastrados em state/fontes.json e ainda idênticos à versão fornecida. Referências permanecem somente leitura. As respostas do modelo podem ser incorretas. Confira a evidência de execução.

O SQLite em state/memory.db contém memórias explícitas e até 100 estados de tarefas sem texto da conversa. Sem criptografia própria. A conversa e a fila ficam em RAM. Após falha, tarefas interrompidas são sinalizadas e não repetidas. Não há escuta contínua, início automático com o Windows ou acesso remoto. O programa não controla a rede de aplicativos que você autorizar abrir.

## Terminal e manutenção

Na pasta do projeto, os comandos abaixo usam o Python local. O terminal oferece um subconjunto de leitura, hora, memória e o painel opcional com --panel.

```powershell
python -m jarvis --gui
python -m jarvis --once "Que horas são?"
python -m jarvis --remember personal "Prefiro respostas diretas"
python -m jarvis --export-memory
python -m unittest discover -s tests -v
```

Ambiente validado com Python 3.14.10 x64, PySide6 6.12.1 e Pillow 13.0.0 já presentes. Componentes de inferência em runtime. Para reconstruir uma instalação ausente nesta máquina, os scripts manuais python scripts/runtime.py e python scripts/voice_setup.py verificam hashes e recusam substituir a instalação existente. Para o benchmark de CPU use python scripts/runtime.py cpu. Essas operações requerem internet. Não reinstalam Qwen.

## Reverter ou remover

Feche o JARVIS. Confira git status e preserve mudanças locais antes de trocar de versão. A versão anterior do núcleo está no commit 5441ac4, sem a barra. Para desativar, basta manter o programa fechado. Para remoção, salve as notas e memórias que desejar e remova apenas a pasta deste projeto. Ollama, pesos originais, documentos do Skydive e Python são independentes.

Veja docs/STATUS.md, docs/BENCHMARK.md, docs/ROADMAP.md e docs/DECISOES.md.
