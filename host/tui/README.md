# TUI V05

`marauder_tui_v05.py` usa os arquivos V04 ao lado. Requer Python 3.10+, curses e PySerial, instalados no `.venv` por `../../install.sh`. Inicie na raiz do release com `./run.sh`; `./run.sh --demo` usa dados sintéticos sem serial. A TUI detecta automaticamente portas ttyUSB/ttyACM; com mais de uma placa, pede seleção. `--port /dev/ttyUSB0` seleciona manualmente e `--baud` define a velocidade (padrão 115200). O CP2102 é identificado por VID 10C4/PID EA60 quando o sistema informa esses dados.

F8 abre o visualizador LIVE AUDIT para o log da sessão atual. A captura passiva pode ser iniciada por `audit start` e encerrada por F6 ou `audit stop`; as evidências são gravadas no diretório de dados configurável. F11 alterna AUTO REFRESH e F12 exporta CSV. A V04 foi testada fisicamente pelo usuário; V05 incluída aqui aguarda validação física. `kitty` é opcional para o visualizador auxiliar.
