# JARVIS Local · 0.4.0 · 26/12/2026

**Versão de testes integrada.** Abra JARVIS.exe ou execute python -m jarvis --chat. O modelo Qwen 4B é carregado ao abrir o chat. A barra anterior foi preservada. Dados do usuário e binários permanecem fora do Git.

A evolução desta versão está em docs/ENSAIOS-04.md. Os testes exigem instâncias separadas dos editores. Não execute benchmarks com o chat ou outro modelo aberto. O teste de controle do Windows rejeita mudanças de janela e exige aprovação para escrever. A confirmação automática dos ensaios fica restrita a dados e janelas de teste. A aplicação normal não contém roteamento por nome de aplicativo.

## Histórico da versão 0.3

**Entrega utilizável. Projeto completo ainda parcial.** Inicie por Iniciar JARVIS.cmd. Confira o commit com git log -1 --oneline.

- P0. Pesos locais 4B e 2B e respectivos projetores conferidos por hash. Nomic existe e ficou preservado. CPU e GPU medidas em builds separadas. No primeiro inventário geral do ambiente, antes de ler a restrição, a capacidade de outra unidade também apareceu. O inventário versionado e as medições seguintes usam apenas C.
- P1. Qwen 4B por Vulkan, ferramentas tipadas, streaming, cancelamento, histórico e fila limitados, recusa de efeitos, evidência e controle de processo. Núcleo B provisório. A versão de Python instalada está fora da faixa publicada pelo OpenJarvis examinado. Sem A/B de frameworks.
- P2. Barra Windows com estado e avatar, ditado revisável, voz local e acesso por pedido aos controles ou à captura de uma janela. Não testado com o microfone real.
- P3. SQLite com revisão e exclusão, busca lexical, registro mínimo de tarefas. Os 14 arquivos de pesquisa são consultáveis na instalação local. Registro privado em state/fontes.json. A fila não sobrevive ao fechamento.
- P4. Descoberta de programas, ativação assistida e ações limitadas em controles acessíveis. As notas novas e memórias pessoais exigem confirmação. Não há automação irrestrita, integração de conta, envio ou bot de jogo.
- P5. Testes de 8K e 16K, pausa e descarga por inatividade. Sem comparação de FPS ou teste prolongado de 30 minutos.

## Verificação

31 testes passaram. O Windows não permitiu criar um link simbólico para o teste restante. Bloqueio de hard link testado separadamente. O motor real produziu 50/50 evidências esperadas no conjunto restrito e houve 6/6 tarefas de interface verificadas. O teste integrado detectou uma gravação sugerida sem pedido explícito e o caminho de recusa bloqueou a escrita. A verificação inicial de cancelamento da barra falhou por falta do campo trace no resultado interrompido. O contrato e a coleta foram corrigidos e a rodada final passou. Abertura e encerramento pelo iniciador confirmados. Veja BENCHMARK.md e DECISOES.md para condições e limites.

## Retomada

Execute python -m unittest discover -s tests -v e confira git status. A próxima prioridade é ampliar os casos inéditos de uso de ferramentas e reduzir chamadas desnecessárias. Compare com as evidências da versão 0.3 antes de trocar o modelo padrão. Nenhum serviço precisa ficar ligado para retomar.
