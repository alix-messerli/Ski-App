"""Génère data/prix.json : tarifs officiels relevés à la main (forfait journée adulte, CHF).

Pour mettre à jour un prix : modifier la ligne de la station ci-dessous, puis lancer
    python scripts/make_prix.py
ou modifier directement data/prix.json (même format).

Champs : id, nom, canton, lat, lon (coordonnées approximatives de la station, servent
à la relier aux données OpenSkiMap), prix (CHF, None si inconnu), type de prix,
note, source (nom, url), billetterie (url officielle ou None), date du relevé.
"""
import json
import pathlib

RELEVE = "2026-12-03"

SKIINFO_CH = ("Skiinfo (prix communiqués par les stations)", "https://www.skiinfo.fr/suisse/forfaits-de-ski.html")
SKIINFO_VS = ("Skiinfo (prix communiqués par les stations)", "https://www.skiinfo.fr/valais/forfaits-de-ski.html")
SKIINFO_SC = ("Skiinfo (prix communiqués par les stations)", "https://www.skiinfo.fr/suisse-centrale/forfaits-de-ski.html")
TVGD = ("Site officiel TVGD", "https://www.tvgd.ch/en-US/pricing-ski/")
PDS = ("Site officiel Portes du Soleil Suisse", "https://www.skipass-pds-ch.ch/en/winter-fares/")
V4V = ("Verbier 4 Vallées (tarif caisse 2026-2027)", "https://www.seeverbier.com/ski-passes/")
ZERMATT = ("Zermatt Bergbahnen, prix de départ 2026-2027", "https://www.matterhornparadise.ch/ZBAG/13-trade/01-downloads/03-prospekte-broschueren/starting-prices-ski-passes-winter-26-27.pdf")
SEARCHCH = ("search.ch (bulletin d'enneigement)", "https://search.ch/meteo/snow/")
MYSWISS = ("MySwitzerland, bulletin d'enneigement", "https://snow.myswitzerland.com/snow_reports/family-friendly.updated")

# (id, nom, canton, lat, lon, prix, type, note, source, billetterie)
S = [
    # Vaud
    ("villars-gryon-diablerets", "Villars-Gryon-Diablerets", "VD", 46.298, 7.055, 69, "dynamique", "Prix dynamique : jusqu'à 50 % moins cher en ligne à l'avance.", TVGD, "https://www.tvgd.ch/en-US/pricing-ski/"),
    ("leysin-les-mosses", "Leysin – Les Mosses – La Lécherette", "VD", 46.345, 7.011, 62, "des", "Prix dynamique, dès CHF 62.–. Achat en ligne pour 1 ou 2 jours.", ("search.ch", "https://search.ch/meteo/snow/leysin-les-mosses-lecherette"), "https://www.alpesvaudoises.ch/en/pages/rate-tlml"),
    ("glacier-3000", "Glacier 3000", "VD", 46.326, 7.193, 89, "fixe", "", SKIINFO_CH, None),
    ("chateau-doex", "Château-d'Œx", "VD", 46.475, 7.130, 36, "fixe", "", SKIINFO_CH, None),
    ("les-pleiades", "Les Pléiades", "VD", 46.488, 6.910, 35, "fixe", "", SKIINFO_CH, None),
    ("rochers-de-naye", "Rochers-de-Naye – Caux", "VD", 46.432, 6.976, 35, "fixe", "", ("Skiinfo", "https://www.skiinfo.fr/canton-de-vaud/forfaits-de-ski.html"), None),
    ("vallee-de-joux", "Vallée de Joux – Le Brassus", "VD", 46.583, 6.212, 27, "fixe", "", SKIINFO_CH, None),
    ("sainte-croix-les-rasses", "Sainte-Croix – Les Rasses", "VD", 46.830, 6.540, 35, "fixe", "Tarif haute saison.", ("Snow-Online", "https://www.snow-online.com/ski-resort/sainte-croix_lift-ticket-prices.html"), None),
    # Fribourg
    ("les-paccots", "Les Paccots", "FR", 46.523, 6.950, 39, "fixe", "", SKIINFO_CH, None),
    ("moleson", "Moléson-sur-Gruyères", "FR", 46.548, 7.018, 35, "fixe", "", SKIINFO_CH, None),
    ("charmey", "Charmey – Vounetse", "FR", 46.619, 7.168, 41, "fixe", "", SKIINFO_CH, None),
    ("la-berra", "La Berra – La Roche", "FR", 46.680, 7.180, 39, "fixe", "", SKIINFO_CH, None),
    ("jaun", "Jaun", "FR", 46.610, 7.280, 41, "fixe", "", SKIINFO_CH, None),
    # Jura / Neuchâtel / Jura bernois
    ("bugnenets-savagnieres", "Les Bugnenets – Savagnières", "NE", 47.113, 6.998, 42, "fixe", "", SKIINFO_CH, None),
    ("la-robella", "La Robella", "NE", 46.880, 6.560, 24, "fixe", "", SKIINFO_CH, None),
    ("pres-dorvin", "Les Prés-d'Orvin", "BE", 47.170, 7.200, 25, "fixe", "", SKIINFO_CH, None),
    # Valais
    ("verbier-4-vallees", "Verbier – 4 Vallées", "VS", 46.096, 7.228, 94, "caisse", "Forfait 4 Vallées, tarif caisse. Moins cher en ligne.", V4V, "https://verbier4vallees.ch/en/useful-information/prices-winter"),
    ("bruson", "Bruson", "VS", 46.068, 7.215, 63, "caisse", "", V4V, "https://verbier4vallees.ch/en/useful-information/prices-winter"),
    ("la-tzoumaz", "La Tzoumaz", "VS", 46.144, 7.235, 86, "fixe", "", SKIINFO_CH, "https://verbier4vallees.ch/en/useful-information/prices-winter"),
    ("nendaz", "Nendaz", "VS", 46.187, 7.293, 79, "caisse", "Tarif caisse, billets en ligne moins chers.", SKIINFO_VS, None),
    ("veysonnaz", "Veysonnaz", "VS", 46.195, 7.336, 79, "fixe", "", SKIINFO_VS, None),
    ("thyon", "Thyon 4 Vallées", "VS", 46.181, 7.373, 85, "fixe", "", SKIINFO_VS, None),
    ("champery", "Champéry – Portes du Soleil", "VS", 46.177, 6.870, 74, "en_ligne", "Tarif en ligne, domaine Portes du Soleil Suisse + France.", PDS, "https://www.skipass-pds-ch.ch/en/winter-fares/"),
    ("les-crosets", "Les Crosets – Portes du Soleil", "VS", 46.185, 6.835, 74, "en_ligne", "Tarif en ligne, domaine Portes du Soleil Suisse + France.", PDS, "https://www.skipass-pds-ch.ch/en/winter-fares/"),
    ("morgins", "Morgins – Portes du Soleil", "VS", 46.238, 6.860, 74, "en_ligne", "Tarif en ligne, domaine Portes du Soleil Suisse + France.", PDS, "https://www.skipass-pds-ch.ch/en/winter-fares/"),
    ("torgon", "Torgon", "VS", 46.320, 6.880, 67, "fixe", "", SKIINFO_VS, None),
    ("crans-montana", "Crans-Montana", "VS", 46.311, 7.481, 94, "fixe", "", SKIINFO_CH, "https://www.mycma.ch/en-US/winter-prices/"),
    ("anzere", "Anzère", "VS", 46.297, 7.398, 72, "fixe", "", SKIINFO_CH, None),
    ("grimentz-zinal", "Grimentz – Zinal", "VS", 46.178, 7.576, 75, "fixe", "", SKIINFO_CH, None),
    ("st-luc-chandolin", "St-Luc – Chandolin", "VS", 46.220, 7.598, 66, "fixe", "", SKIINFO_VS, None),
    ("vercorin", "Vercorin", "VS", 46.256, 7.533, 61, "fixe", "", ("search.ch", "https://search.ch/meteo/snow/vercorin.fr.html"), None),
    ("nax", "Nax – Mont-Noble", "VS", 46.228, 7.428, 55, "fixe", "", SKIINFO_CH, None),
    ("evolene", "Evolène", "VS", 46.112, 7.495, 42, "fixe", "", SKIINFO_CH, None),
    ("arolla", "Arolla", "VS", 46.025, 7.483, 40, "fixe", "", SKIINFO_CH, None),
    ("ovronnaz", "Ovronnaz", "VS", 46.199, 7.168, 58, "fixe", "Relevé ancien (2022), à vérifier.", ("Skiinfo", "https://www.skiinfo.fr/valais/ovronnaz/forfaits-de-ski.html"), None),
    ("les-marecottes", "Les Marécottes – Salvan", "VS", 46.112, 7.008, 45, "fixe", "", SKIINFO_CH, None),
    ("champex-lac", "Champex-Lac", "VS", 46.030, 7.115, 43, "fixe", "", SKIINFO_CH, None),
    ("la-fouly", "La Fouly – Val Ferret", "VS", 45.935, 7.096, 43, "fixe", "", SKIINFO_CH, None),
    ("leukerbad", "Loèche-les-Bains", "VS", 46.379, 7.627, 65, "fixe", "", SKIINFO_CH, None),
    ("belalp", "Belalp – Blatten – Naters", "VS", 46.375, 7.966, 77, "fixe", "", SKIINFO_CH, None),
    ("aletsch-arena", "Aletsch Arena", "VS", 46.383, 8.060, 84, "fixe", "", SKIINFO_CH, None),
    ("saas-fee", "Saas-Fee", "VS", 46.108, 7.928, 83, "dynamique", "Prix selon la demande : plus tôt on réserve, moins c'est cher.", ("Skiinfo", "https://www.skiinfo.fr/valais/saas-fee/forfaits-de-ski.html"), "https://www.saas-fee.ch/en/winter-in-the-saas-valley/ski-pass-prices/saas-grund"),
    ("grachen", "Grächen", "VS", 46.195, 7.838, 69, "fixe", "", SKIINFO_CH, None),
    ("zermatt", "Zermatt", "VS", 46.020, 7.749, 89, "des", "Prix dynamique, dès CHF 89.– (Zermatt seul), dès CHF 104.– avec Cervinia.", ZERMATT, "https://www.matterhornparadise.ch/en/information/tickets-prices/ski-passes"),
    # Berne
    ("grindelwald-wengen", "Grindelwald – Wengen", "BE", 46.624, 8.034, 83, "fixe", "", SKIINFO_CH, None),
    ("murren-schilthorn", "Mürren – Schilthorn", "BE", 46.559, 7.892, 83, "fixe", "", SKIINFO_CH, None),
    ("lenk", "Lenk", "BE", 46.457, 7.443, 50, "fixe", "", SKIINFO_CH, None),
    ("adelboden", "Adelboden", "BE", 46.493, 7.560, None, "inconnu", "Prix journée non publié dans nos sources.", SKIINFO_CH, None),
    ("gstaad", "Gstaad", "BE", 46.475, 7.286, None, "inconnu", "Prix journée non publié dans nos sources.", SKIINFO_CH, None),
    ("meiringen-hasliberg", "Meiringen – Hasliberg", "BE", 46.743, 8.200, 65, "fixe", "", SKIINFO_CH, None),
    ("kandersteg", "Kandersteg", "BE", 46.495, 7.675, 44, "fixe", "", SKIINFO_CH, None),
    # Suisse centrale
    ("engelberg", "Engelberg – Titlis", "OW", 46.820, 8.405, 66, "fixe", "", SKIINFO_CH, None),
    ("andermatt", "Andermatt – Sedrun", "UR", 46.636, 8.594, 92, "fixe", "", SKIINFO_CH, None),
    ("melchsee-frutt", "Melchsee-Frutt", "OW", 46.775, 8.270, 69, "fixe", "", SKIINFO_CH, None),
    ("sorenberg", "Sörenberg", "LU", 46.822, 8.036, 64, "fixe", "", SKIINFO_SC, None),
    ("stoos", "Stoos", "SZ", 46.977, 8.663, 58, "fixe", "", SKIINFO_SC, None),
    # Grisons / Suisse orientale
    ("laax", "Laax – Flims", "GR", 46.809, 9.258, 89, "fixe", "", SKIINFO_CH, None),
    ("davos-klosters", "Davos – Klosters", "GR", 46.802, 9.836, 91, "fixe", "", SKIINFO_CH, None),
    ("arosa-lenzerheide", "Arosa – Lenzerheide", "GR", 46.779, 9.550, 89, "fixe", "", SKIINFO_CH, None),
    ("st-moritz", "St-Moritz (Corviglia)", "GR", 46.498, 9.838, 75, "fixe", "", SKIINFO_CH, None),
    ("disentis", "Disentis 3000", "GR", 46.703, 8.851, 64, "fixe", "", SKIINFO_CH, None),
    ("obersaxen", "Obersaxen – Val Lumnezia", "GR", 46.750, 9.100, 67, "fixe", "", SKIINFO_CH, None),
    ("scuol", "Scuol – Motta Naluns", "GR", 46.797, 10.299, 69, "fixe", "", MYSWISS, None),
    ("savognin", "Savognin", "GR", 46.596, 9.598, 52, "des", "Prix dynamique, dès CHF 52.–.", MYSWISS, None),
    ("flumserberg", "Flumserberg", "SG", 47.093, 9.284, 72, "fixe", "", SKIINFO_CH, None),
]

out = []
for (sid, nom, canton, lat, lon, prix, typ, note, src, billet) in S:
    out.append({
        "id": sid, "nom": nom, "canton": canton, "lat": lat, "lon": lon,
        "prix": prix, "type": typ, "note": note,
        "source": {"nom": src[0], "url": src[1]},
        "billetterie": billet, "releve": RELEVE,
    })

path = pathlib.Path(__file__).resolve().parent.parent / "data" / "prix.json"
path.write_text(json.dumps({"releve": RELEVE, "devise": "CHF", "type": "forfait journée adulte", "stations": out}, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(out)} stations écrites dans {path}")
