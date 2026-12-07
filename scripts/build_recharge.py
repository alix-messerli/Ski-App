"""Construit data/recharge.json : bornes de recharge publiques près de chaque station.

Source : Office fédéral de l'énergie (OFEN), « Stations de recharge pour voitures
électriques » (je-recharge-mon-auto.ch), données ouvertes, mention de la source requise.
"""
import gzip
import json
import math
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = "https://data.geo.admin.ch/ch.bfe.ladestellen-elektromobilitaet/data/oicp/ch.bfe.ladestellen-elektromobilitaet.json"
RAYON_KM = 6.0


def dist_km(a, b):
    r = 6371.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def coords(rec):
    g = rec.get("GeoCoordinates") or {}
    if "Google" in g and isinstance(g["Google"], str):
        parts = g["Google"].replace(",", " ").split()
        if len(parts) >= 2:
            return float(parts[0]), float(parts[1])
    if "DecimalDegree" in g:
        d = g["DecimalDegree"]
        return float(d["Latitude"]), float(d["Longitude"])
    return None


def puissance(rec):
    kw = 0.0
    for f in rec.get("ChargingFacilities") or []:
        if isinstance(f, dict):
            for k in ("power", "Power"):
                if f.get(k):
                    try:
                        kw = max(kw, float(f[k]))
                    except (TypeError, ValueError):
                        pass
    return kw or None


def nom_lieu(rec):
    for n in rec.get("ChargingStationNames") or []:
        if isinstance(n, dict) and n.get("value"):
            return n["value"]
    a = rec.get("Address") or {}
    return " ".join(x for x in (a.get("Street"), a.get("City")) if x) or "Borne de recharge"


def main():
    print("Téléchargement", URL)
    req = urllib.request.Request(URL, headers={"User-Agent": "ski-app-school-project (GitHub Actions)"})
    with urllib.request.urlopen(req, timeout=300) as r:
        brut = r.read()
    if brut[:2] == b"\x1f\x8b":  # fichier compressé (gzip)
        brut = gzip.decompress(brut)
    data = json.loads(brut.decode("utf-8-sig"))

    bornes = []
    for op in data.get("EVSEData") or []:
        operateur = op.get("OperatorName") or ""
        for rec in op.get("EVSEDataRecord") or []:
            c = coords(rec)
            if not c:
                continue
            a = rec.get("Address") or {}
            bornes.append({"c": c, "kw": puissance(rec), "nom": nom_lieu(rec), "ville": a.get("City") or "", "op": operateur})
    print(len(bornes), "points de recharge lus")
    if bornes:
        print("Exemple :", json.dumps(bornes[0], ensure_ascii=False))

    stations = json.loads((ROOT / "data" / "stations.json").read_text(encoding="utf-8"))["stations"]
    prix = {p["id"]: p for p in json.loads((ROOT / "data" / "prix.json").read_text(encoding="utf-8"))["stations"]}
    out = {}
    for s in stations:
        # Pour les stations avec un tarif, on part du village (coordonnées de prix.json),
        # sinon du centre du domaine skiable.
        p = prix.get(s.get("prix_id") or "")
        centre = (p["lat"], p["lon"]) if p else (s["lat"], s["lon"])
        proches = []
        for b in bornes:
            d = dist_km(centre, b["c"])
            if d <= RAYON_KM:
                proches.append((d, b))
        # Regrouper les points d'un même lieu (même nom + même ville)
        lieux = {}
        for d, b in proches:
            k = (b["nom"], b["ville"])
            L = lieux.setdefault(k, {"nom": b["nom"], "ville": b["ville"], "op": b["op"], "km": round(d, 1), "points": 0, "kw": 0})
            L["points"] += 1
            L["kw"] = max(L["kw"], b["kw"] or 0)
            L["km"] = min(L["km"], round(d, 1))
        liste = sorted(lieux.values(), key=lambda x: x["km"])
        out[s["id"]] = {
            "points": len(proches),
            "lieux": len(liste),
            "rapide": sum(1 for _, b in proches if (b["kw"] or 0) >= 50),
            "plus_proche_km": liste[0]["km"] if liste else None,
            "liste": liste[:6],
        }

    res = {"source": "Office fédéral de l'énergie OFEN – je-recharge-mon-auto.ch (données ouvertes)",
           "rayon_km": RAYON_KM, "stations": out}
    (ROOT / "data" / "recharge.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    avec = sum(1 for v in out.values() if v["points"])
    print(f"recharge.json écrit : {avec}/{len(out)} stations avec au moins une borne à moins de {RAYON_KM} km")
    return 0


if __name__ == "__main__":
    sys.exit(main())
