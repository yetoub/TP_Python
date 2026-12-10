"""TP SQLAlchemy KBO, création des tables et chargement des CSV dans la base.

Étapes :
  1. supprimer puis recréer toutes les tables décrites dans modeles.py ;
  2. lire chaque CSV et insérer ses lignes dans la table correspondante,
     PAR LOTS de 50 000 lignes (et non ligne par ligne), avec un seul commit par fichier

Usage :
    python chargement.py            -> charge data_echantillon/ (10 % des entreprises, pour tester)
    python chargement.py complet    -> charge l'extrait complet, data/
"""

import csv
import re
import sys
import time
from datetime import datetime

from sqlalchemy import Date, insert
from sqlalchemy.orm import Session

from modeles import (
    DOSSIER, FICHIER_BASE, Activity, Address, Base, Code, Contact, Denomination,
    Enterprise, Establishment, engine,
)

# Nombre de lignes envoyées à la base en une seule fois.
TAILLE_LOT = 50_000

# Correspondance fichier CSV -> modèle (table).
# L'ordre compte : les entreprises sont chargées avant leurs établissements, car establishment.enterprise_number fait référence à enterprise.
FICHIERS = [
    ("code.csv", Code),
    ("enterprise.csv", Enterprise),
    ("establishment.csv", Establishment),
    ("denomination.csv", Denomination),
    ("address.csv", Address),
    ("contact.csv", Contact),
    ("activity.csv", Activity),
]


def en_snake_case(nom_colonne):
    """Transforme un en-tête de CSV en nom d'attribut du modèle.

    'EntityNumber' -> 'entity_number', 'MunicipalityFR' -> 'municipality_fr'.
    On insère un « _ » avant chaque majuscule qui suit une minuscule ou un chiffre,
    puis on met tout en minuscules.
    """
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", nom_colonne).lower()


def lire_date(texte):
    """Les dates des CSV sont au format jour-mois-année : '09-08-1960' -> date(1960, 8, 9)."""
    return datetime.strptime(texte, "%d-%m-%Y").date()


def charger_fichier(session, chemin, modele):
    """Insère le contenu d'un CSV dans la table du modèle, par lots de TAILLE_LOT lignes."""
    debut = time.time()

    # Colonnes de type date dans ce modèle : leur texte doit être converti en date Python.
    colonnes_date = {c.key for c in modele.__table__.columns if isinstance(c.type, Date)}

    with open(chemin, newline="", encoding="utf-8") as f:
        lecteur = csv.reader(f)
        # La première ligne du CSV donne les noms des colonnes.
        attributs = [en_snake_case(nom) for nom in next(lecteur)]

        lot, total = [], 0
        for ligne in lecteur:
            # Chaque ligne devient un dictionnaire {nom_attribut: valeur}.
            valeurs = {}
            for attribut, valeur in zip(attributs, ligne):
                if valeur == "":
                    valeur = None               # case vide -> NULL dans la base
                elif attribut in colonnes_date:
                    valeur = lire_date(valeur)  # texte -> date
                valeurs[attribut] = valeur
            lot.append(valeurs)

            # Dès que le lot est plein, on l'envoie à la base en une seule instruction.
            # insert(modele) avec une liste de dictionnaires = insertion groupée de l'ORM.
            if len(lot) == TAILLE_LOT:
                session.execute(insert(modele), lot)
                total += len(lot)
                lot = []
                print(f"\r  {chemin.name:<18} {total:>11} lignes", end="", flush=True)

        # Dernier lot, incomplet.
        if lot:
            session.execute(insert(modele), lot)
            total += len(lot)

    # Un seul commit par fichier, permettant un chargement plus rapide
    session.commit()
    print(f"\r  {chemin.name:<18} {total:>11} lignes  ({time.time() - debut:.0f} s)")


def main():
    # « complet » après le nom du script -> données complètes ; sinon -> échantillon.
    complet = len(sys.argv) > 1 and sys.argv[1] == "complet"
    dossier_data = DOSSIER / ("data" if complet else "data_echantillon")
    print(f"Chargement de {dossier_data} dans {FICHIER_BASE}")

    # On repart d'une base vide, suppression puis création de toutes les tables des modèles.
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        for nom_fichier, modele in FICHIERS:
            charger_fichier(session, dossier_data / nom_fichier, modele)
    print("Base créée.")


if __name__ == "__main__":
    main()