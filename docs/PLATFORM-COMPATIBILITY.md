# Compatibilidade multiplataforma

## Matriz de validação

| Sistema | Estado | Evidência disponível | Requisitos e instalação |
|---|---|---|---|
| Arch Linux | Plataforma Linux de referência | Suítes automatizadas desta revisão executadas em Arch Linux. Uma instalação limpa temporária foi tentada, mas o sandbox não tinha acesso ao índice nem wheel PySerial no cache; por isso instalação limpa não foi concluída. Validação física anterior da V04 foi informada pelo proprietário; V05 pendente. | Python 3.10+, `venv`, `pip`, terminal curses e acesso ao índice de pacotes. `./install.sh`; dependências em `requirements-linux.txt`. |
| Ubuntu / Debian | Compatibilidade prevista, não validada em distro real nesta revisão | Testes de lógica Linux e mocks; sem VM/host Ubuntu ou Debian nesta execução. | Python 3.10+, `python3-venv`, `pip`, terminal curses. `./install.sh`; instale pré-requisitos pelo gerenciador da distro. |
| Fedora | Compatibilidade prevista, não validada em distro real nesta revisão | Testes de lógica Linux e mocks; sem VM/host Fedora nesta execução. | Python 3.10+, `python3`, `python3-pip`, terminal curses. `./install.sh`; instale pré-requisitos pelo gerenciador da distro. |
| Windows 10 / 11 | **Experimental** | Detecção de COM, caminhos, opções serial e bridge verificadas com mocks. Sem execução do instalador, TUI ou teste USB em Windows real. | CPython 3.10+ x86/x64, Python Launcher (`py`) recomendado, Windows Terminal/console, acesso à porta COM. `install.ps1`; `windows-curses` e PySerial em `requirements-windows.txt`. ARM64 não está validado. |
| macOS | **Experimental** | Detecção `/dev/cu.*`, caminhos, opções POSIX e bridge verificadas com mocks. Sem execução do instalador, TUI ou teste USB em macOS real. | Python 3.10+, Terminal.app ou terminal compatível, acesso ao dispositivo USB serial. `./install-macos.sh`; PySerial em `requirements-macos.txt`. |

“Compatibilidade prevista” descreve uso das APIs portáveis e não equivale a teste. Nenhum resultado de mocks comprova funcionamento de terminal, driver, permissões USB ou ESP32 naquele sistema.

## Camada de portas e serial

`serial_ports.py` usa `serial.tools.list_ports.comports()` e filtra nomes reconhecidos pela plataforma: `COMx` no Windows, `/dev/cu.*` e `/dev/tty.*` no macOS, `/dev/ttyUSB*` e `/dev/ttyACM*` no Linux. A seleção manual continua disponível e a seleção numérica é oferecida quando PySerial lista várias portas.

`platform_support.serial_open_options()` pede `exclusive=True` apenas em sistemas POSIX. PySerial documenta exclusividade como opção somente POSIX; no Windows, a abertura COM usa as regras do backend Win32. Isso não elimina conflitos de drivers ou processos externos e precisa de verificação física por sistema. [Documentação oficial da API PySerial](https://pyserial.readthedocs.io/en/latest/pyserial_api.html).

## TUI e curses

Os módulos de TUI importam por `host/tui/curses_compat.py`. Linux e macOS usam o módulo curses fornecido com Python; Windows instala `windows-curses`, que fornece a API `curses` sobre PDCurses. O pacote declara wheels para CPython Windows e licença PSF-2. [windows-curses no PyPI](https://pypi.org/project/windows-curses/).

Os layouts e testes mockados permanecem compartilhados. Windows e macOS continuam experimentais porque ainda faltam execuções reais da TUI, LIVE AUDIT em terminal separado e USB serial nesses sistemas.

## Diretórios de dados

- Linux: `$XDG_STATE_HOME` / `$XDG_DATA_HOME`, com fallback em `~/.local/state` e `~/.local/share`.
- Windows: `%LOCALAPPDATA%/Marauder Security/State` e `%LOCALAPPDATA%/Marauder Security/Data`.
- macOS: logs em `~/Library/Logs/marauder-security/logs` e dados em `~/Library/Application Support/marauder-security`.
- `MARAUDER_DATA_DIR` continua sobrescrevendo a raiz de dados em todas as plataformas.

Os testes cobrem resolução de caminhos com variáveis simuladas. Eles não verificam políticas corporativas, roaming profiles, sandboxing ou permissões reais dos diretórios.

## Como fechar o status experimental

Em cada sistema, registre versão/arquitetura do SO, versão CPython, terminal, driver USB serial, portas listadas pelo PySerial, instalação limpa, abertura/fechamento da COM/TTY, `status`, scan passivo autorizado, CSV e abertura do LIVE AUDIT. Para Windows e macOS, só promover o status após esses testes em máquinas reais. Não grave firmware como parte da validação de portabilidade.
