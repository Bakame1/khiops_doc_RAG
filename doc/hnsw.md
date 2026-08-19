# HNSW : Hierarchical Navigable Small World

Il s’agit ici d’un algorithme utilisé pour la recherche de voisins les plus proches dans des espaces de grande dimension. En effet, l’objectif principal est de gagné en rapidité.

Supposons que l'on a bien transformé notre texte en vecteur, on pourrait se dire qu'il suffit de de simplement regarder tout les vecteurs un par un (Brute Force) pour ainsi savoir quels vecteurs sont les plus "similaires" à notre requête. 

Cependant, cela entraîne une complexité de recherche linéaire $\mathcal{O}(n)$. Pour peu de vecteurs cela est acceptable, cependant, plus le nombre de documents augmente, plus le nombre de chunks augmente, et par conséquent le nombre de vecteurs augmente. On remarque alors que y aller par Brute Force n'est pas scalable.

C'est ici qu'intervient HNSW, en effet sa complexité est logarithmique $\mathcal{O} (\log(n))$ et donc scalable.

Concernant l'algorithme, il s'inspire de 2 concepts: 

* **NSW (Navigable Small World Graphs)** : L’idée est que si l’on prend un graphe mais qu’on le construit de manière à disposer à la fois de liens à longue portée et à courte portée, les temps de recherche sont alors ramenés à une complexité
logarithmique.
Lors d’une recherche dans un graphe NSW, nous commençons par un point d’entrée prédéfini. Ce point d’entrée est connecté à plusieurs sommets voisins. Nous identifions lequel de ces sommets est le plus proche de notre vecteur de requête et nous nous y rendons.
![Graphe NSW](/img/nsw.png)
Nous répétons ainsi le processus de recherche par "greedy-routing search" consistant à passer d’un sommet à l’autre en identifiant les sommets voisins les plus proches dans chaque liste d’amis. À terme, nous ne trouverons plus de sommets plus proches que notre sommet actuel : il s’agit là d’un minimum local, qui sert de condition d’arrêt

* **Probability Skip List :** Elle permet une recherche rapide, à l’instar d’un tableau trié, tout en utilisant une structure de liste chaînée pour faciliter (et accélérer) l’insertion de nouveaux éléments (ce qui n’est pas possible avec les tableaux triés).
Les "Skip Lists" fonctionnent en construisant plusieurs couches de listes chaînées. Sur la première couche, on trouve des liens qui sautent de nombreux nœuds/sommets intermédiaires. À mesure que l’on descend dans les couches, le nombre de « sauts» effectués par chaque lien diminue.
![alt text](/img/skipLists.png)
Pour effectuer une recherche dans une skip list, on commence par la couche la
plus haute, où les sauts sont les plus longs, puis on se déplace le long des arêtes
vers la droite (ou vers le bas). Si l’on constate que la valeur du nœud actuel est su-
périeure à la valeur recherchée, on sait qu’on a dépassé notre cible ; on redescend
alors vers le nœud précédent au niveau suivant.