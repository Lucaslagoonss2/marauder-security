# Status da preparação do release

Revisão do conteúdo de `release-staging/` em 2026-12-09. A seleção local do primeiro release foi preparada. A suíte HTTP completa ainda precisa de execução em host com loopback habilitado e a validação física V05 permanece pendente. O proprietário autorizou MIT exclusivamente para o código original host; veja `LICENSE` para o escopo.

## Implementado e inspecionado

- Caminhos XDG e fallback por `Path.home()`; diretórios relativos XDG inválidos são ignorados.
- Portas via `serial.tools.list_ports`: `/dev/ttyUSB*` e `/dev/ttyACM*` em Linux, `COMx` no Windows e `/dev/cu.*`/`/dev/tty.*` no macOS; identificação CP2102 VID 10C4/PID EA60 quando disponível, seleção manual e prompt para múltiplas portas.
- Exclusividade serial ativada apenas em POSIX (`exclusive=True`); no Windows, abertura usa o backend COM do PySerial sem parâmetro POSIX.
- Diretórios específicos para Linux/XDG, Windows/`LOCALAPPDATA` e macOS/Library; instaladores e requirements por plataforma; camada de importação curses e `windows-curses`.
- TUI com allowlist serial fixa, exclusividade PySerial e entrada de comando normalizada; LIVE AUDIT salva JSON, CSV e JSONL sem gravar automaticamente o usuário Linux.
- `USER:` usa `getpass.getuser()` com fallback e pode ser ocultado por `MARAUDER_SHOW_USER=0`.
- Análise apresenta indicadores descritivos e limitações, sem declarar vulnerabilidade por SSID repetido ou RSSI.
- LAB MODE offline em `host/lab_mode.py`; não importa serial. Dados são identificados como `DEMO/SYNTHETIC`.
- Bridge web permanece vinculada a `127.0.0.1`, RX-only, allowlist de porta, `Host`/`Origin`/`Content-Type`, tamanho máximo do corpo, exclusividade serial e limite de 120 requisições por cliente/minuto.
- Exportação CSV protege texto iniciado por fórmula de planilha, mantendo RSSI numérico válido.
- Instalador cria venv, instala dependência pinada, não usa sudo e não grava firmware.

## Testes executados nesta revisão

- `unittest host/tests`: 13 testes passaram em Arch Linux.
- `unittest host/tui/tests`: 10 testes passaram.
- `unittest host/web_rx_only/tests`: 4 testes mockados de serial e 1 teste de limite passaram. A classe HTTP não iniciou: `PermissionError: Operation not permitted` ao criar socket loopback no sandbox.
- `py_compile` dos módulos host: passou.
- `bash -n` dos scripts: passou.
- Execução do cenário `management-events`: passou e emitiu JSON marcado `DEMO/SYNTHETIC`.
- Instalação limpa em cópia temporária: falhou ao buscar `pyserial==3.5` porque o sandbox não tem acesso ao índice nem wheel disponível no cache. A cópia anterior que carregava `.venv` não conta como instalação limpa. Instaladores Windows/macOS não foram executados.
- Testes simulados de Windows/macOS cobrem nomes de portas, caminhos, opções de exclusividade e validação da bridge. Não foram executados instaladores/terminais nem comunicação serial em máquinas Windows/macOS.
- `install-macos.sh` passou em `bash -n`; PowerShell não está disponível neste ambiente, portanto `install.ps1`/`run.ps1` não foram executados.
- `git diff --check`: sem saída, mas o checkout não rastreia os arquivos de release; esse comando isolado não cobre conteúdo não rastreado.

Esses testes verificam código host, não firmware, rádio ou hardware. As suítes HTTP completas devem ser executadas em máquina que permita loopback. A instalação limpa depende de acesso ao índice de pacotes e deve ser repetida fora do sandbox.

## Firmware e hardware

A revisão de fonte documentada em `DEVKIT_HEADLESS.md` relata estado do rádio, lista de APs e observações beacon disponíveis. Não há contadores/metadados suficientes para afirmar detecção passiva real de desautenticação ou Beacon Flood; esses casos aparecem somente em simulação.

O proprietário informou validação física anterior da V04. Isso não comprova V05. Nenhum ESP32 foi conectado ou acionado nesta revisão. Use a checklist em `HARDWARE-CHECKLIST.md`.

## Licença e publicação

O firmware upstream informa MIT, sujeito a revisão de submódulos e avisos; nenhum firmware foi incluído no pacote. O painel inclui aviso MIT para trechos adaptados de Cyberdeck UI. A licença MIT do host limita-se ao código original host e não substitui esses avisos. Antes da publicação, revise a allowlist descrita em `RELEASE-CHECKLIST.md`.
