#!/usr/bin/env python3
"""Suivi quotidien des calories ingérées et dépensées."""

import json
import sys
from datetime import date
from pathlib import Path

DATA_FILE = Path.home() / ".calorie_tracker.json"

# MET par défaut pour les activités courantes (compilation standard).
ACTIVITIES_MET = {
    "marche": 3.5,
    "course": 9.8,
    "vélo": 7.5,
    "velo": 7.5,
    "natation": 6.0,
    "musculation": 6.0,
    "ménage": 3.5,
    "jardinage": 4.0,
    "yoga": 2.5,
    "ski": 7.0,
}


def load_data():
    if DATA_FILE.exists():
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"profile": None, "days": {}}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def bmr(profile):
    """Métabolisme de base (équation de Mifflin-St Jeor), en kcal/jour."""
    age, sexe, poids, taille = (
        profile["age"], profile["sexe"], profile["poids_kg"], profile["taille_cm"]
    )
    if sexe == "homme":
        return 10 * poids + 6.25 * taille - 5 * age + 5
    return 10 * poids + 6.25 * taille - 5 * age - 161


ACTIVITY_FACTORS = {
    "sédentaire": 1.2,
    "léger": 1.375,
    "modéré": 1.55,
    "actif": 1.725,
    "très actif": 1.9,
}


def daily_burn(profile):
    """Calories dépensées au repos + activité habituelle (hors sport ajouté)."""
    return bmr(profile) * ACTIVITY_FACTORS[profile["niveau_activite"]]


def today():
    return date.today().isoformat()


def cmd_profile(args):
    age = int(args[0])
    sexe = args[1].lower()
    poids = float(args[2])
    taille = float(args[3])
    niveau = args[4].lower() if len(args) > 4 else "sédentaire"
    if sexe not in ("homme", "femme"):
        sys.exit("Erreur : sexe doit être 'homme' ou 'femme'.")
    if niveau not in ACTIVITY_FACTORS:
        sys.exit(f"Erreur : niveau d'activité parmi {list(ACTIVITY_FACTORS)}.")
    data = load_data()
    data["profile"] = {
        "age": age,
        "sexe": sexe,
        "poids_kg": poids,
        "taille_cm": taille,
        "niveau_activite": niveau,
    }
    save_data(data)
    print(f"Profil enregistré : {sexe}, {age} ans, {poids} kg, {taille} cm, activité {niveau}.")
    print(f"Métabolisme de base : {bmr(data['profile']):.0f} kcal/jour.")
    print(f"Dépense quotidienne estimée (hors sport) : {daily_burn(data['profile']):.0f} kcal/jour.")


def get_profile(data):
    if not data["profile"]:
        sys.exit("Aucun profil. Lance d'abord : profile <age> <homme|femme> <poids_kg> <taille_cm> [niveau]")
    return data["profile"]


def cmd_meal(args):
    nom = args[0]
    kcal = float(args[1])
    data = load_data()
    day = data["days"].setdefault(today(), {"meals": [], "activities": []})
    day["meals"].append({"nom": nom, "kcal": kcal})
    save_data(data)
    total = sum(m["kcal"] for m in day["meals"])
    print(f"Repas ajouté : {nom} ({kcal:.0f} kcal). Total ingéré aujourd'hui : {total:.0f} kcal.")


def cmd_activity(args):
    nom = args[0].lower()
    duree = float(args[1])
    met = ACTIVITIES_MET.get(nom)
    if met is None:
        if len(args) > 2:
            met = float(args[2])
        else:
            sys.exit(f"Activité inconnue '{nom}'. Connues : {list(ACTIVITIES_MET)} — ou précise le MET en 3e argument.")
    data = load_data()
    profile = get_profile(data)
    kcal = met * profile["poids_kg"] * duree / 60
    day = data["days"].setdefault(today(), {"meals": [], "activities": []})
    day["activities"].append({"nom": nom, "duree_min": duree, "met": met, "kcal": kcal})
    save_data(data)
    print(f"Activité ajoutée : {nom} {duree:.0f} min ({kcal:.0f} kcal).")


def cmd_day(args):
    d = args[0] if args else today()
    data = load_data()
    profile = get_profile(data)
    day = data["days"].get(d, {"meals": [], "activities": []})
    ingere = sum(m["kcal"] for m in day["meals"])
    sport = sum(a["kcal"] for a in day["activities"])
    depense = daily_burn(profile) + sport
    print(f"=== Bilan du {d} ===")
    print(f"Calories ingérées : {ingere:.0f} kcal")
    for m in day["meals"]:
        print(f"  - {m['nom']} : {m['kcal']:.0f} kcal")
    print(f"Calories dépensées : {depense:.0f} kcal")
    print(f"  - métabolisme + activité habituelle : {daily_burn(profile):.0f} kcal")
    for a in day["activities"]:
        print(f"  - {a['nom']} ({a['duree_min']:.0f} min) : {a['kcal']:.0f} kcal")
    print(f"Bilan net : {ingere - depense:+.0f} kcal")


def cmd_history(args):
    data = load_data()
    profile = get_profile(data)
    for d in sorted(data["days"]):
        day = data["days"][d]
        ingere = sum(m["kcal"] for m in day["meals"])
        sport = sum(a["kcal"] for a in day["activities"])
        depense = daily_burn(profile) + sport
        print(f"{d} : ingéré {ingere:.0f} kcal, dépensé {depense:.0f} kcal, bilan {ingere - depense:+.0f} kcal")


USAGE = """Usage :
  python3 calorie_tracker.py profile <age> <homme|femme> <poids_kg> <taille_cm> [niveau_activite]
      niveaux : sédentaire, léger, modéré, actif, très actif
  python3 calorie_tracker.py meal <nom> <kcal>
  python3 calorie_tracker.py activity <nom> <duree_min> [met]
      activités connues : {activities}
  python3 calorie_tracker.py day [AAAA-MM-JJ]
  python3 calorie_tracker.py history
""".format(activities=", ".join(ACTIVITIES_MET))


def main():
    if len(sys.argv) < 2:
        print(USAGE)
        sys.exit(1)
    cmd, args = sys.argv[1], sys.argv[2:]
    commands = {
        "profile": cmd_profile,
        "meal": cmd_meal,
        "activity": cmd_activity,
        "day": cmd_day,
        "history": cmd_history,
    }
    if cmd not in commands:
        print(USAGE)
        sys.exit(1)
    commands[cmd](args)


if __name__ == "__main__":
    main()
