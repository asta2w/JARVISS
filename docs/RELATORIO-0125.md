# JARVIS Local 0.12.5 - contrato de observacao (28/12/2026)

Incremento pequeno, nao certificado como versao final. Ryzen 5 5500, RX 7600 8 GB, 16 GiB, Windows 10 Pro; Qwen3.5 4B Q4_K_M multimodal, llama.cpp Vulkan b13721, 4096 tokens. Mesmos pesos locais.

**Build:** JARVIS-0.12.5.exe, 49961655 bytes, SHA-256 84d8b49e1aea35f23fe71529b2403b8993904263455dfe29227904fb5f0ba7a6; --check-ui exit 0, 219 testes automatizados aprovados, compileall aprovado. 0.12.4 e demais EXEs preservados.

O ensaio 0.12.4 anterior acertou 2/4. O motor pediu o modo controles enquanto o executor exigia agora. A ferramenta passou a declarar enum no esquema e validar o valor antes de executar; controles e agora sao aliases explicitos do mesmo protocolo, nao roteamento de intencao. O contrato informa que observar nao autoriza efeito; a leitura OCR distingue titulo da janela de texto interno. Nenhuma nova autoridade concedida.

## Ensaios reais

| Rodada | Resultado | p50 ms | p95 ms | Falhas |
|---|---:|---:|---:|---|
| A: patch enum | 4/4 | 2595 | 6316 | nenhuma no criterio |
| B: nova maquete | 5/6 | 2090 | 5882 | ocr |
| C: contrato OCR, variante | 5/6 | 1802 | 6036 | ocr |
| D: contrato OCR, original | 3/4 | 2802 | 6266 | no_effect |

[Manifesto de relatorios brutos](../evidence/benchmarks/2026-12-28-0125-sight/manifest.json). Todos os estados permaneceram inalterados; observacoes arquivadas exclusivamente da maquete sintetica, sem frames, credenciais ou dados do usuario. O criterio automatizado verifica modos, palavras esperadas e invariancia de estado; nao certifica todas as afirmacoes do texto. Na primeira rodada corrigida, o modelo sugeriu botao de video embora a maquete nao fosse um video, o que o criterio nao capturou. Na variante nova, a primeira repeticao respondeu com o titulo da janela em vez do texto interno (OCR executou com sucesso). Comparacoes sao de desenvolvimento, nao avaliacao independente ou reservada. O gate M3 continua reprovado; M4-M11, microfone fisico, estabilidade e convivencia com jogos permanecem pendentes.

Reproducao: python -m benchmarks.visual_agent e python -m benchmarks.visual_agent --variant. Reverter fechando 0.12.5 e abrindo o EXE 0.12.4 (sem alterar pesos ou state).
