# Decisões de engenharia · 26/12/2026

## Fontes e limites

O Documento Unificado e as 14 notas do Skydive orientam esta entrega. Relatos de outros produtos são referências de experiência e resultados históricos. Não são permissões para repetir convites, operar contas, excluir itens ou acessar credenciais. Não há reprodução alegada de tecnologia interna.

| Pesquisa lida | Decisão aplicada |
|---|---|
| ChatGPT e Skydive, documentação | Barra flutuante independente do motor, controle de voz e interrupção |
| Conversa e orientações | Estado separado do modelo, leitura verificável e histórico de turnos |
| Entrega de pesquisa | Testes de integração com memória, janela, tempo e falhas |
| Discord e convite | Confirmar apenas mudanças observadas. Nenhum envio ou convite real |
| Escolhas contextuais | Ação decidida pelo Qwen a partir do estado acessível, sem mapa de telas |
| Agência e mundo físico | Fontes recuperáveis, limites e regressões. Sem controle de hardware externo |
| Pesquisa do Qwen 4B | Pesos e projetor já instalados, carregados sob demanda |
| Relatório de testes do Qwen | Comparação 2B e 4B sem concorrência e com pensamento desligado |
| Visão e reação em jogos | Sem automação de jogo ou captura contínua. Suspensão manual e limites de memória |
| Dot e mascote | Avatar original reage ao estado da tarefa, independente do modelo |
| Pesquisa local | Componentes já disponíveis, Vosk e SAPI com confirmação de ditado |
| Reconhecimento e decisão | Identidade da janela, descoberta de programas e conferência de foco |
| Tela, decisão e ações | UI Automation, revalidação e captura avulsa com prévia |
| Velocidade e tokens | Streaming, preparação antecipada opcional e medição separada de carga, ação e texto |

## Motor e licenças

- [llama.cpp b13721](https://github.com/ggml-org/llama.cpp/releases/tag/b13721), commit 9835ebd03, MIT. Builds Windows x64 CPU e Vulkan. SHA-256 dos dois pacotes em scripts/runtime.py. Arquivos LLVM/OpenMP acompanham o runtime local. [Opções do servidor](https://github.com/ggml-org/llama.cpp/blob/b13721/tools/server/README.md) e [multimodalidade](https://github.com/ggml-org/llama.cpp/blob/b13721/docs/multimodal.md). API de chat local em porta efêmera, com segredo por processo, sem UI web, agentes internos ou proxy de ferramentas.
- Qwen3.5 4B Q4_K_M e 2B Q8_0 no cache do Ollama. Arquivos de pesos e projetores conferidos por SHA-256, identificadores em jarvis/server.py. O Nomic existente não é necessário à busca lexical. Não há cópia ou distribuição dos pesos. O teste não explica por que o Ollama anterior foi lento.
- [OpenJarvis](https://github.com/open-jarvis/OpenJarvis/blob/d5ec4b29e72056fb3f965e0697651de50f9911b4/pyproject.toml), Apache-2.0. O manifesto exige Python >=3.11 e <3.14. Só havia Python 3.14 no inventário do launcher. A análise de compatibilidade impediu a instalação nesta base. Sem medição A/B de frameworks e sem alegação de superioridade do núcleo B.
- [Vosk 0.3.45](https://pypi.org/project/vosk/0.3.45/) e [modelo pt-0.3](https://alphacephei.com/vosk/models), Apache-2.0. DLLs locais do wheel para Windows x64 via ctypes. Pacotes fixados em scripts/voice_setup.py. O catálogo do autor deu tamanho e MD5 do modelo, o SHA-256 foi registrado na primeira obtenção. A voz Maria vem do Windows, sem redistribuição. A tentativa de ditado via SAPI falhou com 0x8004503A.
- [PySide6](https://doc.qt.io/qtforpython-6/), módulos Core, Gui e Widgets da instalação local. [Pillow](https://pillow.readthedocs.io/en/stable/reference/ImageGrab.html) para captura de janela por identificador. [Padrões do UI Automation](https://learn.microsoft.com/en-us/dotnet/framework/ui-automation/ui-automation-control-patterns-overview) para interagir com elementos compatíveis. Não redistribuir os runtimes sem revisão das condições de Qt, DLLs e licenças transitivas.

## Controle e privacidade

O usuário escolhe o escopo da janela por pedido. Compartilhar controles faz uma leitura inicial explícita. O modelo recebe IDs temporários e estados. Um worker fixo verifica janela, título, PID, nome, tipo, estado e RuntimeId antes de acionar. Cada alteração pede confirmação individual. Se o controle sumir ou o retorno não comprovar a transição, interrompe. Interfaces dinâmicas e controles não acessíveis podem falhar.

Aplicativos são descobertos pela janela aberta, registros App Paths e determinadas instalações locais versionadas. A chamada contém um identificador do catálogo. O usuário confere janela ou caminho antes de autorizar. A abertura aceita somente executável registrado, sem argumentos do modelo. O catálogo não cobre todos os instaladores. Um aplicativo pode abrir em processo diferente, impedindo a confirmação.

A janela e o modelo são processos do usuário, sem isolamento forte do sistema. Dados em RAM, cache do servidor e SQLite têm os limites de privacidade da conta Windows. A validação de caminhos reduz riscos, mas não resiste a toda alteração concorrente por outro processo local hostil. A busca de notas do projeto é lexical. Uma consulta pode omitir informações relevantes. O modelo pode inventar fatos, propor ações inadequadas ou citar a linha errada.
