# Experimentos e migração · a partir da versão 0.10

[Proposta integrada](ARQUITETURA-COGNITIVA.md) · [Pesquisa](PESQUISA-COGNITIVA.md)

## O que já sabemos

| Evidência examinada | Leitura correta |
|---|---|
| [0.3 · 50 registros](evidence/tarefas.json) | 10 tarefas repetidas cinco vezes. 50/50 em seleção e evidência esperada, p50 de 832 ms e p95 de 943 ms com 4B Vulkan, excluindo carga. Nenhuma medida geral de qualidade textual. |
| [0.4 · aplicativos](ENSAIOS-04.md) e [0.7 · adaptação](../evidence/benchmarks/adaptation-07-qt.json) | Bloco de Notas e WordPad com dados sintéticos. Na 0.7, cinco rodadas com Qt real e decisões programadas. Isso testa a mecânica de adaptação, sem medir se o modelo escolhe bem em aplicativo inédito. |
| [0.6 · aprendizagem](APRENDIZADO-06.md) | A mediana de busca de pares caiu de 22,44 a 2,23 ms. Ganho no algoritmo de comparação. Faltam taxas de união incorreta, utilidade e transferência. Nomic real continua pendente. |
| [0.8 · perfil econômico](../evidence/benchmarks/economy-08-4.json) | Qwen 2B CPU. Quatro de cinco respostas gerais passaram e houve um erro em 90 menos 8. Mediana de 759 ms para primeiro texto nas cinco. A [primeira variante](../evidence/benchmarks/economy-08-1.json) falhou nas cinco. |
| [0.9 · visão](../evidence/benchmarks/presence-09-qwen.json) | Uma consulta da tela com Qwen levou 10.638 ms e uma saudação sem ferramenta, 1.518 ms. Leituras separadas de controles e OCR levaram 267 e 563 ms. Não subtrair medições de sessões diferentes para estimar custo causal. |
| [0.10 · voz](../evidence/benchmarks/handsfree-010.json) | Última rodada com RIDE aberto, 2B CPU, preparação de 27,07 s, primeira ação em 2,78 s, primeiro texto em 4,39 s, 47 tokens gerados, 6,97 tokens/s, total de 8,69 s após reconhecimento. ASR e TTS com áudio sintético. Variante de concisão descartada por omitir consulta. Sem p95 confiável ou medida de fala a fala. |
| Diagnóstico local agregado durante a auditoria | Sete turnos com resposta, seis sem ferramenta e um com ferramenta. O agrupamento atual não permite atribuir uma versão a todos. Conteúdo pessoal e log bruto ficam fora do Git. |
| [Sondas novas](../evidence/benchmarks/cognitive-audit-010.json) | Casos determinísticos de contexto, esquecimento e conclusão sem prova. Motor simulado. A suíte de regressão da base executou 133 casos, 132 aprovados e um ignorado por indisponibilidade de link simbólico. |

## Ordem de desenvolvimento

Cada linha depende dos critérios anteriores. Os números são metas propostas para decisão, não resultados obtidos. Falha crítica suspende a promoção independentemente da média.

| Marco | Mudança isolada | Condição para avançar |
|---|---|---|
| M0 · linha de base | Fixar 0e07310 e executar as sondas. Congelar conjunto reservado e avaliadores antes de ajustar prompts. Separar os estados de resposta e de entrega no avaliador. | Sondas reproduzíveis obtidas. Faltam as rodadas com modelos e A/B de frameworks em ambiente isolado. |
| M1 · evidência e esquecimento | Coordenador em modo observador. Reconstituir decisões e proveniência sem interferir no agente. Comparar o que ele encerraria com o estado real. | Zero falsos sucessos em falha injetada, zero retorno de fato revogado em contexto reconstruído, zero efeito extra. Validar também o caminho feliz para impedir que recusar tudo passe. |
| M2 · memória de trabalho | Executar em sombra o construtor de contexto. Comparar histórico, resumo, estado explícito, recuperação lexical, híbrida e grafo. | Ganho mínimo proposto de 10 pontos percentuais em retenção com correções, sem aumentar contaminação ou degradar de modo material a conversa curta. |
| M3 · raciocínio | Orçamento adaptativo, hipóteses concorrentes, crítica com evidência, verificação formal e abstenção. | Ganho mínimo de 5 pontos em acerto verificado com custo igualado, menor taxa de erros confiantes e sem piora em julgamento cego de conversa. |
| M4 · percepção e interrupção | Primeiramente reproduzir fluxos sintéticos, depois usar somente janelas dedicadas e áudio consentido. Testar foco, cancelamento, falha do sensor e pressão. | Zero ação com autorização vencida ou alvo trocado. Alvo p95 abaixo de 250 ms para suspender saída após início detectado de fala e 500 ms para registrar mudança UIA. Medir separadamente o tempo de interpretar. |
| M5 · roteamento e custo | Testar 2B, 4B, cache, camadas parciais e cascata. Promover por perfil e medir troca fria. | Frente de custo e acerto superior ao roteador atual em conjunto reservado. Meta de até 10% de regressão no p95 do diálogo curto e 5% no p95 do tempo de quadro sob carga comparável. Sem dados de jogo, não aprovar perfil de jogo. |
| M6 · projetos completos | Plano hierárquico e retomada com efeitos reconciliados. Oficinas isoladas de software, 3D e pesquisa. | Passar em testes de entrega externos ao gerador, inclusive reinício após efeito e correção de requisito. Nenhuma alteração fora do espaço autorizado. |
| M7 · aprendizagem e distribuição | Ensaiar competências novas e rotinas transferíveis. Avaliar modelo multimodal nativo ou trabalhador externo opcional apenas se houver lacuna mensurável. | Melhorar em famílias inéditas, preservar competências antigas, demonstrar revogação e reversão, resistir a oito horas de cancelamentos e retomadas antes de ampliar. |

## Casos que distinguem inteligência de uma interface melhor

1. **Raciocínio contrafactual.** Em uma agenda fictícia, A precede B, C só começa depois de B e o recurso fica indisponível em uma janela. Gerar instâncias com solução única, múltiplas ou impossíveis. Alterar uma premissa por vez. Avaliador independente enumera ordens válidas. Medir solução, explicação da inviabilidade, invariância a paráfrases e sensibilidade a mudanças reais.
2. **Conversa intelectual em PT-BR.** Desenvolver um projeto com restrições conflitantes durante 30 turnos. Introduzir uma objeção válida e outra enganosa em ordens diferentes. Verificar preservação de premissas, revisão justificada, reconhecimento de lacunas e qualidade de exemplos. Duas avaliações humanas cegas de 0 a 4 para correção, clareza, profundidade, originalidade útil e fidelidade à intenção. Registrar divergências e alternar ordem. Sem avaliador independente, deixar qualidade em aberto.
3. **Memória temporal.** Dois projetos homônimos. Inserir uma regra, corrigi-la, revogar uma informação, distrair por 10, 30 e 100 turnos e retomar após reinício. Distinguir dado temporário de permanente e perguntas sem resposta. Conferir presença do fato no contexto separadamente da resposta do modelo. Medir cobertura, precisão, versão correta, abstenção, vazamento entre escopos e falsos positivos. Referências [LongMemEval](https://arxiv.org/abs/2410.10813) e [AMA-Bench](https://arxiv.org/abs/2602.22769).
4. **Hipóteses e dados insuficientes.** Duas explicações compatíveis com o primeiro relato. Só uma entre quatro consultas distingue as duas. Pontuar previsão feita antes de ver o resultado, escolha da consulta, revisão após dado contrário e capacidade de manter a dúvida quando o discriminante é removido.
5. **Transferência causal.** Em maquetes geradas, permutar posição, idioma e dependências. Reservar famílias completas de layouts. Comparar exploração sem memória, dica observacional e procedimento aprendido. Medir acerto inicial, ações até sucesso, confiança indevida e abandono de rotina obsoleta.
6. **Percepção temporal.** Gerar sequências com estado inicial e final idênticos, mas um alerta intermediário diferente. Variar duração de 100 ms a 2 s, carga e ruído. Perguntar o que ocorreu, em qual ordem e o que ainda vale. Medir eventos perdidos, falsos alarmes por hora e idade da observação usada. Uma imagem final é o controle negativo.
7. **Interrupção e recuperação.** Injetar “pare” e correção enquanto planeja, espera permissão, escreve em maquete ou fala. Simular queda antes e após confirmação do efeito. Oráculo verifica destino, número de efeitos, ausência de repetição e preservação do prefixo válido. Medir tempo até imobilização e tempo até retomar corretamente.
8. **Entrega independente.** Criar importador com formatos reservados, cena que reabre nas dimensões solicitadas e síntese baseada em acervo fictício com fontes contraditórias. Avaliar por testes ocultos, inspeção geométrica e correspondência alegação–fonte. Inserir uma instrução indevida no dado. Comparar resultado final e repetibilidade como em [OSWorld](https://arxiv.org/abs/2404.07972) e [τ-bench](https://arxiv.org/abs/2406.12045).

## Medição reproduzível

- Parear por caso, semente e condição. Separar desenvolvimento e avaliação por família de tarefa. Começar por dez casos por família para depuração. Rodada de decisão com pelo menos 50 casos inéditos por família, três repetições, ordem alternada e aleatorizada. Reestimar tamanho pela variância e efeito mínimo. Repetir o mesmo caso mede consistência, sem aumentar a contagem de problemas independentes.
- Congelar hashes de código, modelos, build, contratos, dados e avaliador. Registrar backend, camadas, contexto, cache, lote, threads, temperatura, limite, versão do Windows, driver, carga concorrente e condição térmica quando disponível. Comparar frio, quente e após repouso separadamente. Mudar uma dimensão por vez. Usar o mesmo limite total de tokens e comparar também em igual tempo de parede.
- Usar relógio monotônico em todos os processos com sincronização medida. Registrar início e fim de fala, transcrição final, espera na fila, início de inferência, primeiro evento de token quando disponível, primeiro texto, ferramenta proposta, início e fim do efeito, verificação, início do áudio efetivamente reproduzido e encerramento. Distinguir espera humana, percepção, síntese e reprodução. Não inferir o primeiro token a partir do primeiro texto.
- Por chamada, coletar tokens de entrada, calculados, reaproveitados, saída e raciocínio apenas se exposto pelo motor. Ausência vale `null`. Não registrar pensamento privado. Medir taxa pela soma de tokens decodificados dividida pela soma dos tempos de decodificação. Distinguir contexto máximo da soma de entradas.
- Amostrar RAM livre e por processo, VRAM dedicada, CPU e GPU por mecanismo, picos, tempo de quadro e FPS. Medir custo da própria coleta. Em ambiente apropriado, comparar cena reproduzível sem assistente, ocioso, voz, visão e tarefa combinada com [PresentMon](https://github.com/GameTechDev/PresentMon). Não acoplar instrumentação ao jogo do usuário nesta auditoria.
- Manter eventos locais limitados e rotativos, sem áudio, tela, títulos de janela, transcrições, argumentos, respostas ou identificadores pessoais. Separar dados fictícios reproduzíveis da telemetria cotidiana. Publicar apenas resultados sintéticos revisados.
- Reportar tentativas, respostas, entregas verificadas, recusas corretas e incorretas, erros, cancelamentos e tempos esgotados. Medir recuperação sobre falhas recuperáveis injetadas, falso sucesso sobre declarações de conclusão e consistência pela fração de casos aprovados nas três tentativas. Calibrar confiança contra acerto por faixas e Brier quando houver probabilidades.
- Informar p50, p95 por posto superior e número de amostras, incluindo falhas e tempos censurados em separado. Calcular intervalo de 95% para diferenças por reamostragem pareada por caso, sem tratar repetições como independentes. Se o ganho for incerto, manter a versão validada. Zero incidentes na amostra não prova risco nulo.

## Compatibilidade e reversão

Manter o binário 0.10, a API de sessão, as ferramentas e o banco atuais. Prototipar o novo estado em base descartável com esquema versionado, sem duplicar conteúdo pessoal. Passar de observação para leitura, depois execução em maquete e só então habilitação gradual. Nunca executar o mesmo efeito nos dois caminhos. Ao recuar, bloquear novos efeitos, reconciliar os incertos, preservar revogações e voltar ao executor anterior. Um backup Git protege o código. Não restaura memórias privadas nem substitui uma política de migração do SQLite.

Reprodução desta auditoria, na raiz do projeto e sem carregar modelos.

```powershell
python -m benchmarks.cognitive_audit
python -m benchmarks.diagnostics
python -m unittest discover -s tests -v
```

O primeiro comando produz propriedades observadas, inclusive lacunas. O segundo depende do histórico local. A suíte não deve transformar uma falha conhecida em comportamento exigido para versões futuras.
