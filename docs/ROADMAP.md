# Próximos testes

A versão 0.4 já validou editores locais e captura de janelas. Priorizar mais ensaios inéditos, em especial identificação de controles e redução do tempo até a primeira ação. Veja ENSAIOS-04.md.

1. **Confiabilidade de decisões.** Ampliar o conjunto inédito de comandos, conversas sem ações e recusas. Medir acesso desnecessário a arquivos, recuperação depois de um controle mudar e evidência de respostas negativas.
2. **Voz.** Comparar o Vosk atual com reconhecimento multilíngue local se houver margem. Incluir nomes, sotaque, ruído, interrupção e tempo depois de terminar a fala. Microfone somente por iniciativa do dono.
3. **Windows e navegação.** Testar mais controles UIA em maquetes de várias escalas, menus e navegadores. Ampliar catálogo só com identificação e verificação de efeito. Explorar leitura estruturada de páginas sob autorização. Não usar contas reais na suíte.
4. **Contexto e memória.** Avaliar recuperação de trechos com Nomic já instalado, comparar com a lexical, medir correções e contradições. Permitir retomada de tarefas revisadas sem repetir efeitos.
5. **Recursos.** Medir estabilidade prolongada e uso em repouso. Jogos exigem cena escolhida e condições comparáveis para medir FPS médio, 1% lows e frametimes. O modo manual de pausa já libera o motor.
6. **Pesquisa.** Manter a escolha de arquitetura provisória até poder comparar A/B com Python suportado. Propostas de habilidades treináveis e controle físico só entram após avaliação isolada, revisão e possibilidade de desfazer.


## Camada cognitiva — sequência de implementação

1. **Planejamento persistente (implementado inicialmente).** Planos de até 12 etapas, confirmação na criação, checkpoints, retomada e encerramento verificável.
2. **Recuperação controlada (implementado inicialmente).** Permitir estratégia alternativa após falha e impedir repetição idêntica sem mudança de contexto.
3. **Descoberta de capacidades (implementado inicialmente).** Consultar ferramentas efetivamente registradas, incluindo as disponibilizadas por contexto.
4. **Memória contextual.** Melhorar busca híbrida lexical/semântica, temporalidade, proveniência, confiança e consolidação sob autorização. Não promover automaticamente afirmações do modelo a fatos pessoais.
5. **Aprendizagem procedural.** Propor habilidades a partir de sequências verificadas, executar em sandbox e exigir revisão/aprovação antes de disponibilizar.
6. **Adaptação de interfaces.** Observação, hipóteses, exploração somente leitura, validação de controles e ações com aprovação individual; ampliar layouts e aplicativos de teste.
7. **Autoaperfeiçoamento supervisionado.** Diagnóstico de gargalos, proposta de patch, testes isolados, comparação com baseline, revisão, rollback e promoção explícita.
8. **Roteamento de modelos.** Decisão por capacidade necessária, custo de contexto, latência, VRAM/RAM e disponibilidade; fallback sem obrigar escolha manual.

Cada etapa precisa de testes de regressão, medições no hardware real, evidências reproduzíveis e rollback. Não trocar o modelo padrão nem introduzir serviços externos sem comparação e autorização.


## Memória contextual — evolução incremental

- **Busca lexical BM25 (implementada).** Stopwords, cobertura, frequência, frase exata e recência como desempate; preserva a API de resultados e os registros ativos confirmados.
- **Busca vetorial local (pendente).** Primeiro verificar a presença, licença, dimensão e consumo do Nomic já instalado. Implementar índice reconstruível, fallback lexical, sem serviços externos e sem alterar o SQLite original. Medir recall@k em perguntas e paráfrases fictícias.
- **Proveniência e confiança (pendente).** Expor internamente origem e data; distinguir fato confirmado, preferência temporária e procedimento. Não inferir confiança a partir da frequência.
- **Consolidação (pendente).** Sugerir duplicatas e contradições; nenhuma fusão ou exclusão automática.

## Benchmark contínuo

Cada rodada tem rótulo imutável, artefatos brutos, manifesto SHA-256, commit e hash do executável. Comparar p50/p95, sucesso por caso, seleção de ferramentas, evidência, memória, latência de primeira ação e consumo de RAM/VRAM. Separar aquecimento e carga de inferência. Nunca misturar sessões com jogo aberto e ensaios isolados.

## Atualizacao de 26/12/2026

O nucleo hibrido opcional e o ensaio Nomic isolado foram implementados, com testes simulados aprovados. A avaliacao real e a ativacao no chat continuam pendentes. Consulte [ROADMAP-COGNITIVO.md](ROADMAP-COGNITIVO.md) para a sequencia atualizada, criterios e limites.
