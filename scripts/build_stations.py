"""Construit data/stations.json : toutes les stations de ski alpin de Suisse.

Source : OpenSkiMap (données OpenStreetMap, licence ODbL).
Chaque domaine suisse « downhill » en activité est gardé, avec ses coordonnées,
son altitude et la longueur de pistes par difficulté. Les tarifs de data/prix.json
sont reliés au domaine le plus proche (moins de 8 km).

Si le téléchargement échoue, on garde au minimum les stations de data/prix.json.
"""
import json
import math
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
URLS = [
    "https://tiles.openskimap.org/geojson/ski_areas.geojson",
    "https://tiles.skimap.org/geojson/ski_areas.geojson",
]
MIN_KM = 3.0  # on ignore les tout petits téléskis isolés


def dist_km(a_lat, a_lon, b_lat, b_lon):
    r = 6371.0
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dp, dl = p2 - p1, math.radians(b_lon - a_lon)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def centroid(geom):
    pts = []

    def walk(c):
        if isinstance(c, (list, tuple)) and c and isinstance(c[0], (int, float)):
            pts.append(c)
        elif isinstance(c, (list, tuple)):
            for x in c:
                walk(x)
    walk(geom.get("coordinates", []))
    if not pts:
        return None
    return sum(p[1] for p in pts) / len(pts), sum(p[0] for p in pts) / len(pts)


def download():
    for url in URLS:
        try:
            print("Téléchargement", url)
            req = urllib.request.Request(url, headers={"User-Agent": "ski-app-school-project (GitHub Actions)"})
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            print("  échec :", e)
    return None


def pays(p):
    """Code pays ISO, quel que soit le format d'OpenSkiMap (location ou places)."""
    loc = p.get("location")
    if isinstance(loc, dict) and loc.get("iso3166_1Alpha2"):
        return loc["iso3166_1Alpha2"], loc.get("iso3166_2")
    for pl in p.get("places") or []:
        if isinstance(pl, dict):
            code = pl.get("iso3166_1Alpha2") or pl.get("countryCode") or (pl.get("localized", {}).get("en", {}) or {}).get("countryCode")
            if code:
                return code, pl.get("iso3166_2")
    return None, None


def dans_suisse_bbox(lat, lon):
    return 45.80 <= lat <= 47.82 and 5.95 <= lon <= 10.50


def piste_stats(props):
    try:
        diff = props["statistics"]["runs"]["byActivity"]["downhill"]["byDifficulty"]
    except (KeyError, TypeError):
        return None
    km = lambda k: float((diff.get(k) or {}).get("lengthInKm") or 0)  # noqa: E731
    facile = km("novice") + km("easy")
    moyen = km("intermediate")
    difficile = km("advanced") + km("expert") + km("extreme")
    total = facile + moyen + difficile + km("freeride") + km("other")
    if total <= 0:
        return None
    return {"total_km": round(total, 1), "facile_km": round(facile, 1), "moyen_km": round(moyen, 1), "difficile_km": round(difficile, 1)}


def main():
    prix = json.loads((ROOT / "data" / "prix.json").read_text(encoding="utf-8"))["stations"]
    data = download()
    stations = []

    if data:
        feats = data.get("features", [])
        print(len(feats), "domaines dans le fichier OpenSkiMap")
        exemple = False
        for f in feats:
            p = f.get("properties") or {}
            c = centroid(f.get("geometry") or {})
            if not c:
                continue
            code, region = pays(p)
            if code is None:
                if not dans_suisse_bbox(*c):
                    continue
            elif code != "CH":
                continue
            if not exemple and dans_suisse_bbox(*c):
                exemple = True
                apercu = {k: (v if k != "statistics" else {kk: vv for kk, vv in (v or {}).items() if kk != "lifts"}) for k, v in p.items() if k not in ("sources", "websites", "wikidata_id")}
                print("Exemple de propriétés :", json.dumps(apercu, ensure_ascii=False)[:1500])
            acts = p.get("activities") or []
            if acts and "downhill" not in acts:
                continue
            if p.get("status") not in (None, "operating"):
                continue
            if not p.get("name"):
                continue
            stats = piste_stats(p)
            if not stats or stats["total_km"] < MIN_KM:
                continue
            elev = (p.get("statistics") or {})
            lo, hi = elev.get("minElevation"), elev.get("maxElevation")
            stations.append({
                "id": p.get("id"), "nom": p["name"].split(",")[0].strip(), "canton": (region or "CH-").split("-")[-1],
                "lat": round(c[0], 4), "lon": round(c[1], 4),
                "alt_min": round(lo) if lo else None, "alt_max": round(hi) if hi else None,
                "pistes": stats, "prix_id": None, "source": "OpenSkiMap",
            })
        print(len(stations), "domaines suisses trouvés dans OpenSkiMap")

    # Relier les prix au domaine le plus proche ; ajouter les stations sans correspondance.
    for s in prix:
        best, best_d = None, 8.0
        for st in stations:
            d = dist_km(s["lat"], s["lon"], st["lat"], st["lon"])
            if d < best_d and st["prix_id"] is None:
                best, best_d = st, d
        if best:
            best["prix_id"] = s["id"]
            best["nom_affiche"] = s["nom"]
        else:
            stations.append({
                "id": s["id"], "nom": s["nom"], "nom_affiche": s["nom"], "canton": s["canton"],
                "lat": s["lat"], "lon": s["lon"], "alt_min": None, "alt_max": None,
                "pistes": None, "prix_id": s["id"], "source": "prix.json",
            })

    for st in stations:
        st["id"] = str(st["id"])
        st.setdefault("nom_affiche", st["nom"])

    out = ROOT / "data" / "stations.json"
    out.write_text(json.dumps({"source": "OpenSkiMap (© contributeurs OpenStreetMap, ODbL)" if data else "prix.json uniquement",
                               "stations": stations}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(stations), "stations écrites dans", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
