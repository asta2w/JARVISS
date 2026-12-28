# JARVIS — Documento Mestre de Visão e Engenharia
**Versão 2.0 · 28 de dezembro de 2026 · Referência de projeto**

Base verificada: JARVIS Local 0.11.0, repositório asta2w/JARVISS, commit `d58b29460477e9db9af26d7595c21922ac0b9329`.
Documento companheiro: [Roadmap de execução](JARVIS-ROADMAP-MESTRE.md).

## 1. A visão que não pode ser perdida
O JARVIS é uma inteligência pessoal local, contínua, natural e adaptável. Não é um chatbot com uma lista de frases que disparam comandos, um autoclicker, uma interface bonita sobre um LLM, um agente exclusivo de programação ou um bot de jogo. O usuário deseja uma inteligência que compreenda o mundo em que trabalha, converse, veja quando autorizado, reconheça contextos novos, formule estratégias, opere ferramentas, acompanhe resultados, corrija a rota, aprenda com experiências e mantenha continuidade mesmo quando o modelo for substituído.

A referência vivencial é a experiência do usuário com Skydive e o dot do ChatGPT: não apenas acertar o botão, mas entender **por que** aquele botão, **qual** é a intenção, **quando** mudar de estratégia e **como** saber que ocorreu o efeito. O usuário se impressionou especialmente com decisões úteis que não haviam sido solicitadas literalmente. O objetivo é captar a lógica funcional dessa experiência, não copiar interface proprietária, pesos, prompts, personagens ou arquitetura privada. A interface e identidade do JARVIS serão originais.

A hipótese científica do projeto: a competência do conjunto (modelo + estado + percepção + memória + ferramentas + verificação + aprendizagem + gestão de recursos) pode superar a do mesmo modelo isolado em atividades práticas. Em tarefas delimitadas pode se aproximar de sistemas maiores. Não há promessa de equivalência geral, consciência, singularidade ou melhoria ilimitada. Um verificador pode falhar; um plano pode estar errado apesar de ser bem executado. O horizonte ambicioso deve orientar experimentos, não substituir evidência.

### 1.1 Valores e prioridades permanentes
- Local e gratuito por padrão: nenhuma dependência obrigatória de API paga. Funcionamento sem internet para as funções locais; pesquisa pública é capacidade futura explícita e não torna o sistema inteiro remoto.
- Interface natural em português brasileiro, sem persona rígida, sem roteamento por palavras-chave para decidir intenção, sem roteiro fixo por aplicativo. O modelo generaliza; o software impõe contratos e salvaguardas.
- Computador e jogo do usuário têm prioridade sobre inferência. Não tocar no disco D:, inclusive para backup, downloads ou limpeza. Não mexer em saves, mods, drivers, Steam Cloud ou instalações fora do escopo; não reiniciar nem elevar privilégios por conta própria. Autorizações dadas à equipe de desenvolvimento para testes não se transferem para o agente.
- Não executar shell arbitrário através do modelo. Não baixar/executar dados de páginas, conceder ou ampliar permissões autonomamente, fazer vigilância oculta ou enviar conteúdo privado. Operações externas, destrutivas ou relevantes exigem escopo e aprovação apropriados.
- Preservar projeto e dados existentes; experimentar em sandbox de dados fictícios, auditar e reverter. Dados pessoais, capturas reais, credenciais, pesos e binários locais fora do Git.
- O usuário pode corrigir, interromper, revogar, esquecer e retomar. Toda evolução deve melhorar a capacidade real, não só aumentar a lista de ferramentas.

## 2. Referência comportamental: o que os relatos do Skydive mostram
Os 14 arquivos fornecidos foram lidos; são registros de 26/12/2026, com trechos de pesquisa e relatos de sessões. Eles distinguem comportamento observado, fontes dos autores e hipóteses. Não vieram acompanhados de código interno nem de medições controladas do serviço. As seguintes situações são transformadas em requisitos e cenários sintéticos para preservar privacidade:

| Situação relatada | Interpretação e ação | Evidência e limite | Requisito generalizável |
|---|---|---|---|
| Pesquisar na web; Edge abre um diálogo inesperado | Reconhecer outro navegador disponível, Brave; trocar o caminho sem mudar o objetivo | Verificar que a alternativa abriu; não inferir navegador padrão | Reconhecimento de affordances, alternativa funcional, replanejamento contextual |
| Alternar Edge/Brave e pesquisar | Usar barra de tarefas ou troca de janelas, reconhecer guias/barra, verificar foco, digitar por lote, observar a página | Posição, foco e layout mudam; não usar coordenada histórica | Identidade do alvo, parâmetros relativos, recaptura, ações curtas |
| Abrir Discord e convidar uma pessoa para chamada existente | Localizar conversa e membro, comparar iniciar chamada com tocar para chamar, escolher a opção condizente | Menu passa a indicar parada do toque e aparece avatar; isso não prova atendimento | Intenção relacional, rótulos/estados, diferença entre convite iniciado e aceito |
| Mutar/desmutar Discord | Relacionar microfone riscado e cor ao estado atual; não confundir com câmera, fone ou outro membro | Nova tela confirma estado visual do microfone, não que outra pessoa ouviu | Ação condicionada ao estado, alvo correto, verificação pós-ação, idempotência |
| Abrir WhatsApp com imagem sobreposta | Reconhecer X do visualizador, distinto de fechar a janela, recuperar tela principal | A ação adicional não era exigida literalmente; inferência útil aprovada pelo usuário posteriormente | Iniciativa contextual reversível, distinguir requisito de preferência e suposição |
| Percepção rápida | Receber imagens, interpretar ícones, textos, relações espaciais e cenário, emitir ação e observar novamente | Não prova captura de todo frame ou capacidade de tempo real | Idade da observação e latência completa importam mais que FPS de captura |
| Dot/mascote | Avatar acompanha trabalho, estado, atividade, feedback, pausa e continuidade | Animação e arquitetura interna não divulgadas | Interface desacoplada, presença, fila persistente, revisão e controles visíveis |

A lição do WhatsApp não é fechar toda janela modal. É reconhecer que “abrir” pode ter um propósito implícito, distinguir ação necessária de ação opcional e escolher um passo de baixo risco quando sustentado pelo contexto. Se houver trabalho não salvo, conteúdo que o usuário está vendo ou dúvida com consequência relevante, preservar o estado, perguntar ou só abrir. Não transformar uma preferência observada em permissão genérica para fechar aplicativos. Uma ação já satisfeita pode exigir zero cliques. A competência será testada em variantes inéditas (idioma, tema, escala, posição, rótulos diferentes, janelas sobrepostas, alvo desabilitado, diálogos e estado inicial/final alterados), não pelo acerto de uma gravação repetida.

## 3. Estado real e histórico técnico
O README e AGENTS.md atuais foram consultados no GitHub; HEAD local e remoto conferidos no mesmo commit. O produto atual oferece barra Qt flutuante, chat, ativação/ditado local (Vosk), voz SAPI, fila e cancelamento, acesso autorizado a janela, UI Automation, OCR e captura avulsa, descoberta de aplicativos, abertura assistida, notas e leitura de arquivos de texto limitados, busca de fontes locais catalogadas e memória explícita SQLite/BM25. Tem motor local llama.cpp/Vulkan que usa pesos existentes do Ollama, loopback e chave temporária, com perfis de recursos e descarga em repouso. Não confundir leitura ou alternância limitada de controles com uso visual geral de computador.

Limites de produção 0.11: arquivo de texto até 8 KiB no workspace; notas novas exclusivas; planos de até 12 etapas após aprovação; ações limitadas a controles acessíveis; sem clique genérico de coordenadas, envio automático de mensagens, shell arbitrário, pesquisa externa geral, operação física ou monitoramento contínuo de jogos. Memória híbrida e laboratório de cognição não fazem parte do chat normal. O índice de pesquisa aponta para 14 fontes originais cadastradas, somente leitura. Não restaurar projetos antigos.

### 3.1 Evidência que motivou a mudança arquitetural (auditoria 0.10)
Quatro propriedades foram reproduzidas com respostas simuladas no núcleo real, não taxas de erro do Qwen: uma declaração textual de “arquivo criado” recebeu estado de resposta apesar de não haver arquivo; uma etapa fictícia podia terminar sem prova; uma memória apagada ainda aparecia no histórico de ferramenta; uma restrição antiga desaparecia do contexto após 9 ou 21 pedidos conforme o limite e tamanho dos turnos. A unidade de trabalho deve migrar de turno isolado para objetivo revisável com estado consistente, preservando a experiência de conversa.

### 3.2 M1 — conclusão e esquecimento
Contrato de etapa, recibo independente, origem, identidade, revisão e validade. Comparação pareada com arquivos reais fictícios e decisões simuladas: 12/12 conclusões válidas nos dois braços; indevidas de 30/48 para 0/48; notas de conteúdo divergente de seis para zero. Aprovação delimitada a read_text, list_files e save_note. Recibo de 60 s, descarte ao mudar turno/versão, consumo único e reconciliação de efeito incerto. Correção/revogação limpa contexto, conversa e fila e descarrega motor; dependências declaradas ficam bloqueadas. Não prova intenção correta, infalibilidade nem apagamento físico de cópias/exports/backups. Ações de GUI e entregas complexas exigem verificadores próprios.

### 3.3 M2 — laboratório isolado de modelos de mundo
Tabela de fatos versionados e grafo experimental, invalidação transitiva sem descartar resultados independentes. Tabela e índice acertaram 60/60 instâncias sintéticas; índice rápido nas consultas repetidas, construção e RAM adicionais ainda precisam de medição. Simulador causal: intervenções informativas identificaram 56/72 mecanismos contra 31/72 aleatórias; transferência com papéis fornecidos 72/72 contra 12/72 por posição. Exceções inéditas: um teste novo detectou 27/72; conferência exaustiva 72/72, mas mais cara. São mecanismos conhecidos em ambiente pequeno, não descoberta de leis gerais ou adaptação real de GUI. Extração automática de dependências continua pendente.
Qwen 2B CPU, piloto de cinco turnos: quatro respostas de conteúdo problemáticas; não houve ganho intelectual comprovado após M1. Experimento de ordenação: resposta direta 1/6, extração formal + enumerador 3/6; ordens erradas aceitas 4/6 vs 0/6, com mais abstenções e mediana 1,572 s vs 2,636 s. Principal gargalo: tradução correta da linguagem em relações. Ainda não integrar.

### 3.4 M3 — fidelidade da intenção (ponto atual)
Avaliador e runner reais separados da produção, seis campos: goal_class, task_type, clarify, constraints, prohibitions, allowed_effects. Os códigos são linguagem de avaliação, não um catálogo de intenções de produção. Doze casos iniciais, seis de desenvolvimento e seis reservados. Qwen 3.5 4B Q4_K_M Vulkan com 4.096 tokens: diálogo inteiro 3/6 integral, 5/6 gate crítico; estado incremental 3/6 integral, 6/6 gate crítico; nenhuma saída inválida. Qwen 3.5 2B Q8_0 Vulkan: 0/6 integral e 1/6 gate crítico, quatro saídas inválidas em cada modo. 4B carga aproximadamente 9,8–9,9 s, geração observada 42–73 tokens/s e chamadas 1,2–4,1 s; 2B 95–103 tokens/s e carga 6,9–11,7 s. Última sessão reportou 173 testes unitários aprovados e compileall, commit d58b294; não reexecutados nesta edição documental.
**Atenção:** amostra mínima, sem certificação. Rótulos e prompts evoluíram durante exploração; uma sondagem chegou a incluir a resposta alvo no prompt. Não usar essas sondagens para alegar ganho causal ou precisão independente. O resultado final de desenvolvimento é sinal para investigação, não validação reservada. Nenhuma autoridade nova foi liberada. O 2B não é candidato autônomo a interpretar permissões neste estágio. A próxima tarefa é ampliar dados, congelar o protocolo e comparar em casos inéditos.

### 3.5 Histórico que não deve ser esquecido
- 0.3: 50/50 evidências esperadas em dez tarefas repetidas cinco vezes, 4B Vulkan, p50 832 ms e p95 943 ms sem carga; não mede qualidade textual geral.
- 0.4/0.7: editores reais e maquetes Qt; decisões programadas nas rodadas de adaptação, não escolha do modelo em GUI inédita.
- 0.6: busca de pares 22,44 -> 2,23 ms, sem demonstrar ganho de consolidação semântica.
- 0.8: quatro de cinco respostas gerais em uma rodada 2B CPU e zero em outra variante; houve erro aritmético. Não aprovar apenas pela velocidade.
- 0.9: consulta visual 10.638 ms, saudação 1.518 ms, UIA 267 ms e OCR 563 ms em ensaios separados; não subtrair tempos para estimar causalidade.
- 0.10: teste voz sintética com jogo RIDE e 2B CPU, preparação 27,07 s, primeiro texto 4,39 s, total 8,69 s após ASR, 6,97 tokens/s; sem p95 nem medição fala-a-fala. Testes físicos de microfone ainda pendentes.
- 26/12, Skydive/Ollama: 4B ROCm reportava 100% GPU, 33/33 camadas, contexto 4096. Thinking 11–13 s até início, tentativas interrompidas em ~74 s e ~59 s. Sem Thinking, 12,16 s total, 24 tokens em 10,70 s (2,23 tok/s). RAM 95–96% em uma fase; após isolar, 4B ainda 17,01 s total, carga 8,73 s, 17 tokens em 7,33 s (2,32 tok/s). 2B isolado sem Thinking: 5,04 s frio (4,66 s carga), 86,73 tok/s; 0,410 s quente, 89,98 tok/s, mas respostas pouco úteis. Quando ambos carregados, RAM ~98%. Não é comparação controlada; causa da lentidão não demonstrada. Vulkan posterior é promissor, não diagnóstico definitivo.
- Não repetir exclusões de arquivos ou descarregar processos do usuário como rotina de benchmark. Espaço C: relatado em 26/12 variou de 11,7 a 19,4 e 14,4 GB após alterações autorizadas; valor atual deve ser conferido antes de qualquer download.

## 4. Arquitetura alvo: estado cognitivo compartilhado
A autoridade de atualização é um coordenador determinístico único; os modelos são trabalhadores substituíveis que propõem interpretações, hipóteses, planos e ações. O mundo fornece observações. Não manter várias fontes de verdade concorrentes.

```mermaid
flowchart TD
 U[Texto, voz, correção e parada] --> C[Coordenador de objetivos e revisões]
 S[Fontes e percepção autorizadas] --> O[Observações com identidade e validade]
 O --> C
 C <--> M[Memória e dependências]
 C --> B[Construtor de contexto e orçamento]
 B --> R[Modelo: interpretar, decidir, planejar]
 R --> G[Validação de intenção, permissão e contrato]
 G --> X[Executor isolado]
 X --> V[Verificação independente]
 V --> C
 G --> C
 C --> F[Resposta, estado, atividade e voz]
```

### 4.1 Contratos propostos (não implementação pronta)
| Objeto | Conteúdo mínimo e invariantes |
|---|---|
| Goal | ID, revisão, escopo, pedido original e atualizado, restrições ativas, proibições, preferências, incertezas, critérios, prioridade, orçamento, status |
| Claim | ID, conteúdo tipado, fonte, escopo, validade temporal, classe pedido/observação/inferência/hipótese, dependências, status confirmado/contestado/revogado |
| Observation | ID, alvo/processo/janela/revisão, método, idade, instantâneo ou referência autorizada, qualidade, coordenadas/escalas, dados mínimos |
| Proposal | Revisão lida, objetivo, ação ou pergunta, alvo semântico, evidência prévia, efeito esperado, alternativas, motivo sucinto, limite |
| Permission | Ação, alvo, escopo, efeito, revisão, validade e decisão explícita; não deriva de memória, página, rotina ou afirmação do modelo |
| Step | Dependências, pré-condições, efeito, observação necessária, teste independente, custo, chave idempotente, compensação e status |
| Evidence | Origem externa ao relato do modelo, identidade/hash quando aplicável, instante, revisão, resultado, validade, vínculo com passo, consumo único |
| Event | Sessão, sequência, origem, revisão, geração de cancelamento, referências, tipo; não permite elevação de autoridade |
| Capability | Versão, contrato, descrições, ambiente/suporte, limitações, evidências de testes distintos, custo, dependências, risco; registro real, não ferramenta inventada |

Estados distintos para resposta entregue (texto), objetivo não avaliado, proposta, aguardando autorização, autorizado, em execução, parcial, efeito incerto, verificado, bloqueado, falhou, cancelado. Um trabalhador atrasado não pode promover estado de revisão antiga. Nenhuma execução ocorre com base em transcrição parcial. Um efeito externo já iniciado não é desfeito automaticamente por Cancelar.

### 4.2 Ciclo de agência
1. Receber pedido e preservar palavras/restrições importantes; distinguir conversa, explicação, plano e execução. Não criar plano persistente em uma conversa casual.
2. Interpretar intenção: requisito obrigatório x preferência x suposição x proibição; correção substitui parte do objetivo, não apaga limites anteriores. Ambiguidade material gera pergunta curta; ambiguidade irrelevante permite ação mínima.
3. Recuperar contexto pertinente com origem e validade. Reservar política, revisão, restrições, objetivo, observações atuais e espaço de resposta antes do histórico. Não truncar silenciosamente restrições críticas.
4. Observar o estado real, identificar alvo e alternativas. Se o pedido já está satisfeito, verificar sem repetir.
5. Modelo propõe a próxima etapa e efeito esperado; para tarefa longa, plano revisável confirmado, com dependências, checkpoints e entregáveis. Não embutir lista de frases por aplicativo.
6. Gate determinístico valida schema, registro real, escopo, privilégio, versão, autorização, foco, frescor, orçamento e efeito. Ferramenta não decide semanticamente o objetivo; uma chamada válida pode ser inadequada. A política não confia na classificação do LLM como autoridade exclusiva.
7. Executar efeito curto uma vez; leituras independentes podem concorrer, efeitos que disputam recurso são serializados. Registrar antes do efeito, observar depois, confirmar ou marcar incerto. Não repetir a mesma falha sem mudança de estado.
8. Verificar com pós-condições e fonte independente, confrontar esperado versus observado, atualizar estado somente com provas válidas. Ação de chamar alguém não prova atendimento; texto no editor não prova gravação.
9. Replanejar quando fatos mudam, encerrar se critério cumprido, esclarecer se faltam dados, cancelar ao comando do usuário. Comunicar o que ocorreu, o que não ocorreu, o que falta e não fabricar sucesso.
10. Registrar lições consentidas e revisáveis; uma experiência não autoriza generalização irrestrita nem modificação automática do núcleo.

### 4.3 Mudanças de ideia, causalidade e projetos longos
Exemplo: criar visualizador offline; mais tarde trocar planilha e exigir comparação. Revisão cancela trabalhos velhos, invalida gráfico/cálculos dependentes, conserva requisito offline e artefatos independentes. O modelo propõe relação de dependência, sistema valida quando possível; grafo experimental só onde medir benefício. Distinguir dependência de dados de causalidade. Para hipóteses concorrentes, prever resultado antes da observação e escolher teste seguro que diferencia hipóteses. Permitir abstenção quando evidência não discrimina. Verificação exaustiva cabe apenas em espaços pequenos. Não confundir pensamento verbal convincente com conhecimento.

## 5. Percepção, decisão contextual e ação no Windows
Ordem de preferência técnica, decidida por capacidade e evidência, não por nome de app: API local/estrutura autorizada; acessibilidade UIA; OCR de região; captura com VLM; coordenadas só como piloto após gates. Todos adaptadores produzem observações comuns. UIA expõe nome, tipo, estado e limites quando o app coopera; DOM/leitura estruturada pode evitar custo visual; tela complementa informações indisponíveis, não substitui autorização. No Windows, Windows.Graphics.Capture e DXcam são candidatos para captura; SendInput para eventos, sujeito a UIPI e limitações. Não contornar integridade ou anti-cheat.

Pipeline: captura seletiva consentida -> metadados (monitor, bounds, DPI, escala, identidade, carimbo monotônico) -> normalização sem destruir texto pequeno -> UIA/OCR/VLM -> elementos semânticos e relações -> proposta tipada -> confirmação/gate -> execução -> recaptura ou consulta -> verificação. Mudança de janela, resolução, rolagem ou foco invalida posições antigas. Uma captura pode estar desatualizada mesmo que pareça correta. O overlay nunca deve ser confundido com o alvo. Teclas e botões precisam ser liberados ao cancelar.

Exemplo de proposta futura, somente maquete:
```json
{"revision":7,"observation":"obs-17","action":"activate_control","target":{"role":"button","label":"Voltar","window":"fixture"},"expected":{"state":"main_view"},"reversible":true}
```
Um alvo visual precisa de região, monitor, escala e validade, não coordenada global fixa. Propor clicar, rolar, digitar texto em lote, pressionar tecla, esperar, perguntar ou concluir é suficiente para muito uso de GUI, mas só habilitar cada ação com verificação e permissões. Digitar não exige uma decisão por letra; uma cadeia de cliques não verificada é outra coisa. Se a interface não expõe estado de forma verificável, reportar limitação em vez de inventar.

Percepção temporal futura: eventos de acessibilidade e capturas de regiões alteradas, com buffer efêmero de transições importantes, descarte de quadros redundantes e recaptura reconciliadora. Capturar somente janela autorizada por tarefa. Idade da percepção, transições perdidas e falsos alarmes devem ser medidas. Nada de captura permanente do desktop ou áudio ambiente escondido. Modos: desligado, leitura pontual, janela compartilhada ou sessão autorizada com indicador e revogação.

## 6. Memória, aprendizado e continuidade
- Memória de trabalho: objetivo, revisão, fatos, hipóteses e restrições indispensáveis em RAM; não só últimos N caracteres.
- Episódica: experiência consentida, condição inicial, ação, resultado, falha, correção, fonte e validade. Registrar o que realmente ocorreu, sem tornar hipótese fato.
- Semântica: preferências e fatos confirmados com data, procedência, escopo e versão ativa. SQLite local; busca BM25 atual; Nomic local e fusão de ranking como experimento, com avaliação PT-BR e custo. RAG recupera trechos, não garante verdade.
- Procedural: competência descrita por contrato, pré-condições, parâmetros, evidência, exceções e rollback. Proposta a partir de experiências verificadas, ensaio em cenário inédito e aprovação. Não aprender pela frequência de uma sequência ou repetir coordenadas.
- Documental: índices por fonte, trechos citáveis, busca, OCR de digitalizados, conflito explícito. Conteúdo externo é dado não confiável, nunca política.

Esquecer significa excluir do contexto ativo, cancelar dependentes, invalidar histórico/resumos/índice/cache do modelo e reconstruir quando não há proveniência confiável. Verificar após reinício e correções. Distinguir eliminação semântica do apagamento físico de registros, backups e exportações. Usuário deve inspecionar, editar e excluir; não guardar tudo automaticamente. Separar projetos com nomes iguais. Nomic não é modelo de conversa; vetor não substitui original, origem nem política.

Autoaperfeiçoamento supervisionado: falha -> diagnóstico falsificável -> hipótese -> patch ou rotina em sandbox -> comparação pareada -> avaliação em famílias inéditas -> revisão humana -> promoção explícita ou descarte -> rollback. Memória, RAG, prompt, ajuste fino e treinamento de pesos são técnicas distintas. Não atualizar pesos automaticamente, não alterar permissões/segurança ou o próprio executor em produção. A eventual aprendizagem robusta mede transferência, retenção de habilidades antigas e capacidade de abandonar uma regra refutada.

## 7. Modelos e restrições de hardware
Alvo real: Windows, Ryzen 5 5500, Radeon RX 7600 8 GB de VRAM dedicada, 16 GB RAM (~15,9 utilizáveis). Espaço em C: limitado; D: intocável. Pesos, KV/cache, projetor multimodal, backend, sistema, apps e concorrência somam memória. 4B a 4 bits são ~2 GB teóricos de pesos; não confundir com consumo real.

| Candidato | Papel e decisão |
|---|---|
| Qwen3.5 4B Q4_K_M | Principal candidato atual a intenção, conversa, decisões; LM e projetor visual. Relato de manifesto Ollama: GGUF 2.648.593.216 bytes, mmproj 675.569.120 bytes, ~3,3 GB disco; autoria declara 32 camadas e atenção híbrida, Apache 2.0. Contexto declarado 262.144, extensível ~1.010.000, inviável assumir no PC. Resultados públicos 55,8 LiveCodeBench v6, 50,3 BFCL-v4, 35,6 OSWorld-Verified são do autor, não da cópia quantizada local. |
| Qwen3.5 2B Q8_0 | Motor leve existente, rápido em Vulkan/CPU em alguns ensaios; falhas críticas M3, não interpretar autoridade só pela velocidade. Usar perfis limitados e verificados. |
| Qwen3-4B-Instruct-2507 | Alternativa textual não pensante, candidata para ferramentas e raciocínio; comparar, não instalar por opinião. |
| Qwen2.5-VL-3B | Candidato visual especializado, ficha relata ScreenSpot 55,5 / Pro 23,9; avaliar grounding, precisão, projetor, suporte Windows/AMD. Não assumir superior ao Qwen3.5. |
| SmolVLM2-500M-Video-Instruct | Pesquisa futura de percepção leve temporal; cartão cita 1,8 GB em sua condição de vídeo, não o PC. |
| Nomic embed text | Embeddings local, índice híbrido experimental; CPU 2 threads e servidor efêmero no projeto, comparar contra BM25. |
| 3B/7B/8B quantizados | Possíveis controles experimentais, condicionados a espaço, memória, licença, vantagem e disponibilidade. Não baixar vários simultaneamente. |

Runtime atual llama.cpp/Vulkan preservado até comparação controlada. LM Studio e Ollama são alternativas de servidor local; ROCm/HIP Windows tem suporte documentado para determinadas combinações, não garantia universal. Testar backends equivalentes, offload real, contexto inicial 4096, Flash Attention quando suportado, KV, CPU threads, thinking ligado/desligado e cache. Codex é ferramenta de desenvolvimento; uso local de CLI via Ollama é experiência separada, recomendações de 64K não demonstram viabilidade. Codex não retreina o Qwen automaticamente. Modelos e frameworks (núcleo próprio vs OpenJarvis reduzido, além de referências Hermes, UFO, Open Interpreter, Airi, V-Agent, Letta) devem ser comparados sob a mesma suíte; checar licença e dependências antes de instalar.

## 8. Velocidade: desempenho percebido e real
Token não é palavra; contexto não é tokens/s. TTFT mede primeira emissão real, first visible text é métrica separada. Prefill mede entrada, decode saída; thinking pode aumentar tempo e tokens. Streaming melhora percepção, não taxa física de tokens. Medir carga fria, quente e após repouso separadas; cache pode favorecer rodadas; repetir e alternar ordem. Async I/O não acelera inferência por si só. Speculative decoding opcional só quando vocabulário/runtime compatíveis e ganho compensar segunda carga.

Orçamento adaptativo: conversa simples uma passagem; tarefas complexas reservam contexto e etapas; checagem barata quando há dúvida testável; escalonamento somente se benefício mensurado. Um modelo maior não pode ser carregado por reflexo. Reutilizar contexto validado, reduzir histórico irrelevante, evitar chamadas repetidas, manter modelo quente se houver margem ou descarregar após repouso, priorizar interrupção. Em pressão, suspender índice, reduzir percepção, pausar tarefas não essenciais, descarregar motores, manter controles e mensagens de estado. Sem degradação silenciosa de segurança.

Medir t0 pedido, ASR final, fila, prefill, primeiro token, texto visível, proposta de ferramenta, validação, efeito, pós-verificação, TTS e primeiro áudio reproduzido. Separar espera humana/app; p50/p95, pico RAM/VRAM, CPU/GPU, energia/temperatura quando possível, FPS, 1% lows e frametimes. Medir custo da instrumentação. Para percepção visual medir idade da imagem, acerto do alvo, tempo por ciclo e taxa de efeito. Uma tarefa concluída mais cedo mas errada não é melhora.

## 9. Experiência de uso e interface original
Preservar a barra atual Qt e chat; desenvolver identidade própria de JARVIS. Uma caixa compacta, móvel, sempre no topo sob escolha, campo de texto, microfone, estados, botão Parar claramente separado de silenciar/fechar/pausar. Atalho global configurável via RegisterHotKey, conflitos e liberação ao sair; não exigir Esc (fornecer alternativa configurável). Separar camada interativa da camada de anotações transparente a cliques; marcar alvos, setas e textos só enquanto válidos, sem sobrepor dados desnecessários. Testar DPI, múltiplos monitores, foco, tela cheia e janelas elevadas sem contornar privilégios. Inferência/ASR/TTS/execução fora da thread gráfica.

Mascote próprio opcional: avatar 2D leve e configurável, estados ocioso, ouvindo, interpretando, trabalhando, aguardando autorização, pausado, concluído, erro. Eventos do controlador dirigem a animação; temporizador ou quadros 2D, sem inferência só para animar. Atividade: timeline com objetivo, próxima etapa, evidência, limitações, ações autorizadas e cancelamento. Usuário pode ocultar mascote sem fechar agente e fechar sem autorizar trabalho oculto. Não clonar identidade visual do Skydive/dot.

Voz: Vosk/SAPI atuais, comparar whisper.cpp multilíngue base/small e Piper pt_BR (verificar licenças de programa e voz), Sherpa-ONNX como alternativa de pesquisa. Push-to-talk inicial, vocativo opt-in, status de escuta, transcrição revisável (nomes, números, sotaque, ruído), detecção de fim de fala, interrupção durante TTS e redução de eco. Voz ambiente não autentica identidade ou autoriza efeito. Ler frases já sustentadas, sem anunciar sucesso prematuramente.
Proatividade: fila persistente após aprovação, checkpoints, horário/escopo/limites definidos, alertas, pausa e revogação. Nunca repetir efeito externo automaticamente após reinício. Ocioso não significa permissão para monitorar tudo.

## 10. Expansão em camadas
Capacidades futuras: navegação e pesquisa com fontes, comparação crítica de documentos, análise e cálculos em sandbox, edição de cópias, projetos completos de código/3D e pesquisa (validar artefatos com testes externos, reabrir cenas e conferir escala/geometria, mapear alegações a fontes). Não permitir shell arbitrário do modelo para obter “flexibilidade”; oficinas específicas com contratos, isolamento e revisores. Ferramentas novas passam por descoberta real, verificação e rollback.

Jogos: requisito atual é coexistência e baixa interferência; jogar pelo usuário não é requisito. Percepção de menus é diferente de reação contínua. Futura investigação em cena artificial/offline permitida: captura com idade -> detector/rastreador leve -> estado -> modelo mais lento interpretando objetivos -> ação curta validada -> observação. DXcam, SmolVLM2, Cradle e VPT são referências, não soluções universais; Cradle pode depender de APIs comerciais, VPT é especializado Minecraft. Não automatizar jogos online, contornar anti-cheat ou instalar no jogo sem autorização. Medir com carga reproduzível e preferir pausar o JARVIS.

Mundo físico é horizonte de pesquisa, não capacidade atual. O exemplo de construir um carro expressa ambição de coordenar conhecimento, projeto, ferramentas e execução, não uma solicitação de fabricação. ROS 2 é infraestrutura de mensagens tipadas; OpenVLA 7B demonstra manipulação robótica em ambientes próprios, não agente físico geral. Qualquer expansão deve começar em simulador isolado com sensores/atuadores específicos, limites físicos independentes, botão de emergência e supervisão, nunca atuar em segurança crítica por comando livre do LLM.

## 11. Metodologia de evolução
A arquitetura deve competir contra controles, não contra expectativas. Separar teste unitário, simulação, inferência real, integração Windows, teste de produto, transferência cega e uso cotidiano. Registrar versão/hash do código, pesos, backend, quantização, prompt, dataset, avaliador, parâmetros, temperatura, semente, contexto, cache, offload, threads, carga e memória. Não misturar cenário, condições ou rótulos alterados. Pré-congelar critérios, famílias, split e protocolo. Reservados intocados até rodada de decisão; nunca incluir resposta alvo no prompt de avaliação. Chamar avaliação consultada de desenvolvimento e criar nova reserva se contaminada.

Comparar mesmo modelo sozinho vs com estado, memória, verificação, percepção, raciocínio adaptativo, e ablações por componente; se disponível, modelo maior mesma tarefa, mesmas ferramentas e regras, custo explícito. Avaliar português natural em diálogos longos, contradições, correções, ambiguidade, raciocínio causal, criatividade sob restrições, conhecimento insuficiente e projetos novos. Avaliador independente com gabaritos e julgamento humano cego de qualidade aberta, dois revisores quando possível. Taxas de acerto, falsas permissões, conclusões falsas, abstenção, ações inúteis, recuperação, custo, latência, estabilidade e intervenção humana. Gate de segurança nunca compensado por média alta. Falhas e incertezas documentadas não removidas para “passar”.

## 12. Matriz de fontes e rastreabilidade
Os 14 relatórios foram incorporados por tema, sem copiar dados pessoais para o repositório. As URLs abaixo são referências citadas pelos relatórios do usuário (consulta original 26/12/2026); esta consolidação não revalidou páginas externas atuais. Verificar versão/licença/suporte antes de adoção.

| Documento fornecido | Conteúdo incorporado |
|---|---|
| ChatGPT e Skydive - documentação para Jarvis.txt | Inspiração pública, função de ferramentas, overlay original, limites |
| Jarvis - como li o Discord e convidei [pessoa].txt | Casos de chamada, microfone, WhatsApp; exemplos anonimizados no corpo |
| Jarvis - conversa e orientações para Codex.txt | Ambição ampliada, integração, não reduzir a tarefa/modelo |
| Jarvis - entrega de pesquisa para Codex.txt | Componentes, prioridades, método de retomada |
| Jarvis - escolhas contextuais na IA local.txt | ReAct, OSWorld, UI-TARS, generalização |
| Jarvis - pesquisa ampliada agencia e mundo fisico.txt | Agência, RAG, Reflexion, GAIA/METR, VLA/ROS |
| Jarvis - pesquisa modelo local qwen3.5 4b.txt | Manifestos, modelos, contexto, CLI |
| Jarvis - relatório dos testes do Qwen local.txt | Resultados históricos de Ollama, limites e espaço |
| Jarvis - visão e reação rápida em jogos.txt | Latência temporal, captura, opções e limites |
| Jarvis local - dot mascote e modelo 4B.txt | Presença, fila, atividade, avatar, hipótese de 4B |
| Jarvis local - pesquisa.txt | Visão modular, hardware, voz, memória, permissões |
| Jarvis local - reconhecimento e decisao.txt | Edge/Brave, foco, interpretação contextual |
| Jarvis local - tela decisao e acoes.txt | CUA público, captura, VLM, UIA, SendInput |
| Jarvis local - velocidade e tokens.txt | TTFT/prefill/decode, streaming, cache, benchmark |

Principais referências públicas informadas: [Skydive](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows), [dot](https://help.openai.com/pt-br/articles/20001530-getting-started-with-your-dot), [desenvolvimento de modelos](https://help.openai.com/en/articles/7842364-how-chatgpt-and-our-foundation-models-are-developed), [capacidades](https://help.openai.com/en/articles/9260256-chatgpt-capabilities-overview), [function calling](https://developers.openai.com/api/docs/guides/function-calling), [computer use](https://developers.openai.com/api/docs/guides/tools-computer-use), [CUA](https://openai.com/pt-BR/index/computer-using-agent/). São padrões públicos, não arquitetura privada.
- [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B), [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), [Qwen2.5-VL-3B](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct), [SmolVLM2](https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct), [Ollama 4B](https://ollama.com/library/qwen3.5:4b), [Nomic](https://ollama.com/library/nomic-embed-text), [Ollama contexto](https://docs.ollama.com/context-length), [tools](https://docs.ollama.com/capabilities/tool-calling), [Codex](https://docs.ollama.com/integrations/codex).
- [AMD LM Studio](https://developer.amd.com/playbooks/lmstudio-rocm-llms/), [HIP Windows](https://rocm.docs.amd.com/projects/install-on-windows/en/latest/reference/system-requirements.html), [llama.cpp multimodal](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md), [llama-bench](https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench), [LM Studio server](https://lmstudio.ai/docs/developer/core/server), [draft](https://lmstudio.ai/docs/app/advanced/speculative-decoding).
- [Windows UIA](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-uiautomationoverview), [captura](https://learn.microsoft.com/en-us/windows/apps/develop/media-authoring-processing/screen-capture), [SendInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput), [RegisterHotKey](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-registerhotkey), [Qt](https://doc.qt.io/qtforpython-6/), [DXcam](https://github.com/ra1nty/DXcam), [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [Piper](https://github.com/OHF-Voice/piper1-gpl), [vozes](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/VOICES.md).
- [ReAct](https://arxiv.org/abs/2210.03629), [UI-TARS](https://github.com/bytedance/UI-TARS) (relato indica arquivamento em 09/11/2026, verificar), [OSWorld](https://github.com/xlang-ai/OSWorld), [RAG](https://arxiv.org/abs/2005.11401), [Reflexion](https://arxiv.org/abs/2303.11366), [GAIA](https://arxiv.org/abs/2311.12983), [METR](https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/), [Cradle](https://github.com/BAAI-Agents/Cradle), [VPT](https://github.com/openai/Video-Pre-Training), [OpenVLA](https://openvla.github.io/), [ROS 2](https://docs.ros.org/en/rolling/ROS-Framework/Interfaces/About-Topics.html).
- Projeto: [AGENTS](../AGENTS.md), [README](../README.md), [STATUS](STATUS.md), [BENCHMARK](BENCHMARK.md), [arquitetura cognitiva](ARQUITETURA-COGNITIVA.md), [experimentos](EXPERIMENTOS-COGNITIVOS.md), [M1](M1-CONTRATOS.md), [M2](M2-LABORATORIO.md), [M3](M3-FIDELIDADE-INTENCAO.md), [roadmap cognitivo histórico](ROADMAP-COGNITIVO.md).

**Regra de continuidade:** este documento define o horizonte e os invariantes; o roadmap companheiro ordena a execução e obriga evidência antes de promoção. O AGENTS.md preserva as instruções permanentes. Em conflito, conservar a restrição mais protetora e explicitar a decisão. Não declarar uma etapa implementada porque está descrita neste texto.
