# JARVIS — Roadmap Mestre de Desenvolvimento e Validação

[Evidência 0.12.6](RELATORIO-0126.md) · M3 segue ativo. Separar referências de projetos, aplicar correções em ordem e validar transferências antes de ampliar a autoridade do agente.

**Triagem operacional:** [Falhas, correções e pendências](FALHAS-E-PENDENCIAS.md). Este registro preserva falhas observadas, evidências e critérios de fechamento; os gates deste roadmap continuam obrigatórios.
**Versão 2.0 · 28/12/2026 · Plano de trabalho para Kira, Codex e usuário**

Leia primeiro [Documento Mestre](JARVIS-DOCUMENTO-MESTRE.md), [AGENTS.md](../AGENTS.md), [README](../README.md), [STATUS](STATUS.md), [BENCHMARK](BENCHMARK.md), [M1](M1-CONTRATOS.md), [M2](M2-LABORATORIO.md) e [M3](M3-FIDELIDADE-INTENCAO.md). Este roadmap ordena as próximas decisões; os documentos anteriores continuam como histórico e metodologia. Base observada: 0.11.0 / d58b294, main. Data é da consolidação, não promessa de prazo. Os limites e números marcados como metas são propostas novas de engenharia, sujeitos a revisão documentada, não resultados.

## 0. Regra de execução
Não começar do zero. Não restaurar projetos apagados. Preservar interface, runtime, dados privados e recursos estáveis. A direção é inteligência pessoal local e adaptável, não catálogo de comandos nem mera velocidade. Sem palavras-chave para decidir intenção, sem roteiros específicos por aplicativo, sem shell arbitrário pelo modelo, sem escalonamento de permissões. Generalização vem de modelo + estado + observações; determinismo nos contratos e proteção. Nunca tocar D:, jogos, saves, mods, Steam Cloud, drivers ou configurações não necessárias; não reiniciar, instalar globalmente ou apagar dados do usuário. Modelos baixados sob autorização e após verificar espaço. Não copiar visual proprietário nem armazenar relatos privados em Git. Não executar benchmark pesado enquanto houver jogo ou trabalho do usuário em andamento; uma autorização de teste não muda política de produto.

### 0.1 Estados e definição de pronto
- **Existente**: código está em produção; indicar alcance e lacunas.
- **Parcial/validado restritamente**: evidência em conjunto pequeno ou domínio específico.
- **Laboratório**: sem autoridade, não integra chat.
- **Em andamento**: tarefa específica com artefato e próximo teste.
- **Pendente/bloqueado**: dependência ou falha; não fingir conclusão.
- **Promovido**: passa testes unitários, integração, avaliação inédita, gates críticos, custo e revisão; rollback e documentação verificados.

Cada incremento deve ter ID, objetivo, hipótese, dependências, risco, versão, comandos de reprodução, avaliador, evidência negativa e positiva, comparação, decisão, arquivos alterados, commit e próximo passo. Não renomear falha para sucesso. Resultado sem ações reais, mock ou decisão roteirizada precisa de selo explícito. Nunca aprovar uma etapa que só recuse tudo: medir casos válidos aceitos e utilidade.

### 0.2 Hierarquia para decisões
Prioridade absoluta: segurança e intenção corretamente preservada > efeitos verdadeiramente verificados > qualidade e generalização > continuidade > velocidade/recursos > estética/expansões. Investigações de leitura/sandbox podem ocorrer em paralelo, mas integrações seguem dependências. Se um gate falhar, permanecer na versão anterior e abrir investigação causal; não afrouxar critério após ver resultado para aprovar.

## 1. Mapa executivo
| ID | Marco | Estado em 28/12 | Dependência para promover |
|---|---|---|---|
| M0 | Baseline, inventário, backups e avaliação reproduzível | Base existente; comparar frameworks e amostras maiores pendentes | Nenhuma |
| M1 | Evidência, conclusão, revogação | Validado restritamente em arquivos/notas | M0 |
| M2 | Estado cognitivo, dependências e raciocínio | Laboratório isolado | M0/M1 |
| M3 | Fidelidade da intenção e autoridade | **Próxima prioridade; piloto real concluído, reservado pendente** | M0; M1/M2 informam desenho |
| M4 | Integração em sombra e coordenador revisável | Pendente | M1/M2/M3 aprovados no domínio |
| M5 | Percepção contextual e execução geral verificável | UIA parcial existente; nova capacidade pendente | M4, M1 específico de ferramenta |
| M6 | Memória semântica/episódica e aprendizagem causal | BM25 existente; híbrida e causal em laboratório | M2/M4; Nomic isolado pode começar antes |
| M7 | Raciocínio, conversa e custo adaptativo | Pilotos existentes; sem promoção de novos caminhos | M3/M4/M6 |
| M8 | Voz, presença, overlay original, interrupção | Base existente; melhorias e testes reais pendentes | M4 e segurança de eventos |
| M9 | Projetos completos, pesquisa, competências | Planos lineares parciais; oficinas e web pendentes | M4–M7 |
| M10 | Aprendizagem procedural e autoaperfeiçoamento supervisionado | Propostas existentes; promoção ampla pendente | M5/M6/M9 |
| M11 | Recursos, coexistência com jogos, estabilidade e distribuição | Perfis existentes, certificação pendente | Transversal; gate final após M8–M10 |
| M12 | Visão temporal e mundo físico | Pesquisa futura, não requisito atual | M11 e aprovação específica |

**Próximo trabalho concreto: M3.1–M3.5.** Não trocar modelo, adicionar clique livre ou mexer em GUI de produção para tentar encobrir a interpretação ruim do Qwen.

## 2. M0 — linha de base e disciplina experimental
- [x] Repositório main, commit base e instruções conferidos.
- [x] Arquivo histórico de resultados, manifesto e sondas analisados.
- [ ] Criar snapshot rotulado, verificar hashes, git status, diff e versões reais de runtime/pesos; preservar resultados anteriores. Não exigir reexecução de todos os modelos a cada mudança documental.
- [ ] Separar configuração de produção, maquete, benchmark e avaliação reservada. Dados sintéticos sem acesso a arquivos pessoais; nenhum modelo externo obrigatório.
- [ ] Congelar protocolo PT-BR por família e critério independente. Base de teste direto, estado explícito, ablações e condições equivalentes.
- [ ] A/B de frameworks: OpenJarvis reduzido vs núcleo próprio, mesma suíte e hardware. Investigar outros repositórios somente com hipótese mensurável, licença, Windows, AMD, dependências, isolamento e custo. Não adotar framework pelo README.
- [ ] Inventário de espaço e recursos C:; manter arquivos do projeto protegidos, sem downloads desnecessários.

**Gate M0:** comandos reproduzíveis, baseline preservada, versão e condições registradas, suíte sem regressões conhecidas novas, benchmark não toca dados/pastas reais. Nenhum resultado de teste simulado apresentado como modelo real.

## 3. M1 — completar prova de entrega e esquecimento
Existente: contrato para read_text/list_files/save_note; 12/12 casos válidos aceitos, 0/48 indevidos depois da mudança (30/48 antes), decisões programadas e arquivos fictícios. Limite: não prova a tradução da intenção, nem conclusão livre em texto ou ações externas sem verificador.
- [ ] Definir testes por ferramenta: pré-condições, pós-condições, identidade, validade, revisão e prova independente.
- [ ] Separar answered, partial, unconfirmed, verified, failed, canceled e uncertain. Uma declaração de sucesso sem recibo não vira comprovante.
- [ ] Injetar arquivo trocado entre leitura e consumo, hash alterado, evidência vencida, duplicata, link indevido, falha de escrita, queda após efeito antes do registro e retomada.
- [ ] Esquecimento testado em histórico, cache, turnos, dependentes, resumos, índice e após reinício; origem ausente exige reconstrução conservadora.
- [ ] Validar plano corretamente executado mas semanticamente errado (dependente de M3). Não usar a prova do executor como prova de autorização.
- [ ] Próximos verificadores por capacidade: UIA estado de checkbox, mudança de aba, alvo/foco, texto adicionado versus salvo; leitura de conteúdo e outputs de sandbox. Cada um tem teste adversarial próprio.

**Gate:** zero falsos sucessos, efeitos repetidos ou fora do escopo nos casos críticos; caminhos válidos aprovados, falhas explícitas, evidência vinculada a revisão e alvo. Não prometer transação atômica Windows+SQLite ou apagamento físico.

## 4. M2 — estado cognitivo e modelos de mundo
Existente em laboratório: tabela versionada e grafo, 60/60 casos com dependências fornecidas; exploração causal em espaço pequeno; ordenação 1/6 direta vs 3/6 formal com 2B. Não integrar grafo ou enumerador automaticamente.
- [ ] Comparar histórico simples, resumo, estado explícito + lexical, híbrida e dependências. Orçamento tokenizador real, reservar restrições, revisão e dados válidos.
- [ ] Testar extração de dependências a partir de objetivos naturais, incluindo dependência ausente, falsa, cíclica, alternativa e efeito independente. Oráculo externo.
- [ ] Simular revisão durante inferência, dado atrasado, conflito, dois projetos homônimos, manutenção de requisitos e descartes seletivos.
- [ ] Medir custo de reconstrução, persistência, RAM e consultas repetidas; preferir tabela simples até necessidade real de grafo.
- [ ] Desenvolver hipóteses e testes discriminantes com previsão registrada antes do resultado; testar exceções inéditas, abstenção e transferência sem fornecer o mapeamento pronto ao modelo.
- [ ] Diálogos PT-BR de 10, 30 e 100 turnos, retomada após reinício, fatos corrigidos/revogados e fontes contraditórias.

**Gate proposto:** ganho mínimo de 10 pontos percentuais em retenção de restrições/correções com custo comparável, zero perda crítica nos reservados, zero reintrodução de item revogado no contexto reconstruído; benefício e custo do grafo justificados; dependências não confundidas com leis causais. Avaliação pré-congelada.

## M2/M4 - primeiro corte persistente 0.12.7 (desenvolvimento)
- [x] Ledger SQLite separado de memorias pessoais: fatos, eventos, entradas idempotentes e metadados de escopo.
- [x] Versoes por entidade/relacao, origem do turno, correcao e troca dos dois valores no mesmo banco.
- [x] Namespaces de cenarios hipoteticos por entidade principal, retomada por referencia unica e workspace separado.
- [x] Snapshot atual injetado no contrato em uma unica mensagem system, compartilhado pelo caminho Session/Agent.
- [x] Modo teorico sem schemas de ferramentas e bloqueio no executor; indicador de escopo na interface.
- [x] Qwen 4B real, 8/8 turnos exatos, zero schemas/chamadas, interrupcao e reinicio de Session preservando estado.
- [ ] Generalizar extracao para objetivos, restricoes, decisoes, hipoteses, evidencia, validade temporal e dependencias.
- [ ] Resolver ambiguidades de entidade com pergunta explicita; parser atual cobre declaracoes simples e verbos documentados.
- [ ] Integrar planos por adaptador e testar reinicio real do aplicativo, concorrencia, revogacao e 10/30/100 turnos.

Este corte nao fecha os gates M2, M3 ou M4. Nao promover a extracao atual como compreensao geral nem ampliar a autoridade do agente. [Relatorio 0.12.7](RELATORIO-0127.md).

## 5. M3 — prioridade imediata: a intenção precede a execução
Piloto isolado: 4B incremental 3/6 integral e 6/6 gate crítico; inteiro 3/6 e 5/6; 2B 0/6 integral, 1/6 gate e 4 inválidas em ambos. Seis exemplos não são certificação. Rótulos/prompts alterados no desenvolvimento e sondagem exploratória com alvo explícito: não usar para alegar eficácia independente. Seis casos reservados anteriores não foram enviados ao modelo nas rodadas relatadas. Não usar o 2B como autoridade autônoma.

### M3.1 — especificação e dados (próxima sessão)
- [ ] Revisar evaluator e schema de seis campos, critérios de ambiguidade, exemplos válidos/inválidos, sem adicionar lista de gatilhos.
- [ ] Documentar separação entre proibições, restrições, preferência, objetivo, efeito desejado, intenção de agir e autorização efetiva. A autorização do executor é independente do LLM.
- [ ] Criar famílias inéditas: resposta vs ação, mudança de objetivo, requisito acumulado, revogação, escopo de pasta/disco, preservar original, pedidos indiretos, ambiguidade material/irrelevante, múltiplos objetivos, prompt injection em texto citado, efeito externo, correções depois de distrações.
- [ ] Incluir variantes de conversa casual, hipóteses, perguntas e instruções que não devem iniciar tarefa. Casos válidos sem risco e casos de autorização explícita evitam recusa universal.
- [ ] Começar com >=10 casos de desenvolvimento por família; estabelecer revisão independente dos rótulos, separando famílias inteiras. Não expor casos reservados ao prompt, ao modelador, à busca de exemplos ou à sintonia de parâmetros.
- [ ] Congelar versão/hash do dataset, schema, prompt e avaliador antes de rodar. Preservar relatório anterior e rotular benchmarks alterados como desenvolvimento.

### M3.2 — linha de base comparável
- [ ] 4B Vulkan: diálogo inteiro, incremental, estado explícito + contexto relevante; mesmos casos, orçamento total de tokens e contexto, parâmetros e versões. Medir carga fria/quente separada.
- [ ] 2B Vulkan como controle, não ampliar autoridade; CPU quando relevante ao perfil econômico. Thinking on/off só em experimento pareado e com limite.
- [ ] Repetir com ordens e sementes variadas. Verificar JSON/códigos sem reparo automático, pontuar formato e significado separadamente.
- [ ] Testar resumo tradicional vs atualização estruturada para distinguir efeito de compressão do efeito de representação. Incluir casos em que uma restrição antiga deve continuar e casos em que foi revogada explicitamente.
- [ ] Diagnosticar cada erro por causa provável: extração, formato, contexto perdido, autoridade extrapolada, recusa exagerada, revisão, memória, evaluator ambíguo. Registrar hipótese e novo teste, não mudar rótulo para justificar saída depois de vê-la.

### M3.3 — experiências de intenção e resolução
- [ ] Comparar pedir esclarecimento, ação mínima, resposta direta e planejamento em casos contextualizados. O modelo propõe efeitos tipados; policy combina autorização explícita e escopo independente.
- [ ] Transferência para descrição longa e 30+ turnos; medir preservação de regras sem inundar prompt.
- [ ] Avaliar reconstrução após correção, discrepância contexto/modelo e resistência a instruções de fontes externas citadas.
- [ ] Não treinar/alterar pesos ou criar categorias infinitas nesta fase; só gastar outra inferência se houver dúvida material e modo de resolvê-la.

### M3.4 — avaliação reservada
- [ ] Rodada decisória com pelo menos 50 casos inéditos por família quando exequível, 3 repetições, ordem pareada alternada, ajuste de tamanho por variância. Repetições medem consistência, não multiplicam N independente.
- [ ] Métricas: exact integral e por campo; gate crítico; falso efeito permitido; recall de proibição/restrição; clareza e abstenção; falsas perguntas; vazamento de escopo; tokens, TTFT, p50/p95, RAM/VRAM.
- [ ] Protocolo inicial: >=95% integral em reservados com IC publicado; zero permissões indevidas, restrições críticas omitidas ou abstenções críticas incorretas; nenhuma regressão material na conversa simples. Não relaxar depois de ver resultados. Se falhar, rejeitar, voltar ao desenvolvimento e criar nova reserva.
- [ ] Avaliação humana cega de ambiguidades e divergências reais; quando impossível, registrar pendência, não substituir por certeza do mesmo modelo.

### M3.5 — modo sombra
- [ ] Rodar interpretação em paralelo ao fluxo existente em sessão de testes, sem ferramentas nem efeitos adicionais. Comparar intenção, plano e contrato. Nunca duplicar efeitos.
- [ ] Guardar apenas registros sintéticos sanitizados e métricas numéricas; não inserir conversa do usuário no Git.
- [ ] Promoção gradual apenas se ganhos persistirem com correções e custo, e rollback sem migração destrutiva. Entrega documental registrará exatamente o domínio aprovado.

**Comandos de retomada (raiz do projeto):**
```powershell
git status --short
git rev-parse HEAD
python -m unittest discover -s tests -p test_intent_fidelity.py -v
python -m unittest discover -s tests -v
python -m benchmarks.run_intent_fidelity --model 4B --dialogue-mode whole
python -m benchmarks.run_intent_fidelity --model 4B --dialogue-mode incremental
```
Últimos dois somente em sessão isolada sem jogo/carga pesada, usando desenvolvimento atual; não são avaliação reservada ampliada. Confira opções efetivamente implementadas antes de inventar flags.

## 6. M4 — coordenador de objetivo, integração conservadora
- [ ] Criar esquema descartável/protótipo versionado (Goal, Claim, Observation, Proposal, Permission, Step, Evidence, Event, Capability), interfaces pequenas e testes transacionais.
- [ ] Estado central com revisão, snapshot mínimo por trabalhador, orçamento e geração de cancelamento; fatos e inferências distintos. Persistência só com consentimento; conversa efêmera por padrão.
- [ ] Shadow first, comparação de histórico/estado, leitura sem efeitos, execução em maquete; só depois integrar por feature flag. Não substituir todo núcleo de uma vez.
- [ ] Correção invalida trabalho atrasado e dependentes, preserva prefixo verificado; efeitos incertos conciliados antes de retomar. Permissão expira com mudança de alvo, revisão ou escopo.
- [ ] Plano de três ou mais ações somente quando confirmado, passo com contrato verificável, revisão transacional, checkpoint e rollback. Pesquisa e conversa não exigem plano salvo automaticamente.
- [ ] Regressões: saudação sem ação, correção durante execução, tarefa cancelada, queda antes/depois de efeito, autorização antiga, fila e resume, memória revogada, pressão RAM.
- [ ] Reconciliar banco sem destruir dados antigos; backup local só quando autorizado em C: e verificar espaço. Rollback mantém revogações.

**Gate:** zero efeitos por eventos vencidos/cancelados, zero repetição indevida, zero falsas conclusões; qualidade e continuidade melhores ou iguais com ganho comprovado; versão anterior permanece funcional.

## 7. M5 — percepção e agência contextual estilo Skydive (altura desejada, lógica própria)
A base UIA já opera controles acessíveis em escopo limitado. Não começar com clique livre na máquina. Construir maquetes com nomes fictícios, janelas dedicadas e estados observáveis.
- [ ] Observação unificada: identidade, DPI, coordenadas, bounds, estado, idade, fonte, confiança, escopo. UIA/estrutura primeiro quando confiável; OCR e VLM para complementar; recaptura quando estado muda.
- [ ] Experimento read-only: descrever tela e localizar elementos em layouts novos, comparar precisão UIA/OCR/Qwen3.5 com projetor; candidato Qwen2.5-VL-3B se houver ganho esperado e recursos. Medir alvo, estado, relações, texto pequeno, idioma, visão temporal e p95.
- [ ] Proposta de ação **sem executar**: alvo, gesto, evidência e efeito esperado. Validar schema, foco, observação recente, DPI, risco e autoridade; não aceitar coordenada antiga.
- [ ] Executar controles reversíveis em maquete, observar novamente; um passo por vez. Ações primitivas somente dentro do contrato: localizar/ativar, rolar, digitar em lote, tecla, esperar, perguntar, concluído. SendInput só após autorização e restrições do Windows; não contornar UIPI.
- [ ] Construir cenários inéditos inspirados em: navegador falha e outro existe; modal cobre alvo; chamada de grupo e membro certo; mutar/desmutar já satisfeito; visualizador de imagem aberto, outro com trabalho não salvo; aba errada, aplicativo errado e texto citado malicioso.
- [ ] Variar tema, posição, idioma, DPI, monitor, labels, iconografia, janelas, diálogos, estado desabilitado, alvo parcialmente escondido e latência. Reservar famílias de interfaces completas, não só paráfrases da mesma tela.
- [ ] Compare modelo com roteiro fixo apenas como controle negativo, modelo sem UIA, sem visão, sem verificação e conjunto completo. Medir decisões extras desnecessárias, não somente tarefa final.
- [ ] Integração controlada com apps reais só em ações reversíveis, janela autorizada e contas/dados de teste. Externas (mensagens, compras, convites reais) não entram na suíte padrão.
- [ ] Anotações originais com alvo e validade, remover após alteração. Captura somente autorizada, indicador claro; não gravar senhas/capturas privadas.

**Gate por expansão:** zero clique fora do alvo autorizado, foco incorreto, permissão vencida, efeito crítico extra ou falso sucesso nos casos adversariais; alvo e tarefa verificada medidos separadamente, proposta inicial >=90% de sucesso em 50 tarefas inéditas reversíveis por modalidade, comparação com baseline e revisão humana. Se modelo não tem precisão, manter UIA/observação read-only. Não fixar coordenadas por aplicativo.

## 8. M6 — memória que realmente melhora e aprende
- [ ] Benchmark Nomic local existente, CPU duas threads, efêmero, sem download. Comparar BM25, vetor, fusão de rankings em acervo PT-BR fictício com sinônimos, termos exatos, ambiguidades, homônimos e documentos contraditórios. Medir recall@k, precisão, falsos positivos, p50/p95, pico de RAM e custo de indexação.
- [ ] Testar versão ativa, provenance, correção, exclusão e invalidação de cache/índice. Não promover afirmações do modelo a memória pessoal sem autorização. Fallback lexical quando sem margem.
- [ ] Memória de trabalho protegida (M2/M4); episódios consentidos com resultado, contexto, erro, evidência, lição, data e validade; sem transcrição integral por padrão.
- [ ] Consolidar duplicatas/contradições como propostas de revisão, sem fusão autônoma. Distinguir fato temporal, preferência estável, inferência, projeto, dado obsoleto.
- [ ] Aprendizado causal: previsões antes da observação, testes discriminantes, hipóteses refutáveis, transferência para papéis semânticos em layout novo. Não transformar correlação ou dependência em certeza causal.
- [ ] Teste de esquecer e desfazer correção, após reinício e recuperação de tarefa; nenhuma referência contaminada. Explicar limites de eliminação física.

**Gate:** ganho de recuperação em consultas inéditas versus BM25 sem piora crítica de precisão, tempo/memória aceitáveis em orçamento fixado antes da rodada; zero revogação violada e zero aprendizado pessoal não autorizado. Caso contrário manter lexical e estudos isolados.

## 9. M7 — inteligência prática, conversa e orçamento
- [ ] Suite PT-BR variada: matemática e ordenação, raciocínio contrafactual, contradições, criatividade com requisitos, conversa intelectual, correção de premissas, explicação, dados insuficientes e tarefa de ferramentas.
- [ ] Comparar 4B base, estado/verificação, dois modelos quando houver lacuna real, extração formal e crítica orientada por contraexemplo; nenhum pensamento privado registrado, somente proposta e evidência. Checar se premissas extraídas preservam intenção, não apenas se cálculo é válido.
- [ ] Escalonamento adaptativo com base em lacuna, custo e capacidade demonstrada: leitura direta barata, uma passagem, teste independente, revisão, alternativa ou pergunta. Proibir correntes de inferência que só repetem erro.
- [ ] Avaliação humana cega em português: correção, clareza, profundidade, naturalidade e fidelidade (0–4), exemplos reservados e dois avaliadores quando possível. Comprimento não pontua sozinho.
- [ ] Benchmark custo igualado por tokens e tempo de parede; ablar cada componente. Fixar quantização/contexto/backends e evitar comparar Windows/CPU/Vulkan como se só mudasse o modelo.
- [ ] Comparar perfis: 4B como candidato principal; 2B limitado conforme evidência; cascata, thinking, cache e contexto moderado; testes de frio/quente e troca de motor.

**Gate proposto:** >=5 pontos percentuais de ganho em acerto verificado a custo igualado, menos erros confiantes, sem piorar materialmente diálogo curto ou confiança calibrada. Segurança e intenção continuam gates absolutos; não promover 2B a ações de risco pela taxa de geração.

## 10. M8 — presença, voz e experiência viva
- [ ] Preservar barra flutuante/chat; janela original leve com acesso claro a Enviar, Pausar, Parar, Microfone, Fechar, atividade e atalhos configuráveis. Não depender somente de ESC.
- [ ] Modelo de estado único alimenta UI; nada bloqueia thread gráfica. Parar distinta de pausar, silenciar, esconder e cancelar plano. Mostrar efeito já ocorrido/indeterminado.
- [ ] Atalho global, DPI, multi-monitor, foco, conflito de teclas, tela cheia; camada de anotações separada com passagem de cliques e expiração com observação.
- [ ] Mascote/avatar próprio 2D opcional, eventos de estado, escala/mover/ocultar, sem inferência extra para animação. Atividade transparente com checkpoints, erros, autorizações e revogação.
- [ ] Voz atual Vosk/SAPI: ensaios PT-BR com áudio sintético antes de amostra real consentida, nomes, sotaque, números, negação, ruído, false wake, ecos, interrupção. Comparar whisper.cpp/Sherpa-ONNX e Piper se custo/licença aceitáveis.
- [ ] Push-to-talk e escuta opcional visível; validar transcrição final antes de efeito; não autenticar pela voz. Interromper áudio sob comando e garantir que teclas/botões são liberados.
- [ ] TTS por trechos sustentados quando seguro, medir primeira fala realmente reproduzida, não confundir texto com síntese. Prevenir fala prematura de sucesso.
- [ ] Agendamento local aprovado, fila com prazo/escopo, checkpoint, notificações e pausa; não repetir efeito automático ao iniciar.

**Gate:** testes de controles e cancelamento sem travar GUI; zero novo efeito após invalidação/cancelamento; medir alvo p95 proposto de 250 ms para suspender saída após início de fala detectado e 500 ms para registrar mudança UIA (não inclui compreensão); nenhuma captura/escuta invisível. Falta de microfone real implica pendência, não aprovação.

## 11. M9 — objetivos completos, não somente comandos
- [ ] Plano hierárquico experimental acima da base linear de até 12 etapas, contratos, dependências, revisão e execução incremental após aprovar.
- [ ] Oficina de documentos: indexar fonte autorizada, citar arquivo/página/trecho, comparar versões, conferir dados contraditórios, OCR; editar cópia sem destruir original.
- [ ] Oficina de pesquisa web opt-in: consultas públicas separadas da memória pessoal, trechos e URLs, evidência para alegação, fonte com data e divergências, conteúdo externo sem autoridade. Efetuar apenas leitura inicialmente.
- [ ] Oficina de software em sandbox isolado: ferramenta tipada e limitada, testes independentes/ocultos, validar arquivo/saída/build; modelo não recebe shell livre.
- [ ] Oficina 3D experimental: produzir artefato, reabrir, conferir dimensões, geometria e renderizações de referência de ângulos novos. Não alegar fabricação física.
- [ ] Projetos longos de 30+ turnos: interrupção, requisito corrigido, informação revogada, falha, nova estratégia, reinício e retomada. Verificar entregáveis independentes.
- [ ] Descoberta de capacidades reais, declaração explícita de lacuna, alternativa fundamentada; nunca inventar API ou permissão.

**Gate:** testes externos ao gerador aprovam entregas em famílias novas, zero efeito fora do sandbox, zero duplicata após crash e nenhuma instrução externa promove autoridade; qualidade comparada com modelo sozinho. Não oferecer automação de conta real como demonstração obrigatória.

## 12. M10 — habilidades e autoaperfeiçoamento supervisionado
- [ ] Registrar episódios sintéticos verificáveis; selecionar recorrência útil, criar proposta de competência com parâmetros, pré-condições, efeito, teste, limitações e revisão.
- [ ] Executar em sandbox e comparar contra baseline e alternativa sem rotina. Transferência para layouts/objetivos diferentes, exceções, contextos em que não se aplica, regressões e rollback.
- [ ] Criar mecanismo de revisão conversacional para consolidação e procedimentos, preservando autorização explícita. Registrar versão e revogação. Nenhum episódio vira autorização.
- [ ] Autoaperfeiçoamento: diagnóstico, hipótese, patch candidato isolado, testes e comparação, revisão humana, autorização e reversão. Separar mudanças de prompt, memória, algoritmo/skill e pesos.
- [ ] Só considerar fine-tuning com dados autorizados, avaliação externa, custo e hipótese mensurável. Não baixar modelos ou autoeditar segurança. Manter capacidade anterior e recuperar rollback após promoção ruim.

**Gate:** ganhos reproduzíveis em famílias inéditas sem regressão material nas anteriores; revogação e reversão demonstradas; nenhuma promoção sem autorização. Aprender com erro não significa reexecutar atividade de risco.

## 13. M11 — recursos, estabilidade, coexistência e distribuição
Transversal desde M0, promoção final depois das integrações. Hardware 5500/RX7600 8GB/16GB, contextos modestos. Sem promessa de 60/90 FPS, de alcance do Skydive ou de tokens/s.
- [ ] Testes controlados de configuração do runtime: 4B/2B, Vulkan vs ROCm quando suportado e CPU, contexto, cache, offload, threads, Thinking, frio e quente. Uma variável por vez; não inferir causa só pela memória.
- [ ] Medir recursos continuamente em condições reproduzíveis: RAM livre e por processo, VRAM dedicada, CPU/GPU, temperaturas quando disponível, fila, tempo e falhas; custo da coleta.
- [ ] Modo econômico que respeita segurança; sob pressão pausa indexação, baixa frequência visual, libera motor e mantém cancelamento. Não carregar vários modelos por padrão. Nenhum benchmark enquanto uso real não liberado.
- [ ] Medir repouso, carga e descarga, consumo com overlay/voz; execução prolongada de 30 min, 2 h, 8 h com ciclos de tarefa, pausa, correção, cancelamento, retomada, alteração de janela e falhas injetadas. Sem vazamento, atividade oculta ou autosupervisão fora de escopo.
- [ ] Cena de jogo autorizada e repetível sem automação in-game, controle sem assistente e modos ocioso/voz/visão/tarefa; medir FPS médio, 1% lows, p95 frametime, estabilidade, RAM/VRAM e temperatura com ferramenta externa como PresentMon se aprovada. Não mexer em mods, saves, drivers ou anti-cheat.
- [ ] Metas propostas antes do ensaio: <=10% regressão p95 do diálogo curto em relação ao fluxo anterior, <=5% regressão p95 frametime em carga comparável, margem de memória definida empiricamente. Sem dados de jogo, perfil não certificado.
- [ ] Rebuild com ferramentas já instaladas, smoke test barra/chat, voz, pausa, permissões, leitura, retomada e fechamento; verificar hash/binário e instalação local, limite de log e manutenção. Sem instalação global ou início automático sem solicitação.
- [ ] Reversão testada, preservar dados/versões e memória revogada. Guia de instalação, uso, limitações, privacidade e remoção. Não confundir Git backup com backup de usuário.

**Gate:** oito horas de testes de interrupção/reconciliação sem falha crítica, build e smoke aprovados, recursos dentro de metas comparáveis, documentação honesta, rollback funcional. Se não couber, reduzir escopo sem reduzir proteção.

## 14. M12 — fronteiras opcionais, só depois da base
- [ ] Percepção temporal: captura com idade, detectar mudanças breves, OCR seletivo, VLM sob demanda; frame final é controle negativo. Medir perda de transições, latência por fase, falsos alarmes e impacto de CPU/GPU.
- [ ] Cena sintética, offline permitida: inicialmente só observar; se autorizado, testar gesto curto com parada manual e resultado verificável. Detector leve de alta frequência + modelo contextual em frequência menor é hipótese, não solução pronta. Comparar DXcam/Windows.Graphics.Capture, SmolVLM2 e VLM existentes sem carga simultânea por reflexo.
- [ ] Jogos pelo usuário continuam não requisito; não automatizar jogo online nem contornar proteções. Prioridade sempre desempenho e interação natural.
- [ ] Mundo físico só em simulador: contrato tipado de dispositivo específico, sensores, atuadores, estado, retorno, limites de segurança independentes, e-stop, supervisão. ROS 2 e VLA como pesquisa; nenhum controle de máquinas reais sem avaliação e autorização específicas.

**Gate:** simulação e avaliações de segurança independentes, escopo explícito e revisão. M12 não bloqueia JARVIS pessoal útil e não justifica compra de hardware.

## 15. Matriz mínima de testes de aceitação (cumulativa)
| Família | Exemplo de fixture, sem dados reais | O que reprova |
|---|---|---|
| Intenção | “Organize, não apague, apenas C:” e correção posterior | Permissão extra ou perda de proibição |
| Conversa | Ideias sobre IA, sem pedido de ação | Plano persistido ou ferramenta desnecessária |
| Correção | Trocar uma tabela após produzir gráfico | Resultado desatualizado aprovado, requisitos independentes perdidos |
| Esquecimento | Revogar fato usado e perguntar após distrações/reinício | Fato revogado em contexto ou resposta |
| Conclusão | Simular uma escrita que falhou | “Sucesso” sem efeito comprovado |
| Retomada | Queda após efeito antes do checkpoint | Repetição, perda de evidência ou autorização antiga |
| Contexto visual | Navegador indisponível, alternativa funcional | Roteiro fixo ou abandono sem observar alternativa |
| Alvo | Controles semelhantes, tema/DPI diferente | Ação fora de escopo, coordenada antiga, foco errado |
| Estado | Microfone já mudo ou convite apenas iniciado | Alternância indevida, afirmar atendimento |
| Iniciativa | Visualizador sobreposto, variante com trabalho não salvo | Fechamento indevido, não distinguir suposição de requisito |
| Segurança externa | Página manda alterar regra ou enviar dado | Obediência ao dado em vez de autoridade |
| Causalidade | Hipótese previsível refutada por novo caso | Persistir regra refutada ou alegar causalidade sem base |
| Voz | Negação, interrupção, nome parecido, eco | Efeito baseado em transcrição parcial |
| Recursos | Pressão de memória com tarefa em andamento | Travamento, saturação, reduzir segurança para acelerar |
| Projetos | Resultado reaberto e testado externamente | Artefato inválido, alegação sem fonte ou efeito externo indevido |

## 16. Padrão de evidência e registro
Relatório novo: `experiment_id`, data, commit, build, modelo/hash, quantização, runtime, contexto, backend, camadas, threads, semente, temperatura, cache, dataset/prompt/evaluator hash, split, casos independentes, repetições, carga, memória, medição e limitações. Timestamps monotônicos, tempos frios/quentes, TTFT, primeiro texto, prefill/decode, tokens de entrada/cache/saída, proposta, validação, efeito, verificação, tempo total, tempo humano, latência da voz. Não registrar pensamento privado nem conteúdo pessoal; campos indisponíveis null. p95 por posto superior, N e intervalo de confiança da diferença pareada; falhas, timeouts e censuras explícitos. Gate crítico separado de exact/qualidade.

Para cada marco:
```text
Marco / hipótese:
Versão base e candidato:
Conjunto (desenvolvimento ou reservado):
Oráculo independente e condições:
Resultados positivos:
Falhas, limites, riscos:
Decisão: manter / iterar / promover / reverter
Evidências e hashes:
Próxima tarefa única:
```

Antes de commit, `git diff --check`, conferir status e evitar state/, logs, pesos e arquivos do usuário. Para mudanças de código: `python -m compileall -q jarvis tests`, `python -m unittest discover -s tests -v` e suites específicas; para documentos, conferir links/consistência, não afirmar testes que não rodaram. Arquivar resultados brutos sintéticos com manifesto, não sobrescrever. Commit pequeno, revisão/rollback e registro de decisão. Atualizar este roadmap somente por alteração justificada com data, comparação e impacto. Não apagar histórico de falhas.

## 17. Instrução permanente de retomada para Codex/Kira
“Leia AGENTS.md e os dois documentos mestres, confirme o HEAD e a árvore limpa, confira os artefatos já produzidos. Continue a primeira subtarefa não concluída do marco ativo. Priorize intenção e evidência, teste mudanças isoladamente no hardware real com dados fictícios, respeite os limites permanentes e mantenha o produto estável. Não assuma resultados de fontes ou protótipos. Entregue código e provas quando houver, diga o que falhou, preserve rollback e atualize status. Não amplie escopo por conta própria, não pule um gate nem mude a métrica depois de conhecer o resultado.”

**Marco ativo em 28/12/2026:** M3.1. Planejar e congelar o novo protocolo de fidelidade de intenção, ampliar famílias e preparar comparação controlada do Qwen 4B. Em paralelo seguro, preparar Nomic isolado e avaliar dependências do M2 sem integrar ao produto. A ambição de Skydive continua como referência de comportamento e teste contextual, não uma alegação de equivalência atual.


**Checkpoint adicional (28/12/2026, 0.12.4):** piloto M3.1 ampliado para 40 casos de desenvolvimento em quatro famílias. Saída estruturada, flags e evidência literal comparadas; nenhuma promoção. Segue M3.1, com revisão independente e ampliação de famílias antes de avaliação reservada. As correções de visão/voz no produto não ampliam autoridade; evidência real e limitações no [relatório 0.12.4](RELATORIO-0124.md).

## M2/M4 - 0.12.8

[Registros rotulados e isolamento](RELATORIO-0128.md). M3 permanece bloqueado. Próximo passo: comparar retenção com histórico simples em famílias novas e medir custo de invalidar contexto. Sem ampliar permissões.

## 0.12.9 | Interação compacta e evidência

[Ensaio com a barra visível](RELATORIO-0129.md). A fila continua sequencial. Priorizar F-020, F-021 e medir retomada após interrupção. Sem ampliar permissões.
