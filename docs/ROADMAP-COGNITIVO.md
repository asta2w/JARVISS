# Roadmap cognitivo · revisão de 28/12/2026

1. [M1](M1-CONTRATOS.md) passou no conjunto pareado de arquivos e notas. Próximo limite é a fidelidade entre intenção e contrato e a extensão de verificadores a capacidades com evidência independente.
2. [M2](M2-LABORATORIO.md) permanece isolado. Comparar extração de dependências em linguagem natural, retenção após correções e calibração da abstenção em famílias novas antes de integrar.
3. [M3 · Fidelidade da intenção](M3-FIDELIDADE-INTENCAO.md): avaliador, runner 2B/4B e primeira rodada real concluídos em ambiente isolado. O 4B incremental passou 6/6 no gate crítico em seis casos de desenvolvimento, mas só 3/6 em exatidão integral; ainda não integrar. Próximo: ampliar casos e repetições, validar diálogos longos e manter o conjunto reservado intocado. Nomic e comparação de frameworks continuam pendentes.

## Histórico de 26/12/2026

[Proposta de arquitetura integrada](ARQUITETURA-COGNITIVA.md) · [Pesquisa técnica](PESQUISA-COGNITIVA.md) · [Experimentos e migração](EXPERIMENTOS-COGNITIVOS.md). Auditoria da versão 0.10.0, sem mudança no aplicativo.

Meta: assistente local que planeja, percebe, age, verifica, aprende com revisao e se adapta sem substituir a base existente. Hardware-alvo: Ryzen 5 5500, RX 7600 8 GB, 16 GB RAM.

| Ordem | Avanco | Estado | Criterio de entrega |
|---|---|---|---|
| 1 | Planejamento persistente e retomada | Base implementada | Planos, checkpoints, evidencias e retomada sem repetir efeitos |
| 2 | Recuperacao de falhas e descoberta de ferramentas | Base implementada | Alternativas fundamentadas, limite de repeticao e catalogo real |
| 3 | Memoria hibrida | Experimental, codigo e testes unitarios | Comparar Nomic real com BM25 em PT-BR; medir recall, falsos positivos, p50/p95 e recursos; ativar so apos validar |
| 4 | Proveniencia e consolidacao | Revisão lexical manual implementada | Sugerir duplicatas/contradicoes; manter origem, data, revisao e aprovacao; nunca fundir automaticamente |
| 5 | Aprendizagem procedural | Propostas de leitura implementadas | Transformar sequencias verificadas em propostas tipadas; sandbox, revisao, aprovacao e rollback |
| 6 | Adaptacao de interfaces | Base UIA com reaprendizado na sessão e ensaio Qt | Descoberta de controles, reobservacao apos mudanca, verificacao de efeitos em maquetes reais |
| 7 | Planejamento adaptativo | Revisão transacional com confirmação e limite de ações | Replanejamento por evidencias, retomada segura, orcamento de acoes e cancelamento |
| 8 | Roteamento 2B/4B e recursos | CPU 2B testada com jogo, pressão de memória e seleção automática implementadas | Medir tarefas novas, contexto, latencia e RAM/VRAM; manter 4B por padrao ate comparar |
| 9 | Voz e percepcao | Barra, sessão de voz, OCR e leitura sob demanda implementados, validação de microfone pendente | Avaliar PT-BR real, ruido, nomes, interromper fala e melhorar visao sem vigilancia continua |
| 10 | Autoaperfeicoamento supervisionado | Pendente | Proposta separada de patch, testes em sandbox, comparacao, revisao humana, rollback; nunca autoaplicar permissao |
| 11 | Estabilidade e distribuicao | Pendente | Recompilar, smoke test, testes prolongados, integracao e benchmarks isolados, documentar instalacao e reversao |

Cada marco: preservar contratos existentes, testes de regressao, evidencia sanitizada e commit pequeno. Rodadas reais devem ser feitas sem jogos abertos. Nao tratar mocks como inferencia real. Dados privados, pesos e binarios locais permanecem fora do Git.

## Proxima decisao
Executar o ensaio Nomic real em sessao isolada; se o ganho de recall compensar latencia e falsos positivos, estudar a integracao controlada com o chat e o consumo concorrente. Caso contrario manter lexical e ajustar ou trocar o backend mediante comparacao. Validar a escolha de rotinas aprovadas pelo Qwen e os casos de abstenção. Não expandir para ações com efeito sem nova avaliação.
