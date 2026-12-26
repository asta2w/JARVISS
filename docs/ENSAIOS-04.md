# JARVIS 0.4 · Windows local · 26/12/2026

**Escopo.** Qwen3.5 4B Q4_K_M com llama.cpp b13721 Vulkan e projetor local quando a margem de VRAM permite. Mesmo PC da versão anterior. Não foram iniciados outros servidores de IA. Os testes usaram somente janelas novas, conteúdo sintético e autorizações de teste limitadas. Os ensaios não são uma comparação com o Skydive.

## Executável e chat

O JARVIS.exe final abriu a janela em 1,27 s. O motor iniciou em 12,98 s e a preparação de contexto levou mais 2,21 s. O teste de teclado foi direcionado só à janela do binário. A multiplicação 72 × 3 recebeu resposta 216. Primeiro texto após 138 ms, duração 1,05 s, 12 tokens de saída. O encerramento liberou o processo do motor. SHA-256 do binário em evidence/v04/executavel.json.

No chat integrado em Python e Qt, o pedido sobre eclipse caiu de 3,44 s antes do aquecimento para 1,34 s com a preparação antecipada. A pergunta seguinte de aritmética levou 0,39 s. São observações isoladas. A preparação desloca trabalho para o início e não garante a mesma taxa a cada turno. O desempenho no primeiro pedido inclui compilação de kernels. Um ensaio sem essa preparação chegou a 12,09 s na primeira alteração e caiu para cerca de 1,56 s nas seguintes.

O diagnóstico soma entrada e saída de cada chamada. Os contextos sucessivos podem repetir tokens e a soma não representa a ocupação simultânea do contexto. Tokens/s é a taxa do servidor ponderada pelo tempo de geração. O primeiro texto pode vir após a execução de ferramentas. Abertura e preparação automática são separadas. O cliente mantém um só motor de texto e visão para evitar recargas entre modalidades. As capturas não entram no histórico nem no diagnóstico. O motor pode manter dados temporários na memória até a descarga.

## Aplicativos reais

| Verificação | Bloco de Notas | WordPad |
|---|---:|---:|
| Acrescentar uma frase e reler o campo | 4,28 s | 2,58 s |
| Consultar o nome e o número pela interface | 0,96 s | 1,54 s |
| Identificar nome e número apenas pela imagem | 2,96 s | 1,97 s |

Uma rodada por condição final, sem contar o tempo humano de aprovar. O texto foi conferido no documento real de cada aplicativo. Os editores de teste foram encerrados sem salvar. Nenhum clique global ou área de transferência. A primeira medição sinalizou erro quando o modelo devolveu nome e número separados por palavras. O avaliador agora confere ambas as informações, mantém o resultado literal e exige que não haja número conflitante. A escrita continua exigindo igualdade exata. Na primeira rodada do WordPad, a autorização simulada recusou a proposta. A descrição da ferramenta foi detalhada e a leitura da interface foi reduzida aos controles relevantes. Os artefatos iniciais permanecem para comparação.

Com o chat, a descoberta do Bloco de Notas já aberto, o acesso e a escrita verificada levaram 3,57 s. A consulta por imagem e controles juntos no WordPad levou 3,74 s e recuperou a ficha 831. A leitura via controle tende a ser mais rápida para texto. O ensaio limitou o inventário de janelas aos processos da própria suíte.

Em ensaio independente, o pedido para abrir o Bloco de Notas e escrever começou sem janela de teste. O modelo tentou um identificador não disponível. A verificação de pré-condição impediu qualquer efeito. Depois, consultou o catálogo, abriu o programa, observou o editor e acrescentou o conteúdo esperado. Uma leitura externa ao agente confirmou o texto. Duração de 8,26 s, excluindo carga e tempo humano. A sessão de teste permitiu somente o executável do Windows pretendido e a frase fictícia. Isso não equivale a testar contas, comunicação ou qualquer aplicativo arbitrário.

## Controle de acesso

O cliente usa um worker .NET local, compilado de scripts/Access.cs, no lugar de iniciar o PowerShell para cada observação. O processo verifica HWND, PID, título, propriedades do controle, ordem e identidade antes da operação. Alterações são propostas pelo modelo e confirmadas pelo usuário. Só é permitida a adição de texto em editores nativos compatíveis, curtos, editáveis e fora de campos de senha. O cliente não cola comandos no terminal, não pressiona Enter em aplicações e não realiza envio automático. O controle pode expor conteúdo além da região visível e o destino pode implementar salvamento automático. Um aplicativo alterado ou não acessível pode causar recusa. A leitura após a ação verifica o estado instantâneo, sem garantia de persistência.

O catálogo inclui aplicativos em execução, registros de instalação e atalhos compatíveis dos acessórios comuns do Windows. Lê o [bloco de destino do formato MS-SHLLINK](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-shllink/2224d03c-f417-44a0-81e3-df169938ba72) sem usar os argumentos do atalho. A edição usa [EM_REPLACESEL](https://learn.microsoft.com/en-us/windows/win32/controls/em-replacesel) com seleção no final e verificação do texto por UI Automation. Referências adicionais em DECISOES.md.

## Reprodução

Feche o JARVIS antes dos ensaios. Não execute mais de um benchmark por vez. Os dados sintéticos de medição ficam em results, separados da memória da instalação. Somente dados operacionais do teste de executável entram no diagnóstico da instalação.

```powershell
python -m unittest discover -s tests -v
python -m benchmarks.real_windows
python -m benchmarks.chat
python -m benchmarks.launch
python -m benchmarks.control
python -m benchmarks.desktop
python -m benchmarks.executable
```

39 testes unitários passaram e um foi pulado por indisponibilidade de criação de link simbólico. Os seis casos da janela controlada e a suíte da barra passaram. Limites atuais incluem foco do Windows, compatibilidade de editores, telas densas, interpretação do 4B e tempo inicial de carga. Não houve teste de comunicação, serviço remoto, jogo, navegador com conta ou sessão prolongada.
