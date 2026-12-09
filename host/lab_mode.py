#!/usr/bin/env python3
"""Offline synthetic defensive-analysis scenarios; this module has no radio/serial code."""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    key: str
    title: str
    events: tuple[dict, ...]
    interpretation: str


SCENARIOS = {
    "inventory-change": Scenario(
        "inventory-change", "Inventário alterado",
        ({"kind": "inventory", "action": "added", "ssid": "DEMO-GUEST", "bssid": "02:DE:00:00:00:01"},
         {"kind": "inventory", "action": "removed", "ssid": "DEMO-IOT", "bssid": "02:DE:00:00:00:02"}),
        "Alterações entre snapshots merecem comparação com a janela e o local observados; não provam intrusão.",
    ),
    "duplicate-ssid": Scenario(
        "duplicate-ssid", "Mesmo SSID em múltiplos BSSIDs",
        ({"kind": "observation", "ssid": "DEMO-OFFICE", "bssid": "02:DE:00:00:01:01", "channel": 1, "rssi_dbm": -49},
         {"kind": "observation", "ssid": "DEMO-OFFICE", "bssid": "02:DE:00:00:01:02", "channel": 6, "rssi_dbm": -66}),
        "Pode ser uma rede legítima com vários pontos de acesso. Confirme inventário autorizado antes de concluir.",
    ),
    "management-events": Scenario(
        "management-events", "Eventos de gerenciamento sintéticos",
        ({"kind": "management_event", "event": "deauthentication", "count": 18, "window_seconds": 10},
         {"kind": "management_event", "event": "beacon_observation_burst", "count": 40, "window_seconds": 10}),
        "Padrão sintético compatível com volume incomum de eventos. Uma detecção real exigiria contadores e metadados que o firmware atual não expõe.",
    ),
}


def run_scenario(key: str) -> dict:
    scenario = SCENARIOS[key]
    return {
        "classification": "DEMO/SYNTHETIC",
        "scenario": scenario.key,
        "title": scenario.title,
        "events": [dict(event, source="DEMO/SYNTHETIC") for event in scenario.events],
        "defensive_interpretation": scenario.interpretation,
        "limitations": [
            "Dados inteiramente artificiais e offline; nunca são mesclados com inventário LIVE.",
            "Não transmite quadros, não abre serial, não captura credenciais e não executa brute force.",
            "Repetição de SSID, RSSI fraco ou eventos sintéticos não provam vulnerabilidade nem ataque.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="LAB MODE offline — somente eventos sintéticos")
    parser.add_argument("--list", action="store_true", help="Lista cenários")
    parser.add_argument("--scenario", choices=sorted(SCENARIOS), help="Executa um cenário local")
    args = parser.parse_args()
    if args.list or not args.scenario:
        print("Cenários LAB MODE (todos DEMO/SYNTHETIC):")
        for key, scenario in SCENARIOS.items():
            print(f"  {key}: {scenario.title}")
        return
    print(json.dumps(run_scenario(args.scenario), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
