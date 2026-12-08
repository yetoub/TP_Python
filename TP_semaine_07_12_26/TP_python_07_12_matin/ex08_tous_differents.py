def tous_differents(nombres):
    return len(nombres) == len(set(nombres))


print(tous_differents([1, 5, 7, 9]))
print(tous_differents([2, 4, 5, 5, 7, 9]))
