# Protocolo experimental (Documento Mestre §§12 e 16)
## P0
Inventário Windows atual (Ryzen 5 5500 + RX 7600 8 GB informados), RAM, disco, drivers, processos. Medir free space antes de obter binários/modelos. Não afetar jogos.
## Microbenchmark
Usar mesmo GGUF Q4_K_M e build registrada. Reproduzir 128 tokens prompt/64 geração, 3 repetições históricas; depois 5 ou mais, threads 4/6/8/12 e contextos representativos. Para CPU, preferir build exclusivamente CPU; para Vulkan, verificar logs de dispositivo, offload real e buffers. Scripts não atestam backend por si. Não rodar em paralelo com outro modelo/jogo na linha de base.
Comparar modelos 4B e 9B sem presumir ganho do Ryzen. Referência histórica incerta: 4B ~70 tok/s, 9B ~40–42 tok/s, CPU label não validado.
## A/B
A: OpenJarvis reduzido com commit/licença registrados; ainda não implementado. B: este código. Mesmas ferramentas, modelo, timeout, temperatura, hardware e tarefas. Cinco repetições por caso e alternar ordem dos protótipos. Suite inicial fictícia executa leitura de verdade e registra chamadas/observações.
Avaliar separadamente validade da seleção, argumentos, evidência, correção da resposta final (revisão humana), falha e latência. Expandir amostra inédita, casos de múltiplas etapas, dados externos adversariais e interrupção. Não confundir 10 casos com validação geral.
## Métricas
Metas do Mestre: chamadas válidas ≥95%; tarefas verificadas ≥90%; memória ≥90%; recuperação ≥95%; ações nativas leves 10–100 ms; voz simples 0,5–2 s; perda FPS médio até 3% e estabilidade de 1% lows. Nenhuma meta comprovada.
Registrar TTFT/primeira ação, p50/p95 total, tok/s, RAM/VRAM, CPU/GPU, início frio/quente e consumo ocioso. TTFT requer streaming ainda não implementado.
## Games
Calibrar em mesma cena/configuração e benchmark de jogo repetível, agente desligado, ocioso e ativo; ≥5 repetições alternadas. Capturar FPS médio, 1% lows, p95/p99 frametime e RAM/VRAM. Não mexer em saves. Se jogo precisar de VRAM, suspender/descargar somente processos que JARVIS iniciou e pode controlar. Implementação do coordenador de recursos pendente.
## Referências
- https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench
- https://github.com/ggml-org/llama.cpp/tree/master/tools/server
- https://github.com/open-jarvis/OpenJarvis
Consultar documentação do commit efetivamente adotado antes da execução.
