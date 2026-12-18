import numpy as np
import matplotlib.pyplot as plt
import networkx as nx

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
nx.draw(G, pos, with_labels=True)
plt.show()

entree = [[1 if j in graphe[i] else 0 if not j == i else len(graphe[j]) for j in graphe] for i in graphe]
sortie, ordre = [[len(graphe[j]) for j in graphe] for i in range(2)], []

for k in range(len(entree)):

    if k == 0:
        index_max, j, ordre = 0, 0, [0]
    else:
        solution = [np.linalg.solve(entree, i) for i in sortie]
        L = [[0 if n in ordre else k for k, n in zip(i, range(len(i)))] for i in solution]
        index_max = L.index([i for i in L if max(i) == np.max(L)][0])
        j = L[index_max].index(max(L[index_max]))
        ordre.append(j)

    if index_max == len(sortie) - 1:
        sortie.append([0 if n in ordre else len(graphe[i]) for i, n in zip(graphe, range(len(graphe)))])
    for i in range(len(sortie)): sortie[i][j] = 1 if i == index_max else 0
    for i in range(len(entree)): entree[j][i] = 1 if i == j else 0

print("Le graphe est " + str(len(sortie) - 1) + "-Colorable")
for a in range(len(sortie) - 1): print(sortie[a])

color = [i for i in range(len(sortie))]
color_map = [None for i in graphe]
for i, j in zip(color, sortie):
    for k, n in zip(j, range(len(graphe))):
        if k == 1:
            color_map[n] = i

print(color_map)

nx.draw(G, pos, node_color=color_map, with_labels=True)
plt.show()