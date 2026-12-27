# Recursos e roteamento · 0.8

## Como o perfil é escolhido

A escolha ocorre ao carregar o motor, com leitura dos recursos do Windows. As entradas são disponibilidade dos pesos já instalados, projetor, RAM física livre, VRAM dedicada ocupada, utilização de CPU e soma dos contadores de motores 3D. Essa soma é um indicador de pressão e pode exceder 100. O roteador não precisa saber qual jogo está aberto. As regras de pressão são específicas deste PC com RX 7600 de 8 GB e 16 GB de RAM.

- Sem 10 GiB de disco, 5 GiB de RAM livre ou com outro motor ativo, a carga é recusada.
- Acima de 3,5 GiB de VRAM ocupada ou atividade 3D agregada de pelo menos 70, o modo econômico usa o 2B Q8_0 na CPU. Exige pelo menos 5,25 GiB de RAM livre e CPU em até 65%. Usa prioridade abaixo da normal, duas threads, contexto de 6144 tokens, cache f16, lote 256, microlote 128, polling desligado e nenhuma camada na GPU. O servidor continua local, sem download ou upload.
- Com GPU disponível, o 4B Q4_K_M é preferido. Abaixo de 6 GiB livres ou acima de 3 GiB de VRAM usada, o 2B tem preferência. Uma janela anexada, imagem, pedido longo ou histórico com quatro turnos pode manter o 4B a partir de 5,75 GiB de RAM e até 2 GiB de VRAM usada. Com margem reduzida, são quatro threads e contexto 6144 ou 8192 para tarefas maiores. Com folga, são seis threads e contexto 8192.
- A visão só é pré-carregada a partir de 7 GiB de RAM livre e até 2,5 GiB de VRAM usada. Quando solicitada, exige 6 GiB e no máximo 3 GiB de VRAM usada. O caminho econômico usa texto e controles acessíveis. Um pedido de imagem com GPU ainda ocupada é adiado sem descartar o motor de CPU aquecido.
- A conversa reutiliza o motor carregado. A seleção não classifica intenção por palavras. No perfil econômico, o modelo recebe inicialmente as consultas de hora, sistema e descoberta. A descoberta pode expor os demais contratos e não concede permissões. As confirmações permanecem no executor.

## Durante a sessão

O monitor em segundo plano lê a RAM a cada segundo e mede VRAM por PDH quando o JARVIS usa Vulkan. Duas amostras consecutivas abaixo de 2,6 GiB livres ou a partir de 7,1 GiB de VRAM usada sinalizam liberação no fim do turno ou em repouso. Abaixo de 1,75 GiB de RAM ou a partir de 7,65 GiB de VRAM usada pelo sistema no perfil Vulkan, a interface solicita cancelamento. Em CPU a pressão sobre a VRAM não cancela a geração. O motor do JARVIS é descarregado após 45 s de inatividade em CPU, 75 s em Vulkan com margem reduzida e 150 s com folga. Uma nova carga reavalia a situação. Nenhum jogo é fechado.

## Ensaio real com Ride em execução

Windows 10, Ryzen 5 5500, RX 7600, 16 GB. Motor local llama.cpp b13721 CPU. O ensaio usa Session e um diretório descartável, sem a interface gráfica. Dados fictícios, sem permissão de escrita em aplicativos do usuário. As ideias de aquecimento, contexto enxuto, streaming e carga sob demanda vieram das pesquisas fornecidas sobre velocidade, tokens e modelos locais. Os tempos abaixo foram medidos novamente neste computador.

| Rodada | Carga | Aquecimento | Primeiro texto p50 | p95 | Consultas gerais aprovadas |
|---|---:|---:|---:|---:|---:|
| [Instruções iniciais](../evidence/benchmarks/economy-08-1.json) | 10,59 s | 16,77 s | 4,131 s | 4,189 s | 0/5 |
| [Instruções compactas](../evidence/benchmarks/economy-08-2.json) | 10,48 s | 11,64 s | 0,736 s | 0,870 s | 4/5 |
| [Variante descartada](../evidence/benchmarks/economy-08-3.json) | 10,30 s | 12,09 s | 0,806 s | 0,853 s | 2/5 |
| [Versão final](../evidence/benchmarks/economy-08-4.json) | 10,56 s | 11,78 s | 0,759 s | 0,783 s | 4/5 |

Cada pergunta geral é independente e começa com histórico vazio após aquecimento. O p95 é o máximo das cinco medições. A resposta precisa coincidir com o formato esperado e não chamar ferramentas. Na primeira rodada o modelo chamou o relógio em todos os casos. Na rodada final não houve consultas indevidas. O modelo respondeu 12 para 90 menos 8, cujo resultado é 82. O tempo total mediano das cinco respostas curtas foi 1,02 s, a taxa mediana foi 8,24 tokens/s e o mínimo de RAM livre observado foi 3,79 GiB. Não há medição de FPS ou de impacto em jogabilidade.

A sexta consulta verifica a chamada real de system_info, aprovada em todas as rodadas. No último ensaio o primeiro texto chegou em 4,14 s e a conclusão em 5,90 s. As duas mensagens adicionais com histórico compartilhado passaram no teste de retenção de uma cor. A carga e o aquecimento iniciais somam cerca de 22,3 s e não entram nas medianas. A amostra é pequena e respostas longas ainda dependem da taxa de geração.

Para reproduzir o ensaio com GPU ocupada e margem disponível, use `python -m benchmarks.economy`. Para verificar os testes de regressão, use `python -m unittest discover -s tests -v`. Os limites críticos foram testados com valores simulados para evitar provocar falta real de memória.
