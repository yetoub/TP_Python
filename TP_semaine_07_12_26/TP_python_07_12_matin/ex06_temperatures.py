saisie = input("Température à convertir (ex. 45F, 102C) : ").strip()
valeur = float(saisie[:-1])
unite = saisie[-1].upper()

if unite == "C":
    resultat = valeur * 9 / 5 + 32
    print(f"La température en Fahrenheit est de {round(resultat)} degrés.")
elif unite == "F":
    resultat = (valeur - 32) * 5 / 9
    print(f"La température en Celsius est de {round(resultat)} degrés.")
else:
    print("Unité inconnue : terminez par C ou F.")
