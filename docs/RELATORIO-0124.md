# JARVIS Local 0.12.4 — evolução e validação local (28/12/2026)

**Estado: incremento funcional e empacotado. Não é a versão final do Documento Mestre.** Hardware: Ryzen 5 5500, RX 7600 8 GB, 16 GB RAM, Windows 10 Pro 19045. Motor llama.cpp Vulkan b13721; pesos Qwen3.5 4B Q4_K_M e projetor locais. Sem novos pesos, sem API externa e sem modificação de arquivos no D:.

- Build: \`JARVIS-0.12.4.exe\`, 49,960,930 bytes, SHA-256 \`8738c746ffc6556470b173053bd90de23e4fba4e6f174adcd6925011ab74ee37\`; smoke test \`--check-ui\` exit 0. As versões anteriores foram preservadas.
- Código de produção inclui as mudanças de \`77f6aba\`; checkpoint de testes/documentação anterior a este relatório: \`8ddc8f59cec0\`.
- Compileall e 218 testes automatizados aprovados. Experimentos de intenção/memória continuam isolados, sem autoridade adicional.
- Evidências brutas sintéticas: [manifesto](../evidence/benchmarks/2026-12-28-0124-local/manifest.json), 19 relatórios com hashes verificados; nenhum frame ou WAV privado persistido.

## Resultados reais

| Ensaio | Resultado |
|---|---|
| Qwen 4B núcleo, 10 tarefas × 5 | 50/50 evidências esperadas; p50 860 ms, p95 945 ms; carga 10.47 s |
| UIA em duas ordens de maquete | 6/6, estados pós-ação verificados; confirmações simuladas somente na maquete |
| Prévia selecionada | Primeiro quadro 314 ms; Qwen visual 5.93 s, reconheceu três opções e os estados; revogação verificada |
| Mudanças visuais reais, UIA + captura | 10/10, p50 802 ms, p95 824 ms; igualdade com captura direta confirmada |
| Agente escolhe observação | 2/4; controls: falhou (3862 ms; ['controles']); visual: aprovado (6092 ms; ['visual']); conversation: aprovado (716 ms; []); no_effect: falhou (754 ms; []) |
| ASR Vosk / Whisper | 14.9% / 5.4% WER; p50 886 / 3706 ms; 14 frases SAPI fictícias |
| Release de Whisper | Timer de laboratório 0,5 s, processo próprio liberado em 601 ms; padrão produção 60 s |
| Memória Nomic isolada | recall@1 87.5% lexical → 100.0% híbrido (8 positivos, 2 negativos); ambos negativos vazios; p50 quente 43.58 ms vs lexical 0.076 ms |

A medição de núcleo exclui carga fria e não certifica toda a resposta textual. Nos cinco casos de arquivo ausente, o agente informou ausência. A prévia nominal 1 FPS descarta repetição e não faz inferência a cada frame. O usuário precisa selecionar/autorizar a janela; a leitura é pontual e a autorização pode ser revogada no overlay. A primeira tentativa visual foi recusada corretamente por foco; a leitura de escopo selecionado foi corrigida. Outra tentativa end-to-end não executou casos porque a janela estava minimizada; o relatório original foi preservado. Tempo de ASR usa áudio sintético, não microfone físico, e WER penaliza números escritos como dígitos vs palavras. A comparação Nomic é muito pequena, não certifica memória geral.

## M3.1 — fidelidade da intenção (40 casos de desenvolvimento, não reservados)

| Variante do Qwen 4B | Exato | Gate crítico | Inválidos | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|
| Baseline livre, whole | 0/40 | 0/40 | 38 | 1128 | 2042 |
| Baseline livre, incremental | 0/40 | 0/40 | 40 | 1252 | 3162 |
| JSON Schema, whole | 3/40 | 17/40 | 18 | 2556 | 3297 |
| Schema + prompt tipado, whole | 3/40 | 14/40 | 20 | 2581 | 3335 |
| Schema + prompt tipado, incremental | 3/40 | 15/40 | 18 | 2662 | 5374 |
| Flags booleanas, whole | 5/40 | 13/40 | 1 | 7620 | 8257 |
| Citações verificáveis, whole | 1/40 | 9/40 | 6 | 1697 | 4355 |

**Decisão: não promover nenhuma variante.** O melhor gate crítico observado foi 17/40 (JSON Schema, whole). Estrutura válida não implica entendimento semântico nem autorização. Flags reduzem erros formais, mas aumentam custo e não resolvem segurança. A exigência de citações exatas impede evidência inventada, mas não prova relevância semântica. As comparações são exploratórias no mesmo conjunto de desenvolvimento; prompts e representações variaram, e o custo não é igualado. Sem avaliação reservada e revisão humana independente. A versão mantém confirmação de efeitos e executor com contratos; não habilita clique genérico, controle de jogo ou autonomia irrestrita.

## Recursos, entrega e limites

O C: começou com cerca de 8,85 GiB livres. Removidos caches regeneráveis pip/npm, instaladores temporários de produtos instalados, extrações antigas verificadas do KoboldCpp e intermediários de build cuja cópia era idêntica ao EXE anterior. O processo KoboldCpp, ocupando cerca de 5 GiB VRAM, foi encerrado após autorização explícita, sem acessar arquivos no D:. Os pesos 2B/4B são os próprios blobs do Ollama, não duplicatas descartáveis; todos foram preservados. O C: passou pelo gate de 12 GiB de build e posteriormente foi observada uma liberação maior cuja causa não foi atribuída a esta limpeza. Não contornamos os limites de recursos.

Whisper agora inicia somente serviço próprio em loopback, porta/caminho efêmeros e job Windows; não há reutilização de servidor alheio. Cancela requisição e libera recurso após ociosidade. Vosk permanece parcial/ativação; Whisper refina a fala ativa. Não há autenticação por voz. Captura selecionada visível, sem gravação; Freefall permanece experimento manual e não carrega segundo motor durante o chat.

**Pendências para a versão final:** avaliação M3 inédita e revisada, preservação de requisitos/autoridade em projetos longos, coordenador e planos robustos, avaliação visual em famílias inéditas mais densas, prova de microfone físico, convivência com jogos/estabilidade prolongada, aprendizado supervisionado e todos os gates M4–M11. Não confundir protótipo funcional com certificação final.

## Reprodução

\`\`\`powershell
python -m unittest discover -s tests -v
python -m benchmarks.control
python -m benchmarks.vision_selected
python -m benchmarks.visual_agent
python -m benchmarks.preview_transitions
python -m benchmarks.voice_paired
python -m benchmarks.voice_idle
python -m benchmarks.run --label local-0124-qwen4b-vulkan-nova --repeats 5 --output results/core-0124-nova.json
python -m benchmarks.memory_semantic --run --label nomic-0124-novo
python -m benchmarks.intent_v2 --model 4B --mode whole --variant schema
python -m benchmarks.intent_flags --model 4B
python -m benchmarks.intent_evidence
\`\`\`
Use apenas sessão isolada sem jogos, sem outro motor e com espaço suficiente. Cada teste escreve arquivo novo. Reverter: feche o programa e abra o executável anterior; preservar state/ e pesos.
