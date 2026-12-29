# JARVIS Local - 0.12.9

[Barra compacta, fila e ensaio no Brave](RELATORIO-0129.md). Em desenvolvimento. Clique no ícone da barra para ver a conversa. O navegador isolado existe somente no teste. M3 continua bloqueado.

## Histórico 0.12.8

[Retenção e isolamento de cenários](RELATORIO-0128.md) em desenvolvimento. Use, por exemplo, `Restricao [tinta]: proibido usar violeta.` e `Revogar restricao [tinta]`. A regra orienta o modelo e não altera permissões do executor.

## Histórico 0.12.7

## 0.12.7 em desenvolvimento

[Relatorio do estado cognitivo](RELATORIO-0127.md) - 238 testes, percurso real Qwen 4B 8/8, sem schemas ou chamadas de ferramentas no modo teorico. Primeiro corte do M2/M4; M3 continua bloqueado.

## Historico 0.12.6


## 0.12.6 em desenvolvimento

[Relatório integrado](RELATORIO-0126.md) · 225 testes, build local verificado, 16/19 verificações automáticas no percurso de referência. M3 continua aberto.

## Histórico 0.12.5

[Registro vivo de falhas e pendências](FALHAS-E-PENDENCIAS.md): triagem por prioridade, evidência de falhas e correções riscadas somente após reteste.

219 testes aprovados; build versionado verificado. Contrato de observacao tipado, OCR separado de metadados e sem novos efeitos. Resultados reais do contrato revisado: 5/6 na variante, 3/4 no original. [Relatorio](RELATORIO-0125.md). M3 e demais gates continuam pendentes.

# JARVIS Local · 0.12.4 · 28/12/2026

Incremento empacotado e testado: 218 testes automatizados, 50/50 evidências de núcleo, 10/10 transições de prévia, ASR comparativo real e Nomic isolado. [Relatório completo](RELATORIO-0124.md). M3 continua em laboratório; nenhuma variante atingiu o gate de promoção. O build `JARVIS-0.12.4.exe` foi verificado com `--check-ui` e hash `8738c746ffc6556470b173053bd90de23e4fba4e6f174adcd6925011ab74ee37`. Versões anteriores preservadas.

# JARVIS Local · 0.12.2 · 28/12/2026

Correcao funcional e de privacidade: a selecao real de janela agora alimenta a previa; o chat comeca sem leitura visual, a sessao visual e confirmada e limitada a janela escolhida. Quadros repetidos sao ignorados na apresentacao. Revogacao invalida trabalho pendente e limpa a imagem. Freefall/Ollama nao e ferramenta do agente; o motor proprio processa a imagem. Corrigido transporte de controles compactos do Sight. Deteccao de motores concorrentes inclui KoboldCpp e llmster.

- 202 testes automatizados aprovados na rodada anterior ao congelamento. Controle real: 6/6 tarefas aprovadas na maquete, duas ordens e verificacao por UIA. Uma tentativa anterior foi bloqueada pela margem da VRAM; KoboldCpp estava utilizando cerca de 5 GiB. Processo encerrado com autorizacao explicita, sem acesso aos arquivos em D:. Qwen 4B/llama.cpp continua usando blobs existentes.
- M3.1: novo piloto de desenvolvimento com 40 casos sinteticos, quatro familias com 10 casos cada, JSON estrito e hashes. Sem revisao humana independente, sem familias reservadas ampliadas, sem promocao. Resultados reais serao registrados em rodada separada.
- Testes fisicos de microfone, estabilidade prolongada, integracao geral e gates do roadmap continuam pendentes.

# JARVIS Local · 0.12.1 · 28/12/2026

0.12.1 acrescenta prévia visual contínua e local de uma janela explicitamente selecionada: captura em worker, nominalmente 1 FPS, sem enviar imagens automaticamente ao modelo, indicador de captura e parada imediata. Capturas atrasadas são descartadas por geração. Backend inicial reaproveita Access.exe/Pillow; não é ainda Windows.Graphics.Capture acelerado por GPU.
- `python -m compileall -q jarvis tests`: aprovado.
- `python -m unittest discover -s tests -q`: 180/180 aprovados.
- A leitura da janela sob demanda está habilitada por padrão no chat, sem captura em repouso, e pode ser revogada no menu. O agente pode solicitar observação visual pontual via `observe_screen(visual)`, que usa o Qwen multimodal local somente se o projetor já estiver carregado; não há envio contínuo automático de frames ao modelo.
- Build 0.12.1 bloqueado pelo limite preventivo do script: exige 12 GiB livres no C:, há aproximadamente 11,06 GiB. Não removi caches, versões anteriores nem arquivos do usuário para forçar a compilação. O executável 0.12.0 permanece intacto.
- `python launcher.py --check-ui`: aprovado (exit 0), sem microfone ou inferência.

# JARVIS Local · 0.12.0 · 28/12/2026

Modo Desktop Contínuo iniciado em branch isolada: chat completo com mini overlay flutuante compartilhando a mesma sessão e conversa por voz contínua (Vosk local + SAPI), com parada de voz independente do cancelamento da tarefa. O launcher CMD e o launcher Python passam a abrir o chat completo; a barra Companion anterior permanece em `--gui`. Novos testes cobrem alternância chat/overlay, fila/sessão compartilhada, parada de voz e reativação da escuta.

- Base: `48829e1`; branch `feature/desktop-companion-20261228`.
- `python -m compileall -q jarvis tests`: aprovado.
- `python -m unittest discover -s tests -v`: 176/176 aprovados.
- `python launcher.py --check-ui`: aprovado, sem microfone ou inferência.
- Clones de pesquisa: OpenJarvis `5e15339` e Freefall `9c899c0`, em `research/`, sem instalar dependências.
- OpenJarvis exige Python `<3.14`; o ambiente atual é Python 3.14. Freefall Windows permanece preview; Background exige aplicação privada e Drive não está habilitado no cliente headless.
- A prévia de tela em tempo real e a integração do executor Freefall ainda não foram implementadas. Microfone físico e desempenho em uso prolongado permanecem pendentes.
- Build versionado: `JARVIS-0.12.0.exe`, 49.932.554 bytes, SHA-256 `2dd9f0cf7efbf9718bf6f519bce792fddb969a358615ece0f2e37e806813262f`.
- `JARVIS-0.12.0.exe --check-ui`: exit 0. Teste visual em desktop real e microfone físico permanecem pendentes.

# JARVIS Local · 0.11.0 · 28/12/2026

Base remota 8419b9d. [M1](M1-CONTRATOS.md) validado em escopo restrito a arquivos e notas. [M2](M2-LABORATORIO.md) em laboratório separado. Aplicativo 65f09a2, build com `python scripts/build.py --versioned`. Executável local JARVIS-0.11.0.exe aprovado em `--check-ui`, sem microfone ou inferência nesse teste. A suíte executou 161 testes, com um ignorado por indisponibilidade de link simbólico. [Manifesto de evidências](../evidence/benchmarks/m1-m2-manifest.json).

A compilação versionada não sobrescreve a anterior. As tabelas novas no SQLite são aditivas. Uma versão antiga pode não respeitar a revogação das referências mais recentes. Usar dados descartáveis para comparar versões.

# JARVIS Local · 0.10

[Proposta de arquitetura integrada](ARQUITETURA-COGNITIVA.md) · [Pesquisa técnica](PESQUISA-COGNITIVA.md) · [Experimentos e migração](EXPERIMENTOS-COGNITIVOS.md). Auditoria da versão 0.10.0, sem mudança no aplicativo.

[Conversa sem atalhos e diagnóstico local](CONVERSA-010.md). Ativação com áudio sintético e teste do Qwen 2B na CPU. Falta validar o microfone físico e o desempenho em uso prolongado.

# JARVIS Local · 0.9

[Barra, voz e percepção da janela](PRESENCA-09.md). Testes com Qwen local, áudio sintético, UI Automation e OCR. Falta validar com a voz do usuário e microfone em ambiente real.

# JARVIS Local · 0.8

A [versão 0.8](RECURSOS-08.md) seleciona o perfil de inferência e monitora RAM e VRAM. O Qwen 2B real foi avaliado na CPU com o Ride em execução. As seções abaixo registram versões anteriores.

# JARVIS Local · 0.7 · 26/12/2026

A [versão 0.7](ADAPTACAO-07.md) adiciona reobservação de interfaces dinâmicas e revisão das etapas restantes de planos. A avaliação com Qwen em interfaces desconhecidas ainda está pendente. As seções abaixo são históricas.

# JARVIS Local · 0.6 · 26/12/2026

A [versão 0.6](APRENDIZADO-06.md) adiciona revisão de memórias, rotinas de leitura com autorização, roteamento de modelos na carga e chat redesenhado. Nomic continua em avaliação. As seções de versões anteriores registram o estado histórico.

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


## Camada cognitiva inicial · 26/12/2026

A base 0.4 foi preservada. Foi criada a branch local `safety/before-cognitive-layer-20261226` antes das alterações.

- Planejamento persistente: tabela `task_plans` no SQLite, planos de 1–12 etapas, estados pending/in_progress/completed/blocked, progresso e recuperação por ID.
- `start_plan` grava um plano após confirmação do usuário; `update_plan`, `get_plan` e `list_active_plans` atualizam e recuperam o progresso.
- `discover_capabilities` consulta o registro dinâmico de ferramentas sem executar ações.
- O contrato do agente orienta planejamento para objetivos com três ou mais ações, recuperação de planos e uso contextual da memória.
- Recuperação: uma ferramenta que falhou pode ser seguida por uma estratégia alternativa; a mesma chamada idêntica com os mesmos argumentos não é executada novamente na mesma tarefa.
- A suíte completa passou: 51 testes. Inclui ciclo de plano, aprovação, limites, descoberta e recuperação.

**Limites desta entrega:** não há aprendizagem autônoma de modelos, geração automática de novas ferramentas, memória semântica vetorial, adaptação visual geral ou autoedição do núcleo. Essas etapas permanecem no roadmap e exigem ensaios próprios. O executável precisa ser recompilado para incorporar o código novo.


## Build da camada cognitiva · 26/12/2026

- `python -m compileall -q jarvis tests`: aprovado.
- `python -m unittest discover -s tests -v`: 51/51 aprovados.
- `python scripts/build.py`: concluído com código 0.
- Novo `JARVIS.exe`: 49.787.781 bytes; SHA-256 `9a6bf24faafb92be90faeff7549fca4d5a3d9d7162796c80949c7fd9e450159a`.
- O smoke test de abertura real ficou pendente porque havia jogos em execução; não iniciar o JARVIS nem benchmarks pesados enquanto o usuário estiver jogando. Fazer esse teste quando houver uma janela segura.


## Memória contextual e arquivo de benchmarks · 26/12/2026

- Busca de memória evoluída de sobreposição simples de palavras para ranking lexical BM25, com cobertura da consulta, bônus de frase exata, remoção de palavras funcionais em português/inglês e desempate temporal.
- Mantém somente memórias ativas explicitamente registradas; não cria memórias a partir de inferências do modelo.
- Ainda não é busca semântica por embeddings: sinônimos e paráfrases exigem etapa vetorial futura e avaliação separada.
- Criado `benchmarks/archive.py`: arquiva sem executar testes, nunca sobrescreve snapshots e verifica SHA-256 de cada cópia.
- Arquivo de linha de base: `evidence/benchmarks/baseline-2026-12-26/`, 44 artefatos, 1.022.189 bytes, todas as cópias verificadas.
- Testes após as alterações: 55/55 aprovados; compilação Python aprovada.
- Nenhum benchmark pesado foi iniciado porque Roblox e Ride estavam ativos. O novo EXE ainda precisa ser recompilado e submetido a smoke test depois de uma janela segura.


## Verificação incremental seguinte · 26/12/2026

- A suíte completa após o ranking BM25 e o arquivador passou em 55/55 testes.
- `compileall` e `git diff --check` aprovados.
- Snapshot imutável de benchmarks preservado e verificado. Manifesto SHA-256: `d751bd2254e2f2d10afec65b510985b9e24404801d781e2c600c6d4992d7f913`.
- A busca semântica por embeddings ainda não foi ativada. O ranking BM25 é lexical e não deve ser descrito como compreensão de sinônimos.
- O executável atualmente instalado ainda corresponde ao build anterior à última alteração de memória. Recompilar e testar abertura real em sessão sem jogos ativos.
- Nenhum modelo foi iniciado nesta rodada; nenhum benchmark novo de inferência foi produzido. A linha de base histórica foi arquivada, não reexecutada.

## Memoria hibrida experimental - 26/12/2026

- Indice opcional em RAM, limite de 64 registros, vetores normalizados, fusao por ranking, limiar de similaridade provisoria 0,65 e fallback BM25. Nenhuma migracao SQLite; correcoes e exclusoes invalidam o cache. Chat padrao continua lexical.
- Backend Nomic local experimental: blob de 274290656 bytes identificado no manifesto Ollama; arquivo de licenca local Apache 2.0. Hash verificado ao iniciar o ensaio, dimensao esperada 768 validada em resposta; ainda nao confirmada por inferencia. Motor CPU separado, dois threads, sem download, sem internet. Ajuda do binario confirmou as opcoes de embedding.
- 63 testes unitarios aprovados, oito novos com vetores simulados. A porta de seguranca do benchmark recusou a execucao com jogos ativos; nenhum servidor Nomic iniciado, nenhum resultado de inferencia criado.
- O executavel continua no build anterior. Nao ha ativacao automatica do Nomic. Recompilar e medir em sessao segura antes de promover. Roadmap atualizado em ROADMAP-COGNITIVO.md.
