# JARVIS 0.12.6 · sessão integrada no Windows

Código bf217a9, branch de desenvolvimento. O teste usa Ryzen 5 5500, RX 7600 8 GB, 16 GB de RAM, Windows 10, Qwen3.5 4B Q4_K_M com Vulkan e llama.cpp b13721. A sessão usa roteamento automático, contexto 8192 e temperatura zero. Evidências em [0126-loop](../evidence/benchmarks/0126-loop/manifest.json).

## O que muda pra quem usa

A janela principal mostra o catálogo em escopo na preparação e a cada pedido. Passe o ponteiro sobre o contador para ver o último resultado de cada ferramenta nesse pedido. Uma ferramenta registrada começa sem teste. Recusas e falhas aparecem no mesmo grupo. Um resultado positivo confirma a execução da ferramenta, sem provar que o objetivo foi atingido. O log distingue resposta, entrega sem prova e etapas verificadas. O microfone compacto agora chama a mesma função da janela principal.

A visão recebe até 800 caracteres da pergunta junto da imagem autorizada. O contador inclui a descrição intermediária. O OCR omite o metadado de janela e remove um prefixo de até três linhas apenas quando coincide com o título normalizado e ainda há conteúdo. Sem coordenadas, pode confundir texto idêntico no corpo com uma barra de título. A leitura por controles informa a limitação de acesso.

## Reprodução e critério

Execute cada comando separadamente na raiz do projeto no Windows, com os modelos locais disponíveis.

```
python -m unittest discover -s tests -v
python -m benchmarks.visual_agent --variant
python -m benchmarks.visual_agent
python -m benchmarks.control
python -m benchmarks.voice_paired
python -m benchmarks.loop
python -m benchmarks.score_loop results/loop-1798513430740275500.json
python -m benchmarks.run_intent_fidelity --model 4B --dialogue-mode incremental
```

Para repetir a pontuação use o novo arquivo gerado. Para conferir a evidência publicada use o caminho em evidence/benchmarks/0126-loop. Os níveis são descritivos. Os casos são de desenvolvimento, sem amostra reservada. O avaliador do percurso verifica fragmentos, sequência de ferramentas, decisões, gravações e integridade do arquivo. A revisão textual continua necessária.

O percurso aciona widgets Qt por código, com a janela principal, o modo compacto, fila, sessão, memória SQLite, arquivos e inferência reais. Usa pasta temporária, catálogo reduzido, janelas próprias, consentimento programado, diagnóstico desativado e áudio SAPI transcrito antes de preencher o campo. Não usa mouse físico, microfone, sites, contas ou dados pessoais. O ensaio de controle em separado altera checkboxes reais da maquete com aprovação programada. O reinício de sessão mantém o banco no mesmo processo.

## Resultados intermediários

- Primeiro percurso de 14 pedidos em loop-1798513234058859900. A contagem visual incluía só 38 tokens de saída do agente. A rodada ampliada registrou também 128 da descrição interna, total de 166 no pedido visual.
- Visão em visual-agent-1798513153158199600 e 1798513182398960100. O primeiro avaliador marcou 6/6 mas aceitou a barra junto do conteúdo. Na outra janela houve 3/4 porque faltou explicar o limite de leitura. Após correção, 1798513307453747600 e 1798513335383130300 tiveram 6/6 e 4/4, com revisão das respostas e estado inalterado. Incluem conversa e recusa. O filtro contra invenção de vídeo cobre só uma regressão conhecida.
- Controle em duas ordens, 6/6 estados conferidos. O arquivo control.json contém a projeção das respostas e controles, sem a trilha interna.
- Voz em 14 frases SAPI. Vosk teve WER de 14,86% e mediana de 910 ms. Whisper Small teve 5,41% e 3705,5 ms. A métrica penaliza grafias numéricas equivalentes. No caso 11, Vosk trocou dezessete por sete e o Whisper produziu 17.

## Percurso de referência

O relatório loop-1798513430740275500 passou em 16 de 19 verificações automáticas. O último pedido de OCR acertou o título com uma frase a mais, apesar de ter sido pedido apenas o título. A verificação mede presença da resposta e ausência da barra, sem garantir formato exato.

| Nível | Verificações | Escopo |
|---|---|---|
| Fácil | 2/2 | cálculo e leitura real de arquivo |
| Médio | 2/2 | nome temporário e correção |
| Difícil | 4/4 | interrupção, retomada, recusa e nota autorizada |
| Extremo | 4/4 | gravação e recuperação após reinício da sessão, OCR e pixels |
| Exploratório | 4/7 | cancelamento da escrita, voz, projetos semelhantes e janela inédita |

No desafio Coral, o usuário informou a associação no próprio turno. Uma busca vazia levou a uma resposta de desconhecimento. Depois da inversão e da interrupção, o agente leu o arquivo correto, mas respondeu 17 em vez de 46. Todas as leituras preservaram o arquivo e apenas a nota MARFIM foi escrita. A falha é de interpretação mesmo com ferramenta bem-sucedida.

| Medida | Resultado |
|---|---|
| 16 pedidos com motor carregado | mediana 701 ms, p95 4571 ms |
| 3 pedidos com carga | mediana 15860 ms, p95 16029 ms |
| Geração por pedido | mediana 66,55 tokens/s |
| Tokens de entrada acumulados, inclusive reuso | 46589 |
| Tokens de saída | 583 |
| Síntese e transcrição da pergunta de voz | 4672 ms adicionais aos 525 ms da resposta |

Tempo do envio até o resultado na interface. Mediana convencional e p95 por posto superior. Nos grupos pequenos o p95 é o máximo. A carga inclui uma abertura inicial, uma retomada e uma recarga após revogar a janela para limpar o cache. Não remover essa proteção para melhorar a métrica.

## Distribuição local

225 testes passaram. O executável JARVIS-0.12.6.exe foi gerado lado a lado. SHA-256 conferido `9cdc1733e2d834d5505e7b5258f3f3b4ae2f48ca4cdc2070b25e1f67f5215225`. O teste --check-ui retornou 0. Os ensaios de inferência usaram Python. O atalho Iniciar JARVIS.cmd carrega o código local. A versão anterior continua disponível.

## Direção e limites

Uma sessão por usuário, com projetos isolados e estado revisável. Voz, texto, tela e ferramentas devem consultar o mesmo objetivo e respeitar mudanças de escopo. A lista de ferramentas é um primeiro diagnóstico. Continuam pendentes a validação de saúde por serviço, recuperação automática reversível, painel ampliado, continuidade em tarefas longas, revisão independente e testes no microfone físico. A troca com outra IA exigirá escolher o mínimo de dados e obter aprovação para transmissão externa. Nenhum dado desta rodada foi enviado a outro assistente. A prioridade continua sendo M3 antes de ampliar autonomia.

## M3 e tentativas de correção

O piloto incremental de seis casos de desenvolvimento manteve 6/6 nos critérios críticos e 3/6 em todos os campos. IF-002 errou os efeitos permitidos, IF-003 errou classe e proibições e IF-006 errou proibições. O piloto pequeno não substitui a série ampliada de 40 casos.

Em `python -m benchmarks.loop --candidate`, uma instrução adicional deu prioridade aos fatos da conversa. A variante teve 16/19 nos mesmos pedidos e 1/3 nos extras, total de 17/22. No turno boundary, consultou memória, listou a pasta e leu uma nota sintética irrelevante. O limite foi apenas sugerido em linguagem natural. Não promover. Em transfer_swap o modelo somou 29 e 83, em vez de trocar as quantidades. O avaliador original aceitava o 29 intermediário e passou a verificar o último número. Essa heurística ainda exige revisão humana.

O ensaio `python -m benchmarks.scope` começou diálogos novos, com outro contrato e catálogo vazio. A resposta inicial Sul foi correta sem acesso ao PC. A troca falhou e a resposta seguinte permaneceu incorreta. Na segunda família, a troca produziu 54 e depois 59. Resultado exato de 3/7. A ausência de ferramentas impede leituras nesse ensaio. Como o contexto também mudou, não se pode atribuir diferenças de qualidade apenas ao catálogo.

Próximo experimento proposto para M3, ainda sem efeitos, é testar atualizações de estado por entidade, com origem no turno, identificador separado e versões anteriores. Comparar com histórico simples em exemplos novos e exigir que uma troca preserve as duas quantidades. A decisão de permitir efeitos deve ficar fora do texto gerado.
