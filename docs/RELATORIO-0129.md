# JARVIS 0.12.9 | Ensaio visível no Windows

29/12/2026 • Desenvolvimento • Base 9780bfd • Primeira rodada 33a289a

## Experiência pretendida

O usuário acompanha o computador trabalhando. A conversa completa fica disponível ao abrir o painel pelo ícone. A barra Companion inicia com 458 × 60 e mostra andamento, resposta parcial e resumo em uma linha, com 97 de altura durante a interação. A janela de chat tradicional continua disponível. Esta mudança visual não compacta a memória do modelo.

## Protocolo

- Ryzen 5 5500, RX 7600 8 GB, 16 GB RAM, Qwen 3.5 4B local, Vulkan, llama.cpp b13721. Interface Companion visível via Python, digitação QtTest pelo campo real, Enter, fila, botão de parada, Session e inferência reais. Acompanhamento por eventos e capturas pontuais da barra e da página. Sem microfone, áudio ou captura geral do desktop.
- O roteiro injeta pedidos predefinidos. O Qwen escolhe ferramentas. A extensão Playwright executa operações predefinidas no Brave visível em perfil temporário. A pesquisa está limitada a três termos e à Wikipédia. O leitor usa texto renderizado do DOM. Não demonstra controle visual livre, mouse físico ou navegação geral no executável.
- O ensaio substitui a instalação de habilidades gerais pela extensão de laboratório, desativa percepção de outras janelas e rejeita confirmações. Arquivos e memórias são sintéticos. Não incluir capturas, páginas copiadas, perfil do browser ou estado pessoal no Git.
- Para repetir, com Brave e Playwright locais, usar `python -m benchmarks.live_desktop` e depois `python -m benchmarks.live_desktop --focused`. Requer desktop visível e acesso público à Wikipédia. A revisão final inclui correções posteriores às primeiras rodadas.
- Cronômetro monotônico em ms desde o início de cada ensaio. `sent` precede Enter, `begin` indica retirada da fila, `tools` marca início observado, `first` é o primeiro fragmento de texto recebido pela interface, `stop` precede o clique e `end` indica chegada do resultado. A apresentação de um resultado não valida seu conteúdo.

## Observações

1. Na primeira rodada, enviei o segundo pedido 432 ms depois do primeiro. O modelo retornou 52 e 104. O segundo ficou 16.832 ms na fila. Isso demonstra continuidade, com processamento sequencial.
2. Parada durante geração de um conto em 782 e 1.039 ms. A resposta seguinte, 54, levou 16.713 e 26.265 ms com recarga. A sessão encerra o servidor ao cancelar. O custo é perceptível. Houve compilação e testes concorrentes em parte dos ensaios, sem controle de carga.
3. O pedido direto por farol.txt resultou em falsa ausência nas duas primeiras rodadas. Listar a raiz antes de ler levou ao valor turquesa. A falha de um caminho agora sugere verificar a raiz, sem trocar silenciosamente de arquivo.
4. O primeiro leitor filtrava parágrafos curtos e o modelo inventou uma citação sobre Saturno. A captura mostrou uma desambiguação. Na segunda rodada o leitor extraiu o corpo renderizado e o Qwen reproduziu a abertura correta. O validador de teste recusou indevidamente títulos de links com parênteses. A revisão seguinte separou termos de busca e títulos permitidos. A resposta sobre Marte da primeira rodada não comprova a leitura do artigo específico.
5. O cenário Rubi manteve o bloqueio de ferramentas, mas o Qwen respondeu “Pardo” em vez de “roxo” na primeira rodada. Testar separadamente a retenção do dado, sua citação e o cumprimento da restrição.

## Decisão

M3 segue bloqueado. Manter o navegador experimental fora da distribuição normal. Antes de ampliar o acesso, medir a retomada sem recarga completa com isolamento demonstrado, exigir evidência de trechos lidos e repetir com novos arquivos, páginas e frases em avaliação reservada.

## Verificação e rastreabilidade

- O checkpoint 01b5220 contém o ajuste da leitura de arquivo. Ao repetir o mesmo pedido na terceira rodada, o Qwen tentou JARVIS/farol.txt, recebeu a orientação de verificar a raiz, fez list_files e leu farol.txt. Resposta correta em 9.318 ms. Para inexistente.txt, a resposta foi compatível com a listagem anterior, sem nova consulta.
- A validação do link ainda rejeitou a URL absoluta na terceira rodada. O teste final usa o endereço resolvido pelo navegador, exige igualdade com o destino autorizado e aguarda a URL final. Reproduzir com python -m benchmarks.live_desktop --links.
- 248 testes automatizados aprovados, compileall e git diff --check. Build lado a lado JARVIS-0.12.9.exe, 49.979.106 bytes, SHA-256 f0f1a6fdb1d904b5841cab57f26b041c5d0309ea6c07fde1e40e0d6eafa28c32. Verificação --check-ui com saída 0. O executável anterior continua disponível.
- [Manifesto das medições](../evidence/benchmarks/0129-live/manifest.json). Em turnos com páginas, a resposta foi substituída por SHA-256 para evitar redistribuir trechos externos. A latência inclui fila e carga, do Enter ao resultado, incluindo cancelamentos. P95 por posto superior. Amostras pequenas e tarefas diferentes, sem comparação controlada entre rodadas.
- Nas três rodadas de Rubi, a pergunta direta produziu Pardo. Ao pedir explicitamente a citação da restrição no turno seguinte da terceira rodada, o modelo recuperou corretamente proibido usar roxo. A regra continuava acessível. Ainda falta fidelidade na interpretação da pergunta comum.
- Na quarta rodada, a busca em navegador com modelo frio levou 26.317 ms. O pedido seguinte acionou follow_article em 5.193 ms e terminou em 8.616 ms. Captura, URL e resposta confirmaram Saturno (planeta). O clique de Marte permanece sem reteste.

| Rodada | Turnos | p50 (ms) | p95 (ms) |
|---|---:|---:|---:|
| Inicial | 11 | 8042 | 19416 |
| Repetição | 14 | 9417 | 26265 |
| Arquivo e regra | 10 | 10111 | 22993 |
| Destino do link | 2 | 17466,5 | 26317 |

Os 37 turnos incluem respostas erradas e duas interrupções deliberadas.
