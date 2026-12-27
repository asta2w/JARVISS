# Aprendizado local · versão 0.6

## Memória

A revisão acontece ao abrir **Memória → Revisar pares**. A comparação usa igualdade de texto normalizado, rótulos iguais com valores a comparar e termos em comum. Só considera registros ativos da mesma categoria. Preferências de estilo têm seu próprio fluxo. Os pares apresentados são hipóteses e podem incluir alarmes falsos. O limite é de 24 sugestões por consulta e 24 candidatos recentes por termo. A análise lexical pode deixar passar contradições ou paráfrases.

A união exige confirmação e verifica de novo as duas origens na transação. O banco mantém os registros originais inativos com data e fonte. A tabela memory_reviews liga os dois IDs à nova versão, com a data da revisão. Manter separadas dispensa a sugestão. A reversão restaura os originais e desativa o registro consolidado. Se o novo registro foi corrigido ou uma origem foi apagada, a operação é recusada. A exclusão de uma memória também remove os vínculos de revisão que a referenciam. Versões já salvas separadamente continuam existindo até serem excluídas.

## Rotinas de leitura

O chat observa, ao final do turno, sequências ordenadas de duas a quatro ferramentas de leitura distintas. Cada retorno precisa atender às verificações do seu contrato. Uma chamada recusada, uma falha, cancelamento, uma janela anexada ou uma etapa fora da lista impedem o registro. O êxito técnico de uma consulta não garante que o usuário ficou satisfeito com a resposta.

A tabela routines guarda nomes de ferramentas, versão, contador, ID aleatório da última tarefa registrada, datas e estado. Ela não guarda textos, caminhos, valores consultados ou argumentos. Após duas observações, **Memória → Rotinas** apresenta a proposta. A simulação compila as etapas em um registro isolado de ferramentas fictícias e verifica a ordem e o cancelamento. Ativar pede confirmação. Apenas a interface local decide sobre ativação e revogação.

Uma rotina ativa ganha um contrato tipado disponível ao modelo. Em cada uso as etapas recebem argumentos novos e passam pelas mesmas validações das consultas avulsas. As leituras possíveis são relógio, dados do sistema, listagem da pasta autorizada, leitura de arquivo e busca de lembranças. Cada etapa precisa ter parâmetros conhecidos de antemão. Não existe execução de scripts, reprodução de cliques, alteração de dados nem ampliação das permissões. O limite é de quatro rotinas ativas. A desativação é conferida inclusive em ferramentas já registradas. As tabelas novas usam CREATE TABLE IF NOT EXISTS e preservam os dados das versões anteriores.

## Roteamento e interface

O chat e a barra flutuante consultam os pesos já existentes na carga. O 4B é prioritário pela evidência anterior em tarefas com ferramentas. Entre 5 e 6 GiB de RAM livre ou acima de 3 GiB de VRAM ocupada, o roteador prefere o 2B se disponível. A proteção geral impede iniciar abaixo de 5 GiB de RAM livre, acima de 3,5 GiB de VRAM ocupada, com menos de 10 GiB livres no C ou com outro motor ativo. Visão exige pelo menos 6 GiB de RAM livre e no máximo 3 GiB de VRAM ocupada e projetor compatível. Um motor aquecido é reutilizado. A seleção por complexidade de cada pedido ainda precisa de avaliação em tarefas reais.

O painel **Atividade** reúne tempo, tokens e chamadas. O histórico operacional continua local. Se a preparação falhar, a fila com pedidos fica pausada para retomada. O modo de verificação do executável abre e testa a interface fora da tela, com o motor desligado.

## Evidências

- Base d4ceb16 com 62 testes aprovados e um ignorado por falta de suporte à criação de links simbólicos. Nesta versão foram 85 aprovados e o mesmo teste ignorado.
- O ensaio de aprendizado usa SQLite e arquivos temporários reais, com entradas fictícias, 102 registros, 30 rodadas, Ryzen 5 5500, 16 GB e RX 7600. A medição exclui inferência, tempo de aprovação e interface. A preparação dos termos uma vez por registro reduziu o custo da revisão.

| Operação | p50 antes | p95 antes | p50 depois | p95 depois |
|---|---:|---:|---:|---:|
| Busca de pares | 22,44 ms | 24,57 ms | 2,23 ms | 3,77 ms |
| Rotina de listar e ler arquivo | 1,16 ms | 1,72 ms | 1,07 ms | 1,47 ms |

Os números da rotina indicam a variação entre ensaios. A otimização afetou a comparação de pares. [Amostras anteriores](../evidence/benchmarks/learning-06-antes.json) e [amostras posteriores](../evidence/benchmarks/learning-06-depois.json).

O Ride estava aberto. A verificação do Nomic recusou a carga. Não foram feitas medições novas de inferência ou de desempenho em jogos. A busca lexical permanece ativa. O próximo ensaio deve avaliar o Qwen com rotinas aprovadas, recusadas e irrelevantes, incluindo pedidos nos quais só uma etapa é necessária.

## Reproduzir localmente

```powershell
python -m unittest discover -s tests -v
python -m benchmarks.learning
python scripts/build.py
Start-Process -FilePath .\JARVIS.exe -ArgumentList '--check-ui' -WindowStyle Hidden -Wait -PassThru
```

Com os jogos e motores encerrados, os testes de integração disponíveis são `python -m benchmarks.executable` e `python -m benchmarks.memory_semantic --run --label nomic-06-isolado`. Use um rótulo novo a cada medição. O executável e os pesos locais ficam fora do repositório.
