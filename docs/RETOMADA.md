# Ponto de retomada · 26/12/2026

**Ao retomar:** abra [FALHAS-E-PENDENCIAS.md](FALHAS-E-PENDENCIAS.md), priorize os P0 e M3 ativo. Atualize a evidência e risque somente após validar a correção. Veja também [STATUS](STATUS.md).

Pasta C:\Users\Kaua\JARVIS. Leia AGENTS.md e docs/STATUS.md. A revisão 128fbd3 contém as mudanças após 0.4. O Git local não possui remoto configurado. O histórico está em work/resgate/*.bundle. Os ZIPs locais incluem dados privados. Nunca os publique.

## O que mudou

- Access.exe usa PrintWindow em processo limitado e percorre os filhos de documentos web. O agente recebe controles agrupados por tipo, ação e ID. O executor revalida a janela e o controle. A localização usa a posição relativa e dispensa cliques.
- PyAutoGUI 0.9.54 fica em runtime/automation. Para reinstalar em pasta vazia use `python -m pip install --target runtime/automation --no-deps --no-build-isolation --require-hashes -r scripts/pointer.lock`. A ferramenta point_control exige permissão, verifica alvo e cursor e só aponta. A leitura do monitor e posição funcionou. O movimento real ainda requer ensaio em janela de teste.
- A ferramenta adapt_style pode manter tom, detalhe e formato na sessão ou salvar mediante confirmação. O diálogo Memória permite revisar as preferências. Falta avaliar o uso espontâneo pelo Qwen em conversa real.
- O diagnóstico registra tempo até a primeira ferramenta bem-sucedida após a leitura. A confirmação do usuário entra no tempo.

## Evidências e próximos testes

45 testes unitários, 44 aprovados e 1 ignorado. Em results/apps-1798318976086873400.jsonl, Qwen 3.5 4B com visão, carga de 14,75 s. Brave instalado com perfil descartável e página local, dois layouts. Acertou 2/2 mudanças com verificação dos quatro estados e 2/2 leituras da imagem. Ações confirmadas em 6,69 e 2,68 s, turnos em 8,50 e 3,61 s. A autorização automática do ensaio é exclusiva da opção esperada. Rodadas anteriores tiveram falhas. Amostra insuficiente para p95 ou equivalência ao Skydive.

Discord real somente leitura. Acertou ambas as localizações na rodada sem visão. Na última rodada reconheceu o app por imagem e localizou Ajuda, mas a localização das preferências não passou no critério. Não persistir texto, títulos ou capturas do Discord. Nenhuma mensagem enviada.

Para continuar, medir em mais layouts e reduzir a consulta locate_control redundante antes de change_control, preservando a revalidação. Testar preferências em sessões descartáveis. Compilar com `python scripts/build.py` e testar com `python -m benchmarks.executable`. O executável depende de runtime e dos pesos locais existentes no cache Ollama. Não baixar novamente.

Referências consultadas

- [Microsoft sobre PrintWindow](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-printwindow)
- [UI Automation no Chromium](https://developer.chrome.com/blog/windows-uia-support)
- [Acessibilidade no Electron](https://www.electronjs.org/docs/latest/tutorial/accessibility)
- [Proteção do PyAutoGUI](https://pyautogui.readthedocs.io/en/latest/index.html)
- [Regras do Discord](https://support.discord.com/hc/en-us/articles/115002192352-Automated-User-Accounts-Self-Bots)


## Retomada após camada cognitiva inicial · 26/12/2026

- Branch de segurança: `safety/before-cognitive-layer-20261226`.
- Novos arquivos: `tests/test_planning.py`.
- Alterados: `jarvis/memory.py`, `jarvis/skills.py`, `jarvis/core.py`, `tests/test_core.py`.
- O SQLite cria a tabela `task_plans` automaticamente; as memórias existentes não são apagadas nem migradas destrutivamente.
- Ferramentas novas: `start_plan`, `update_plan`, `get_plan`, `list_active_plans`, `discover_capabilities`.
- Testes atuais: 51/51 passaram após as alterações.
- Build concluído: JARVIS.exe com SHA-256 `9a6bf24faafb92be90faeff7549fca4d5a3d9d7162796c80949c7fd9e450159a`. 51/51 testes passaram. Smoke test de abertura real pendente até o usuário terminar os jogos em execução.
- Próximo: executar `python -m benchmarks.executable` em janela segura; depois avançar memória contextual e adaptação em maquetes.


## Continuação · arquivo e memória · 26/12/2026

- `benchmarks/archive.py` e `tests/test_archive.py` criados.
- 44 artefatos históricos copiados e SHA-256 verificado em `evidence/benchmarks/baseline-2026-12-26/`.
- Busca de memória atualizada para BM25 lexical, stopwords PT/EN, cobertura da consulta, frase exata e desempate temporal.
- Suíte: 55/55; `compileall` e `git diff --check` aprovados.
- Próximo passo: depois de fechar Roblox/Ride, recompilar o EXE, executar benchmark de abertura real e iniciar nova bateria isolada com rótulo exclusivo.
- Não foi feita inferência ou benchmark pesado durante a sessão de jogo.
