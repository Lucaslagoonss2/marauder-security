# Checklist de validação física V05

## Alvo e conexão

- [ ] ESP32 DevKit V1 com ESP32-WROOM-32.
- [ ] Conversor CP2102 reconhecido pelo sistema; registrar porta detectada sem publicar dados locais.
- [ ] LCD 16×2 com backpack PCF8574: endereço I²C e contraste conferidos.
- [ ] Serial 115200 baud; uma única aplicação aberta na porta.
- [ ] Confirmar que abertura serial pode reiniciar a placa; observar sem assumir que DTR/RTS impedem reset.

## Roteiro V05 (pendente)

- [ ] TUI abre e identidade/atalhos/layout são legíveis no terminal usado.
- [ ] `status` e `radio status` retornam respostas coerentes.
- [ ] `radio wifi on`, `scanall`, `list -a` apresentam SSID, BSSID, canal e RSSI observados.
- [ ] Atualização automática da tabela (F11) e `stopscan`/F6 encerram o scan.
- [ ] LCD mostra estado esperado, quando a variante de firmware instalada oferece esse suporte.
- [ ] F8 abre LIVE AUDIT e F12/F6 geram CSV, JSON e JSONL nos diretórios XDG configurados.
- [ ] Inspecionar exportação usando dados de laboratório autorizados; remover os arquivos locais antes de compartilhar capturas.
- [ ] Conferir que LAB MODE não abre porta serial e que registros estão marcados `DEMO/SYNTHETIC`.

## Histórico e distinção de evidência

O proprietário informou teste físico anterior na V04. Isso não valida V05. Todos os itens acima continuam pendentes até execução em hardware real e registro de resultados. Nenhum hardware foi acionado durante esta preparação do release.
