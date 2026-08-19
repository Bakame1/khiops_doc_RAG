# Indexation inversée

![Comparaison d’indexation directe et inversée](/img/reversedIndex.png)

Lorsqu’un moteur de recherche doit retrouver, parmi des milliers de documents, ceux contenant un mot précis, la méthode la plus naïve consisterait à parcourir chaque document un par un pour vérifier s’il contient ce mot. Cette approche, dite indexation directe (un document pointant vers la liste de ses mots), devient rapidement im praticable lorsque le volume de documents augmente : la recherche d’un seul terme nécessiterait de relire l’intégralité du corpus.

L’indexation inversée renverse ce principe. Plutôt que d’associer à chaque document la liste de ses mots, elle associe à chaque mot la liste des documents dans lesquels il apparaît (Figure 31). Retrouver tous les documents contenant un terme donné revient alors à une simple lecture directe de l’entrée correspondante dans cet index, sans avoir à parcourir l’ensemble du corpus. C’est le principe fondateur de la quasi-totalité des moteurs de recherche textuels, y compris des moteurs web généralistes.