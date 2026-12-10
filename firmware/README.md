# Firmware

O código-fonte upstream Marauder e suas dependências não são redistribuídos neste pacote host. A integração do perfil `MARAUDER_DEVKIT_HEADLESS` está documentada em [`docs/DEVKIT_HEADLESS.md`](../docs/DEVKIT_HEADLESS.md), e o histórico de origem/adaptações está em [`INTEGRATION-PLAN.md`](INTEGRATION-PLAN.md).

## Teste manual registrado

Em 10/12/2026, o mantenedor reportou build e upload concluídos para ESP32 DevKit V1 / ESP32-WROOM-32 usando:

- Arduino CLI 1.5.1.
- Plataforma `esp32:esp32` 3.3.4.
- FQBN `esp32:esp32:esp32:PartitionScheme=min_spiffs,FlashSize=4M`.
- Dependências Arduino instaladas separadamente em diretório temporário.

A placa reiniciou após o upload; a serial reportou `[LCD] Inicializado`, `v1.20.0` e a identificação personalizada. O checklist físico e o status da auditoria registram os testes de TUI, LCD, Web RX-only e LAB MODE.

## Limites de reprodução

O sucesso de uma compilação manual não significa que este repositório ofereça um processo de build firmware reproduzível. Ainda falta fixar em documentação versionada toda a cadeia de dependências, hashes, proveniência e configuração do ambiente. O instalador host `./install.sh` não instala bibliotecas Arduino, não compila nem grava firmware.

Qualquer artefato local em `firmware/candidates/` precisa ser inspecionado e aprovado separadamente antes de ser incluído em commit ou release.

## Segurança e licença

Não use esta pasta como substituta do checkout upstream. Preserve a licença e os avisos do firmware original e de cada dependência. A licença MIT na raiz deste repositório aplica-se apenas ao código original do software host MARAUDER SECURITY.
