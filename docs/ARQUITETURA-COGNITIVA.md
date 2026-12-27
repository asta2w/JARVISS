# JARVIS · proposta de arquitetura cognitiva integrada

**Decisão proposta para a base 0.10.0 · 0e07310.** Preservar o cliente e o executor. Mudar a unidade de trabalho de um turno de chat para um objetivo revisável, com evidências e critérios de conclusão. Testar primeiro em paralelo, sem autoridade para agir. Capacidade geral é uma direção de pesquisa. A base atual não demonstra inteligência geral.

[Pesquisa e alternativas](PESQUISA-COGNITIVA.md) · [Experimentos e migração](EXPERIMENTOS-COGNITIVOS.md) · [Sondas reproduzíveis](../benchmarks/cognitive_audit.py)

## O que muda para quem conversa

“Crie um visualizador dos meus dados, que funcione offline.” Depois de dez minutos, “na verdade preciso comparar duas versões, e aquela planilha não vale mais”. A segunda fala altera o projeto em andamento. O assistente preserva o requisito offline, invalida a planilha e cálculos dependentes, interrompe trabalho obsoleto, verifica quais testes continuam válidos e entrega um artefato testado. Só pergunta quando uma ambiguidade muda materialmente o resultado ou uma ação requer autoridade do usuário. Uma conversa exploratória sobre as ideias continua livre, sem criar um projeto persistente por conta própria.

O teste decisivo é conseguir mudar de ideia no meio, explicar a mudança, continuar sem repetir efeitos e demonstrar o que ficou pronto. O mesmo mecanismo deve servir para corrigir uma hipótese científica, revisar uma decisão de design e trocar de aplicativo.

## Auditoria do que existe

| Caminho da versão 0.10 | O que preservar | Limite observado |
|---|---|---|
| [Companion](../jarvis/companion.py), [Desktop](../jarvis/desktop.py), [Chat](../jarvis/chat.py) | Barra, fila, cancelamento, confirmação, métricas ocultas | Estado de escuta, fala e tarefa distribuído em flags da interface. O histórico é diferente do estado do plano. Digitar ou cancelar não equivale a revisar um objetivo já em execução. |
| [Wake](../jarvis/wake.py), [Listen](../jarvis/listen.py), [Voice](../jarvis/voice.py) | PCM local, Vosk incremental, vocativo e SAPI | A espera usa blocos de 100 ms e pausa de 600 ms. O turno seguinte usa 800 ms. A chamada exige transcrição final. Fala após o resultado, em novo processo, escuta alternada e sem cancelamento acústico de eco. |
| [Session](../jarvis/session.py), [Agent](../jarvis/core.py), [Engine](../jarvis/engine.py) | Um orquestrador, streaming, limites, recuperação e substituição do motor | Novo agente e registro por pedido. Histórico truncado por caracteres JSON. Até 7 passos na interface mais extensões de plano. Até 512 tokens por geração, temperatura zero, pensamento estendido desligado. Uma resposta textual pode encerrar o ciclo mesmo sem entregar o objetivo. |
| [Server](../jarvis/server.py), [Budget](../jarvis/budget.py) | Servidor local, seleção automática, monitor de pressão | A seleção acontece na partida. Com motor saudável, `start` retorna cedo. Imagem, janela, mais de 1.200 caracteres ou quatro turnos são sinais grosseiros de complexidade. O custo de trocar e a precisão esperada por tarefa não são estimados. |
| [Memory](../jarvis/memory.py), [Retrieval](../jarvis/retrieval.py), [Embeddings](../jarvis/embeddings.py) | SQLite, versão ativa, busca lexical, índice híbrido opcional | A busca depende de chamada. O histórico pode reintroduzir texto esquecido. O índice vetorial experimental tem limite de 64 registros e limiar provisório. Tipos de memória no banco não constituem recuperação episódica automática. |
| [Skills](../jarvis/skills.py), [Tools](../jarvis/tools.py) | Ferramentas tipadas, confirmação e descoberta do catálogo real | Busca por termos do catálogo e documentos locais. Descobrir uma descrição não cria um executor novo. Plano linear de até 12 etapas, duas revisões por pedido, versão otimista no banco. A regra de planejar tarefas grandes depende do modelo. |
| [Procedures](../jarvis/procedures.py), [Consolidation](../jarvis/consolidation.py), [Review](../jarvis/review.py) | Rotinas de 2–4 leituras distintas, ensaio, autorização, reversão | Recorrência de uma sequência não mede utilidade ou transferência. O antigo editor saiu da navegação. Faltam caminhos conversacionais equivalentes para revisar pares e aprovar rotinas. |
| [Perception](../jarvis/perception.py), [Windows](../jarvis/windows.py), [Pointer](../jarvis/pointer.py) | Identidade da janela, reobservação, controle verificado | O modo automático lê até 28 controles ou OCR. Mudanças comparam até quatro leituras a intervalos de 350 ms mais custo da leitura. Não há fluxo visual temporal. A navegação em RAM guarda pistas, sem causalidade comprovada. |
| [Diagnóstico](../benchmarks/diagnostics.py), [voz](../benchmarks/handsfree.py) | Dados locais sem texto de conversa | `answered` mede resposta. `first_delta` mede texto visível. O log para de crescer perto de 2 MB. Grupos históricos misturam versões e perfis. A validação sintética de horário verifica invocação e bytes de áudio, sem comparar a hora falada com o relógio. |

### Quatro verificações no núcleo real

[Dados brutos](../evidence/benchmarks/cognitive-audit-010.json) · `python -m benchmarks.cognitive_audit`. Motor simulado, banco SQLite em memória e entradas inventadas. Duas execuções iguais. São testes de propriedades do sistema. Não estimam a frequência de erros do Qwen.

1. Um gerador que responde “Arquivo criado” sem chamar ferramentas recebe `answered`. Nenhum arquivo foi criado. Separar a entrega de uma mensagem da comprovação de uma ação.
2. Uma nota vazia falha, mas “Tudo certo” encerra o plano fictício sem um resultado vinculado. Um histórico de conclusão assim não é base confiável para ensinar rotinas.
3. Após `search_memory` e exclusão simulada com autorização pelo caminho `revise_memory`, a busca devolveu zero registros. O marcador retornou ao próximo contexto pelo histórico da ferramenta. Desapareceu após limpar o histórico. Isso demonstra resíduo no contexto em RAM. Não foi medido o cache interno do servidor.
4. Com uma restrição inicial, respostas “OK” e mensagens de cerca de 500 caracteres, o marcador desapareceu do pedido 9 no limite de 4.500 caracteres e do pedido 21 no de 12.000. Esses números dependem do tamanho das mensagens. A falta de um lugar reservado para restrições independe deles.

## Arquitetura proposta

```mermaid
flowchart TD
    U[Conversa e interrupções] --> C
    V[Eventos visuais e de áudio] --> F[Filtro de escopo e diferenças]
    F --> C[Coordenador único de estado]
    C <--> M[Memória e índice de dependências]
    C --> S[Visão consistente do objetivo em uma revisão]
    S --> R[Roteamento e orçamento]
    R --> P[Resposta, hipóteses ou plano]
    P --> G[Verificador de evidência e autorização]
    G --> X[Executor isolado]
    X --> O[Observação independente]
    O --> C
    G --> C
    C --> T[Texto e voz]
```

**A integração está nas invariantes compartilhadas.** Apenas o coordenador confirma transições. Cada trabalhador recebe um recorte mínimo do mesmo estado e devolve uma proposta com a revisão lida. O modelo não é dono da verdade, da autorização ou do relógio. O executor não escolhe o objetivo. A telemetria observa o caminho sem poder alterar decisões.

| Objeto | Campos e regras mínimas |
|---|---|
| Objetivo | ID, revisão, pedido, restrições ativas, dúvidas, critérios de aceitação, prioridade, prazo, orçamento e escopo. Conversa efêmera por padrão. Persistência do plano após confirmação. |
| Afirmação | ID, conteúdo, origem, classe (pedido, observação, inferência, hipótese), validade, dependências, estado contestado ou revogado. Uma hipótese não vira fato por repetição. |
| Evidência | ID, alvo e versão, método, instante monotônico e relógio civil, resultado, validade e referência local autorizada. Guardar o mínimo. Evitar persistir conteúdo de tela ou fala. |
| Passo | Dependências, pré-condições, efeito esperado, teste independente, custo, chave de execução e compensação possível. Estados separados para proposto, autorizado, em curso, incerto, verificado, falhou e cancelado. |
| Evento | Sessão, objetivo, revisão, sequência, origem, geração de cancelamento, validade e referências. Conteúdo externo sempre tratado como dado. |
| Permissão | Autoridade concedida pelo usuário para ação, alvo, escopo, revisão e duração específicos. Expira se algum deles mudar. Sem herança por memória, resultados de busca ou rotinas. |

### Decisão e revisão

1. Incorporar a fala final ou texto. Resultados parciais podem antecipar leituras reversíveis dentro do escopo. Nenhum efeito parte de transcrição parcial. O modelo propõe se é conversa, revisão de intenção ou objetivo novo, sem tabela de frases por aplicativo.
2. Construir contexto por orçamento do tokenizador real. Reservar primeiro política, pedido atual, restrições, correções e espaço para resposta e ferramenta. Preencher o restante com evidências válidas, episódios e histórico recente. Se o indispensável exceder o limite, decompor a tarefa e informar a incerteza.
3. Para questão simples, responder em uma passagem. Para problema ambíguo, manter duas hipóteses com previsões diferentes e escolher a observação barata que as discrimina. Para raciocínio formal, traduzir premissas em restrições e testar também se a tradução preservou o pedido. Para discussão aberta, explicitar premissas, contraponto forte e o que mudaria a conclusão. Não exigir prova mecânica de gosto ou imaginação.
4. Só gastar outra inferência se houver uma dúvida identificável e um teste capaz de mudar a decisão. Sem evidência suficiente, qualificar a resposta ou pedir o dado decisivo. A confiança será calibrada por desempenho em tarefas independentes.
5. Executar leituras independentes em paralelo com limites. Serializar efeitos por recurso, revalidar revisão e alvo imediatamente antes do efeito. Registrar intenção antes de executar e verificar o mundo depois. Se houver queda entre os dois, marcar incerto e reconciliar. Não prometer execução exatamente uma vez em programas externos.
6. Ao receber correção, avançar a revisão, cancelar trabalho superado, invalidar descendentes e preservar provas independentes. Um resultado atrasado pode informar o que já aconteceu, mas não autoriza o próximo passo. Na retomada, conferir o estado real e perguntar apenas quando não for possível distinguir efeitos.
7. Emitir a resposta com estados separados para resposta produzida, tarefa verificada, parcial, incerta ou recusada. Falar trechos já sustentados. Impedir anúncio de sucesso durante a geração de uma chamada pendente.

### Memória e aprendizagem

Trabalho em RAM mantém decisões e hipóteses de uma sessão. Episódios consentidos preservam problema, tentativa, erro, correção e resultado. Memória semântica contém fatos com origem, escopo e validade. Rotinas armazenam pré-condições, parâmetros, evidências exigidas e limites. Indexar todas por objetivo e proveniência. Uma referência esquecida invalida resumos, histórico enviado, vetores, cache e propostas derivadas. Enquanto faltar rastreabilidade, reconstruir um contexto limpo e descartar o cache afetado. Não prometer apagamento físico de versões anteriores sem auditoria.

Para uma capacidade desconhecida, localizar documentação autorizada, comparar opções, formular contrato de entrada e saída, produzir um candidato isolado e testá-lo em material sintético. Promover apenas com benefício em exemplos inéditos, revisão, autorização e reversão. Para software, exigir testes externos à solução e reprodução limpa. Para 3D, reabrir a cena, verificar escala, geometria e renderizações em ângulos reservados. Para pesquisa, mapear alegações a fontes e registrar evidências contrárias. Esses ambientes de execução ainda precisam ser construídos.

### Percepção concorrente

- Ocioso, manter somente a ativação local habilitada e metadados mínimos. Durante objetivo visual autorizado, assinar eventos de acessibilidade e observar a janela permitida em fluxo. Se o recurso estiver ausente, voltar à observação sob demanda. Nunca ampliar silenciosamente para o desktop inteiro.
- Manter em RAM um último estado por alvo e uma fila separada de transições importantes. Descartar quadros redundantes, conservar erros breves, mudanças de foco e confirmações. Reconciliar por leitura periódica limitada. Eventos perdidos invalidam a certeza. Usar OCR em regiões alteradas e visão multimodal quando posição ou imagem forem necessárias.
- Executar áudio, percepção e verificação em trabalhadores canceláveis. Manter inicialmente uma fila de geração com prioridade para interrupção e diálogo. Interromper fala sintética ao detectar voz provável após remover eco, validar transcrição antes de alterar objetivo. Diarização não autentica a pessoa. Com áudio ambíguo, manter efeitos suspensos.
- Sob pressão, reduzir frequência visual, suspender indexação, descartar hipóteses especulativas e só então trocar o motor se o benefício superar a carga. Preservar cancelamento e validação de efeitos durante toda a degradação.

**Limite da proposta.** Coordenar melhor os modelos existentes pode recuperar contexto e evitar conclusões falsas. Não cria conhecimento ausente, competência geral ou compreensão audiovisual nativa por si só. Cada ganho precisa sobreviver aos testes de transferência e custo.
