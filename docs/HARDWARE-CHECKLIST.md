# Checklist de validação física — ESP32 DevKit V1 / TUI V05

**Última atualização:** 10 de dezembro de 2026
**Plataforma do teste:** Arch Linux

Este checklist distingue os itens observados durante a sessão prática daqueles que ainda não foram confirmados. Os resultados registrados refletem os testes e capturas fornecidos pelo mantenedor do projeto.

## Hardware e conexão

- [x] ESP32 DevKit V1 com ESP32-WROOM-32 usado no teste.
- [x] CP2102 reconhecido pelo sistema (USB VID:PID `10c4:ea60`).
- [x] Porta serial detectada; o caminho alternou entre `/dev/ttyUSB1` e `/dev/ttyUSB0` após reconexão USB.
- [x] Comunicação serial em 115200 baud e recebimento do banner do firmware v1.20.0.
- [x] LCD 16×2 com backpack PCF8574 inicializado; mensagens de estado foram exibidas.
- [x] Foto de hardware e foto de detalhe do LCD registradas em `docs/visuals/`.

## Build e gravação do firmware

- [x] Compilação manual concluída com Arduino CLI 1.5.1 e plataforma `esp32:esp32` 3.3.4.
- [x] Alvo informado: `esp32:esp32:esp32:PartitionScheme=min_spiffs,FlashSize=4M`.
- [x] Upload manual informado como concluído; o carregador reportou reset via RTS.
- [x] Saída serial posterior confirmou inicialização do LCD e identificação personalizada `Custom: lucas-rodrigues1100`.
- [ ] Reproduzir o build a partir de um manifesto versionado dentro deste repositório.
- [ ] Registrar e revisar a lista completa de dependências de firmware e seus hashes em documentação de build reproduzível.
- [ ] Revisar o binário final de forma independente; a compilação bem-sucedida não substitui uma auditoria binária.

## TUI V05 e LIVE AUDIT

- [x] TUI V05 abriu em sessão LIVE usando a porta USB serial.
- [x] Status do rádio e estado Wi-Fi foram exibidos na interface.
- [x] Observação passiva foi iniciada com `F5`; a interface exibiu redes listadas pelo firmware.
- [x] LIVE AUDIT foi aberto com `F8` e a captura foi registrada.
- [ ] Confirmar e registrar o comportamento do auto refresh (`F11`) em um teste dedicado.
- [ ] Confirmar exportação CSV (`F12`) e conferir o arquivo gerado.
- [ ] Conferir persistência e conteúdo dos artefatos JSON/JSONL do LIVE AUDIT em um teste dedicado.

## Painel Web RX-only

- [x] Servidor local iniciado em `127.0.0.1:8080`.
- [x] CP2102 selecionado manualmente no campo de serial usando a porta atual.
- [x] Endpoint serial reportou `connected: true`, porta e baud 115200 durante o teste.
- [x] Painel recebeu mensagens de boot, inicialização LCD e banner do firmware.
- [x] Indicadores do resumo superior foram sincronizados com o estado serial após correção do JavaScript.
- [x] Limitação confirmada: o painel é RX-only; não envia comandos nem inicia scans.
- [ ] Executar a suíte HTTP completa em ambiente que permita sockets loopback.

## LAB MODE e dados sintéticos

- [x] `./run.sh --lab --scenario inventory-change` executado.
- [x] Resultado marcou os registros como `DEMO/SYNTHETIC`.
- [ ] Executar e registrar separadamente `duplicate-ssid` e `management-events` após futuras alterações nesses cenários.

## Limites e interpretação

- A sessão prática demonstra o funcionamento do conjunto específico testado, não compatibilidade universal.
- A observação Wi-Fi depende do firmware e dos dados reportados pelo rádio.
- Um SSID repetido ou RSSI baixo não prova vulnerabilidade ou atividade maliciosa.
- Eventos de desautenticação e rajadas de beacon no LAB MODE são artificiais. Não devem ser descritos como detecção real.
- O perfil headless bloqueia a inicialização Bluetooth por precaução com NVS.
- Não foi realizada medição RF independente para certificar a ausência de transmissão em qualquer circunstância. A revisão de código e a allowlist são evidências de implementação, não certificação externa.

## Evidências

As capturas de TUI, LIVE AUDIT, hardware, LCD, Web e LAB MODE estão em `docs/visuals/`. A capa é arte ilustrativa gerada; não deve ser apresentada como fotografia do hardware.
