# Interfaces dinâmicas e planejamento · 0.7

## O que o assistente aprende

O JARVIS observa os controles por UI Automation dentro da janela compartilhada. A cada leitura há novos identificadores para o modelo. O executor mantém a correspondência com a árvore nativa e valida o aplicativo, a janela, a identidade do controle e o estado antes de agir. Uma mudança de posição que preserve a identidade dispensa coordenadas.

Depois de uma alteração verificada por change_control, uma nova leitura informa os controles que apareceram, desapareceram ou mudaram de estado. Se uma opção ou aba identificável divergir da confirmação, o turno termina com resultado incerto. O assistente guarda em RAM até 32 associações entre controle, estado inicial e elementos que apareceram em seguida. São pistas observacionais, sem garantia de causalidade. Só reaparecem se a identidade da janela e do controle coincidir. Limpar a conversa apaga essas pistas. Não geram código nem concedem acesso adicional.

O código 3 do processo Access.exe indica que o alvo divergiu antes da ação. O agente descarta os IDs antigos e fornece uma nova observação ao modelo. Uma nova ação exige nova autorização. São admitidas duas recuperações por turno. Falhas de resultado incerto, perda da janela e recusa de autorização não disparam repetição automática. Uma tela desenhada sem controles acessíveis pode exigir visão e continuar indisponível para ações.

## Planejamento

Depois de criar ou consultar um plano, o agente pode propor revise_plan. A confirmação mostra o motivo, as etapas antigas e as substituições. O banco conserva os títulos e as evidências concluídas e grava a alteração em plan_revisions na mesma transação. Revisões antigas ou repetidas, etapas concluídas e tentativas de saltar a etapa atual são rejeitadas. O histórico permite conferir o caminho anterior. Não há desfazer automático de ações externas.

Ao falhar uma consulta recuperável num plano ativo, o modelo recebe o identificador e a etapa pendente. É dele a escolha da alternativa. Há até duas revisões por turno e até oito rodadas adicionais de registro de plano, sem ampliação do limite de chamadas operacionais. A alteração do plano não libera uma tentativa idêntica que já falhou. A proteção contra duplicação de efeitos no turno cobre notas, texto anexado, gravação de memória e ativação de aplicativos. A retomada em outra sessão depende das evidências registradas e da verificação do estado atual.

## Validação

A suíte local executou 100 testes. Foram 99 aprovados e um ignorado porque o Windows não disponibilizou a criação de link simbólico. Os testes incluem invalidação de IDs, estado revertido, cancelamento durante a revisão, interrupção por instabilidade, retomar via SQLite reaberto, rejeitar versões antigas e impedir nota duplicada.

O ensaio usa um processo Qt real e um decisor determinístico. A janela substitui uma opção e insere outra entre observação e ação. A autorização automática aceita somente o controle do laboratório. O ensaio verifica a escolha renovada, a abertura de uma opção dependente, o retorno ao estado anterior e a pista de navegação. O próprio aplicativo registra as duas transições.

Nas primeiras rodadas houve divergências intermitentes no estado após a ação. A causa não foi determinada. A janela passou a recusar foco e eventos de mouse, e o executor passou a detectar estado revertido durante a releitura. As cinco rodadas finais passaram. Mediana de 1,641 s e p95 de 1,782 s da observação inicial até a resposta do decisor de teste. Com cinco amostras o p95 é o máximo. A medição exclui abertura da maquete, restauração e inferência. [Resultados brutos](../evidence/benchmarks/adaptation-07-qt.json).

O Ride estava em execução. A proteção de recursos adiou o ensaio de inferência. Falta validar a seleção autônoma do Qwen, inclusive em telas de terceiros. Nenhum resultado desta série mede o desempenho do modelo de linguagem.

## Reprodução

```powershell
python -m unittest discover -s tests -v
python -m benchmarks.adaptation --rounds 5
```

Com jogos e outros motores encerrados, use `python -m benchmarks.adaptation --real --rounds 3` para testar o Qwen local. O benchmark usa o worker nativo da versão 0.7. Para atualizá-lo, execute `python scripts/build.py`. O modo `JARVIS.exe --check-ui` valida só a interface fora da tela, sem carregar o modelo.
