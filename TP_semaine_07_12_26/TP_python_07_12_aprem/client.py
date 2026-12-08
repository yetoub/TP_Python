import socket

ADRESSE_IP = "127.0.0.1"
NUM_PORT = 6000


def est_une_invite(texte):
    """Une invite est une ligne qui se termine par ' >'."""
    return texte.endswith(" >")


def demarrer_client():
    try:
        liaison = socket.create_connection((ADRESSE_IP, NUM_PORT))
    except ConnectionRefusedError:
        print("Connexion refusée : le serveur n'est pas lancé.")
        return

    flux = liaison.makefile("rw", encoding="utf-8")
    try:
        while True:
            recu = flux.readline()
            if not recu:  # le serveur a coupé
                break
            recu = recu.rstrip("\n")

            if est_une_invite(recu):
                # Le serveur attend une réponse : on la tape et on l'envoie
                saisie = input(recu + " ")
                flux.write(saisie + "\n")
                flux.flush()
            else:
                print(recu)
    except (KeyboardInterrupt, EOFError):
        print()  
    finally:
        liaison.close()


if __name__ == "__main__":
    demarrer_client()
