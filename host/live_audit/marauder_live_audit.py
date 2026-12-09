#!/usr/bin/env python3
import re
import sys
import time
from pathlib import Path
from collections import Counter, deque
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tui"))
from curses_compat import curses, run as run_curses
try:
    LOG = Path(sys.argv[1]).expanduser()
except IndexError:
    raise SystemExit("Uso: marauder_live_audit.py CAMINHO_DO_LOG")

class LiveAudit:
    def __init__(self):
        self.events = deque(maxlen=16)
        self.aps = {}
        self.total = 0
        self.scan_state = "AGUARDANDO"
        self.insight = "Aguardando dados do ESP32..."
        self.started = time.monotonic()
        self.offset = 0
        self.load_existing()

    def parse_ap(self, msg):
        # Formato da tabela: [0][CH:3] SITIO -52
        m = re.search(
            r"\[\s*\d+\s*\]\[CH:(\d+)\]\s*(.*?)\s+(-\d{1,3})(?:\s*dBm)?$",
            msg,
            re.I
        )
        if m:
            channel = int(m.group(1))
            ssid = m.group(2).strip() or "(oculto)"
            rssi = int(m.group(3))
            key = f"LIST:{ssid.casefold()}:{channel}"
            self.aps[key] = {
                "ssid": ssid, "channel": channel,
                "rssi": rssi, "bssid": "não informado"
            }
            return ("Tabela Wi-Fi", ssid, channel, rssi)

        # Formato de beacon: -73 Ch: 5 MAC ESSID: NOME
        m = re.search(
            r"(-\d{1,3})\s+Ch:\s*(\d+)\s+"
            r"((?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2})"
            r"\s+ESSID:\s*(.*)$",
            msg,
            re.I
        )
        if m:
            rssi = int(m.group(1))
            channel = int(m.group(2))
            bssid = m.group(3).upper()
            ssid = m.group(4).strip() or "(oculto)"
            self.aps[bssid] = {
                "ssid": ssid, "channel": channel,
                "rssi": rssi, "bssid": bssid
            }
            return ("Beacon recebido", ssid, channel, rssi)

        return None

    def interpret(self, kind, msg):
        low = msg.lower()

        if "stop the current scan first" in low:
            self.scan_state = "VARREDURA JÁ ATIVA"
            self.insight = "O ESP32 informou que já havia uma varredura em andamento."
            return "Varredura já estava ativa"

        if "listening for wi-fi beacons" in low:
            self.scan_state = "OBSERVANDO"
            self.insight = "O ESP32 está aguardando quadros beacon Wi-Fi."
            return "Recepção de beacons iniciada"

        if "stopping scan" in low:
            self.scan_state = "ENCERRANDO"
            self.insight = "O pedido para interromper a varredura foi recebido."
            return "Encerrando varredura"

        if "scan stopped" in low or "scanning stopped" in low:
            self.scan_state = "PARADA"
            self.insight = "A varredura foi encerrada."
            return "Varredura parada"

        if "bluetooth blocked" in low:
            return "Bluetooth bloqueado pelo perfil de segurança"

        if kind == "SENT":
            if "scanall" in low:
                self.scan_state = "INICIANDO"
                return "Comando enviado: varredura passiva"
            if "list -a" in low:
                return "Solicitada atualização da tabela Wi-Fi"
            if "stopscan" in low:
                self.scan_state = "ENCERRANDO"
                return "Solicitado encerramento da varredura"
            return "Comando enviado: " + msg

        ap = self.parse_ap(msg)
        if ap:
            label, ssid, channel, rssi = ap
            self.insight = (
                f"{ssid} foi observado no canal {channel}, "
                f"com sinal de {rssi} dBm."
            )
            return f"{label}: {ssid} | CH {channel} | {rssi} dBm"

        if kind == "ERROR":
            self.insight = "O registro contém uma mensagem de erro. Confira o evento."
            return "Erro: " + msg

        if kind == "INFO":
            return "Sistema: " + msg

        if kind == "WARN":
            return "Atenção: " + msg

        if kind == "RX":
            return "ESP32: " + msg

        return msg

    def ingest(self, line):
        line = line.rstrip("\r\n")
        if not line:
            return

        m = re.match(
            r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\s+\[(\w+)\]\s+(.*)$",
            line
        )
        if m:
            stamp, kind, msg = m.groups()
            stamp = stamp[-8:]
        else:
            stamp = time.strftime("%H:%M:%S")
            kind = "LOG"
            msg = line

        noise = re.sub(r"^ESP32:\\s*", "", msg, flags=re.I)
        if re.fullmatch(r"[@#=\\-_.\\s]+", noise):
            return

        self.total += 1

        if msg.strip() == "0 selected":
            return

        human = self.interpret(kind.upper(), msg)
        self.events.append((stamp, kind.upper(), human))

    def load_existing(self):
        if not LOG.exists():
            return
        try:
            with LOG.open("r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    self.ingest(line)
                self.offset = f.tell()
        except OSError:
            pass

    def poll(self):
        try:
            if not LOG.exists():
                return
            size = LOG.stat().st_size
            if size < self.offset:
                self.offset = 0
            with LOG.open("r", encoding="utf-8", errors="replace") as f:
                f.seek(self.offset)
                lines = f.readlines()
                self.offset = f.tell()
            for line in lines:
                self.ingest(line)
        except OSError:
            pass

    def stats(self):
        entries = list(self.aps.values())
        ssids = {
            a["ssid"] for a in entries
            if a["ssid"] != "(oculto)"
        }
        bssids = {
            a["bssid"] for a in entries
            if a["bssid"] != "não informado"
        }
        channels = Counter(str(a["channel"]) for a in entries)
        weak = sum(1 for a in entries if a["rssi"] <= -80)
        strongest = max((a["rssi"] for a in entries), default=None)
        repeated = any(
            n > 1 for n in Counter(a["ssid"] for a in entries).values()
        )
        return entries, ssids, bssids, channels, weak, strongest, repeated

    def put(self, screen, y, x, value, attr=0, width=None):
        h, w = screen.getmaxyx()
        if y < 0 or y >= h or x < 0 or x >= w:
            return
        limit = w - x - 1
        if width is not None:
            limit = min(limit, width)
        if limit <= 0:
            return
        try:
            screen.addnstr(y, x, str(value), limit, attr)
        except curses.error:
            pass

    def draw(self, screen):
        screen.erase()
        h, w = screen.getmaxyx()

        cyan = curses.color_pair(7)
        green = curses.color_pair(2)
        yellow = curses.color_pair(3)
        red = curses.color_pair(4)
        white = curses.color_pair(5)
        dim = curses.color_pair(6) | curses.A_DIM

        self.put(screen, 0, 2, "MARAUDER SECURITY // LIVE AUDIT", curses.color_pair(1) | curses.A_BOLD)
        self.put(screen, 1, 2, "ESP32 PASSIVE MONITOR  |  ANALISE LOCAL EM TEMPO REAL", dim)
        self.put(
            screen, 2, 2,
            f"ESTADO: {self.scan_state}   EVENTOS: {self.total}   "
            f"HORA: {time.strftime('%H:%M:%S')}",
            green | curses.A_BOLD
        )

        if h < 19 or w < 68:
            self.put(screen, 4, 2, "Aumente a janela do Kitty para pelo menos 68x19.", yellow)
            self.put(screen, 6, 2, "Q ou F10: fechar este monitor", white)
            screen.refresh()
            return

        left_w = int((w - 4) * 0.61)
        right_x = left_w + 3
        right_w = w - right_x - 2

        self.put(screen, 4, 1, "EVENT STREAM", cyan | curses.A_BOLD, left_w)
        self.put(screen, 4, right_x, "ANALISE", cyan | curses.A_BOLD, right_w)

        for i, (stamp, kind, message) in enumerate(self.events):
            y = 5 + i
            if y >= h - 5:
                break
            attr = white
            if kind in ("ERROR",):
                attr = red
            elif kind in ("WARN",):
                attr = yellow
            elif kind in ("SENT",):
                attr = cyan
            elif kind in ("INFO",):
                attr = green
            self.put(
                screen, y, 1,
                f"{stamp} {kind:<5} {message}",
                attr, left_w
            )

        entries, ssids, bssids, channels, weak, strongest, repeated = self.stats()

        y = 5
        self.put(screen, y, right_x, f"Registros: {len(entries)}", white); y += 1
        self.put(screen, y, right_x, f"SSIDs distintos: {len(ssids)}", white); y += 1
        self.put(screen, y, right_x, f"BSSIDs identificados: {len(bssids)}", white); y += 1
        self.put(screen, y, right_x, f"Sinais <= -80 dBm: {weak}", yellow if weak else green); y += 2

        self.put(screen, y, right_x, "CANAIS OBSERVADOS", cyan | curses.A_BOLD); y += 1
        channel_text = ", ".join(
            f"{ch}({count})" for ch, count in channels.most_common(5)
        ) or "Aguardando dados"
        self.put(screen, y, right_x, channel_text, white, right_w); y += 2

        self.put(screen, y, right_x, "PONTOS RECENTES", cyan | curses.A_BOLD); y += 1
        for ap in sorted(entries, key=lambda a: a["rssi"], reverse=True)[:4]:
            if y >= h - 5:
                break
            label = f"{ap['ssid']} CH{ap['channel']} {ap['rssi']}dBm"
            self.put(screen, y, right_x, label, white, right_w)
            y += 1

        insight_y = h - 4
        self.put(screen, insight_y, 1, "INTERPRETACAO", yellow | curses.A_BOLD)
        self.put(screen, insight_y + 1, 1, self.insight, white, w - 3)

        if repeated:
            note = "Observacao: nome repetido em entradas; confira BSSIDs. Pode ser mesh ou repetidor."
        elif weak:
            note = "Observacao: ha sinais fracos; distancia e obstaculos podem influenciar."
        elif entries:
            note = "Sem alerta automatico confirmado. Dados observados passivamente."
        else:
            note = "Nenhum ponto registrado ainda. Aguardando resposta do ESP32."
        self.put(screen, insight_y + 2, 1, note, dim, w - 3)

        self.put(
            screen, h - 1, 1,
            "SOMENTE MONITORAMENTO PASSIVO  |  Q / F10 FECHAR",
            green | curses.A_BOLD, w - 3
        )
        screen.refresh()


def main(screen):
    try:
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, 203 if curses.COLORS >= 256 else curses.COLOR_RED, -1)
        curses.init_pair(2, 114 if curses.COLORS >= 256 else curses.COLOR_GREEN, -1)
        curses.init_pair(3, 220 if curses.COLORS >= 256 else curses.COLOR_YELLOW, -1)
        curses.init_pair(4, 203 if curses.COLORS >= 256 else curses.COLOR_RED, -1)
        curses.init_pair(5, 255 if curses.COLORS >= 256 else curses.COLOR_WHITE, -1)
        curses.init_pair(6, 245 if curses.COLORS >= 256 else curses.COLOR_WHITE, -1)
        curses.init_pair(7, 110 if curses.COLORS >= 256 else curses.COLOR_CYAN, -1)
        curses.curs_set(0)
    except curses.error:
        pass

    screen.keypad(True)
    screen.timeout(250)
    audit = LiveAudit()

    while True:
        audit.poll()
        audit.draw(screen)
        key = screen.getch()
        if key in (ord("q"), ord("Q"), 27, getattr(curses, "KEY_F10", -999)):
            break


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python3 marauder_live_audit.py caminho_do_log")
        raise SystemExit(2)
    run_curses(main)
