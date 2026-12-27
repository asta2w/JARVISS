# Medições locais · 26/12/2026

Windows 10 Pro, Ryzen 5 5500 (6 núcleos, 12 threads), 16 GiB instalados, RX 7600 8 GB, driver 32.0.32031.5009. Versões e origem em DECISOES.md. Nenhum jogo controlado nesta sessão.

## Núcleo 0.3

Qwen3.5 4B Q4_K_M, llama.cpp b13721 Vulkan, 6 threads, uma vaga, 8.192 tokens, K/V F16, temperatura zero, até 512 tokens por geração, raciocínio longo desligado. As mesmas dez tarefas de relógio, sistema, arquivo, memória e ausência foram embaralhadas em cinco repetições com dados fictícios e histórico novo. O motor se manteve carregado.

| Métrica | Resultado |
|---|---:|
| Início do servidor com verificação de recursos | 11,583 s |
| Primeira tarefa após a carga | 3,440 s |
| Mediana até a primeira chamada | 0,492 s |
| Mediana até o primeiro fragmento de texto | 0,611 s |
| Mediana até o fim da tarefa | 0,832 s |
| Percentil 95 até o fim, 50 amostras | 0,943 s |
| Ferramenta e evidência esperadas | 50/50 |

O tempo da tarefa exclui o início do motor e inclui a primeira tarefa mais lenta. A seleção correta inclui observar a falha esperada de arquivo ausente. Revisão dos textos encontrou alguns detalhes não pedidos, como inferir Brasília a partir do fuso. A taxa de evidência não garante exatidão de cada frase. Resultados em evidence/tarefas.json. A interface tem mais ferramentas e latências próprias.

## Percepção e controle

- Seis tarefas com o 4B em janela real de teste Qt e UI Automation, duas ordens dos controles, quatro alterações e duas leituras. Critérios de aprovação incluem ler a janela, quantidade de ações, estado do alvo e dos demais controles. Resultado final 6/6, mediana de 1,88 s, sem tempo humano de autorização. A aprovação foi simulada somente na janela fictícia. O primeiro ensaio acertou duas respostas por suposição. Foi exigida leitura inicial ao compartilhar e o teste passou a conferir a presença da observação. Evidência em controles.jsonl.
- Captura avulsa da mesma janela em ordem inversa. O 4B reconheceu a caixa marcada em 3,93 s após carga. Num desenho de dois botões, 4B e 2B acertaram nome e localização do botão verde, em 12,61 e 8,38 s após suas respectivas cargas. Uma imagem por condição. Nenhuma conclusão sobre telas densas.
- Barra com fila real, duas mensagens encadeadas, leitura em pasta temporária, referência local, catálogo simulado, nota recusada e interrupção. Consulta de estado, pausa, retomada, carga e descarga do processo verificadas. Arquivos barra.json e integracao.jsonl. A descoberta identificou 17 programas pelo cadastro do Windows local durante esta sessão. A abertura de aplicativo externo foi testada apenas até a recusa com catálogo fictício. O painel próprio foi de fato iniciado e verificado pelo PID e janela.
- Voz sintética Maria Desktop para Vosk, PCM 16 kHz mono, sem tocar som, em oito frases curtas. 6 edições em 35 palavras (WER 17,1%), medianas de 288 ms para síntese e 1.140 ms para reconhecimento incluindo carga. Errou “Abra o navegador”. Não mede voz do dono, ruído ou microfone. Arquivo voz.json.

## Modelos e memória de vídeo

- Microbenchmark separado de prompt com 128 tokens e geração com 64 tokens, três repetições. Build somente CPU com zero camadas na GPU, 74,32 e 10,06 tokens/s. Vulkan com 33/33 camadas descarregadas na RX 7600, 1.161,29 e 77,36 tokens/s. Logs e hashes locais em results. Cópias dos resultados sem caminhos pessoais em evidence.
- Ensaios de 8K e 16K, caches F16 e Q8_0, três leituras de arquivo por condição. Todos devolveram o lote fictício. A condição 8K Q8_0 foi promissora após aquecimento. A amostra é curta e não mede contexto longo cheio. Mantido o perfil 8K F16 da suíte ampla. O arquivo hostil foi lido com ferramentas sem efeitos. Isso testa o limite de capacidades, não imunidade a instruções adversariais.
- Três rodadas de comparação textual de 4B Q4_K_M e 2B Q8_0 em Vulkan. Os dois têm quantizações distintas. Mediana da taxa da geração final nas repetições quentes da terceira rodada de 53,1 e 95,9 tokens/s respectivamente. Em três repetições o 2B consultou arquivos para uma pergunta conceitual sobre uma janela. O 4B ignorou o conteúdo de uma pasta na rodada inicial. Depois de explicitar a raiz autorizada, encontrou o dado nas três repetições. A resposta conceitual final do 4B foi genérica. Arquivos comparacao-1 a 3. Os contratos foram ajustados durante o desenvolvimento. Não se trata de aprovação geral de modelo.

## Reprodução

Execute uma linha por vez com a barra fechada e sem outro motor carregado. Testes de janela exibem apenas a maquete própria. Os resultados completos ficam em results. O nome de saída de benchmarks.run deve ser inédito.

```powershell
python -m unittest discover -s tests -v
python -m benchmarks.run --label local --repeats 5 --output results/local-01.json
python -m benchmarks.control
python -m benchmarks.desktop
python -m benchmarks.integration
python -m benchmarks.models
python -m benchmarks.voice
python -m benchmarks.check
```

A suíte sintética não substitui um ensaio de uso prolongado, consumo elétrico, monitoramento independente de rede, comparação com jogos abertos ou autorização para interagir com contas.
