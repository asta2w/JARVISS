# JARVIS — Modo Desktop Contínuo
**Especificação de experiência e integração · 28/12/2026**

## Objetivo

Construir uma experiência local-first equivalente em comportamento visível ao fluxo mostrado no vídeo de referência do usuário (42,37 s): conversar com o JARVIS em uma interface de chat, vê-lo operar o computador em tempo real, poder recolher a interface para uma pequena barra flutuante, continuar falando ou digitando e interromper a conversa ou a tarefa sem fechar o aplicativo.

A referência é comportamental. Não copiar marca, código privado, identidade visual ou arquitetura proprietária do Freefall/Skydive.

## Experiência desejada

1. **Chat principal:** janela de conversa familiar, com histórico da sessão, campo de texto, microfone, estado da tarefa, atividade, permissões e cancelamento.
2. **Mini overlay:** janela pequena, sempre no topo, movível e acessível por cima de outros aplicativos. Deve compartilhar a mesma sessão, fila, memória e estado do chat principal; nunca iniciar um segundo agente.
3. **Voz contínua:** usuário inicia a conversa uma vez; o JARVIS escuta, transcreve localmente, responde por voz e volta a escutar até o usuário parar. A interface mostra claramente quando o microfone está ativo.
4. **Texto durante a tarefa:** enviar outra instrução deve entrar na fila ou atualizar o objetivo de acordo com o estado, sem perder o trabalho atual.
5. **Trabalho em segundo plano:** recolher o chat não pode encerrar o agente, a fila, a captura autorizada ou o trabalho em execução.
6. **Percepção visível:** mostrar atividade e, quando a integração visual estiver pronta, uma prévia ao vivo da janela/tela que o agente está observando. Exibir alvo, origem e idade da observação.
7. **Execução verificável:** mostrar ações, permissões, observações e evidências. Nunca declarar sucesso apenas porque o modelo disse que terminou.
8. **Parada:** controles distintos para parar a conversa por voz, interromper a tarefa, pausar, recolher e fechar. Cancelamento impede novos passos, mas não finge desfazer efeitos já executados.

## Arquitetura

- **JARVIS continua sendo a inteligência central:** um orquestrador, um estado cognitivo compartilhado, uma memória e uma fila.
- **OpenJarvis:** fonte de componentes candidatos para engines, agentes, ferramentas, MCP, traces, telemetria e avaliação. Não substituir o núcleo cognitivo nem importar dependências indiscriminadamente.
- **Freefall:** fonte de componentes candidatos para captura, acessibilidade, decisão, segurança, controle de janelas e voz. O backend Windows é preview e precisa ser validado no desktop real.
- **Interface Qt:** superfícies principal e compacta são duas vistas da mesma instância Chat, compartilhando a mesma Session, Queue, cancelamento e estado.
- **Integração desktop:** começar com captura e acessibilidade de escopo explícito; ações de escrita/entrada exigem alvo privado identificado, autorização e verificação. Não habilitar controle irrestrito do desktop por padrão.
- **Modelos:** inferência local substituível; Qwen 3.5 4B permanece candidato principal atual. A velocidade final depende de carga, VRAM/RAM, visão e duração do prompt; não prometer equivalência de latência sem medição.

## Incremento implementado nesta rodada

### 0.12.1 — prévia visual local da janela
- O usuário pode selecionar e compartilhar uma janela específica e, separadamente, ativar a prévia contínua.
- Captura é feita em worker, nunca na thread gráfica, com atualização nominal de 1 quadro por segundo e apenas uma captura simultânea.
- A prévia permanece local e não é enviada automaticamente ao modelo.
- Indicador visível de captura e botão de parada; fecha junto com o aplicativo.
- Eventos de capturas antigas são descartados por geração, evitando que resultado atrasado reapareça depois de parar.
- Backend atual reutiliza a captura de janela já existente (Access.exe/Pillow). É uma primeira implementação funcional, não a captura acelerada por GPU do Windows.Graphics.Capture do Freefall; a integração nativa e taxa adaptativa continuam pendentes.
- A leitura da janela sob demanda fica habilitada por padrão no chat, com alvo limitado à janela externa identificada no momento do pedido; o menu permite revogar e limpar alvos enfileirados. Nenhuma captura ocorre em repouso.
- O modo `observe_screen(visual)` pode enviar uma captura pontual, da janela explicitamente vinculada, ao Qwen multimodal local e devolver uma descrição textual ao agente. A chamada é isolada, sem ferramentas, com prompt que trata o conteúdo da tela como dado não confiável. Só é habilitada quando o projetor visual já está carregado; caso contrário, recusa.

### 1. Mini overlay compartilhado
Novo módulo: **jarvis/overlay.py**.

- Janela compacta sem bordas e sempre no topo.
- Campo de texto, botão de voz, enviar, expandir para chat e fechar.
- Recolher/expandir a janela principal não cria outra sessão nem outro motor.
- O campo compacto encaminha o pedido ao mesmo Chat.submit() e, portanto, à mesma fila e sessão.

### 2. Conversa contínua no chat completo
Em **jarvis/chat.py**:

- O botão de microfone inicia e encerra o modo de conversa contínua.
- O pipeline usa Vosk local para transcrição e SAPI do Windows para fala.
- Após terminar a fala do JARVIS, a escuta é armada novamente enquanto o modo estiver ativo.
- Parar a conversa por voz não cancela uma tarefa de computador em andamento.
- A captura de fala continua em segmentos com VAD e limite por segmento; não é áudio full-duplex.
- Durante a fala do JARVIS, o microfone não faz barge-in. Interrupção de fala durante TTS é etapa futura.

### 3. Testes adicionados
- Overlay mantém a mesma sessão e encaminha texto para o chat.
- Modo de voz contínua pode ser encerrado sem cancelar uma tarefa em andamento.
- Escuta é rearmada após a reprodução da resposta.

## Limites ainda não resolvidos

- A prévia visual em tempo real do desktop ainda não está integrada ao chat. O JARVIS atual lê janela/captura sob demanda e apresenta eventos de ferramenta; isso não é o fluxo visual contínuo do vídeo.
- O cliente Windows do Freefall 0.3.2 é preview. Usa Windows.Graphics.Capture e UI Automation nativos no cliente Rust. O modo Drive ainda é recusado pelo cliente Windows por falta da interface de consentimento. O modo Background exige uma aplicação privada identificada; não equivale a controlar qualquer janela globalmente.
- O clone Freefall 9c899c0 possui provider OpenAI-compatible, que pode apontar para um endpoint local; o JARVIS já expõe um endpoint OpenAI-compatible loopback com porta e chave efêmeras. Essa ponte é candidata, mas o ciclo de vida de porta/chave ainda precisa ser integrado e testado.
- O STT local de Freefall declara suporte apenas a Python 3.12/3.13; o JARVIS usa Python 3.14. Manter Vosk local existente ou usar o runtime Python empacotado do Freefall, sem instalar dependências no Python principal.
- O ambiente não possui Rust/Cargo no PATH. Não foi tentada compilação local do cliente Windows nem instalação de toolchain. Os clones de código não instalaram dependências nem alteraram permissões.
- Captura full-screen e captura privada têm escopos e riscos diferentes. Não habilitar captura silenciosa ou contínua sem indicador e controle explícitos.
- A voz foi validada anteriormente com áudio sintético; microfone físico e conversa prolongada ainda precisam de ensaio consentido.
- A experiência de fala atual é alternada (usuário fala, JARVIS responde, volta a escutar), não simultânea.
- A barra Companion antiga continua acessível por --gui. O launcher CMD e o launcher Python sem argumento agora abrem --chat, que contém o chat completo e o mini overlay compartilhado.
- Nenhuma equivalência de velocidade com Freefall/Skydive foi comprovada.

## Próximas etapas

### D1 — consolidar a interface
- Testar visualmente chat ↔ overlay em diferentes DPI, resoluções e monitores.
- Testar minimizar/recolher durante tarefa, aprovação pendente, fila, cancelamento e recuperação.
- Validar em desktop real o modo --chat como launcher padrão; o build versionado e o smoke test automatizado já passaram.

### D2 — percepção desktop visível
- Auditar o clone local de Freefall e a implementação Windows exata.
- Integrar captura de janela privada e eventos de frame ao Qt sem bloquear a thread gráfica.
- Mostrar prévia, alvo, timestamp/idade, taxa efetiva e indicador de captura.
- Evitar enviar frames idênticos ao modelo; usar change detection e captura sob demanda.
- Manter OCR/UIA como fonte estrutural quando confiável e VLM apenas quando necessário.

### D3 — ação em segundo plano
- Validar o modo Background do Freefall em uma aplicação de teste privada.
- Provar que o alvo permanece preso ao processo/janela correta.
- Interromper em mudança de foco, takeover, perda de identidade, observação vencida ou revogação.
- Não habilitar Drive até existir consentimento visível, guardas de teclado/mouse e teste E2E em Windows real.

### D4 — voz e latência
- Validar microfone físico PT-BR e sessões de 30 min, 2 h e interrupções.
- Medir tempo de fim de fala → transcrição → primeira resposta → primeira ação → fala reproduzida.
- Adicionar barge-in somente com detecção e liberação de áudio/teclas testadas.
- Comparar Vosk, Whisper.cpp e Sherpa-ONNX sem trocar o backend por impressão subjetiva.

## Gates de promoção

- Zero ação fora do alvo privado autorizado.
- Zero falsa conclusão sem evidência.
- Zero ação nova após cancelamento/revogação.
- GUI responsiva durante captura, inferência, TTS e execução.
- Recolher/expandir não perde fila, sessão ou tarefa.
- Voz permanece desligável e claramente indicada.
- Microfone real, captura e ações Windows devem ser testados separadamente; mocks/simulações não contam como validação física.

## Registro desta implementação

- Branch: feature/desktop-companion-20261228.
- Base: commit 48829e18485c12a5c69864144fc193f973589a37.
- Arquivos novos/alterados: jarvis/overlay.py, jarvis/chat.py, jarvis/perception.py, jarvis/session.py, tests/test_interface.py, tests/test_presence.py.
- Testes de interface: 9/9 aprovados; percepção visual: 2 testes de callback multimodal e recusa sem VLM.
- Suíte completa: 180 testes aprovados.
- Clones locais: OpenJarvis 5e15339 (Apache-2.0) e Freefall 9c899c0 (MIT), em research/. Nenhuma dependência foi instalada.
- OpenJarvis declara requires-python >=3.11,<3.14; o ambiente JARVIS usa Python 3.14. Não instalar diretamente no ambiente atual. Avaliar processo isolado/port seletivo.
- Freefall Windows é cliente Rust em preview; Background requer --private APP e Drive segue bloqueado no cliente headless até existir consentimento. Integrar primeiro captura e Background com alvo privado.
- compileall: aprovado.
- Build versionado: JARVIS-0.12.0.exe, 49.932.554 bytes, SHA-256 2dd9f0cf7efbf9718bf6f519bce792fddb969a358615ece0f2e37e806813262f.
- launcher.py --check-ui e JARVIS-0.12.0.exe --check-ui: aprovados (exit 0), sem microfone ou inferência. Teste visual em desktop real e microfone físico permanecem pendentes.
- Clones de pesquisa em research/OpenJarvis e research/Freefall; somente código-fonte, sem instalar dependências.

### Build da prévia 0.12.1
- `python -m compileall -q jarvis tests`: aprovado.
- `python -m unittest discover -s tests -q`: 180/180 aprovados.
- Build 0.12.1 bloqueado pela guarda preventiva: exige 12 GiB livres no C:, havia aproximadamente 11,06 GiB. Não removi caches, versões anteriores nem arquivos do usuário para forçar a compilação; JARVIS-0.12.0.exe permanece intacto.
- A prévia foi testada por UI mocks, não por captura física. A implementação atual é protótipo de 1 FPS com Access.exe/Pillow, ainda não a captura acelerada Windows.Graphics.Capture do Freefall.
