"""Construit data/meteo.json : prévisions sur 7 jours pour chaque station.

Source : API gratuite Open-Meteo (usage non commercial), qui redistribue le modèle
de MétéoSuisse (ICON-CH, données ouvertes) et 4 autres modèles pour comparaison.
"""
import datetime as dt
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODELS = ["meteoswiss_icon_seamless", "ecmwf_ifs025", "icon_seamless", "meteofrance_seamless", "gfs_seamless"]
DAILY = ["weather_code", "temperature_2m_max", "temperature_2m_min", "snowfall_sum", "wind_speed_10m_max"]
BATCH = 40


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "ski-app-school-project (GitHub Actions)"})
    for essai in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            print("  erreur", e, "– nouvel essai")
            time.sleep(5 * (essai + 1))
    return None


def as_list(x):
    return x if isinstance(x, list) else [x]


def main():
    stations = json.loads((ROOT / "data" / "stations.json").read_text(encoding="utf-8"))["stations"]
    out = {}
    for i in range(0, len(stations), BATCH):
        lot = stations[i:i + BATCH]
        elev = []
        for s in lot:
            lo, hi = s.get("alt_min"), s.get("alt_max")
            elev.append(str(round((lo + hi) / 2)) if lo and hi else "1800")
        base = {
            "latitude": ",".join(str(s["lat"]) for s in lot),
            "longitude": ",".join(str(s["lon"]) for s in lot),
            "elevation": ",".join(elev),
            "timezone": "Europe/Zurich",
            "forecast_days": "7",
        }
        q1 = dict(base, daily=",".join(DAILY), models=",".join(MODELS))
        q2 = dict(base, hourly="snow_depth", models="meteoswiss_icon_seamless,ecmwf_ifs025")
        r1 = get("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(q1))
        r2 = get("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(q2))
        if r1 is None:
            print("Lot", i, "ignoré")
            continue
        r1, r2 = as_list(r1), as_list(r2) if r2 else [None] * len(lot)
        for s, a, b, e in zip(lot, r1, r2, elev):
            daily = a.get("daily") or {}
            dates = daily.get("time") or []
            jours = []
            for k, date in enumerate(dates):
                modeles = {}
                for m in MODELS:
                    def v(name):
                        arr = daily.get(f"{name}_{m}")
                        return arr[k] if arr and k < len(arr) else None
                    modeles[m] = {"code": v("weather_code"), "tmax": v("temperature_2m_max"), "tmin": v("temperature_2m_min"),
                                  "neige_fraiche": v("snowfall_sum"), "vent": v("wind_speed_10m_max")}
                depth = None
                if b and b.get("hourly"):
                    h = b["hourly"]
                    times = h.get("time") or []
                    idx = next((j for j, t in enumerate(times) if t == f"{date}T12:00"), None)
                    # Plus haute valeur des deux modèles : le modèle à très court terme
                    # renvoie parfois 0 cm à tort sur les premières heures.
                    vals = []
                    for m in ("meteoswiss_icon_seamless", "ecmwf_ifs025"):
                        arr = h.get(f"snow_depth_{m}")
                        if idx is not None and arr and arr[idx] is not None:
                            vals.append(arr[idx])
                    if vals:
                        depth = round(max(vals) * 100)
                jours.append({"date": date, "modeles": modeles, "neige_sol_cm": depth})
            out[s["id"]] = {"altitude": int(e), "jours": jours}
        print(f"{min(i + BATCH, len(stations))}/{len(stations)} stations")
        time.sleep(12)  # rester bien sous la limite par minute d’Open-Meteo

    if not out:
        print("Aucune donnée météo, fichier inchangé.")
        return 1
    res = {"mise_a_jour": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
           "source": "MétéoSuisse (ICON-CH) et autres modèles via Open-Meteo",
           "modeles": MODELS, "stations": out}
    (ROOT / "data" / "meteo.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("meteo.json écrit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
