# Testes automatizados

Os testes usam `unittest` e mocks e não exigem ESP32. Execute a partir da raiz do release:

```sh
./.venv/bin/python -m unittest discover -s host/tests -v
./.venv/bin/python -m unittest discover -s host/tui/tests -v
./.venv/bin/python -m unittest discover -s host/web_rx_only/tests -v
```

Os testes HTTP iniciam um servidor em loopback efêmero. Em ambientes que bloqueiam sockets locais, essa classe não consegue iniciar; os testes de `SerialState` continuam podendo ser executados separadamente. Compilar os módulos Python verifica sintaxe, não substitui os testes ou validação física.

Testes de portabilidade simulam `sys.platform`, diretórios e retornos de `serial.tools.list_ports`; não comprovam suporte real do sistema. Consulte `docs/PLATFORM-COMPATIBILITY.md` para o status por plataforma e requisitos de instalação.
