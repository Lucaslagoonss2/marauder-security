# Status de auditoria e validação

**Atualizado em:** 10 de dezembro de 2026

Este documento separa resultados de revisão automatizada, resultados reportados durante a sessão prática no hardware e itens que ainda precisam de validação. A palavra “validado” neste documento refere-se ao ambiente específico testado, não a uma certificação independente.

## Resumo do estado

- **Host Linux / Arch:** ambiente de referência usado na sessão.
- **TUI V05:** executada em conexão LIVE com ESP32 DevKit V1; observação passiva, lista de APs e abertura do LIVE AUDIT foram demonstradas.
- **LCD:** inicialização reportada pela serial e exibição de estados na tela 16×2 fotografada.
- **Painel Web:** conexão RX-only estabelecida em `/dev/ttyUSB0` a 115200 baud; o endpoint informou `connected: true` e recebeu mensagens de boot/banner.
- **LAB MODE:** cenário `inventory-change` executado e saída `DEMO/SYNTHETIC` conferida.
- **Windows/macOS:** continuam experimentais; os testes com mocks não equivalem a validação em máquinas reais.

## Sessão prática de 10/12/2026

O mantenedor reportou os seguintes resultados:

1. Compilação manual do firmware Marauder v1.20.0 com Arduino CLI 1.5.1, pacote `esp32:esp32` 3.3.4 e alvo `esp32:esp32:esp32:PartitionScheme=min_spiffs,FlashSize=4M`.
2. Resultado de build informado: 1.092.843 bytes de programa (55% do espaço disponível indicado pelo compilador) e 60.136 bytes de variáveis globais (18% da RAM indicada).
3. Upload manual concluído, seguido de reset via RTS.
4. CP2102 identificado como USB `10c4:ea60`. A porta mudou entre `/dev/ttyUSB1` e `/dev/ttyUSB0` ao reconectar o dispositivo.
5. Mensagens seriais incluíram `[LCD] Inicializado`, firmware `v1.20.0` e `Custom: lucas-rodrigues1100`.
6. TUI V05 abriu sessão LIVE, exibiu estado do Wi-Fi e redes listadas pelo firmware; a captura de hardware mostra três entradas no inventário daquela sessão.
7. LIVE AUDIT foi aberto pela TUI com `F8`.
8. Painel Web conectado em RX-only e recebeu linhas de boot/banner. A interface Web foi ajustada para restaurar o estado de conexão reportado pelo endpoint após atualização do navegador.
9. `./run.sh --lab --scenario inventory-change` foi executado e retornou eventos artificiais com classificação `DEMO/SYNTHETIC`.

Os resultados acima foram observados no equipamento e ambiente do mantenedor. Não representam validação em todas as combinações de placa, driver, sistema operacional ou firmware.

## Testes automatizados registrados na revisão anterior

A revisão anterior registrou:

- `unittest host/tests`: 13 testes aprovados em Arch Linux.
- `unittest host/tui/tests`: 10 testes aprovados.
- `unittest host/web_rx_only/tests`: testes mockados de serial e limite de requisições aprovados; a classe HTTP completa não iniciou no sandbox porque a criação do socket loopback foi negada (`PermissionError: Operation not permitted`).
- Análise sintática Python e `bash -n` dos scripts: aprovadas.
- Instalação limpa temporária: não concluída no sandbox por falta de acesso ao índice de pacotes e ausência da wheel PySerial no cache.
- Instaladores e comunicação serial reais em Windows/macOS: não executados.

Os resultados precisam ser repetidos em ambiente apropriado quando houver mudanças relevantes. Consulte a suíte atual antes de publicar uma nova versão.

## Firmware e perfil passivo

O firmware v1.20.0 foi compilado e enviado ao hardware durante a sessão de 10/12/2026. A documentação do perfil headless descreve guards de compilação, allowlist de comandos, observação Wi-Fi e bloqueio de Bluetooth por precaução com NVS.

A revisão de código não equivale a uma medição RF independente. Não foi feita uma auditoria binária independente nem instrumentação externa para certificar que qualquer versão compilada jamais transmite. A documentação deve descrever a implementação e os testes observados sem usar linguagem de certificação.

O firmware e seu código-fonte upstream são mantidos separadamente do pacote host. A presença de uma pasta local `firmware/candidates/` não significa que seus conteúdos estejam revisados ou prontos para publicação. Inspecione-a arquivo por arquivo antes de qualquer `git add`.

## Pendências conhecidas

- Reproduzir o build do firmware por meio de um manifesto versionado e independente.
- Registrar hashes e proveniência das bibliotecas Arduino usadas no build manual.
- Executar a suíte HTTP completa fora de ambientes que bloqueiem sockets loopback.
- Confirmar F11 auto refresh, F12 CSV e os artefatos exportados em teste dedicado.
- Ampliar validação em outras distribuições Linux.
- Executar instalações e testes físicos reais em Windows/macOS antes de remover o estado experimental.
- Continuar revisão de segurança, permissões, dados locais e avisos de terceiros antes de cada publicação.

## Licença

`LICENSE` cobre somente o código original do software host MARAUDER SECURITY. Não substitui licenças nem avisos de firmware upstream, bibliotecas, submódulos, fontes ou componentes de terceiros.
