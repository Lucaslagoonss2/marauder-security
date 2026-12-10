<div align="center">

<img src="docs/visuals/marauder-security-banner.png" alt="ESP32 MARAUDER — LAGOON CYBER" width="100%">

# MARAUDER SECURITY

**Monitoramento passivo de Wi-Fi com ESP32 · análise defensiva · laboratório offline**

[ TUI V05 ] · [ LIVE AUDIT ] · [ WEB RX-ONLY ] · [ LAB MODE ]

</div>

> O MARAUDER SECURITY é um projeto de laboratório que reúne ferramentas Python para observar redes Wi-Fi com um ESP32 em perfil passivo, revisar registros de sessão e demonstrar cenários sintéticos offline. Ele está em evolução: correções, melhorias de compatibilidade e ajustes de documentação continuarão sendo publicados conforme novos testes forem realizados.

## Visão geral

O projeto nasceu de testes práticos com um **ESP32 DevKit V1 / ESP32-WROOM-32**, conversor USB-serial CP2102 e LCD 16×2. A ideia é manter as ferramentas do computador organizadas em uma interface de terminal, um visualizador de auditoria e um painel Web local, sem confundir dados reais observados com demonstrações fictícias.

### O que faz

- **TUI V05:** interface de terminal para consultar o estado do dispositivo, iniciar/parar observação passiva e listar pontos de acesso reportados pelo firmware.
- **LIVE AUDIT:** visualizador dos registros da sessão atual, com exportação de evidências nos formatos implementados pelo host.
- **Painel Web RX-only:** recebe e apresenta texto enviado espontaneamente pela serial do ESP32. Não envia comandos, não inicia scans e não transmite quadros.
- **LAB MODE:** executa cenários offline com dados artificiais marcados `DEMO/SYNTHETIC`.
- **Análise defensiva:** apresenta informações de inventário como SSID, BSSID, canal e RSSI quando o firmware as fornece.

### O que não faz

- Não é uma ferramenta de intrusão nem uma suíte de testes ofensivos.
- Não captura senhas, credenciais ou conteúdo de tráfego.
- Não executa brute force, desautenticação, flood, Evil Portal ou injeção de quadros no perfil documentado.
- Não detecta de forma comprovada ataques de desautenticação ou Beacon Flood em redes reais. O firmware disponível não fornece os contadores e metadados necessários para sustentar essa afirmação.
- Não faz monitoramento Bluetooth no perfil DevKit headless: a inicialização Bluetooth está bloqueada por precaução com NVS.

## Capturas do projeto

As imagens abaixo documentam o estado observado durante os testes locais. A capa é uma arte ilustrativa gerada para a identidade visual; as fotos de hardware e as capturas de tela são registros do projeto em execução.

<div align="center">
  <img src="docs/visuals/tui-v05.png" alt="TUI V05 conectada ao ESP32" width="100%">
  <p><sub>TUI V05 — sessão LIVE e inventário observado.</sub></p>
  <img src="docs/visuals/live-audit.png" alt="LIVE AUDIT da sessão" width="100%">
  <p><sub>LIVE AUDIT — registros da sessão local.</sub></p>
</div>

| Hardware e LCD | Painel Web |
|---|---|
| <img src="docs/visuals/hardware-overview.jpg" alt="ESP32, LCD e TUI V05" width="100%"> | <img src="docs/visuals/web-dashboard.png" alt="Visão geral do painel Web RX-only" width="100%"> |
| <img src="docs/visuals/lcd-display.jpg" alt="LCD 16 por 2 em funcionamento" width="100%"> | <img src="docs/visuals/web-dashboard-details.png" alt="Console com mensagens seriais recebidas" width="100%"> |

<div align="center">
  <img src="docs/visuals/lab-mode.png" alt="LAB MODE com cenário sintético de alteração de inventário" width="100%">
  <p><sub>LAB MODE — exemplo offline. Os eventos desta captura são inteiramente sintéticos.</sub></p>
</div>

Mais detalhes e a classificação de cada imagem: [documentação visual](docs/visuals/README.md).

## Estado e ambiente testado

**Teste local registrado em 10 de dezembro de 2026:** Arch Linux, ESP32 DevKit V1 / ESP32-WROOM-32, CP2102, 115200 baud e LCD 16×2 com backpack I²C PCF8574.

Durante essa sessão, o firmware personalizado v1.20.0 foi compilado e enviado à placa; a inicialização serial reportou o LCD e o banner `Custom: lucas-rodrigues1100`. A TUI V05 foi utilizada em sessão LIVE, exibiu resultados de observação e abriu o LIVE AUDIT. O painel Web recebeu mensagens de inicialização pela serial e o cenário `inventory-change` do LAB MODE foi executado.

Isso documenta uma validação prática do conjunto usado no laboratório, não uma certificação de segurança, nem uma garantia de funcionamento em todas as placas, distribuições ou versões de firmware. Consulte [status de auditoria](docs/AUDIT-STATUS.md) e [checklist de hardware](docs/HARDWARE-CHECKLIST.md) para os limites exatos.

## Hardware e firmware

**Alvo documentado**

- ESP32 DevKit V1 com módulo ESP32-WROOM-32.
- USB-serial CP2102.
- Serial em 115200 baud.
- LCD 16×2 com backpack PCF8574.

O software host **não instala, compila, grava nem atualiza o firmware**. A placa precisa estar preparada separadamente com uma versão compatível do perfil passivo e do dispatcher descrito na documentação. O código-fonte upstream e suas dependências não são redistribuídos por este pacote; consulte [`firmware/`](firmware/README.md) e [`docs/DEVKIT_HEADLESS.md`](docs/DEVKIT_HEADLESS.md).

## Instalação no Linux

Requisitos: Python 3.10 ou superior, `venv`, `pip`, acesso ao índice de pacotes durante a instalação e um terminal compatível com `curses`.

### 1. Instale os pré-requisitos do sistema

**Arch Linux**

```bash
sudo pacman -S --needed python python-pip
```

**Ubuntu / Debian**

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
```

**Fedora**

```bash
sudo dnf install -y python3 python3-pip
```

### 2. Baixe o projeto e instale as dependências

Clone pelo botão **Code** do repositório no GitHub ou baixe o ZIP. Depois, entre na pasta raiz do projeto:

```bash
cd <pasta-do-projeto>
./install.sh
```

O instalador cria o ambiente `.venv` e instala as dependências Python declaradas. Ele não usa `sudo`, não altera grupos/permissões USB e não grava o ESP32.

### 3. Inicie a aplicação

Pré-visualização sem hardware:

```bash
./run.sh --demo
```

TUI em modo LIVE, com detecção/seleção da porta:

```bash
./run.sh
```

Seleção manual da porta:

```bash
./run.sh --port /dev/ttyUSB0 --baud 115200
```

O nome da porta pode mudar para `/dev/ttyUSB1` ou outro número quando o dispositivo USB é reconectado. Use sempre a porta que o sistema detectou naquele momento.

## Como usar

### TUI V05

Atalhos principais:

| Tecla | Ação |
|---|---|
| `F1` | Ajuda |
| `F2` | Status do dispositivo |
| `F3` | Estado do rádio |
| `F4` | Habilitar Wi-Fi |
| `F5` | Iniciar observação/scan passivo |
| `F6` | Parar scan |
| `F7` | Listar redes observadas |
| `F8` | Abrir LIVE AUDIT da sessão |
| `F9` | Desligar os rádios |
| `F10` | Sair |
| `F11` | Alternar atualização automática |
| `F12` | Exportar CSV |

A abertura da serial pode reiniciar algumas placas USB-serial. Aguarde o boot do ESP32 antes de interpretar as mensagens. Use apenas redes e equipamentos que você tem autorização para observar.

### LIVE AUDIT

O visualizador apresenta os registros da sessão atual. A TUI V05 abre o LIVE AUDIT por `F8`. Ele não é uma segunda conexão serial independente; trabalha sobre os registros locais da sessão.

### Painel Web RX-only

Inicie a bridge a partir da raiz:

```bash
./run.sh --web
```

Abra no navegador:

```text
http://127.0.0.1:8080
```

No campo **LIVE SERIAL PORT**, informe somente a porta detectada, por exemplo `/dev/ttyUSB0`, e clique em **CONNECT LIVE · RX ONLY**. A velocidade padrão é 115200 baud.

O painel recebe mensagens seriais — por exemplo, texto de inicialização — e não envia comandos ao ESP32. A tabela de redes pode continuar vazia com `NO DEMO DATA`: isso é esperado, pois o painel Web não executa scans. Para observar redes, use a TUI V05.

**Atenção:** a TUI e o painel Web não podem manter a mesma porta serial aberta ao mesmo tempo. Desconecte a serial no painel Web ou feche a TUI antes de mudar de interface. O servidor fica restrito a `127.0.0.1`; não o exponha diretamente à rede.

### LAB MODE

Liste os cenários:

```bash
./run.sh --lab --list
```

Execute um cenário:

```bash
./run.sh --lab --scenario inventory-change
```

Outros cenários:

```bash
./run.sh --lab --scenario duplicate-ssid
./run.sh --lab --scenario management-events
```

`./run.sh --lab` sem `--scenario` apenas lista as opções disponíveis. O LAB MODE é offline, não abre serial, não acessa o rádio e marca todos os eventos como `DEMO/SYNTHETIC`.

## Solução de problemas

Reunimos os problemas mais comuns observados durante a montagem e os testes, com a forma de diagnóstico e correção: [Guia de solução de problemas](docs/TROUBLESHOOTING.md).

Em resumo:

- **Porta não encontrada:** reconecte o USB e descubra o caminho atual; ele pode alternar entre `/dev/ttyUSB0` e `/dev/ttyUSB1`.
- **`Resource temporarily unavailable` / porta ocupada:** feche a outra aplicação serial. Use TUI ou Web, nunca as duas conectadas ao mesmo tempo.
- **Web mostra offline:** selecione manualmente a porta atual no campo; digite apenas `/dev/ttyUSB0`, não o texto de status.
- **Web conectada, mas sem redes:** esperado. O painel é RX-only; faça scans pela TUI.
- **`NAVI STANDBY`:** é o estado do elemento visual NAVI, não o estado da conexão do ESP32. Confira `ESP32 LINK ACTIVE` e `LIVE RX ACTIVE`.

## Limites e interpretação dos dados

RSSI varia com distância, obstáculos, antena e ambiente. Um SSID repetido pode corresponder legitimamente a vários pontos de acesso. Mudanças no inventário merecem comparação com o local e o horário observados, mas não provam intrusão. Eventos de desautenticação e rajadas de beacon exibidos pelo LAB MODE são sintéticos e não são detecções reais.

As imagens podem mostrar SSIDs e BSSIDs do ambiente de teste. Revise essas informações antes de compartilhar capturas de redes de terceiros.

## Sistemas operacionais

Linux é a plataforma de referência desta versão. Arch Linux foi o ambiente de desenvolvimento e teste reportado. Ubuntu/Debian e Fedora têm compatibilidade prevista, mas não foram validados em instalações reais nesta revisão. Windows 10/11 e macOS permanecem experimentais: os testes disponíveis usam mocks e não substituem testes com terminal, driver USB e hardware reais. Veja [matriz de compatibilidade](docs/PLATFORM-COMPATIBILITY.md).

## Testes automatizados

Após instalar as dependências:

```bash
.venv/bin/python -m unittest discover -s host/tests -v
.venv/bin/python -m unittest discover -s host/tui/tests -v
.venv/bin/python -m unittest discover -s host/web_rx_only/tests -v
```

Os resultados e limitações dos testes atuais estão registrados em [`docs/AUDIT-STATUS.md`](docs/AUDIT-STATUS.md). Testes automatizados do host não substituem validação no ESP32.

## Projeto em evolução

Este repositório continuará recebendo correções e melhorias. Prioridades incluem ampliar a cobertura de testes, melhorar mensagens de diagnóstico da serial, documentar a instalação em outras distribuições, validar Windows/macOS em máquinas reais e aperfeiçoar a documentação conforme novos testes forem concluídos. Mudanças de firmware serão tratadas separadamente e passarão por revisão própria.

Relatos de erro são bem-vindos. Ao abrir uma issue, informe sistema operacional, versão do Python, porta serial detectada e a mensagem de erro — sem anexar credenciais ou dados privados.

## Créditos e licença

A licença MIT em [`LICENSE`](LICENSE) cobre **somente o código original do software host MARAUDER SECURITY** neste repositório. Ela não altera as licenças do firmware upstream, de submódulos, bibliotecas, fontes ou componentes de terceiros. Consulte [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) e os avisos específicos em cada componente.

---

<div align="center">

**MARAUDER SECURITY · LAGOON CYBER**

*Observação responsável. Evidências claras. Limites explícitos.*

</div>
