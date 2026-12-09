# Painel web RX-only

Inicie na raiz do release com `./run.sh --web` ou use `./run-local.sh` nesta pasta, após o instalador do seu sistema. Requer Python 3.10+ e PySerial. Abre somente em `127.0.0.1:8080`; selecione manualmente uma porta PySerial (`COMx`, `/dev/cu.*`, `/dev/ttyUSB*` ou `/dev/ttyACM*`). Baud padrão: 115200. O servidor só lê bytes da serial; não implementa comandos, scans ou escritas. Outro programa não pode manter a mesma porta aberta simultaneamente. Alguns drivers podem reiniciar o ESP32 ao abrir a porta.

A interface possui modo DEMO sintético. Testes sem hardware: `python -m unittest discover -s tests -v` na raiz do release. Créditos visuais estão em `THIRD_PARTY_NOTICES.md`.
