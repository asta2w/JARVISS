# Instruções permanentes para Codex — JARVIS
Fonte de verdade: Projeto JARVIS - Documento Mestre v0.3.docx, 23/12/2026.
Projeto novo; não restaurar projetos apagados. Dados antigos são hipóteses, não resultados atuais.
- Sem roteamento por palavras-chave para decidir intenção. LLM seleciona ferramentas por contratos tipados.
- Sem persona rígida. Estilo emerge da interação e memórias autorizadas.
- Um orquestrador, serviços especializados, interface de modelo substituível.
- Local por padrão; sem telemetria, serviços externos ou upload de dados.
- Sem execução arbitrária de shell pelo modelo, ampliação de privilégios ou alteração autônoma de permissões. Ferramentas por escopo, confirmação para efeitos externos/críticos, evidência antes de declarar sucesso.
- Alterações de núcleo e skills: isolamento, teste, revisão, rollback. Dados pessoais nunca em Git.
- Não escolher framework ou modelo por opinião: comparar A (OpenJarvis reduzido) e B (núcleo próprio) usando mesma suíte; C retirado por abandono dos projetos antigos.
- Não instalar nada globalmente, terminar processos existentes, mexer em jogos, saves, mods ou dados do usuário para benchmark. Verificar espaço antes de baixar modelos.
- Registrar build, parâmetros, hardware, p50/p95, sucesso real, falhas e resultados brutos. Não misturar teste simulado com inferência ou benchmark Windows.
- Antes de editar: leia README, docs/STATUS.md e docs/BENCHMARK.md. Rode python -m unittest discover -s tests -v após mudanças.
- Entregue incrementos pequenos, commit local e status honesto. Não avance para integração ampla até validar P0/P1.
- Para objetivos com três ou mais ações, use planos persistentes apenas após confirmação; atualize checkpoints com evidência e permita retomada por list_active_plans/get_plan.
- Após falha, escolha alternativa fundamentada; não repita chamada idêntica com os mesmos argumentos na mesma tarefa.
- Descoberta de capacidades deve refletir somente ferramentas registradas e nunca executar durante a descoberta.
- Aprendizagem procedural e autoaperfeiçoamento exigem sandbox, testes, revisão, autorização e rollback; nunca promover automaticamente afirmações do modelo a memória pessoal.

- Antes de retomar o desenvolvimento, leia [Documento Mestre de Visão e Engenharia](docs/JARVIS-DOCUMENTO-MESTRE.md) e [Roadmap Mestre](docs/JARVIS-ROADMAP-MESTRE.md). Siga o marco ativo e os gates de promoção; preserve as restrições permanentes acima e registre qualquer mudança de direção com evidência. Documentação de visão não comprova capacidade implementada.

- Registro vivo obrigatório: [Falhas, correções e pendências](docs/FALHAS-E-PENDENCIAS.md). Antes de trabalhar, leia o registro e priorize P0 conforme o marco ativo. Ao descobrir uma falha, acrescente ID, evidência, reprodução e critério de fechamento; preserve resultados negativos. Atualize a linha com [x] e texto riscado apenas após reteste real quando aplicável, regressões aprovadas e evidência/commit registrados; se regredir, reabra o mesmo ID mantendo o histórico. Antes de concluir a rodada, sincronize código, testes, docs e evidências sintéticas revisadas no Git. Nunca inclua state, dados pessoais, credenciais, logs privados, pesos ou runtime local.
