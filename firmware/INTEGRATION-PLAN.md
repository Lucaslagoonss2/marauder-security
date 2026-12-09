# Plano de integração do firmware

## Origem observada

- Checkout: `firmware/source/ESP32Marauder-v1.20.0` no projeto de trabalho.
- Repositório remoto `origin`: `https://github.com/justcallmekoko/ESP32Marauder.git`.
- HEAD upstream observado: `7fe11e4c404834b1e727a026498532458d38701f` — `Promote v1.20.0 to master (#1682)`, data registrada `2026-10-28T01:34:49-04:00`.
- O checkout declara licença MIT no `LICENSE` de origem.

## Modificações locais rastreadas

O `git status` do checkout indicou modificações nestes sete arquivos:

- `esp32_marauder/CommandLine.cpp`
- `esp32_marauder/EvilPortal.cpp`
- `esp32_marauder/EvilPortal.h`
- `esp32_marauder/WiFiScan.cpp`
- `esp32_marauder/WiFiScan.h`
- `esp32_marauder/configs.h`
- `esp32_marauder/esp32_marauder.ino`

O diff observado tinha 884 inserções e 50 remoções. Não foi aplicado, compilado nem copiado para este staging.

## Arquivos próprios não rastreados

- `esp32_marauder/MarauderLCD.h` — header próprio identificado no status.
- `DEVKIT_HEADLESS.md` — documentação própria; uma cópia foi incluída em `docs/DEVKIT_HEADLESS.md` para revisão.
- Diretório `backups/` com sete arquivos de recuperação `.bak` ou variantes prévias — deliberadamente excluído.
- Arquivo de nome acidental literal `ed -n 1,240p DEVKIT_HEADLESS.md` — deliberadamente excluído e não inspecionado/copiado.

O status foi consultado com `--untracked-files=all`; os sete itens em `backups/` são os snapshots visíveis nessa consulta. Nenhum conteúdo de backup foi aberto.

## Submódulos e dependências

O `.gitmodules` registra oito submódulos:

| Submódulo | URL | Estado observado |
|---|---|---|
| `lv_arduino` | `https://github.com/lvgl/lv_arduino.git` | não inicializado |
| `LinkedList` | `https://github.com/ivanseidel/LinkedList.git` | inicializado em `b22db1e7a74eaadceeaa4c834abf2cfcfc64d8f3` |
| `TFT_eSPI` | `https://github.com/justcallmekoko/TFT_eSPI.git` | não inicializado |
| `JPEGDecoder` | `https://github.com/Bodmer/JPEGDecoder.git` | não inicializado |
| `NimBLE-Arduino` | `https://github.com/h2zero/NimBLE-Arduino.git` | inicializado em `0d9f039ba7f960946a8c9aeb639c3a64294f0d60` |
| `Adafruit_NeoPixel` | `https://github.com/adafruit/Adafruit_NeoPixel.git` | não inicializado |
| `ArduinoJson` | `https://github.com/bblanchon/ArduinoJson.git` | inicializado em `079ccadbee4100ad0b2d06f11de8c412b95853c1` |
| `SwitchLib` | `https://github.com/justcallmekoko/SwitchLib.git` | não inicializado |

As licenças individuais dessas dependências precisam ser conferidas e preservadas no fork. O `platformio.ini` visível define um ambiente `native` com Unity para testes nativos; não foi identificada nele uma configuração de build embarcado para validar este perfil. A cadeia de toolchain/placa para build embarcado segue pendente.

## Licenças

O upstream declara MIT. O status de licença dos submódulos deve ser avaliado individualmente; não presumir que a licença do projeto raiz cubra conteúdo externo. A licença do projeto host MARAUDER SECURITY também continua pendente de decisão/autorização.

## Estratégia de transferência recomendada

1. Criar manualmente um fork separado do upstream, sem misturar arquivos privados do checkout local.
2. Partir do commit upstream listado acima e confirmar que esse é o ponto-base desejado.
3. Revisar cada diff rastreado e o header `MarauderLCD.h`; transferir somente as alterações pretendidas.
4. Recriar e revisar `DEVKIT_HEADLESS.md`, sem incluir backups nem o arquivo com nome acidental.
5. Preservar avisos MIT e licenças dos submódulos; fixar referências de submódulos e dependências.
6. Fazer build reproduzível, revisão de caminhos de rádio e validação física somente em etapa autorizada posterior.

Nenhum fork, submódulo, commit, push ou alteração no checkout original foi realizado para este plano.
