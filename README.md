# JARVIS local — fundação experimental v0.1.0
Implementação nova orientada pelo Documento Mestre v0.3 de 23/12/2026.
Este pacote é código inicial executável, não o assistente completo. Não contém pesos de IA, binários de terceiros nem dependências externas. Não instala nada automaticamente.
## Testes sem modelo
Na raiz, com Python 3.11+:
```powershell
python -m unittest discover -s tests -v
```
## Windows: diagnóstico P0
```powershell
powershell -NoProfile -File scripts/inventory.ps1
```
Se a política local impedir scripts, não altere a política global; revise e execute as consultas manualmente com autorização.
## Modelo real
Apenas depois de confirmar espaço, compatibilidade, versão e licença: obtenha uma build oficial do llama.cpp e GGUF compatível com tool calling. Exemplo de inicialização, verificar flags no executável específico:
```powershell
.\llama-server.exe -m "C:\modelos\modelo.gguf" --host 127.0.0.1 --port 8080 --jinja -ngl 999 -c 4096
python -m jarvis --model local
```
Não executar se porta ocupada; não encerrar processo existente. Para CPU, compare build CPU e offload zero. Não expor servidor à rede; loopback não autentica outros programas locais.
O comando acima é somente exemplo, não executado. Ajustar nome do modelo/API e flags à build. Não iniciar com privilégios administrativos.
## Memória, somente gravações explícitas do dono
```powershell
python -m jarvis --remember personal "Prefiro respostas diretas"
python -m jarvis --export-memory
python -m jarvis --forget 1
```
Corrigir memória com --supersedes ID. Exportação contém dados pessoais; não compartilhar. SQLite não é criptografado; exclusão lógica/SQL não garante apagamento físico de disco.
## Ferramentas
Por padrão somente leitura no workspace criado em state/workspace, hora, sistema e busca de memória. Não usar a pasta pessoal inteira como workspace. Para abertura opcional de aplicativos, passar --apps com JSON criado pelo proprietário mapeando nomes a caminhos absolutos .exe verificados. Sem shell nem argumentos arbitrários. O agente mostra eventos de ação e resultado; ainda não verifica janela ou texto final automaticamente.
## Benchmarks
```powershell
python -m benchmarks.run --model local --label "build-X Q4 Vulkan" --repeats 5 --output results/b-001.json
```
Para microbenchmark, ver scripts/microbench.ps1 (apenas após P0). Consulte docs/BENCHMARK.md.
## Continuação no Codex
Abra a pasta como projeto, leia AGENTS.md e docs/STATUS.md; forneça o Documento Mestre v0.3 junto. Próximo incremento: completar P0 e rodar B com modelo real; portar mesmas ferramentas e tarefas para A antes da escolha. 
## Limites atuais
Sem voz, visão, GUI, celular, modo gamer ou aprendizado de skills. Sem streaming. A chamada de rede local é síncrona com timeout; cancelamento cooperativo entre passos. O limite de contexto é por caracteres do histórico, não tokens, e não compacta tarefas. A seleção de ferramentas vem do modelo real, não de regras de frase; tests usam respostas simuladas explicitamente.
