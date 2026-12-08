import socket
import sqlite3
import threading
from datetime import datetime

ADRESSE_IP = "127.0.0.1"
NUM_PORT = 6000
FICHIER_BASE = "chat.db"

TEXTE_MENU = "1 : écrire un message   2 : voir la conversation   3 : qui est là >"

# Historique du chat, qui est commun à tous les clients
historique = []
# Pseudos des utilisateurs connectés en ce moment 
connectes = set()
cadenas = threading.Lock()  # protège historique, connectes et la base

# sauvegarde dans SQLite permet de garder la conversation entre deux exécutions du serveur
# check_same_thread=False : plusieurs threads utilisent la même connexion,
# c'est sans danger car on passe toujours par le cadenas.
base = sqlite3.connect(FICHIER_BASE, check_same_thread=False)


def preparer_base():
    """Crée la table si besoin et recharge l'ancienne conversation."""
    base.execute(
        "CREATE TABLE IF NOT EXISTS evenements ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, texte TEXT NOT NULL)"
    )
    base.commit()
    for (texte,) in base.execute("SELECT texte FROM evenements ORDER BY id"):
        historique.append(texte)


def noter_evenement(texte):
    """Enregistre une ligne (mémoire + base) et l'affiche côté serveur."""
    with cadenas:
        historique.append(texte)
        base.execute("INSERT INTO evenements (texte) VALUES (?)", (texte,))
        base.commit()
    print(texte)


def dire(canal, texte):
    """Envoie une ligne au client."""
    canal.write(texte + "\n")
    canal.flush()


def ecouter(canal):
    """Récupère la réponse du client. Erreur si le client a quitté."""
    recu = canal.readline()
    if not recu:  # rien reçu est égale àconnexion coupée
        raise ConnectionError
    return recu.strip()


def nettoyer(texte):
    """Retire les '>' et les espaces en fin de texte."""
    return texte.rstrip("> ")


def demander_pseudo(canal):
    """Redemande le pseudo tant qu'il est vide ou déjà pris (bonus 2)."""
    while True:
        dire(canal, "Choisissez un pseudo >")
        nom = nettoyer(ecouter(canal))
        if not nom:
            dire(canal, "Pseudo invalide.")
            continue
        with cadenas:
            # Vérifie ET réserve en une seule fois, pour que deux clients
            # ne puissent pas prendre le même pseudo au même instant
            if nom not in connectes:
                connectes.add(nom)
                return nom
        dire(canal, "Ce pseudo est déjà connecté.")


def afficher_historique(canal):
    """Envoie toute la conversation au client."""
    dire(canal, "--- conversation ---")
    with cadenas:
        copie = historique[:]
    if not copie:
        dire(canal, "(vide)")
    for texte in copie:
        dire(canal, texte)
    dire(canal, "--- fin ---")


def afficher_connectes(canal):
    """Bonus 3 : envoie la liste des pseudos connectés."""
    with cadenas:
        presents = sorted(connectes)
    dire(canal, "--- connectés ---")
    for nom in presents:
        dire(canal, nom)
    dire(canal, "--- fin ---")


def session_utilisateur(connexion):
    """Dialogue complet avec un utilisateur (un thread par utilisateur)."""
    canal = connexion.makefile("rw", encoding="utf-8")
    nom = None
    try:
        nom = demander_pseudo(canal)
        dire(canal, f"Bienvenue {nom} !")
        noter_evenement(f"*** {nom} s'est connecté(e)")

        while True:
            dire(canal, TEXTE_MENU)
            option = ecouter(canal)

            if option == "1":
                dire(canal, "Votre message >")
                contenu = nettoyer(ecouter(canal))
                if not contenu:
                    dire(canal, "Message vide.")
                    continue
                horaire = datetime.now().strftime("%H:%M")
                noter_evenement(f"[{horaire}] {nom} : {contenu}")
                dire(canal, "Message envoyé.")
            elif option == "2":
                afficher_historique(canal)
            elif option == "3":
                afficher_connectes(canal)
            else:
                dire(canal, "Choix invalide.")

    except (ConnectionError, OSError):
        pass  # l'utilisateur est parti
    finally:
        if nom is not None:
            with cadenas:
                connectes.discard(nom)  # libère le pseudo
            noter_evenement(f"*** {nom} s'est déconnecté(e)")
        connexion.close()


def lancer_serveur():
    preparer_base()

    ecoute = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    ecoute.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    ecoute.bind((ADRESSE_IP, NUM_PORT))
    ecoute.listen()
    print(f"Serveur en écoute sur {ADRESSE_IP}:{NUM_PORT}")

    try:
        while True:
            connexion, _ = ecoute.accept()  # attend qu'un utilisateur arrive
            fil = threading.Thread(target=session_utilisateur, args=(connexion,), daemon=True)
            fil.start()
    except KeyboardInterrupt:
        print("\nServeur arrêté.")
    finally:
        ecoute.close()
        base.close()


if __name__ == "__main__":
    lancer_serveur()