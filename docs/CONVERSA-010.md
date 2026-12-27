# Conversa local · 0.10.0

![Barra com chamada por voz](barra-010.png)

A barra escuta localmente ao abrir. Diga “Assistente” e o pedido na mesma frase ou digite e pressione Enter. Durante a conversa falada, espere a resposta terminar antes de continuar. O próximo turno aceita até 12 segundos de áudio sem vocativo. Após silêncio, volte a chamar. Clique no microfone para silenciar. Esc na barra também interrompe a tarefa. O estado de silêncio vale até reativar ou reabrir o programa.

O reconhecimento não identifica o dono. Vozes de terceiros e áudio reproduzido no ambiente podem acionar a barra. Silencie em locais compartilhados. Os pedidos seguintes à ativação podem ser enviados ao modelo local mesmo sem repetir a chamada. A tela continua sob demanda. A barra não grava vídeo contínuo.

## Funcionamento

- A espera usa blocos PCM de 100 ms e reutiliza 20 buffers WinMM. O detector mantém os três blocos mais recentes e começa a transcrição após detectar voz em dois blocos. A espera encerra a frase após 600 ms de silêncio. Os turnos seguintes usam 800 ms. A fala em espera é transcrita localmente pelo Vosk. Sem o vocativo no início, o resultado é descartado. Nenhum áudio é salvo pelo programa.
- “Jarvis” e “Járvis” também são aceitos se transcritos corretamente. A síntese em português provocou três transcrições como “árvores”, que não ativa o assistente. O vocativo só abre a conversa. A escolha de ferramenta é do modelo.
- Ao digitar, a barra cancela a espera e ignora eventos atrasados. A captura é suspensa durante respostas. O microfone físico, ruído ambiente e falsos acionamentos ainda precisam de avaliação.
- O modelo pode buscar um fato pessoal e propor correção ou exclusão pelo ID recuperado na mesma tarefa. A confirmação exibe o texto. O registro é conferido novamente antes da alteração. Excluir remove apenas a versão escolhida. Correções mantêm a anterior inativa. A verificação dessas ferramentas usou banco em memória. A escolha pelo Qwen para esses pedidos ainda não foi medida.
- O editor manual e os gráficos saíram da navegação. O diagnóstico local registra contagens, chamadas, tempos e estado em `state/diagnostico.jsonl`. O comando interno `python -m benchmarks.diagnostics` calcula p50 e p95 por posição superior entre turnos respondidos e separa erros na contagem de tentativas. O resumo não diferencia versões históricas.

## Ensaio

Windows, Ryzen 5 5500, 16 GiB, RX 7600, RIDE aberto. Qwen3.5 2B na CPU com duas threads. O comando `python -m benchmarks.handsfree --real` usa SAPI em memória, Vosk real, barra fora da tela e banco temporário. Substitui o dispositivo por áudio sintético entregue sem esperar tempo real. Uma frase sem chamada deve ser ignorada antes de “Assistente, que horas são?”. A ferramenta precisa registrar sucesso e a resposta precisa produzir áudio. O teste não mede o atraso até o som sair pelos alto-falantes.

O tempo de turno começa no processamento do pedido, após o reconhecimento. A preparação inicial ocorre à parte. O primeiro ensaio consultou o relógio em 2,34 s, produziu texto em 4,03 s e terminou em 8,47 s. Uma instrução experimental de concisão levou o modelo a responder sem consultar o relógio. O ensaio foi interrompido pela verificação e a instrução foi revertida. Com pausa reduzida e relógio em segundos, a consulta voltou a ocorrer, o primeiro texto levou 4,29 s e o total foi 10,07 s. A pausa menor economiza dois blocos de silêncio no detector. Não se demonstrou ganho de inferência.

A repetição no commit 8a0be69 levou 27.07 s para preparar o motor. A ferramenta respondeu em 2,78 s desde o início do turno. Primeiro texto em 4,39 s, turno completo em 8,69 s e geração de 6,97 tokens/s. A suíte registrou 132 aprovações e uma omissão por indisponibilidade de link simbólico.

[Resultados sem dados pessoais](../evidence/benchmarks/handsfree-010.json). Os ensaios usam variantes diferentes e não formam uma série para estimar p95 de produção.

O executável local passou em `--check-ui`. SHA-256 `56F2C33B0AC0DCA27EB743CAB87C57AA996CD5CDE9628AE8E546AC3205FA2ACA`. Para retornar à versão anterior use o executável 0.9 após fechar a sessão atual. Não abra duas sessões no mesmo diretório.
