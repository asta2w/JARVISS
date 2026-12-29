[Barra visível e pesquisa em laboratório 0.12.9](RELATORIO-0129.md)

[Retenção 0.12.8 com 100 interrupções](RELATORIO-0128.md)

[Estado cognitivo persistente 0.12.7 - percurso Qwen real](RELATORIO-0127.md)

# Medições locais · 26/12/2026

[Rodada 0.12.6](RELATORIO-0126.md) · Qt, modelos locais, arquivos, controle e intenção.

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


## Arquivo imutável de evidências · 26/12/2026

Os 44 artefatos que já existiam em `results/` foram copiados para `evidence/benchmarks/baseline-2026-12-26/`. Total: 1.022.189 bytes. Cada cópia foi verificada comparando SHA-256 com o arquivo de origem. O manifesto registra hash, tamanho, commit e hash do executável usado como referência.

A operação de arquivo não iniciou modelos nem executou medições. Os números abaixo continuam sendo resultados históricos, não uma nova rodada:

| Linha de base | Resultado registrado |
|---|---:|
| Núcleo: ferramenta e evidência esperadas | 50/50 |
| Núcleo: p50 até o fim da tarefa | 0,832 s |
| Núcleo: p95 até o fim da tarefa | 0,943 s |
| UI em maquete: tarefas verificadas | 6/6 |
| UI em maquete: mediana | 1,88 s |
| Qwen 4B Vulkan: prompt 128 tokens | 1.161,29 tokens/s |
| Qwen 4B Vulkan: geração 64 tokens | 77,36 tokens/s |
| Qwen 4B CPU: prompt 128 tokens | 74,32 tokens/s |
| Qwen 4B CPU: geração 64 tokens | 10,06 tokens/s |
| Voz sintética: WER | 17,1% |

O arquivo preserva JSON, JSONL, logs, imagens e resultados brutos. Consulte `manifest.json` para os hashes individuais e `README.md` para o resumo. A próxima rodada deverá usar um rótulo novo; nunca sobrescrever a linha de base.

### Procedimento de arquivamento

Depois de cada bateria concluída, execute:

```powershell
python -m benchmarks.archive --label nome-unico-da-rodada
```

Esse comando somente arquiva os resultados existentes. Não inicia benchmarks. Para comparações futuras, registre também o commit, hash do executável, modelo, quantização, backend, contexto, condição térmica e processos concorrentes. Não comparar medições feitas com jogos abertos com as rodadas isoladas como se fossem equivalentes.

### Próxima rodada

A bateria 0.4 cognitiva ainda não foi executada. Há jogos abertos nesta sessão; não iniciar llama-server, benchmarks de modelo ou testes de carga até a sessão de jogo terminar. A próxima execução deve começar pela suíte unitária e smoke test do executável, depois núcleo, controle em maquete, integração, voz e modelos em sessões isoladas.

## Memoria hibrida experimental - 26/12/2026

63/63 testes unitarios passaram, incluindo oito testes com vetores artificiais (nao inferencia). O comando `python -m benchmarks.memory_semantic --run --label nomic-isolated-01` recusou iniciar enquanto havia jogos ativos, como previsto. Nenhum resultado de recall/latencia Nomic real foi produzido. O ensaio futuro usa oito fatos ficticios e dez consultas, inclui dois negativos, mede recall@1, recall@5, p50/p95 e separa indice frio e quente. O limiar 0,65 e provisório. Com 10 amostras, o p95 por posto mais proximo corresponde ao maximo; a amostra nao permite generalizacao. Artefato JSON novo em results/ e apenas dados ficticios; o arquivo de evidencia historico permanece intacto.


## Rodada 0.12.4 · 28/12/2026
Veja [relatório da rodada](RELATORIO-0124.md) e [manifesto](../evidence/benchmarks/2026-12-28-0124-local/manifest.json). Novas medidas reais de núcleo, UIA, imagem, ASR, memória e intenção, sem alterar a linha de base histórica.


## 0.12.5

[Relatorio de observacao e regressao](RELATORIO-0125.md): modos tipados e separacao entre OCR e metadados; resultados reais por variante, estados inalterados, limites e evidencias.
