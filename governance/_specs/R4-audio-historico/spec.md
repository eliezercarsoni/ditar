---
name: spec-r4-audio-historico
description: Contrato do áudio opcional dos ditados com poda por limite de espaço (US-3.3). Base enquanto ativa.
alwaysApply: true
---

# Spec — R4 / Áudio opcional dos ditados, com poda (US-3.3)

> **Fonte da verdade.** Status: **implementado e confirmado pelo usuário no Windows**, inclusive no
> executável empacotado. Tier: Pequeno. Origem: business case É3; completa o AC-3 da
> [spec do histórico](../R3-historico/spec.md).

## Resumo
Se a pessoa quiser, o Ditar guarda o áudio de cada ditado na própria máquina, dentro de um limite de
espaço, e ela pode ouvi-lo na janela de Histórico.

## Critérios de aceite

### AC-1: Desligado por padrão
- **Dado** uma instalação nova, ou uma atualização de versão anterior
- **Quando** a pessoa dita sem mexer nas Configurações
- **Então** nenhum áudio é gravado e o ditado funciona como antes.

### AC-2: Guardar o áudio
- **Dado** a opção ligada
- **Quando** um trecho é transcrito e colado
- **Então** o áudio vai para `%LocalAppData%\Ditar\audio\<timestamp>-<id>.wav` (16 kHz, mono, 16 bits,
  ~2 MB por minuto), ligado ao registro do histórico. Nada sai da máquina.

### AC-3: Poda por limite de espaço
- **Dado** um limite em MB (padrão 500, ~4h30 de fala)
- **Quando** o total dos áudios passa dele, após um ditado ou ao salvar um limite menor
- **Então** os mais antigos são apagados até caber, e o texto de todos os ditados continua no histórico.
- Limite 0 não guarda nada e apaga os áudios que houver.

### AC-4: Bancos antigos continuam abrindo
- **Dado** um `history.db` de versão anterior
- **Quando** o Ditar ou a janela de Histórico o abre
- **Então** a coluna `audio` é acrescentada e nenhum registro se perde ou muda.

### AC-5: O áudio nunca atrapalha o ditado
- **Dado** a opção ligada e disco lento, disco cheio, arquivo em uso ou banco com erro
- **Quando** a pessoa dita
- **Então** o texto já foi colado antes de a gravação do arquivo começar, o Ditar volta a "pronto" sem
  esperar por ela, e a falha só vai para o log.

### AC-6: Ouvir no Histórico
- **Dado** a janela de Histórico
- **Quando** a pessoa seleciona um item com ♪ e clica em "Ouvir áudio"
- **Então** o áudio toca, e "Parar" o interrompe. Sem áudio, o botão fica desabilitado.

### AC-7: Configurar
- **Dado** a janela de Configurações
- **Quando** a pessoa liga ou desliga a opção, ou muda o limite, e salva
- **Então** vale a partir do próximo ditado, sem reiniciar. A tela diz que o áudio não sai do computador.

## Casos de borda e erros
- Arquivo apagado à mão → o item perde o ♪; o texto fica.
- Ditado maior que o limite inteiro → não é guardado, para não apagar todos os outros.
- Limite inválido no `config.json` → vale o padrão.
- Falha no meio da gravação → não sobra `.wav` pela metade (grava em `.tmp` e renomeia no fim).
- Arquivo que o Ditar não criou dentro da pasta → a poda não toca nele.
- Desligar a opção mantém os áudios já guardados; para apagá-los, limite 0 e Salvar.
- Sair do Ditar logo após um ditado pode perder o áudio daquele ditado, nunca o texto.

## Fora de escopo
- Excluir itens do histórico (#8) e exportar (#9). Ao fazer a #8, excluir um ditado deve apagar também
  o arquivo de áudio dele.
- Comprimir o áudio · transcrever de novo a partir do áudio guardado.

## Validação
- Automática (`tests/test_audio_store.py`): AC-1 a AC-5.
- Linux, janelas reais em Xvfb: AC-6 e AC-7, com sinal sintético e banco no formato antigo.
- Windows, pelo usuário: histórico antigo preservado, colagem na mesma velocidade, ouvir e parar o áudio,
  poda com limite de 1 MB e executável empacotado.

## Rastreabilidade
- Business case: [`../../business-case.md`](../../business-case.md) (É3, US-3.3)
- Código: `audio_store.py` (gravar, podar, tocar), `db.py` (coluna `audio`), `ditar.py`
  (`_do_transcribe`), `history.py`, `settings.py`, `config.py` (`save_audio`, `audio_limit_mb`).
