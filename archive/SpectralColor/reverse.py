import numpy as np
import matplotlib.pyplot as plt
import networkx as nx
import random

def verifier_coloration(graphe, sortie):
    n = len(graphe)
    k = len(sortie)

    # 1. Chaque sommet doit avoir exactement une couleur
    for v in range(n):
        couleurs = sum(sortie[c][v] for c in range(k))
        if couleurs != 1:
            print(f"Sommet {v+1} a {couleurs} couleurs")
            return False

    # 2. Deux sommets adjacents ne doivent pas partager la même couleur
    sommets = list(graphe.keys())
    for i, u in enumerate(sommets):
        for v in graphe[u]:
            j = sommets.index(v)
            for c in range(k):
                if sortie[c][i] == 1 and sortie[c][j] == 1:
                    print(f"Conflit : sommets {u} et {v} ont la couleur {c}")
                    return False

    print("Coloration valide")
    return True

nb_edge = input().split()
graphe = dict()
for i in range(int(nb_edge[2])):
    graphe[str(i + 1)] = []
for i in range(int(nb_edge[3])):
    t = input().split()
    graphe[t[1]].append(t[2])
    graphe[t[2]].append(t[1])

for i in graphe:
    print(i + " : " + str(graphe[i]))

G = nx.Graph(graphe)
pos = nx.spring_layout(G)
maxi = 0

while True:

    entree = [[[1 if j in graphe[i] else 0 if not j == i else len(graphe[j]) for j in graphe] for i in graphe] for i in range(1)]
    sortie = [[len(graphe[j]) for j in graphe] for i in range(1)]

    for l in range(len(entree[0])):

        if l == 0:
            index_min = 0
            j = 0

            sortie[index_min][j] = 0
            for i in range(len(entree[0])): entree[index_min][j][i] = 1 if i == j else 0
        else:
            solution = [np.linalg.solve(i, j) for i, j in zip(entree, sortie)]
            L = [[1 if k < 0.0001 else k for k in i] for i in solution]
            index_min = L.index([i for i in L if min(i) == np.min(L)][0])
            j = L[index_min].index(min(L[index_min]))
            print(np.min(L))
            print(L[index_min][j])

            sortie[index_min][j] = 0
            for i in range(len(entree[0])): entree[index_min][j][i] = 1 if i == j else 0

            print(solution)
    break

    if maxi <= np.sum(sortie):
        maxi = np.sum(sortie)
        print(maxi)
    if np.sum(sortie) == len(graphe):
        print("Le graphe est " + str(len(sortie)) + "-Colorable")
        for a in range(len(sortie)): print(sortie[a])
        verifier_coloration(graphe, sortie)
