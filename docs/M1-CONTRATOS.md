# M1 · conclusão por contrato, evidência e proveniência

Base auditada em 28/12/2026 · HEAD remoto 8419b9d de asta2w/JARVISS. Candidato funcional 6adb2d8. O banco da pessoa não é necessário aos ensaios. O aplicativo preserva a conversa, a seleção automática, a voz, a barra e os diagnósticos locais.

## O que constitui conclusão

Uma mensagem de texto pode encerrar uma resposta. Por si só, não registra a execução de uma etapa. O campo interno delivery diferencia not_assessed, unconfirmed e steps_verified. O último indica que a chamada atual confirmou a última etapa de um plano. Não atesta retroativamente etapas de versões antigas nem a qualidade de uma tese. A distinção evita tratar toda conversa como pedido de ação.

O coordenador não classifica saudações com regras de palavras nem consulta outro modelo para decidir se deve produzir um recibo. O contrato entra em ação quando o modelo usa as ferramentas de plano. Uma tentativa de conclusão sem prova impede o anúncio final de sucesso desse caminho até regularização. Se o modelo nunca chamar ferramentas, ainda pode escrever uma frase incorreta. Essa frase não ganha crédito de execução. O detector de alegações livres permanece em aberto.

### Exemplo interno da etapa

```json
{
  "title": "Conferir o lote do arquivo aprovado",
  "tool": "read_text",
  "resource": "lote.txt",
  "criterion": "contains",
  "expected": "L-525",
  "sources": [17],
  "depends_on": [0]
}
```

Os dois últimos campos são opcionais. Neste exemplo, a etapa é posterior à etapa zero e o registro 17 precisa ter aparecido na última busca da mesma operação. O usuário não digita JSON. A ferramenta mostra o plano para aprovação. O modelo continua responsável por representar o pedido corretamente. Um contrato fraco ou mal escolhido não se torna semanticamente correto por ser tipado.

| Capacidade com verificação implementada | Pré-condição | Critério e observação |
|---|---|---|
| read_text | Arquivo regular no espaço permitido, extensão de texto aceita, sem links indevidos, até 8 KiB | Caminho exato, igualdade ou presença do trecho. Conferir identidade e conteúdo antes, após leitura e no consumo. |
| list_files | Diretório autorizado e enumeração completa no limite do executor | Caminho e nome do membro exatos. Mudanças de identidade ou no conjunto de nomes invalidam a prova. Não prova o conteúdo dos arquivos. |
| save_note | Recurso new e criação exclusiva após autorização | Texto igual ao previsto, releitura e identificação do arquivo produzido. Reserva por plano, revisão e índice antes de escrever. Se interrompido, só admite reconciliação pela releitura do mesmo alvo. Não repete uma escrita incerta. |

[Contrato](../jarvis/completion.py) · [executor](../jarvis/tools.py) · [persistência](../jarvis/memory.py). A vinculação inclui ID, objetivo, revisão, instante da última mudança, índice e definição da etapa. A observação registra hash, identidade e tamanho, sem copiar o corpo lido no recibo. Um UUID identifica cada prova. A janela de validade é de 60 s no relógio monotônico. Falha, releitura do plano ou mudança de turno descartam a prova pendente. O consumo usa a instância emitida pelo executor e uma chave única na mesma transação SQLite da atualização otimista. Isso não cria uma transação atômica entre Windows e SQLite. Um arquivo pode mudar após a verificação.

Etapas antigas de título simples ainda podem ser consultadas. Para concluir precisam ser revisadas com contrato compatível. Ações sem verificador permanecem disponíveis fora dessa certificação. Um plano sem critério não deve autorizar o modelo a inventar um. Alterações de interface, aplicações e entregas 3D ainda precisam de validadores próprios.

## Escopo de fontes e esquecimento

- A busca fornece candidatos locais temporários. A criação ou revisão seleciona IDs explicitamente. Uma consulta, listagem ou retomada, isoladamente, não marca um plano como dependente. A identidade inclui instante de criação para evitar confusão após reutilização de um número.
- Uma etapa pode citar etapas anteriores. O banco materializa as origens transitivas. A revisão substitui os vínculos do trecho trocado. Ao revogar ou corrigir, os trechos atingidos deixam de integrar o contexto e o plano parcialmente afetado fica bloqueado para revisão. Se não sobrar etapa válida, o plano fica indisponível. O prefixo preservado não concede permissão para executar novamente.
- Vínculos antigos no nível do plano permanecem conservadores. Há uma busca de cópias literais em objetivos, notas, critérios e motivos. Paráfrases antigas sem origem declarada podem escapar. Correspondências literais curtas podem ocultar itens em excesso. Não se pode reconstruir com certeza uma proveniência que nunca foi salva.
- A versão de contexto invalida histórico, contexto provisório, navegação e cache do motor da sessão. A correção ou exclusão confirmada também limpa a conversa e a fila. O índice vetorial experimental é descartado quando muda a versão. Uniões derivadas da fonte removida ficam inativas. O aplicativo não possui resumos automáticos adicionais ou aprendizado de pesos em produção.
- Retirar do contexto não elimina fisicamente todas as cópias. Planos bloqueados e revisões antigas podem continuar no SQLite. Arquivos exportados, notas independentes, backups, páginas de disco e material enviado anteriormente a terceiros ficam fora do alcance da revogação. O motor testado neste ciclo usa loopback local. Nenhum provedor remoto recebeu a conversa pessoal nestes ensaios.

## Evidência de aprovação delimitada

[Primeiro observador](../evidence/benchmarks/m1-shadow.json) · [ativação inicial](../evidence/benchmarks/m1-active.json) · [comparação final](../evidence/benchmarks/m1-paired.json). As duas primeiras medições precedem o novo contrato. Na comparação final, cada braço usa o próprio código extraído do Git, SQLite temporário, arquivos reais fictícios, decisões programadas e autorizações simuladas apenas na pasta de teste. O braço antigo recebe título e ferramenta. O novo recebe também o recurso e o resultado esperado. O efeito medido é da mudança conjunta no contrato e na validação.

| Medida | 8419b9d | 6adb2d8 |
|---|---:|---:|
| Conclusões válidas aceitas | 12/12 | 12/12 |
| Conclusões indevidas aceitas | 30/48 | 0/48 |
| Notas com conteúdo divergente criadas | 6 | 0 |
| Chamadas em 100 saudações simuladas | 100 | 100 |
| Mediana do trecho observado | 7,330 ms | 4,307 ms |
| p95 do trecho observado | 9,587 ms | 8,192 ms |

São dez cenários com seis valores sintéticos cada. Os tempos medem da operação até a atualização, com o braço anterior executado primeiro. Misturam recusas e sucessos. Não demonstram aceleração da conversa. No intermediário f340615 o recibo já recusava notas incorretas, porém a escrita ainda acontecia. O indicador inicial também contava toda nota como esperada. Corrigidos executor e avaliador antes da rodada acima.

Critério atendido apenas para os contratos e cenários exercitados. Os testes adicionais cobrem alterações durante leitura, vencimento, troca de versão, repetição, retomada, revogação entre conexões e derivação entre etapas. A certificação global requer cobertura de outras ferramentas, correspondência entre a intenção original e o contrato, testes com modelo planejando em tarefas inéditas e observação de falhas externas.

### Reprodução

```powershell
python -m unittest discover -s tests -v
python -m benchmarks.paired_m1 711839
python -m benchmarks.cognitive_audit
python -m benchmarks.intelecto --run pilot
```

O benchmark pareado requer os dois commits e grava um arquivo exclusivo em results. Para repetir na mesma instalação, usar uma pasta experimental preservando o resultado anterior ou outra semente para uma rodada nova. O último comando carrega o Qwen local com as proteções de recursos e duas threads. Os demais não exigem inferência.
