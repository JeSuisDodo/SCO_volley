#!/usr/bin/env python3
"""
Mise à jour des matchs du SCO Volley (Angers).

Lit les calendriers et classements publiés par la FFvolley et réécrit matchs.json,
lu par index.html, et un agenda par équipe (calendriers/*.ics) pour Google Agenda. Lancé une fois par jour par .github/workflows/maj-matchs.yml.

Aucune dépendance : Python 3.9 ou plus suffit.
Utilisation :  python3 maj_matchs.py
"""
import datetime
import json
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

# --- Réglages ---------------------------------------------------------------
SAISON = "2026/2027"
SORTIE = Path(__file__).with_name("matchs.json")
AGENDAS = Path(__file__).with_name("calendriers")
DUREE = datetime.timedelta(hours=2)  # durée d'un match dans l'agenda
BASE = "https://www.ffvbbeach.org/ffvbapp/resu/vbspo_calendrier.php"

NAT, LIGUE, DEP = "ABCCS", "LIPL", "PTPL49"  # national, Pays de la Loire, Maine-et-Loire

# id, nom court (affiché après « SCO »), nom complet, groupe
EQUIPES = [
    ("n2f", "N2F", "Nationale 2 féminine", "Féminines"),
    ("pnf", "PNF", "Pré-nationale féminine", "Féminines"),
    ("r1f", "R1F", "Régionale 1 féminine", "Féminines"),
    ("d1f", "D1F", "Départementale féminine", "Féminines"),
    ("n3m", "N3M", "Nationale 3 masculine", "Masculins"),
    ("pnm", "PNM", "Pré-nationale masculine", "Masculins"),
    ("r2m", "R2M", "Régionale 2 masculine", "Masculins"),
    ("d1m", "D1M", "Départementale masculine", "Masculins"),
    ("m21m", "M21M", "M21 masculins", "Jeunes"),
    ("m18f1", "M18F 1", "M18 féminines 1", "Jeunes"),
    ("m18f2", "M18F 2", "M18 féminines 2", "Jeunes"),
    ("m18f3", "M18F 3", "M18 féminines 3", "Jeunes"),
    ("m18m1", "M18M 1", "M18 masculins 1", "Jeunes"),
    ("m18m2", "M18M 2", "M18 masculins 2", "Jeunes"),
    ("m18m3", "M18M 3", "M18 masculins 3", "Jeunes"),
    ("m15f1", "M15F 1", "M15 féminines 1", "Jeunes"),
    ("m15f2", "M15F 2", "M15 féminines 2 (4x4)", "Jeunes"),
    ("m15m1", "M15M 1", "M15 masculins 1", "Jeunes"),
    ("m15m2", "M15M 2", "M15 masculins 2 (4x4)", "Jeunes"),
    ("m13m", "M13M", "M13 masculins", "Jeunes"),
    ("m13x", "M13 mixte", "M13 mixte (4x4)", "Jeunes"),
    ("sco1", "1", "Loisir mixte, SCO 1", "Loisir"),
    ("sco2", "2", "Loisir mixte, SCO 2", "Loisir"),
    ("sco3", "3", "Loisir mixte, SCO 3", "Loisir"),
    ("sco4", "4", "Loisir mixte, SCO 4", "Loisir"),
    ("sco5", "5", "Loisir mixte, SCO 5", "Loisir"),
    ("sco6", "6", "Loisir mixte, SCO 6", "Loisir"),
    ("scods", "DS", "Loisir masculin, SCO DS", "Loisir"),
]

# comité, code FFvolley, nom affiché, équipes du club dans la poule.
# "*" : toute équipe nommée « SCO » ou « Sporting Club de l'Ouest ».
MIXTE = {f"SCO {i}": f"sco{i}" for i in range(1, 7)}
POULES = [
    (NAT, "2FB", "Nationale 2 féminine, poule B", {"*": "n2f"}),
    (NAT, "3MD", "Nationale 3 masculine, poule D", {"*": "n3m"}),
    (LIGUE, "PNF", "Pré-nationale féminine", {"*": "pnf"}),
    (LIGUE, "PNM", "Pré-nationale masculine", {"*": "pnm"}),
    (LIGUE, "R1F", "Régionale 1 féminine", {"*": "r1f"}),
    (LIGUE, "R2M", "Régionale 2 masculine", {"*": "r2m"}),
    (DEP, "DFR", "Départementale féminine", {"*": "d1f"}),
    (DEP, "DMR", "Départementale masculine", {"*": "d1m"}),
    (LIGUE, "8F1", "M18 féminines, régional poule Or", {"*": "m18f1"}),
    (DEP, "8FE", "M18 féminines, départemental poule haute", {"SCO 1": "m18f2", "SCO 2": "m18f3"}),
    (DEP, "8F1", "M18 féminines, départemental phase 1", {"SCO 1": "m18f2", "SCO 2": "m18f3"}),
    (LIGUE, "8M1", "M18 masculins, régional poule Or", {"*": "m18m1"}),
    (LIGUE, "8M2", "M18 masculins, régional poule Argent", {"*": "m18m2"}),
    (DEP, "8M1", "M18 masculins, départemental", {"*": "m18m3"}),
    (LIGUE, "MFR", "M15 féminines, régional poule Argent", {"*": "m15f1"}),
    (DEP, "5FE", "M15 féminines 4x4, poule haute", {"*": "m15f2"}),
    (DEP, "5F2", "M15 féminines 4x4, phase 1", {"*": "m15f2"}),
    (LIGUE, "MMR", "M15 masculins, régional poule Argent", {"*": "m15m1"}),
    (DEP, "5ME", "M15 masculins 4x4, phase 2", {"*": "m15m2"}),
    (DEP, "5M1", "M15 masculins 4x4, phase 1", {"*": "m15m2"}),
    (LIGUE, "M3J", "M13 masculins, régional phase 3", {"*": "m13m"}),
    (DEP, "MM2", "M13 mixte 4x4, poule basse", {"*": "m13x"}),
    (DEP, "3X1", "M13 mixte 4x4, phase 1", {"*": "m13x"}),
    (DEP, "DS1", "Loisir mixte, 1re division", MIXTE),
    (DEP, "DS2", "Loisir mixte, 2e division", MIXTE),
    (DEP, "DS3", "Loisir mixte, 3e division", MIXTE),
    (DEP, "DS4", "Loisir mixte, 4e division", MIXTE),
]
COUPES = [
    (DEP, "COF", "Coupe de l'Anjou féminine", {"SCO PNF": "pnf", "SCO R1": "r1f", "SCO DEP": "d1f"}),
    (DEP, "COM", "Coupe de l'Anjou masculine",
     {"SCO PNM": "pnm", "SCO R2": "r2m", "SCO DEP 1": "d1m", "SCO DS": "scods"}),
    (DEP, "CDM", "Coupe de l'Anjou mixte", MIXTE),
]
# Les Coupes de France jeunes changent de poule à chaque tour : elles sont saisies
# dans matchs.json (coupes sans "code") et conservées telles quelles par ce script.

# Noms coupés ou abrégés par la FFvolley -> nom affiché
NOMS = {
    "A.S.CHAPELLE SAINT AUBIN": "AS La Chapelle-Saint-Aubin",
    "A.S.L. VENDEE VOLLEY-BALL": "ASL Vendée Volley-Ball",
    "A.S.L. VENDEE VOLLEY-BALL 2": "ASL Vendée Volley-Ball 2",
    "ALTERNA STADE POITEVIN VOLLEY BA": "Stade Poitevin Volley",
    "ALTERNA STADE POITEVIN VOLLEY-BA": "Stade Poitevin Volley",
    "AS SAINT-BARTHELEMY D'ANJOU V.B.": "Saint-Barthélemy-d'Anjou VB",
    "AS. CHATEAU GONTIER VB": "AS Château-Gontier VB",
    "AS.SP.DE ST-SYLVAIN D'ANJOU": "AS Saint-Sylvain-d'Anjou",
    "ASB.REZE VOLLEY 44 - 2": "ASB Rezé Volley 44 2",
    "ASCED RIAILLE": "ASCED Riaillé",
    "ASSOCIATION SPORTIVE ILLACAISE V": "AS Illacaise",
    "ATHLETIQUE CLUB LONGUEEN": "AC Longué",
    "C.A. BRIVE/CORREZE VOLLEY": "CA Brive Corrèze Volley",
    "CESSON VOLLEY SAINT-BRIEUC COTES": "Cesson Saint-Brieuc Côtes d'Armor",
    "CONCORDE DE COUERON": "Concorde Couëron",
    "CSSG LE MANS": "CSSG Le Mans",
    "CS SABLONS GAZONFIER LE MANS": "CSSG Le Mans",
    "ELAN SPORTIF DE CARPIQUET DE VOL": "ES Carpiquet Volley",
    "ENT.SP.CULT. MOULINS": "ESC Moulins",
    "ENTENTE NORD OUEST ANJOU V.B.": "Entente Nord Ouest Anjou VB",
    "EPESSES HERBIERS VOLLEY-BALL": "Épesses Herbiers Volley-Ball",
    "ETINCELLE MAYENNE": "Étincelle Mayenne",
    "EVEIL SPORTIF FLORENTIN VOLLEY-B": "Éveil Sportif Florentin",
    "JEANNE D ARC DE RENNES": "Jeanne d'Arc de Rennes",
    "LA ROCHE/YON VOLLEY-BALL": "La Roche-sur-Yon Volley-Ball",
    "LES NEPTUNES NANTES VOLLEY ASSOC": "Les Neptunes de Nantes",
    "MONTAIGU-VENDEE BOUFFERE VOLLEY-": "Montaigu Vendée Boufféré VB",
    "MONTGERMONT NATIONALE 3 F": "Montgermont Volley-Ball",
    "SABLES ETUDIANTS CLUB VOLLEY-BAL": "Sables Étudiants Club",
    "SPORT ATHLETIQUE MERIGNACAIS": "SA Mérignacais",
    "SPORT ATHLETIQUE MERIGNACAIS 2": "SA Mérignacais 2",
    "SS ST DENIS MAUVES SUR LOIRE": "Mauves Volley-Ball",
    "ST NAZAIRE VB ATLANTIQUE": "Saint-Nazaire VB Atlantique",
    "ST NAZAIRE VB ATLANTIQUE 1": "Saint-Nazaire VB Atlantique",
    "SAINT-NAZAIRE VOLLEY-BALL ATLANT": "Saint-Nazaire VB Atlantique",
    "STELLA SPORT VOLLEY-BALL LA ROMA": "Stella Sport La Romagne",
    "US CHAMBRAY-SAINT CYR VOLLEY-BAL": "US Chambray Saint-Cyr",
    "RENNES ETUDIANTS CLUB 2": "Rennes Étudiants Club 2",
    "VOUILLE VOLLEY BALL": "Vouillé Volley-Ball",
    "SAINT-BARTHELEMY-D'ANJOU VB": "Saint-Barthélemy-d'Anjou VB",
    "ST BARTHELEMY 1": "Saint-Barthélemy 1",
    "ST BARTHELEMY 2": "Saint-Barthélemy 2",
    "ST MACAIRE 1": "Saint-Macaire 1",
}
# ---------------------------------------------------------------------------

SIGLES = {"AC", "AS", "ASB", "ASCED", "ASL", "ASPTT", "CA", "CM", "CSSG", "ES", "ESC", "SA", "SS", "US", "VB", "VBC", "VC",
          "ASSSA", "VBCM", "ASBAVB", "ECVB", "SMVB", "VCA", "ENOA", "ASLM", "SCO", "ASCCHU", "VVB", "DEP", "DS", "DSM",
          "PNF", "PNM", "USAC", "VSF", "EVCB"}
ACCENTS = {"BAUGE": "Baugé", "LONGUE": "Longué", "DOUE": "Doué", "MURS": "Mûrs", "ERIGNE": "Érigné", "LAIQUE": "Laïque",
           "VELO": "Vélo"}
PETITS = {"DE", "DU", "DES", "LA", "LE", "LES", "SUR", "ET", "D", "L"}
RE_CLUB = re.compile(r"^(ANGERS )?SCO( |$)|^SPORTING CLUB DE L.? ?OUEST", re.I)
RE_CODE = re.compile(r"^(?=.*[A-Za-z])[A-Za-z0-9]{2,7}\d{3}$")  # 2FB001, DS2A004, mixA011
RE_DATE = re.compile(r"^(\d{2})/(\d{2})/(\d{2})$")
RE_HEURE = re.compile(r"^\d{1,2}:\d{2}$")
RE_SCORE = re.compile(r"^[0-3]$")
RE_TOTAL = re.compile(r"^\d{1,3}\s*-\s*\d{1,3}$")
RE_SET = re.compile(r"\d+\s*:\s*\d+")
RE_RANG = re.compile(r"^\d+\.?$")
RE_TOUR = re.compile(r"(tour|finale|coupe|challenge)", re.I)


def joli(nom):
    """Nom d'équipe lisible à partir du nom FFvolley."""
    nom = re.sub(r"\s+", " ", nom).strip()
    nom = re.sub(r"( U1[358])?( Féminines)?$", "", nom)
    if nom.upper() in NOMS:
        return NOMS[nom.upper()]
    if nom != nom.upper():
        return nom.replace("Barthelemy", "Barthélemy")

    def mot(m):
        w = m.group(0)
        if w in SIGLES or re.search(r"\d", w):
            return w
        if w in ACCENTS:
            return ACCENTS[w]
        if w in PETITS and m.start() > 0:
            return w.lower()
        return w.capitalize()
    return re.sub(r"[^\W_]+", mot, nom)


def equipe_club(nom, equipes):
    """Identifiant de l'équipe du club, ou None pour un adversaire."""
    cle = re.sub(r"\s+", " ", nom).strip().upper()
    if cle in equipes:
        return equipes[cle]
    return equipes.get("*") if RE_CLUB.match(cle) else None


class Lignes(HTMLParser):
    """Récupère toutes les lignes <tr> sous forme de listes de cellules texte."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lignes, self.pile = [], []

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.pile.append([])
        elif tag in ("td", "th") and self.pile:
            self.pile[-1].append("")

    def handle_endtag(self, tag):
        if tag == "tr" and self.pile:
            self.lignes.append(self.pile.pop())

    def handle_data(self, data):
        if self.pile and self.pile[-1]:
            self.pile[-1][-1] += " " + data

    def resultat(self):
        while self.pile:
            self.lignes.append(self.pile.pop())
        return [[re.sub(r"\s+", " ", c).strip() for c in ligne] for ligne in self.lignes]


def telecharger(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (site SCO Volley, maj quotidienne)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        brut = r.read()
        charset = r.headers.get_content_charset() or "iso-8859-1"
    try:
        page = brut.decode(charset)
    except (LookupError, UnicodeDecodeError):
        page = brut.decode("iso-8859-1", errors="replace")
    lecteur = Lignes()
    lecteur.feed(page)
    return lecteur.resultat()


def est_forfait(sets):
    s = RE_SET.findall(sets)
    return bool(s) and (all(re.match(r"0\s*:", x) for x in s) or all(re.search(r":\s*0$", x) for x in s))


def lire_match(cellules, equipes):
    """Match du club, ou None si la ligne n'en est pas un."""
    c = [x for x in cellules if x]
    if len(c) < 4 or not RE_CODE.match(c[0]):
        return None
    i_date = next((i for i, x in enumerate(c) if RE_DATE.match(x)), None)
    if i_date is None:
        return None
    j, m, a = RE_DATE.match(c[i_date]).groups()
    reste = c[i_date + 1:]
    heure = ""
    if reste and RE_HEURE.match(reste[0]):
        heure, reste = reste[0].zfill(5), reste[1:]
    noms, scores, sets, autres = [], [], "", []
    for x in reste:
        if RE_SCORE.match(x):
            scores.append(int(x))
        elif RE_TOTAL.match(x):
            continue
        elif RE_SET.search(x):
            sets = ", ".join(s.replace(" ", "") for s in RE_SET.findall(x))
        elif len(noms) < 2:
            noms.append(x)
        else:
            autres.append(x)
    if len(noms) < 2 or any("xxxx" in n.lower() for n in noms):
        return None  # équipe exempte ou ligne incomplète
    ed, ee = (equipe_club(n, equipes) for n in noms)
    if not (ed or ee):
        return None
    joue = len(scores) >= 2
    return {
        "code": c[0], "date": f"20{a}-{m}-{j}", "heure": heure,
        "dom": joli(noms[0]), "ext": joli(noms[1]), "ed": ed, "ee": ee,
        "sd": scores[0] if joue else None, "se": scores[1] if joue else None,
        "sets": "Forfait" if joue and est_forfait(sets) else sets if joue else "",
        "salle": "" if joue or not autres else autres[0],
    }


def entier(v):
    v = (v or "").strip().rstrip(".")
    return int(v) if re.match(r"^-?\d+$", v) else 0


def lire_classement(lignes, equipes):
    """Rang, équipe, points, joués, gagnés, perdus, forfaits, 3-0, 3-1, 3-2, 2-3, 1-3, 0-3,
    sets pour, sets contre..."""
    classement, vus = [], set()
    for ligne in lignes:
        if any(RE_CODE.match(x) for x in ligne if x):
            continue  # ligne de match
        for k in range(len(ligne) - 14):
            if RE_RANG.match(ligne[k]) and re.search(r"[A-Za-z]", ligne[k + 1]):
                v = ligne[k:]
                if v[1] not in vus:
                    vus.add(v[1])
                    classement.append({
                        "rang": entier(v[0]), "equipe": joli(v[1]), "nous": equipe_club(v[1], equipes),
                        "pts": entier(v[2]), "j": entier(v[3]), "g": entier(v[4]), "p": entier(v[5]),
                        "sp": entier(v[13]), "sc": entier(v[14]),
                    })
                break
    return classement


def lire(comite, code, nom, equipes, coupe):
    url = f"{BASE}?saison={SAISON}&codent={comite}&{'division' if coupe else 'poule'}={code}"
    lignes = telecharger(url if coupe else url + "&calend=COMPLET")
    matchs, vus, tour = [], set(), ""
    for ligne in lignes:
        pleines = [x for x in ligne if x]
        if coupe and len(pleines) == 1 and len(pleines[0]) < 60 and RE_TOUR.search(pleines[0]):
            tour = pleines[0]
            continue
        m = lire_match(ligne, equipes)
        if m and m["code"] not in vus:
            vus.add(m["code"])
            if coupe:
                m["tour"] = tour
            matchs.append(m)
    p = {"id": f"{comite}-{code}", "code": code, "nom": nom, "url": url, "source": "FFvolley", "matchs": matchs}
    if not coupe:
        p["classement"] = lire_classement(lignes, equipes)
    return p


def joues(p):
    return sum(m["sd"] is not None for m in p["matchs"])


def mettre_a_jour(liste, anciennes, coupe):
    """Relit chaque compétition ; en cas de problème, garde la version précédente."""
    sortie, lues = [], 0
    for comite, code, nom, equipes in liste:
        ancienne = anciennes.get(f"{comite}-{code}")
        try:
            p = lire(comite, code, nom, equipes, coupe)
            if not p["matchs"]:
                raise ValueError("aucun match du club trouvé")
            # Un petit écart est normal (match annulé, forfait retiré) ; un gros écart, non.
            if ancienne and joues(ancienne) - joues(p) > max(2, joues(ancienne) // 4):
                raise ValueError("beaucoup moins de résultats que la veille")
            if ancienne and not coupe and not p["classement"]:
                p["classement"] = ancienne["classement"]
            print(f"{comite} {code} : {len(p['matchs'])} matchs du club")
            sortie.append(p)
            lues += 1
        except Exception as e:
            suite = "données précédentes conservées" if ancienne else "ignorée"
            print(f"{comite} {code} : {e} ({suite})", file=sys.stderr)
            if ancienne:
                sortie.append(ancienne)
        time.sleep(2)  # reste poli avec le serveur de la fédération
    return sortie, lues


def main():
    ancien = json.loads(SORTIE.read_text("utf-8")) if SORTIE.exists() else {}
    if ancien.get("saison") != SAISON:
        ancien = {}
    poules, n1 = mettre_a_jour(POULES, {p["id"]: p for p in ancien.get("poules", [])}, False)
    coupes, n2 = mettre_a_jour(COUPES, {c["id"]: c for c in ancien.get("coupes", [])}, True)
    if n1 + n2 == 0:
        print("::warning::Site de la FFvolley indisponible, matchs.json n'est pas modifié.")
        return 0
    coupes += [c for c in ancien.get("coupes", []) if not c.get("code")]
    ecrire(poules, coupes, datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
    return 0


def ics_texte(t):
    return t.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def ics_plier(ligne):
    """Coupe les lignes à 75 octets, comme le demande le format iCalendar."""
    sortie, taille = "", 0
    for c in ligne:
        n = len(c.encode("utf-8"))
        if taille + n > 74:
            sortie, taille = sortie + "\r\n ", 1
        sortie, taille = sortie + c, taille + n
    return sortie


def agenda(eq, competitions, maj):
    """Agenda iCalendar de tous les matchs d'une équipe."""
    noms = {e[0]: f"SCO {e[1]}" for e in EQUIPES}
    horodatage = datetime.datetime.fromisoformat(maj).astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lignes = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//SCO Volley//Matchs//FR", "CALSCALE:GREGORIAN",
              "METHOD:PUBLISH", f"X-WR-CALNAME:{ics_texte(noms[eq[0]])} (volley)", "X-WR-TIMEZONE:Europe/Paris",
              f"X-WR-CALDESC:{ics_texte('Matchs de l’équipe ' + eq[2])}",
              "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"]
    matchs = [(c, m) for c in competitions for m in c["matchs"] if eq[0] in (m["ed"], m["ee"])]
    for c, m in sorted(matchs, key=lambda x: (x[1]["date"], x[1]["heure"], x[1]["code"])):
        titre = f"{noms.get(m['ed'], m['dom'])} - {noms.get(m['ee'], m['ext'])}"
        details = [c["nom"] + (f", {m['tour'].lower()}" if m.get("tour") else "")]
        if m["sd"] is not None:
            nous, eux = (m["sd"], m["se"]) if m["ed"] == eq[0] else (m["se"], m["sd"])
            titre += f" ({'victoire' if nous > eux else 'défaite'} {nous}-{eux})"
            if m["sets"]:
                details.append(m["sets"] if m["sets"] == "Forfait" else "Sets : " + m["sets"])
        else:
            details.append("Domicile" if m["ed"] == eq[0] else "Extérieur")
            if not m["heure"]:
                details.append("Heure à confirmer")
        jour = datetime.date.fromisoformat(m["date"])
        if m["heure"]:
            debut = datetime.datetime.combine(jour, datetime.time.fromisoformat(m["heure"]), ZoneInfo("Europe/Paris"))
            utc = [d.astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ") for d in (debut, debut + DUREE)]
            dates = [f"DTSTART:{utc[0]}", f"DTEND:{utc[1]}"]
        else:  # heure inconnue : événement sur la journée
            dates = [f"DTSTART;VALUE=DATE:{jour:%Y%m%d}", f"DTEND;VALUE=DATE:{jour + datetime.timedelta(days=1):%Y%m%d}",
                     "TRANSP:TRANSPARENT"]
        # L'identifiant suit le code du match : un match reporté est déplacé, pas dupliqué.
        lignes += ["BEGIN:VEVENT", f"UID:{c['id']}-{m['code']}@sco-volley", f"DTSTAMP:{horodatage}", *dates,
                   f"SUMMARY:{ics_texte(titre)}", f"DESCRIPTION:{ics_texte(chr(10).join(details))}"]
        if m["salle"]:
            lignes.append(f"LOCATION:{ics_texte(m['salle'].title())}")
        lignes.append("END:VEVENT")
    lignes.append("END:VCALENDAR")
    return "".join(ics_plier(x) + "\r\n" for x in lignes)


def ecrire(poules, coupes, maj):
    donnees = {
        "maj": maj, "saison": SAISON,
        "equipes": [dict(zip(("id", "court", "nom", "groupe"), e)) for e in EQUIPES],
        "poules": poules, "coupes": coupes,
    }
    SORTIE.write_text(json.dumps(donnees, ensure_ascii=False, indent=1) + "\n", "utf-8")
    AGENDAS.mkdir(exist_ok=True)
    for e in EQUIPES:
        (AGENDAS / f"{e[0]}.ics").write_bytes(agenda(e, poules + coupes, maj).encode("utf-8"))
    print(f"Écrit : {SORTIE} et {len(EQUIPES)} agendas")


if __name__ == "__main__":
    sys.exit(main())
