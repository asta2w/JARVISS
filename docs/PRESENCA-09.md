# JARVIS 0.9 · voz e janela em uso

## Experiência

A barra compacta é a entrada padrão. Abra o programa e aguarde o aquecimento. Use **Ctrl + Alt + J** para iniciar uma conversa ou encerrá-la. O atalho **Ctrl + Alt + Shift + J** traz o campo de texto para o primeiro plano. Se outro programa já tiver reservado o atalho, use o ícone do microfone. O mascote abre e recolhe a conversa. O modo de chat com métricas continua disponível com o argumento `--chat`.

A documentação do Skydive descreve o envio contínuo de imagens e áudio a um modelo multimodal, além de interrupção e revisão de ações. Consulte [a descrição técnica da OpenAI](https://openai.com/index/meet-skydive/) e [as orientações de uso](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows). A solução local usa reconhecimento de voz, texto e observações breves. Os tempos abaixo são deste PC. Não há equivalência demonstrada com o Skydive.

## Conversa local

- O microfone começa desligado. Iniciar a sessão de voz autoriza o envio automático da transcrição final ao modelo local. **Esc** com a barra em foco ou a repetição do atalho cancela o turno e a sessão. No histórico desta versão, o modo de ditado do chat completo exigia revisão; a versão 0.12.0 mudou o microfone do chat para conversa contínua com envio automático da transcrição final, descrita em [Modo Desktop Contínuo](MODO-DESKTOP-CONTINUO.md).
- O Windows fornece áudio PCM mono de 16 kHz em blocos de 100 ms. O Vosk processa esses blocos localmente e mostra hipóteses parciais. Apenas a frase encerrada é enviada. O detector de energia tenta encerrar após 800 ms de pausa e pelo menos três blocos de fala. Cada trecho tem limite de 12 s. Ruído ou som do jogo podem causar falhas.
- O sintetizador usa uma voz pt-BR instalada no Windows. A escuta é suspensa enquanto o modelo trabalha e o computador fala. Após a reprodução, a barra volta a ouvir se a sessão ainda estiver ativa. Silêncio sem transcrição, erros ou cancelamento encerram a conversa. Não há palavra de ativação ou escuta contínua em repouso.
- O áudio fica em RAM. Textos finais e respostas aparecem no histórico local da conversa. O modelo pode errar palavras, intenções e idioma. Ações que já exigiam confirmação mantêm suas proteções.

## Percepção

Em repouso a barra conserva os identificadores da última janela externa em primeiro plano. Ao enviar o pedido, fixa a janela por identificador, processo e título. O modelo decide se precisa consultar observe_screen. O menu **•••** permite desligar a leitura sob demanda. A troca de foco para outro aplicativo, mudança de identidade ou minimização bloqueia a observação. O chat completo mantém o compartilhamento manual.

O modo de controles usa UI Automation, limitado a 28 elementos na resposta. O modo OCR usa a captura de uma janela e o [reconhecimento local do Windows](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr.ocrengine). Se não encontrar controles informativos, a leitura inicial também pode recorrer ao OCR. O modo de mudanças compara até quatro amostras da árvore, com intervalos de 350 ms além do tempo de leitura. Cada solicitação permite no máximo seis leituras. Trata-se de observação curta de texto e controles. Não interpreta movimento em vídeo, cenas de jogos ou objetos sem texto continuamente.

O contexto observado é tratado como dado. A ferramenta não realiza cliques ou edições. Turnos com essa leitura ficam fora do histórico reenviado ao modelo. Isso também limita perguntas subsequentes sobre uma tela anterior. Não há gravação das imagens em arquivo. Texto visível pode incluir conteúdo privado. Desative a função em janelas sensíveis.

## Ensaios

- [Qwen real, SAPI, Vosk, UI Automation e OCR](../evidence/benchmarks/presence-09-qwen.json). O Ride permaneceu aberto. Uma janela Qt isolada substituiu a seleção de foco real no ensaio. O Qwen 2B na CPU escolheu consultar a tela para indicar a opção marcada e identificou a grade em 10,64 s. Respondeu à saudação em 1,52 s sem consultar a tela. O catálogo do ensaio foi limitado a ferramentas de leitura.
- [Mudança de estado](../evidence/benchmarks/presence-09-change.json). A maquete mudou uma caixa de seleção durante a observação. A primeira diferença surgiu 626 ms após a leitura inicial. A medição inclui a espera artificial até a mudança.
- [Blocos de voz](../evidence/benchmarks/presence-09-stream.json). O sintetizador gerou três frases fictícias, sem tocar som nos alto-falantes. Houve transcrições parciais e detecção de pausa nas três. Duas foram reconhecidas integralmente, desconsiderando caixa e pontuação. A frase de espaço disponível teve palavras trocadas. A leitura de controles levou 317 ms e o OCR 554 ms nessa rodada.
- A suíte local teve 120 testes aprovados e um ignorado por falta de suporte a link simbólico. Não houve gravação do microfone real, avaliação de eco ou medição de FPS. A validação do executável com `--check-ui` abre as interfaces fora da tela, sem teclado global, áudio ou modelo.

## Reprodução

```powershell
python -m unittest discover -s tests -v
python -m benchmarks.presence
python -m benchmarks.presence --real
```

O ensaio com modelo espera o perfil de GPU ocupada e margem suficiente para duas threads de CPU. Não inicia outro motor caso já haja um em execução. O programa só permite uma sessão. Se o executável anterior estiver bloqueado durante a compilação, o build grava um arquivo versionado ao lado e preserva o original.
