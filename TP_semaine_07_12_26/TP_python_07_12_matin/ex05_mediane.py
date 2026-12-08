a = float(input("Premier nombre : "))
b = float(input("Deuxième nombre : "))
c = float(input("Troisième nombre : "))

if (b <= a <= c) or (c <= a <= b):
    mediane = a
elif (a <= b <= c) or (c <= b <= a):
    mediane = b
else:
    mediane = c

print("Médiane des trois nombres :")
print(int(mediane) if mediane.is_integer() else mediane)
