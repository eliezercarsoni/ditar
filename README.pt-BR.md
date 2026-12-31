# Ditar — ditado por voz e transcrição 100% locais

[English](README.md) · **Português (Brasil)**

Ditado por voz ao vivo (estilo Wispr Flow) e transcrição de áudios em lote, **100% locais**,
acelerados por GPU com [faster-whisper](https://github.com/SYSTRAN/faster-whisper). Sem nuvem,
sem conta, sem mensalidade — o áudio **nunca sai da máquina**.

## Instalar (Windows)

Na [última release](https://github.com/eliezercarsoni/ditar/releases/latest), baixe o instalador
certo para o seu computador e execute:

| Seu computador | Instalador | Tamanho | Modelo padrão |
|---|---|---|---|
| **Sem placa NVIDIA**, ou não sabe | `Ditar-Setup-CPU-<versão>.exe` | ~80 MB | `small` (~500 MB, baixado na 1ª execução) |
| **Com placa NVIDIA** | `Ditar-Setup-<versão>.exe` | ~1 GB (traz as bibliotecas CUDA) | `large-v3-turbo` (~1,5 GB, baixado na 1ª execução) |

Se a release ainda não tiver um arquivo `Ditar-Setup-CPU`, use o completo: ele também funciona sem placa.

Os dois instalam **por usuário, sem prompt de administrador**, em `%LocalAppData%\Ditar`, e criam
atalhos no Menu Iniciar e na Área de Trabalho. A versão CPU tem os mesmos recursos, menos o texto
ao vivo, que precisa da placa; dá para escolher um modelo maior, mais preciso e mais lento, nas
*Configurações*.

> **Trocar de versão:** feche o Ditar e execute o outro instalador. Ele substitui o anterior e
> mantém suas configurações e o histórico, **inclusive o modelo que estava escolhido**; por isso,
> confira o modelo nas *Configurações*: `small` é o leve para CPU, `large-v3-turbo` para NVIDIA.

> Os arquivos `delta-*.zip` da release são atualizações incrementais aplicadas pelo próprio
> app (ver *Atualizações automáticas*) — **não** servem para uma instalação nova.

> **Aviso do Windows SmartScreen.** O instalador ainda **não é assinado digitalmente**, então
> o Windows mostra *"O Windows protegeu o computador"*. Para seguir: **Mais informações →
> Executar assim mesmo**. A assinatura gratuita para projetos open source está a caminho
> ([ADR-0007](governance/adr/0007-code-signing-signpath-foundation.md)): o instalador passa a
> ser gerado no GitHub Actions ([#12](https://github.com/eliezercarsoni/ditar/issues/12)) e
> assinado pela SignPath Foundation. Se preferir não executar o binário, rode do código-fonte
> (seção *Desenvolvimento*) — são três comandos.

## Ditado por voz

Um ícone fica na **bandeja do sistema**. Atalho padrão: **`CTRL+ALT+D`** (configurável).

- **Modo Toggle** (padrão): aperte para começar, aperte de novo para parar.
- **Modo Segurar**: segure `CTRL+ALT+D` enquanto fala, solte → o texto é digitado no app em foco.
- Um **HUD** flutuante mostra "Ouvindo…" / "Escrevendo…"; um **som suave** marca início/fim.
- **Texto ao vivo**: com placa NVIDIA, o HUD mostra as palavras enquanto você fala. É uma prévia:
  o texto colado no fim sai da gravação inteira. Dá para desligar nas Configurações.
- O texto é colado via clipboard (robusto para acentuação PT) e o clipboard anterior é restaurado;
  se o clipboard estiver ocupado por outro app, o Ditar digita o texto direto (SendInput) — sem perder o ditado.

**Configurações** (menu da bandeja → *Configurações*): microfone, **modelo de voz**, **idioma do ditado**,
som on/off, texto ao vivo, áudio dos ditados, modo (segurar/toggle), atalho e **idioma da interface** (segue o Windows
por padrão; vale ao reabrir a janela). Mic, som, idioma do ditado, texto ao vivo e áudio dos ditados valem na hora; modo e atalho aplicam
em segundos; **trocar o modelo exige reiniciar o Ditar** (e baixa o novo modelo na 1ª vez).

> A janela de **Configurações** existe em português e inglês; o resto da interface ainda está só em
> português. Para ajudar a traduzir, veja o
> [CONTRIBUTING](CONTRIBUTING.md#translating-the-interface) (em inglês).

**Guardar o áudio (opcional, desligado por padrão)**: o Ditar também pode guardar o áudio de cada
ditado, para você ouvir de novo na janela de *Histórico* (itens com ♪). Os arquivos são WAV (~2 MB
por minuto), ficam em `%LocalAppData%\Ditar\audio` e nunca saem do computador. Você define o limite
de espaço (padrão 500 MB, cerca de 4h30 de fala); passou dele, os áudios mais antigos são apagados e
o texto fica. Desligar a opção mantém o que já foi guardado; para apagar tudo, ponha o limite em 0.

> Para digitar dentro de apps abertos **como administrador**, o Ditar também precisa rodar como
> admin (limitação do hook de teclado do Windows). Em apps normais, funciona sem elevação.

## Transcrição em lote (CLI)

`Transcrever.exe` (instalado junto, em `%LocalAppData%\Ditar`) transcreve arquivos e pastas:

```powershell
Transcrever .\reuniao.m4a               # um arquivo
Transcrever "C:\audios\caixa-de-entrada" # uma pasta inteira
Transcrever -r .\pasta-com-subpastas     # incluir subpastas
Transcrever --skip-existing .\lote        # pular o que já foi transcrito
Transcrever --output-dir .\saida .\lote  # gravar .srt e .md em PATH
```

Saída no mesmo diretório de cada áudio: `<nome>.srt` (legendas) e `<nome>.md` (parágrafos por turno).
Formatos: qualquer um que o ffmpeg leia (`.ogg`, `.mp3`, `.m4a`, `.wav`, `.opus`, `.flac`, …). Com `--output-dir PATH`, os arquivos `.srt` e `.md` são gravados em `PATH` (espelhando subpastas com `-r`, e `--skip-existing` verifica o diretório de saída).

## Atualizações automáticas

O app checa a [página de releases](https://github.com/eliezercarsoni/ditar/releases) e avisa quando
há versão nova (menu da bandeja → *Verificar atualizações*). A atualização é **delta**: baixa só os
arquivos que mudaram (uns MB), não o pacote inteiro — fecha, atualiza e reabre o app sozinho.
A versão CPU e a completa seguem cada uma as suas próprias atualizações.

## Performance

Com a versão completa na RTX 3050 6GB: **~16× mais rápido que tempo real** (1h de áudio em ~4 min). Modelo padrão
`large-v3-turbo` (CUDA, `int8_float16`, pt), qualidade equivalente ao Whisper large-v3.

## Troubleshooting

- **O ditado não escreve nada** → o microfone certo pode não ser o padrão do Windows. Em
  *Configurações → Microfone*, escolha o dispositivo correto e teste.
- **Acentuação errada no `.md`** → o arquivo está em UTF-8; abra no VS Code/Obsidian/Notepad com UTF-8.
- **Saída do CLI muda a cada execução / alucina no fim** → o default em CUDA é `int8_float16`
  (determinístico). Para forçar o antigo: `Transcrever --compute-type float16`.
- **VRAM cheia** → `Transcrever --model medium` ou feche outros apps que usem a GPU.

## Desenvolvimento / build

Stack: Python 3.12 + faster-whisper/CTranslate2 (CUDA via wheels `nvidia-*`), `sounddevice`,
`keyboard`, `pystray`, Tk. Empacotado com **PyInstaller** (`build/ditar.spec`) e **Inno Setup**
(`build/installer.iss`); auto-update por delta via `build/make_delta.py` (ver `governance/`).

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt          # runtime
.venv\Scripts\python.exe -m pip install -r build\requirements-build.txt  # build (PyInstaller)
# rodar do código:
.venv\Scripts\python.exe ditar.py            # daemon de ditado
.venv\Scripts\python.exe transcrever.py <arquivo|pasta>
# empacotar:
.venv\Scripts\pyinstaller.exe build\ditar.spec --distpath build\dist --workpath build\work --noconfirm
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" build\installer.iss
# versão CPU (sem CUDA):
.venv\Scripts\pyinstaller.exe build\ditar.spec --distpath build\dist --workpath build\work --noconfirm -- --variant cpu
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" /DCPU build\installer.iss
```

O workflow *Release build* (`.github/workflows/release.yml`) gera os dois instaladores no GitHub Actions.

A governança do projeto (business case, ADRs, specs, roadmap) está em [`governance/`](governance/).

## Licença

MIT.
