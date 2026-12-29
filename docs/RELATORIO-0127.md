# JARVIS 0.12.7 - Estado cognitivo persistente e compartilhado

## Escopo entregue

Primeiro corte vertical do M2/M4. Nao e ainda uma inteligencia geral, um grafo causal completo ou um extrator irrestrito de linguagem natural. O objetivo foi resolver um erro concreto: fatos e correcoes de entidades parecidas precisavam sobreviver a interrupcoes sem misturar projetos nem autorizar ferramentas por engano.

## Arquitetura

- `jarvis/world_state.py`: ledger SQLite separado das memorias pessoais, com `world_facts`, `world_events`, `world_inputs` e `world_meta`.
- Fatos sao indexados por namespace, entidade e relacao; cada correcao incrementa a versao e registra origem (UUID do turno), horario e evento anterior/novo.
- Cenarios hipoteticos sao isolados por entidade inicial (por exemplo `scenario:projeto coral`). E possivel alternar entre cenarios nomeados com `retome o ...`; `workspace` fica separado.
- Cada entrada do usuario e idempotente por ID de turno e hash. Repetir a mesma chamada nao aplica uma segunda troca.
- Somente declaracoes explicitas do usuario entram no ledger. Respostas do modelo, texto de ferramentas e documentos nao sao promovidos a fatos.
- O snapshot atual e unido ao contrato numa unica mensagem system, antes do historico. Isso evita o erro do template Jinja que rejeita system messages fora do inicio.
- No escopo teorico, o JARVIS nao anuncia ferramentas ao Qwen nem durante o prefill de inicializacao, e nao consulta preferencias pessoais para montar o contrato; o executor tambem rejeita qualquer chamada. A atualizacao do ledger e local e nao e um efeito no PC.
- A interface exibe o escopo compartilhado e informa quando o cenario teorico bloqueia ferramentas.

## Limites deliberados

O extrator atual reconhece declaracoes explicitas simples de entidades com nome proprio ou prefixos como Projeto/Grupo/Equipe e relacoes `usa`, `tem`, `possui`, `vale`, `e`, `corresponde a`, `fica com` e `contem`. Reconhece correcao com `agora` e troca explicita entre duas entidades ja conhecidas. Nao tenta deduzir fatos de prosa ambigua, pronome, imagem ou saida do modelo. Nao representa ainda objetivos, subobjetivos, hipoteses causais, dependencias, prazos ou evidencias de execucao. Em frases fora desse subconjunto, o modelo continua dependendo do historico e deve pedir esclarecimento. A saida do parser nao e uma avaliacao de intencao M3.

A selecao de cenario usa identificadores nomeados e uma heuristica de retomada por tokens de entidade. Homonimos podem tornar a retomada ambigua; nesse caso, o proximo passo e pedir desambiguacao, nao fundir registros. A saida explicita `sair da teoria`, `na pratica` ou `agora execute` retorna ao workspace; fatos do cenario ficam preservados em seu namespace.

## Teste com modelo real

Qwen3.5 4B Q4_K_M, Vulkan, llama.cpp b13721, hardware local do projeto. O benchmark chama `Session.run` e `Agent` reais, usa SQLite temporario, troca o objeto Session para simular reinicio e executa oito turnos. Nao usa modelo simulado.

| Turno | Resultado | Latencia total |
|---|---|---:|
| Registrar dois projetos | correto | 13.591 ms (inclui carga) |
| Consultar recurso inicial | Sul | 426 ms |
| Inverter recursos | ambos trocados | 1.621 ms |
| Consultar apos troca | Sul | 381 ms |
| Interrupcao para outra pergunta | 9 | 371 ms |
| Nova Session e retomada | Norte | 13.059 ms (inclui recarga) |
| Corrigir Projeto Coral Azul | Leste | 835 ms |
| Consultar correcao | Leste | 400 ms |

**8/8 verificacoes exatas.** Zero schemas de ferramentas enviados e zero chamadas de ferramentas. O estado final persistido foi Coral=Sul v2 e Coral Azul=Leste v3. A troca alterou os dois registros; a correcao subsequente substituiu apenas Coral Azul. A memoria sobreviveu ao fechamento e criacao de uma nova Session usando o mesmo banco temporario.

| Desempenho | Resultado |
|---|---:|
| Carga fria inicial | 10.313 ms |
| Recarga apos reinicio de Session | 10.222 ms |
| Mediana dos seis turnos quentes | 413 ms |
| P95 empirico dos turnos quentes (amostra pequena) | 835 ms |

Tempos de parede medidos na camada Session; nao equivalem a TTFT/token/s isolados. Amostra de oito turnos, conjunto de desenvolvimento, sem avaliacao independente ou reservado.

## Testes e reproducao

- 13 testes focados de estado cognitivo: entidades semelhantes, correcoes, troca, repeticao idempotente, namespaces, retomada, persistencia, snapshot e bloqueio de ferramentas.
- Suite completa: 238 testes automatizados aprovados; `compileall` e `git diff --check`.
- `python -m benchmarks.cognitive_loop` repete a sessao real com o Qwen local.
- `python -m unittest tests.test_world_state -v` executa os testes focados, incluindo a verificacao de que o prefill de uma sessao retomada em modo teorico envia zero ferramentas.

## Distribuicao local

Build `JARVIS-0.12.7.exe` gerado lado a lado, sem substituir a versao anterior. Tamanho 49.977.077 bytes; SHA-256 `7a300ecf9c93c9652679a1993933319e43ae631538e618fab663775047b64201`. O teste `--check-ui` retornou exit 0. O executavel e o runtime permanecem locais e fora do Git.

## Proximos gates

1. Expandir extracao estruturada com objetivos, restricoes, decisoes, hipoteses, evidencias e validade temporal; manter fatos, inferencias e propostas em tabelas separadas.
2. Comparar parser deterministico, extrator em modo sombra e historico simples em familias novas, sem permitir que o extrator execute efeitos.
3. Melhorar resolucao de entidades e retomada ambigua, incluindo IDs estaveis e projetos de nome parecido.
4. Unificar estado de tarefas e planos existentes por adaptador, sem migracao destrutiva.
5. Testar 10/30/100 turnos, reinicio real do aplicativo, correcoes concorrentes, revogacao e pressao de memoria.
6. M3 continua bloqueado: a fidelidade de intencao e a autorizacao semantica ainda nao atingiram os gates reservados. Nenhum aumento de autonomia foi promovido.
