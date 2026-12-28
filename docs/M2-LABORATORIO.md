# M2 · laboratório de modelos de mundo e transferência

**Decisão experimental.** Conservar o fluxo atual de conversa. Testar no laboratório uma tabela de fatos versionados, com dependências explícitas e confirmação externa. Adiar a integração do índice de grafo, do raciocínio formal e de qualquer escalonamento para outro modelo. Não houve treinamento de pesos, envio de dados externos ou intervenção em aplicativos do usuário.

[Modelo e capacidades](../benchmarks/world_lab.py) · [experimentos](../benchmarks/m2_trials.py) · [resultados reservados](../evidence/benchmarks/world-heldout.json) · [manifesto SHA-256](../evidence/benchmarks/m1-m2-manifest.json)

## 1. O que o ambiente permite aprender

Cada registro tem chave, classe, valor, origens, revisão e indicador de validade. Pode representar objetivo, subobjetivo, restrição, decisão, hipótese, conhecimento confirmado ou incerto, dependência causal, recurso, capacidade, evidência ou resultado esperado. Uma modificação cria nova revisão, invalida dependentes e mantém informações independentes. Reconfirmação exige a versão correta e pais válidos. A ordem de inserção é topológica. A fila de reconstrução segue essa ordem. Não permite ciclos nem infere relações causais a partir de uma dependência de dados.

Exemplo de projeto com duas entregas. Trocar a unidade de uma tabela invalida o cálculo e o gráfico derivados. O texto introdutório continua válido se não depender dessa unidade. Se um trabalhador entregar o gráfico antigo depois da correção, sua revisão vencida impede a confirmação. Em tarefas desconhecidas, o problema difícil será extrair as dependências corretas. Neste protótipo elas são fornecidas.

A inspiração para separar entidade, atividade e derivação é o [modelo PROV](https://dvcs.w3.org/hg/prov/raw-file/default/model/prov-dm.html). O princípio de recomputar somente partes afetadas vem da [computação incremental](https://arxiv.org/abs/1609.05337). Planejamento com [modelos de mundo](https://arxiv.org/abs/2305.14992) sugere prever estados seguintes. [Planejamento hierárquico](https://arxiv.org/abs/2605.07707) sugere decompor um objetivo em métodos alternativos. O ensaio atual só implementa dependências, revisão e reconfirmação.

### Comparação de representações

Semente 778063 sorteada após congelar o protótipo f6176a3. Vinte instâncias por tamanho, com cinco raízes e um a três pais para os demais registros. Um oráculo recalcula integralmente um valor por nó. Comparamos os conjuntos alterados com três estratégias. A linear descarta o sufixo inteiro. A tabela varre os pais em ordem. O grafo mantém um índice reverso. As duas últimas representações expressam as mesmas relações. Alternamos a ordem de medição. Tempos em microssegundos, mediana e p95 por posto superior.

| Registros | Descartes indevidos do sufixo, soma | Construção tabela | Consulta tabela | Construção índice | Consulta índice |
|---|---:|---:|---:|---:|---:|
| 32 | 289 | 19,9 / 28,5 | 16,3 / 18,5 | 37,6 / 44,5 | 3,9 / 9,8 |
| 128 | 1.478 | 67,4 / 107,4 | 45,7 / 68,1 | 108 / 174,4 | 4,6 / 21,9 |
| 512 | 6.515 | 281,2 / 423,4 | 172,1 / 262,2 | 425,2 / 632,2 | 9,2 / 85,1 |

Tabela e índice acertaram 60/60. A vantagem observada está na consulta repetida. O custo de reconstrução da fila completa, persistência, extração por LLM e consumo de RAM do índice não entraram nos tempos. Começar simples. Só manter índice se o mesmo estado receber revisões suficientes para compensar construção e memória.

## 2. Aprendizagem causal

Em um simulador com três entradas binárias, há oito intervenções e 18 hipóteses de mecanismos com dois pais. O algoritmo mantém hipóteses compatíveis, escolhe a intervenção que mais equilibra suas previsões, registra a previsão antes de observar o resultado e elimina alternativas incompatíveis. A hipótese anterior pode ser descartada por contraexemplo. O oráculo não fornece sua tabela ao aprendiz. O espaço de hipóteses foi definido pelo experimento.

[Primeira rodada](../evidence/benchmarks/world-initial.json) e [rodada reservada](../evidence/benchmarks/world-heldout.json). Quatro layouts por mecanismo, 72 pares, com repetições. Os 18 mecanismos são conhecidos como possibilidades. A avaliação reservou novas instâncias, permutações e perturbações, sem demonstrar descoberta geral de leis inéditas.

| Pergunta | Controle | Resultado |
|---|---|---|
| Identificação com até quatro intervenções | Sorteio sem reposição | 31/72 aleatória e 56/72 informativa |
| Transferência para posições novas | Repetir posições do layout anterior | 12/72 por posição e 72/72 com papéis estáveis e hipótese anterior |
| Regra trocada por outra na família | Hipótese anterior contradita | 72/72 abandonadas e nova regra identificada com até cinco consultas |
| Exceção inédita em uma das oito entradas | Aceitar a regra candidata sem desafio | 0/72 abstenções corretas |
| Mesma exceção com um teste novo | Tentar refutar em uma entrada distante | 27/72 abstenções corretas |
| Mesma exceção com conferência completa | Testar todas as entradas restantes até o primeiro conflito | 72/72 abstenções corretas e 72/72 regras estáveis mantidas |

No primeiro piloto a regra ternária de maioria enganou o algoritmo. Na segunda rodada a exceção altera um único bit em uma tabela conhecida. São desafios diferentes. As comparações pareadas de verificação são feitas dentro da segunda rodada. A transferência recebeu mapeamento dos papéis e experiência prévia do mesmo mecanismo. Não equivale a reconhecer autonomamente uma interface real. A conferência exaustiva precisou de 2,14 intervenções adicionais em média nos casos de exceção, chegando a oito estados totais em regras estáveis. Em problemas grandes, usar testes discriminantes com orçamento e deixar incerteza explícita.

As bases metodológicas são [CausalWorld](https://arxiv.org/abs/2010.04296) e [Active Causal Discovery Benchmark](https://arxiv.org/abs/2609.31675). O laboratório não executa esses benchmarks publicados.

## 3. Competências e esforço adaptativo

O objeto Capability guarda contrato, versão, dependências, limitações, condições e observações com caso, resultado, custo e referência de evidência. O teste exige ambiente compatível, três casos distintos e três provas independentes distintas sem falha da versão atual. É uma heurística conservadora de laboratório. Cinquenta repetições idênticas não bastam. Troca de versão, uma falha ou ausência de dependência altera o diagnóstico. Ainda falta medir calibração, distinguir falhas transitórias e renovar provas em condições novas. Não autoriza novas ferramentas.

O esboço de duas velocidades usa sinais estruturados. Sem lacuna ou conflito, manter uma resposta direta. Diante de afirmação testável sem base suficiente, procurar verificador barato. Se houver conflito e alternativa já validada, avaliar o segundo modelo. Lacuna externa só permite pesquisa autorizada. A função experimental não executa essas ações. A detecção dos sinais ainda precisa ser treinada ou validada separadamente. O plano é estimar valor esperado pela redução de erro observada por classe de problema, descontando latência e pressão de memória. Referências para [decisão rápida ou deliberada](https://arxiv.org/abs/2508.16636) e [alegações em desacordo com o contexto](https://arxiv.org/abs/2609.20812).

## 4. Conversa e raciocínio real em português

[Piloto inicial](../evidence/benchmarks/intelecto-0937bbb.json) e [repetição](../evidence/benchmarks/intelecto-6adb2d8.json). Qwen3.5 2B, CPU, duas threads, KV F16, 6.144 tokens, llama.cpp b13721, sem visão ou execução de ferramentas. Cinco turnos em quatro casos. Mesmos textos e respostas nas duas versões, uma chamada por turno. Primeiro texto da saudação em 689 e 681 ms. A saudação foi repetitiva. Houve erro de ordem, uma resposta internamente contraditória, inversão de taxas após correção e aceitação de regras incompatíveis. O M1 protege o processo de conclusão. Não se observou ganho intelectual nesse piloto.

O conjunto [intelecto](../benchmarks/intelecto.py) inclui também perguntas sobre criatividade com restrições, explicação científica, causalidade, profundidade e continuidade. Essas provas mais longas ainda não receberam avaliação humana cega. O desenho foi informado por [MultiChallenge](https://arxiv.org/abs/2501.17399) e estudos de [modelos em português](https://arxiv.org/abs/2603.03543). Avaliar cada dimensão de 0 a 4, com exemplos reservados e dois avaliadores. Zero corresponde a erro central ou fuga do pedido, dois a resposta útil com lacuna relevante, quatro a resposta precisa, natural e adaptada à correção. Extensão não recebe pontos.

### Teste que separa interpretação de cálculo

[Protocolo](../benchmarks/pt_order.py) congelado em ad99333 antes da semente 324739. [Respostas brutas](../evidence/benchmarks/pt-order-324739.json). Seis problemas novos com três letras e duas relações. A ordem dos braços alterna. Mesmos pesos, limite de tokens, temperatura e máquina. Cada braço usa uma única inferência. No braço direto o modelo devolve a ordem. No formal extrai dois pares e um enumerador aceita somente solução única, sem consultar o gabarito.

| Medida | Direto | Extração e verificação |
|---|---:|---:|
| Corretas | 1/6 | 3/6 |
| Ordem errada aceita | 4/6 | 0/6 |
| Resposta inválida ou sem solução única | 1/6 | 3/6 |
| Mediana total após aquecimento | 1,572 s | 2,636 s |

A segunda abordagem resolveu dois casos adicionais, com aumento de cerca de 1,06 s na mediana. O gargalo observado foi a tradução da frase em relações. Um conjunto errado de relações ainda pode ter solução única. A amostra não sustenta promoção automática. O próximo controle é igualar o custo de geração, variar enunciados, incluir relações impossíveis ou ambíguas e validar extração em famílias reservadas.

## 5. Verificação e limites

```powershell
python -m benchmarks.verify_m1_m2
python -m unittest discover -s tests -v
```

O verificador local confere hashes normalizados em LF, reexecuta decisões sintéticas e recalcula pontuação das saídas salvas do Qwen. Não reexecuta o modelo. Para uma nova rodada, usar sementes ainda não usadas com os comandos abaixo. A segunda linha inicia o Qwen com duas threads, sem rede externa, microfone, GPU ou ferramentas.

```powershell
python -m benchmarks.m2_trials 918640
python -m benchmarks.pt_order 918641
```

Os resultados de interface são tratados separadamente pelo smoke test do executável. FPS e custo de percepção visual não foram medidos neste ciclo. Nada no laboratório habilita captura contínua, delegação externa ou escrita em aplicativos pessoais.
