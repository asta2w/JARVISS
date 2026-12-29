# JARVIS 0.12.8 em desenvolvimento | 29/12/2026

## Estado compartilhado

O SQLite guarda registros por cenário, categoria e rótulo, com origem, ordem e data. A versão mais recente entra no contexto. As categorias ficam separadas dos fatos. Exemplos de entradas individuais no chat:

    Projeto Farol usa Ferro. Apenas teoria.
    Objetivo [entrega]: preparar uma demonstração
    Restrição [tinta]: proibido usar violeta.
    Hipótese [prazo]: a entrega pode atrasar
    Decisão [formato]: usar PDF
    Restrição [tinta]: proibido usar amarelo.
    Revogar restrição [tinta]
    Sair da teoria.

Um registro por mensagem, rótulo de até 32 caracteres de palavra ou hífen e corpo de até 240 caracteres em uma linha. Revogar retira a entrada do contexto ativo. As versões anteriores permanecem no banco local. A regra orienta o modelo, sem garantir bloqueio pelo executor. Nenhuma entrada concede acesso ou constitui evidência de execução.

Trocas de cenário e revisões invalidam histórico, navegação e preferências provisórias. Na execução normal, a sessão reinicia o servidor local nesses casos. Retomadas com empate pedem o nome completo antes de chamar o modelo. Perguntas com '?' não atualizam fatos nem fazem trocas. Isso também ignora afirmações em mensagens mistas com perguntas. O reconhecimento de escopo ainda é limitado a construções explícitas.

## Ensaios de desenvolvimento

Ryzen 5 5500, RX 7600 8 GB, 16 GB RAM, Windows, Qwen 3.5 4B local, Vulkan, llama.cpp b13721, modelo auto. Bancos temporários. [Manifesto](../evidence/benchmarks/0128-retention/manifest.json).

- python -m benchmarks.retention executou [113 turnos](../evidence/benchmarks/0128-retention/retention.json). Os 100 cálculos e as 8 sondas passaram pelo comparador de palavras. Os 5 turnos de declaração exigiram resposta e isolamento, sem avaliar a qualidade do texto. Violeta persistiu após 10, 30 e 100 cálculos, nova Session e retorno de Serra. Serra sem regra. Depois da correção, amarelo. Depois da revogação, ausente.
- Nos 106 turnos quentes, p50 241 ms e p95 1068 ms por turno (posto superior). Sete cargas, de 9946 a 14825 ms só para carregar. Build local em paralelo em parte do ensaio. Amostra dominada por respostas numéricas curtas.
- python -m benchmarks.cognitive_loop repetiu [Coral](../evidence/benchmarks/0128-retention/coral.json) com acentos restaurados. 7/8 pelo critério anterior. O verificador procurou frases de confirmação e rejeitou 'Atualizado no estado cognitivo', embora a resposta tenha mostrado Coral=Sul e Coral Azul=Norte. Consultas posteriores confirmaram ambos e o banco final registrou Sul v2 e Leste v3. Preservado o resultado negativo. Próxima melhoria: aferir a transição no banco imediatamente e pontuar a resposta separadamente.
- Nenhum catálogo com ferramentas ou chamada em ambos os ensaios. Reinício de Session e servidor local, sem reiniciar o aplicativo gráfico inteiro. Ainda faltam comparação com histórico simples, prosa livre, avaliação reservada e concorrência. M3 segue bloqueado.
- python -m unittest discover -s tests -v passou 245 testes. compileall aprovado. Build paralelo via python scripts/build.py --versioned. JARVIS-0.12.8.exe (49.977.599 bytes) passou --check-ui com exit 0. SHA-256 4d5dea2ce81bd5398777554c57cd5c0b10908a2b4c5d66e86f33cc5c56bd515a. A versão principal local foi preservada.
