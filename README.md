# PoolLab 1.0 Local BLE — Home Assistant Integration

Lokale Bluetooth-Integration für den **PoolLab 1.0** Photometer von Water-i.d. Liest Messwerte direkt per BLE aus — ohne Cloud, ohne App, ohne Internet.

![PoolLab 1.0](custom_components/poollab_local/brand/icon.png)

## Features

- 📡 **Vollständig lokal** — keine Cloud, kein Account erforderlich
- 🔵 **Bluetooth Low Energy** — via ESPHome BT Proxy oder lokalem BT-Adapter
- 💾 **Persistente Speicherung** — letzte Messwerte bleiben nach HA-Neustart erhalten
- 🔔 **Benachrichtigung** — Persistent Notification nach jedem erfolgreichen Datenabruf
- ⚙️ **Parameterauswahl** — nur gewünschte Messwerte als Sensoren anlegen
- 📱 **NFC-Tag Support** — Datenabruf per NFC-Tag auslösen

## Unterstützte Messwerte

- pH-Wert
- Chlor (frei) / Gesamtchlor / Gebundenes Chlor
- Alkalinität (TA)
- Cyanursäure (CYA)
- Kalziumhärte / Gesamthärte
- Brom, Aktivsauerstoff, Wasserstoffperoxid, Harnstoff, PHMB

## Voraussetzungen

- Home Assistant 2024.1 oder neuer
- **ESPHome BT Proxy** in Reichweite des PoolLabs (ESP32-basiert), oder lokaler Bluetooth-Adapter
- PoolLab 1.0 Photometer von Water-i.d.

## Installation

### Via HACS (empfohlen)

1. HACS öffnen → **Integrationen** → ⋮ → **Benutzerdefinierte Repositories**
2. URL: `https://github.com/DEIN_USERNAME/poollab_local` — Kategorie: **Integration**
3. **PoolLab 1.0 Local BLE** suchen und installieren
4. HA neu starten

### Manuell

1. Den Ordner `custom_components/poollab_local/` in dein HA-Verzeichnis `/config/custom_components/` kopieren
2. HA neu starten

## Einrichtung

1. **Einstellungen → Geräte & Dienste → Integration hinzufügen → "PoolLab 1.0 Local BLE"**
2. PoolLab einschalten (BT ist sofort aktiv) — Gerät wird automatisch gefunden
3. Gewünschte Parameter auswählen (Standard: pH, Chlor frei, Alkalinität, Cyanursäure)

## Verwendung

Der PoolLab ist normalerweise ausgeschaltet. Workflow:

1. **PoolLab einschalten** — Bluetooth ist sofort aktiv
2. **Messen** — gewünschte Parameter messen
3. **Daten abrufen** — Button in HA drücken, oder NFC-Tag ans Handy halten
4. **Notification** erscheint mit den neuen Messwerten
5. **PoolLab ausschalten**

### NFC-Tag einrichten

1. NFC-Tag in HA registrieren: **Einstellungen → Companion App → NFC-Tags**
2. Automation erstellen: Tag scannen → Button `button.poollab_daten_abrufen` drücken
3. Tag an die Poolbox oder den PoolLab kleben

## Entitäten

| Entität | Beschreibung |
|---|---|
| `sensor.poollab_*` | Messwerte (pH, Chlor, etc.) |
| `sensor.poollab_batterie` | Akkustand des Geräts |
| `sensor.poollab_letzte_aktualisierung` | Zeitpunkt des letzten Datenabrufs |
| `button.poollab_daten_abrufen` | Manueller Datenabruf per BLE |

## BT Proxy (ESPHome)

Falls noch kein BT Proxy in Poolnähe vorhanden, einfach in der ESPHome YAML des nächsten ESP32 ergänzen:

```yaml
bluetooth_proxy:
  active: true

esp32_ble_tracker:
  scan_parameters:
    active: true
```

## Protokoll

Basiert auf der offiziellen BLE API von Water-i.d. (poollab.org/static/api/BLE.pdf).  
C# Referenzimplementierung: [100prznt/PoolLabIo](https://github.com/100prznt/PoolLabIo)

## Lizenz

MIT License
