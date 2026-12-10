# Solução de problemas

Este guia reúne os problemas que apareceram durante a configuração do ESP32 DevKit V1, da TUI V05 e do painel Web RX-only. Execute os diagnósticos sem presumir que a porta serial manterá sempre o mesmo nome.

Execute os diagnósticos a partir da raiz do projeto, após rodar `./install.sh`, para usar o PySerial instalado no ambiente `.venv`.

## 1. O ESP32 aparece no USB, mas `/dev/ttyUSB0` não existe

O CP2102 pode ser reconhecido pelo USB e receber outro número de porta após reconectar o cabo.

Diagnóstico:

```bash
lsusb -d 10c4:ea60
ls -l /dev/ttyUSB* /dev/ttyACM* 2>/dev/null || true
.venv/bin/python -m serial.tools.list_ports -v
```

Para procurar mensagens recentes do driver:

```bash
sudo dmesg --ctime | tail -30
```

Se o dispositivo aparecer como `/dev/ttyUSB1`, use esse caminho. Não copie `/dev/ttyUSB0` de um tutorial sem verificar a porta atual.

Para a TUI:

```bash
./run.sh --port /dev/ttyUSB1 --baud 115200
```

Para o painel Web, digite `/dev/ttyUSB1` no campo **LIVE SERIAL PORT**. O nome é apenas um exemplo: use a porta que o seu sistema listou.

## 2. Erro `Could not exclusively lock port` ou `Resource temporarily unavailable`

A porta já está aberta por outro programa. O dispositivo serial normalmente aceita apenas um consumidor ao mesmo tempo.

Veja quem está usando a porta:

```bash
fuser -v /dev/ttyUSB0
```

Substitua o caminho se a sua porta for diferente.

Feche o programa que aparece no resultado: TUI, painel Web conectado, Arduino Serial Monitor ou outro terminal serial. Se estiver no painel Web, clique em **DISCONNECT LIVE** antes de abrir a TUI.

Não encerre processos desconhecidos nem use `kill -9` como primeira tentativa. A regra é simples: mantenha **TUI ou Web**, nunca as duas conectadas à mesma serial ao mesmo tempo.

## 3. Erro de permissão ao abrir `/dev/ttyUSB*`

Confira dono, grupo e grupos do usuário:

```bash
stat -c '%A | %U:%G | %n' /dev/ttyUSB0
id -nG
```

No Arch Linux, o dispositivo CP2102 costuma pertencer ao grupo `uucp`. Em sistemas Debian/Ubuntu, normalmente é `dialout`; outras distribuições podem usar grupos diferentes.

Se o grupo correto não estiver na lista do usuário, consulte a documentação da sua distribuição. Exemplo para Arch:

```bash
sudo usermod -aG uucp "$USER"
```

Para Debian/Ubuntu, quando o dispositivo pertence a `dialout`:

```bash
sudo usermod -aG dialout "$USER"
```

Depois, encerre a sessão do Linux e entre novamente para o novo grupo ser aplicado. O instalador MARAUDER SECURITY não usa `sudo` e não altera grupos ou permissões USB automaticamente.

## 4. O painel Web não conecta ou mostra `OFFLINE / NO PORT OPEN`

O painel não escolhe a porta automaticamente. Verifique a porta atual:

```bash
.venv/bin/python -m serial.tools.list_ports -v
```

No campo **LIVE SERIAL PORT**, digite apenas o caminho, por exemplo:

```text
/dev/ttyUSB0
```

Não digite o texto `LIVE RX ACTIVE`, nem inclua baud rate no campo. A velocidade já é 115200.

Clique em **CONNECT LIVE · RX ONLY**. O indicador esperado é `LIVE RX ACTIVE /dev/ttyUSB0 / 115200`.

Se o botão não conectar, confira o terminal em que `./run.sh --web` está rodando e leia a mensagem de erro exibida nele.

## 5. O Web mostra `LIVE RX ACTIVE`, mas o resumo superior parece desconectado

Primeiro, atualize os arquivos da interface com `Ctrl + Shift + R`.

Para consultar o estado real informado pelo servidor, execute em outro terminal:

```bash
curl -fsS http://127.0.0.1:8080/api/serial/status | python3 -m json.tool
```

Uma conexão ativa deve retornar `"connected": true`, a porta atual em `"port"` e `"baud": 115200`. Se o endpoint indicar `true` mas a página continuar desatualizada, confira se o navegador está aberto em `http://127.0.0.1:8080` e se o servidor está executando a versão atual do projeto.

O indicador `NAVI STANDBY` pertence ao elemento visual `/dev/navi0`; ele não é o estado da serial do ESP32. Para a conexão física, observe `ESP32 LINK ACTIVE` e `LIVE RX ACTIVE`.

## 6. O Web está conectado, mas a tabela de redes mostra `NO DEMO DATA`

Isso é esperado. O painel Web é estritamente RX-only: recebe e exibe linhas seriais, mas não envia `scanall`, `status` ou qualquer outro comando. Ele não inicia varreduras e não popula o inventário real de APs.

Para observar redes, desconecte a serial Web e abra a TUI V05. Use `F5` para iniciar a observação passiva e `F7` para listar os resultados, conforme o firmware compatível.

Os botões de demonstração do painel Web usam dados artificiais e devem permanecer claramente identificados como DEMO.

## 7. O servidor Web não inicia ou a porta 8080 já está ocupada

Execute a partir da raiz do projeto:

```bash
./run.sh --web
```

Se aparecer `Address already in use`, outro processo já está usando a porta local 8080. Encerre a instância antiga do servidor Web de forma normal antes de iniciar outra. Não altere o bind para `0.0.0.0`: o painel foi projetado para `127.0.0.1`.

## 8. A serial abre, mas o terminal mostra caracteres estranhos ou nenhuma mensagem nova

Confirme a velocidade de 115200 baud e aguarde a inicialização. Algumas placas USB-serial reiniciam o ESP32 quando a porta é aberta. Se for necessário, pressione uma vez o botão `EN` da placa para reiniciar e observe as mensagens de boot.

Não abra dois monitores seriais para tentar comparar a saída: eles disputam a mesma porta. Feche o outro consumidor e repita a leitura em uma única interface.

## 9. `./run.sh --lab` só lista cenários

Esse comportamento é intencional. Sem `--scenario`, o programa mostra as opções disponíveis.

Use:

```bash
./run.sh --lab --list
./run.sh --lab --scenario inventory-change
./run.sh --lab --scenario duplicate-ssid
./run.sh --lab --scenario management-events
```

Os eventos são `DEMO/SYNTHETIC`, criados localmente. O LAB MODE não abre serial nem interage com o rádio.

## 10. Erros `LinkedList.h`, `ESP32Ping.h` ou `MicroNMEA.h` ao compilar firmware

Esses cabeçalhos pertencem à cadeia de bibliotecas do **firmware Arduino**, não às dependências Python do MARAUDER SECURITY host.

O instalador `./install.sh` prepara somente o ambiente host. Ele não instala bibliotecas Arduino, não compila firmware e não grava a placa. Para compilar firmware em outro checkout, use a versão de core e as bibliotecas exigidas por aquele firmware e mantenha as dependências em uma pasta de bibliotecas Arduino separada. Não tente resolver esses erros instalando pacotes Python ou copiando headers aleatórios para `host/`.

Este repositório não deve ser tratado como um instalador de firmware pronto.

## 11. `ModuleNotFoundError: serial` ou dependência Python ausente

Entre na raiz do projeto e rode novamente:

```bash
./install.sh
```

Confira a instalação no ambiente virtual:

```bash
.venv/bin/python -c 'import serial; print(serial.VERSION)'
```

A instalação precisa de acesso ao índice de pacotes Python. Se estiver sem internet, o `pip` pode não conseguir baixar a dependência.

## 12. O LIVE AUDIT não abre em uma janela separada

O visualizador trabalha com os registros locais da sessão e é aberto pela TUI V05 usando `F8`. Verifique se a TUI está em execução e se o terminal usado suporta os recursos de `curses`. O `kitty` é opcional para o fluxo auxiliar indicado pela documentação da TUI.

Se o erro persistir, registre a mensagem exata, a distribuição Linux e o terminal utilizado.

---

## Antes de abrir uma issue

Inclua:

- Distribuição e versão do sistema operacional.
- `python3 --version`.
- Porta serial identificada pelo sistema.
- Se a TUI ou o Web estava usando a porta.
- Mensagem completa do erro, removendo informações privadas.

Não envie credenciais, dumps de flash, logs domésticos completos ou dados de redes de terceiros.
