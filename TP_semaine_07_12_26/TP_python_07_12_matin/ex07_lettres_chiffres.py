chaine = input("Saisissez une chaîne : ")
lettres = 0
chiffres = 0
for c in chaine:
    if c.isalpha():
        lettres += 1
    elif c.isdigit():
        chiffres += 1
print("Lettres", lettres)
print("Chiffres", chiffres)
