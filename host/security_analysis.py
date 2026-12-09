"""Conservative, descriptive indicators for AP inventory snapshots."""
from __future__ import annotations
from collections import defaultdict


def analyze_access_points(rows: list[dict]) -> dict:
    by_ssid: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_ssid[str(row.get("ssid") or "<SSID oculto/não informado>")].append(row)
    repeated = []
    for ssid, records in sorted(by_ssid.items()):
        bssids = sorted({str(row.get("bssid")) for row in records if row.get("bssid")})
        if len(records) > 1:
            repeated.append({"ssid": ssid, "observations": len(records), "distinct_bssids": len(bssids), "bssids": bssids})
    rssi = [value for row in rows if isinstance((value := row.get("rssi_dbm")), int)]
    return {
        "indicators": [
            {"kind": "repeated_ssid", **item, "interpretation": "Pode ser uma configuração legítima; requer contexto."}
            for item in repeated
        ],
        "rssi_summary_dbm": {
            "minimum": min(rssi) if rssi else None,
            "maximum": max(rssi) if rssi else None,
            "average": round(sum(rssi) / len(rssi), 1) if rssi else None,
        },
        "limitations": [
            "Indicadores descrevem somente este snapshot e não classificam redes como vulneráveis ou maliciosas.",
            "RSSI depende do ambiente, distância e antena; sinal fraco isolado não indica risco.",
        ],
    }
