# MARAUDER SECURITY

Ferramentas Linux para observação passiva com ESP32, análise defensiva de inventário e demonstrações sintéticas offline. O pacote reúne a TUI V05, o visualizador LIVE AUDIT, um painel serial web RX-only e o LAB MODE. Não instala nem grava firmware.

> **Estado do release:** release candidate em validação. A V05 ainda precisa de validação física; consulte [checklist de hardware](docs/HARDWARE-CHECKLIST.md) e [status da auditoria](docs/AUDIT-STATUS.md).

## Instalação

Requer Linux, Python 3.10+, `venv`, `pip` e terminal compatível com curses. No Arch, Python vem no pacote `python`; em outras distribuições use o pacote equivalente. A instalação do projeto não precisa de sudo e não altera permissões USB.

```sh
git clone <REPOSITORY_URL>
cd MARAUDER-SECURITY
./install.sh
./run.sh --demo
```

`./run.sh` inicia a TUI em LIVE. A aplicação detecta portas PySerial `/dev/ttyUSB*` e `/dev/ttyACM*`, reconhece CP2102 por VID/PID quando disponível e pede seleção quando há várias placas. Também é possível escolher com `./run.sh --port /dev/ttyUSB0 --baud 115200`. Feche outros monitores seriais. Se não houver acesso ao dispositivo, consulte a documentação da distribuição para grupos/permissões USB; o instalador não executa `sudo` nem muda grupos.

## Áreas da aplicação

- **PASSIVE SCAN:** descoberta e atualização de SSID, BSSID, canal e RSSI; observação passiva e exportação de inventário CSV.
- **SECURITY ANALYSIS:** estatísticas do snapshot e indicadores como SSID repetido/múltiplos BSSIDs. São observações para investigação; não indicam vulnerabilidade por si só.
- **LAB MODE:** cenários offline para alteração de inventário, SSID em vários BSSIDs e volume sintético de eventos de gerenciamento. Use `./run.sh --lab --list` ou `./run.sh --lab --scenario management-events`. Todos os registros carregam `DEMO/SYNTHETIC`; não existe serial, rádio, transmissão, captura de credenciais ou brute force nesse módulo.

O firmware analisado entrega estado do rádio, inventário de APs e observações de beacon/listagem disponíveis. Não entrega contadores de quadros de gerenciamento nem metadados suficientes para afirmar detecção de desautenticação ou flood em rede real. Esses eventos existem somente como cenário sintético no LAB MODE.

## TUI V05 e LIVE AUDIT

O rodapé mantém os atalhos da interface: F1 ajuda, F2 status, F3 rádio, F4 Wi-Fi on, F5 scan, F6 stop, F7 list, F8 LIVE AUDIT, F9 all off, F10 sair, F11 auto refresh e F12 export CSV. LIVE aceita somente comandos na allowlist passiva/status. A marca fixa é `[ LAGOON CYBER // ESP32 PASSIVE SECURITY MONITOR ]`.

Por padrão, a TUI exibe `USER: nome` de forma discreta. Para ocultar, configure `MARAUDER_SHOW_USER=0`; o nome não é gravado em logs nem evidências. Logs usam `$XDG_STATE_HOME/marauder-security/logs` (padrão `~/.local/state/marauder-security/logs`). CSVs e evidências usam `$MARAUDER_DATA_DIR` ou `$XDG_DATA_HOME/marauder-security` (padrão `~/.local/share/marauder-security`).

## Painel web RX-only

`./run.sh --web` inicia em `http://127.0.0.1:8080`. O painel recebe serial e não contém endpoint/comando para escrita serial ou transmissão. Só faça bind em loopback. A UI web oferece uma simulação local separada da conexão serial.

## Testes

Execute a partir de `release-staging/` após a instalação:

```sh
./.venv/bin/python -m unittest discover -s host/tests -v
./.venv/bin/python -m unittest discover -s host/tui/tests -v
./.venv/bin/python -m unittest discover -s host/web_rx_only/tests -v
```

Há testes HTTP que abrem socket loopback; alguns sandboxes negam isso. Consulte resultados efetivamente obtidos em `docs/AUDIT-STATUS.md`. Testes sem hardware não substituem validação em placa.

## Hardware e limites

Alvo documentado: ESP32 DevKit V1 (ESP32-WROOM-32), CP2102, serial 115200 e LCD 16×2 com PCF8574. A V04 teve teste físico anterior informado pelo proprietário; V05 está pendente. Instruções e checklist estão em `docs/DEVKIT_HEADLESS.md` e `docs/HARDWARE-CHECKLIST.md`.

O monitoramento é passivo e limitado ao que o firmware e o rádio reportam. RSSI varia com distância/ambiente; SSIDs repetidos podem ser legítimos. Nenhum indicador isolado classifica uma rede como vulnerável ou maliciosa.

## Sistemas operacionais

Linux é a plataforma de referência. Ubuntu/Debian e Fedora têm compatibilidade prevista, sem validação específica de distro nesta revisão. Windows 10/11 e macOS permanecem **experimentais**, cobertos por testes com mocks, sem testes em máquinas reais. Requisitos e matriz detalhada: [PLATFORM-COMPATIBILITY.md](docs/PLATFORM-COMPATIBILITY.md). No Windows use `./install.ps1` e `./run.ps1`; no macOS use `./install-macos.sh` e `./run.sh`.

Pré-requisitos comuns: Python 3.10+ e acesso ao índice de pacotes na instalação. Arch: Python com `venv`/pip; Ubuntu/Debian: `python3`, `python3-venv`, `python3-pip`; Fedora: `python3`, `python3-pip`; Windows: CPython x86/x64 e Python Launcher recomendados, terminal Windows; macOS: Python 3 e Terminal. Instale pré-requisitos do sistema pelo gerenciador apropriado; os instaladores do projeto não usam privilégios administrativos.

## Créditos, licença e publicação

O MIT em `LICENSE` aplica-se exclusivamente ao código original do software host MARAUDER SECURITY neste repositório. Não relicencia nem substitui avisos/licenças de terceiros, inclusive os trechos adaptados do Cyberdeck UI descritos em `host/web_rx_only/THIRD_PARTY_NOTICES.md`. Consulte também `THIRD_PARTY_NOTICES.md`.

Este pacote não contém firmware derivado, código-fonte do firmware upstream, submódulos, firmware compilado nem ferramentas de gravação. O host comunica-se com firmware Marauder instalado separadamente; sua licença e redistribuição são independentes. A documentação de integração em `firmware/` não inclui código de firmware.

Vídeos e imagens são materiais opcionais de documentação: não são necessários para instalar, executar ou testar o software. A pasta `docs/visuals/` está reservada a capturas reais futuras; nenhuma imagem foi criada ou incluída nesta preparação.

Veja `docs/RELEASE-CHECKLIST.md` para proveniência, exclusões de dados locais, capturas necessárias e texto de divulgação.
