# RAG for Khiops documentation 

## Comprendre le principe (RAG 101)

Un LLM seul ne connaît pas la documentation Khiops (trop spécifique, trop récente, ou absente de ses données d'entraînement) : sans aide, il risque de répondre à côté ou d'inventer. Le **RAG (Retrieval-Augmented Generation)** consiste à aller chercher, avant de répondre, les passages de doc réellement pertinents pour la question posée, et à les fournir au LLM comme contexte. Il ne "devine" plus, il **cite** la vraie doc.

Pour que cette recherche soit rapide et pertinente, toute la doc est préparée à l'avance (une seule fois, via `scripts/build_index.py`) selon ce pipeline :

```mermaid
flowchart LR
    A["📂 Fichiers doc<br/>(.md / .rst / .py / .ipynb)"] --> B["1. Crawl<br/>lister les fichiers pertinents"]
    B --> C["2. Parse<br/>extraire le texte brut"]
    C --> D["3. Chunk<br/>découper en petits morceaux"]
    D --> E["4. Embed<br/>texte → vecteur numérique"]
    E --> F["5. Upsert<br/>stocker dans Qdrant"]
```

1. **Crawl** : on parcourt l'arborescence de `data/` et on ne garde que les dossiers/fichiers pertinents (doc Khiops, doc Python, exemples de code réels), en excluant explicitement le hors-périmètre (PDF, code interne, anciennes versions).
2. **Parse** : chaque fichier gardé est converti en texte brut, selon son format (`.md`/`.rst`/`.py` lus tels quels, `.ipynb` où seules les cellules `markdown`/`code` sont extraites).
3. **Chunk** : un fichier entier est trop long et trop hétérogène pour être utile tel quel à un modèle d'embeddings ou à un LLM. On le découpe donc en petits morceaux cohérents (par titre `#`/`##`, par fonction/classe pour le code), avec un léger chevauchement entre morceaux pour ne pas couper une idée en deux.
4. **Embed** : chaque morceau de texte (chunk) est transformé en un **vecteur** (une liste de nombres, ex: 384 valeurs) qui représente son sens. Deux textes proches en signification auront des vecteurs proches, même s'ils n'utilisent pas les mêmes mots (et même dans des langues différentes, ici FR/EN).
   - Concrètement, cette transformation est faite par un **modèle de réseau de neurones pré-entraîné** (ici `paraphrase-multilingual-MiniLM-L12-v2`, via la librairie `SentenceTransformers`), exécuté localement sur CPU — aucun appel à une API externe.
   - Ce modèle a déjà appris, sur d'énormes quantités de texte, à repérer le sens d'une phrase indépendamment des mots exacts employés. Il convertit donc chaque chunk en un point dans un espace à 384 dimensions, où "distance courte entre deux points" = "sens proche".
   - À la recherche, la question de l'utilisateur est passée par ce même modèle pour obtenir son propre vecteur, puis on calcule sa similarité (cosinus) avec tous les vecteurs stockés : les chunks les plus proches sont les plus pertinents.
5. **Upsert dans Qdrant** : tous ces vecteurs (+ leurs métadonnées : fichier source, titre, type) sont stockés dans `Qdrant`, une base de données spécialisée dans la recherche par similarité de vecteurs, persistée localement dans `storage/qdrant_data/`.
   - `Qdrant` est **open source**, et utilisé ici en **mode "embedded" / persistant local** (`QdrantClient(path=...)`) : ce n'est ni un serveur distant, ni un conteneur Docker, ni un appel réseau,  c'est une librairie Python qui lit/écrit directement des fichiers sur disque, un peu comme SQLite mais pour des vecteurs. Rien ne sort de la machine.
   - Chaque chunk devient un **point** dans une **collection** nommée `khiops_docs` : un identifiant (UUID), son vecteur (384 valeurs), et un `payload` (le texte du chunk + `source_file`/`h1`/`h2`/`heading_path`/`type`). C'est ce que fait `QdrantProvider.upsert()`.
   - À la recherche, `QdrantProvider.search()` appelle `client.query_points(query=<vecteur de la question>, limit=...)`. En interne, Qdrant compare ce vecteur à tous les vecteurs stockés via une similarité **cosinus** (configurée à la création de la collection), en s'appuyant sur un index **HNSW** (recherche approximative des plus proches voisins) pour rester rapide même avec des milliers de chunks. Il renvoie les `limit` points les plus proches, triés par score, avec leur `payload` d'origine.

Une fois cet index construit, l'usage réel (via le serveur MCP) est symétrique : la question de l'utilisateur est vectorisée de la même façon, comparée aux vecteurs stockés dans Qdrant, et les chunks les plus proches (donc les plus pertinents) sont renvoyés au LLM comme contexte pour répondre.

### Recherche hybride : dense + BM25

La recherche sémantique (embeddings) seule a un angle mort : un terme technique exact (ex: `KhiopsClassifier`, `NBClassifier`) peut apparaître mot pour mot dans un document sans que celui-ci remonte en tête, parce que l'embedding privilégie le "sens global" du texte plutôt que la correspondance exacte de mots-clés — c'est le compromis qu'on avait déjà identifié en choisissant le cosinus plutôt que TF-IDF.

La majorité des systèmes RAG modernes combinent les deux approches sous la forme d'une **recherche hybride**, pour tirer parti de leurs complémentarités et maximiser la probabilité de retrouver les passages pertinents : la recherche **dense** capture les correspondances sémantiques, tandis que la recherche **sparse** (BM25) assure la couverture des termes techniques exacts. C'est exactement pour ça que chaque chunk stocke en réalité **deux** vecteurs dans Qdrant, pas un seul :

- **Dense** (existant) : similarité cosinus sur les embeddings `SentenceTransformers`, capte le sens.
- **BM25** (sparse, nouveau) : score lexical classique (fréquence des mots, pondérée par leur rareté dans le corpus), capte les correspondances exactes de mots-clés/identifiants. Généré par `fastembed` (modèle `Qdrant/bm25`), l'extra officiel du même `qdrant-client` déjà utilisé — pas une dépendance tierce.

#### Comment les deux vecteurs sont stockés (à l'indexation)

Les deux vecteurs n'ont pas du tout la même structure, et Qdrant les stocke/indexe donc différemment sous le capot, bien qu'ils appartiennent au même `Point` (un `Point` par chunk) :

- **Vecteur dense** : un tableau **fixe** de 384 nombres flottants, toujours entièrement rempli (ex: `[0.023, -0.11, 0.087, ..., 0.004]`, 384 valeurs). Indexé par Qdrant via un graphe **HNSW** pour la recherche par similarité cosinus.
- **Vecteur sparse (BM25)** : une paire de listes de **longueur variable**, `indices` (quels mots/tokens sont présents, sous forme d'identifiants numériques) et `values` (leur poids BM25 dans ce chunk précis). Sur un vocabulaire de dizaines de milliers de tokens possibles, un chunk n'en contient réellement qu'une poignée (souvent 50-150 pour un chunk de ~1000 caractères) — tout le reste est implicitement zéro et n'est **jamais stocké**. Exemple pour un chunk qui mentionne "KhiopsClassifier" : `indices=[91234, 5023, 1872, ...], values=[2.3, 0.8, 1.1, ...]`. Indexé par Qdrant via un **index inversé** (comme un moteur de recherche classique : token → liste des chunks qui le contiennent), pas par HNSW.

Concrètement, dans [`QdrantProvider.upsert()`](../../src/khiops_rag_mcp/vectordb/qdrant_provider.py), chaque chunk produit **un seul `Point`** portant les deux vecteurs sous des noms distincts (`"dense"` et `"bm25"`) :

```mermaid
flowchart LR
    C["Chunk (texte + métadonnées)"]
    C --> DE["Encodage dense<br/>SentenceTransformers"]
    C --> SE["Tokenisation BM25<br/>fastembed (Qdrant/bm25)"]

    DE --> DV["vecteur dense<br/>[0.023, -0.11, ..., 0.004]<br/>384 valeurs, toujours pleines"]
    SE --> SV["vecteur sparse<br/>indices=[91234, 5023, ...]<br/>values=[2.3, 0.8, ...]<br/>~50-150 valeurs non nulles"]

    DV --> POINT["Un seul Point Qdrant<br/>id = UUID du chunk<br/>vector = { dense: ..., bm25: ... }<br/>payload = contenu + source_file/h1/h2/heading_path/type"]
    SV --> POINT

    POINT --> COLL["Collection 'khiops_docs'<br/>index HNSW (dense) + index inversé (bm25), en parallèle"]
```

L'`IDF` (poids des mots rares) n'est pas calculé une fois pour toutes à l'indexation : `Modifier.IDF` sur le vecteur `"bm25"` indique à Qdrant de le recalculer à partir des statistiques globales de la collection à chaque recherche — ce qui reste cohérent même si de nouveaux documents sont ajoutés plus tard sans réindexer tout l'existant.

#### Comment fonctionne la recherche par index inversé

C'est la structure des moteurs de recherche classiques (Lucene/Elasticsearch), et même de l'index papier à la fin d'un livre : au lieu de dire "ce chunk contient ces mots", on inverse la logique et on dit **"ce mot apparaît dans ces chunks"**. Pour chaque token du corpus, Qdrant garde une *posting list* : la liste des chunks qui le contiennent, avec son poids BM25 dans chacun.

```text
Token "khiopsclassifier" → [ (chunk_42, poids=2.3) ]                                   ← mot rare, 1 seul chunk
Token "khiops"           → [ (chunk_7, 0.4), (chunk_42, 0.3), (chunk_91, 0.5), ... ]   ← mot fréquent, des centaines de chunks
Token "api"               → [ (chunk_3, 0.1), (chunk_42, 0.2), ... ]                   ← très fréquent, poids faible (IDF bas)
```

Quand une requête arrive, elle est tokenisée exactement comme les chunks à l'indexation, puis pour chaque token de la requête, Qdrant :

1. **Va chercher directement** la posting list de ce token — pas de scan de toute la collection. C'est la différence fondamentale avec HNSW : un vecteur dense a *toutes* ses dimensions non-nulles partout, donc il faut naviguer un graphe pour trouver les voisins ; un vecteur sparse permet de sauter directement aux chunks concernés via le token.
2. **Cumule un score** pour chaque chunk trouvé : `poids_du_mot_dans_la_requête × poids_du_mot_dans_le_chunk`.
3. Les chunks qui ne partagent **aucun** token avec la requête ne sont jamais touchés — ils restent implicitement à score 0.

Sur `q33` (cf. [specifications.md](.github/agents/specifications.md)), le mot "khiopsclassifier" est rare (une poignée de chunks le contiennent) → IDF élevé → le chunk de `doc/sklearn/index.rst` reçoit un gros bonus de score dès qu'il partage ce mot exact avec la requête, alors qu'un mot très commun comme "api" ne différencie presque rien. C'est ce mécanisme qui a fait remonter ce document en tête avec BM25, alors que le dense seul le classait en fin de top-10.

Les deux classements sont fusionnés **nativement par Qdrant** (pas de code de fusion écrit à la main) via son *Query API* : chaque recherche lance un `Prefetch` dense et un `Prefetch` sparse en parallèle, puis une `FusionQuery` combine les deux classements. Deux algorithmes de fusion sont supportés :

- **RRF (Reciprocal Rank Fusion)**, retenu par défaut : ignore la valeur brute des scores, ne regarde que le **rang** de chaque document dans chaque classement (`1 / (60 + rang)`, sommé sur les deux listes). Un document bien classé par les deux signaux remonte en tête ; ignorer les scores bruts évite le problème de comparer des échelles incompatibles (cosinus borné `[0,1]` vs BM25 non borné).
- **DBSF (Distribution-Based Score Fusion)** : normalise les scores de chaque liste par leur moyenne/écart-type avant de les sommer, conservant plus d'information de magnitude.

Les deux ont été testés empiriquement sur les 38 requêtes de référence (même hit rate 97.4%, MRR légèrement meilleur en DBSF, Recall légèrement meilleur en RRF) — **RRF retenu par défaut** pour sa simplicité et son statut de standard de l'industrie. Configurable via `HYBRID_FUSION=rrf|dbsf` dans `.env`.

### Les deux outils MCP exposés au LLM

Le serveur ne fait pas la synthèse finale lui-même : il fournit deux **outils** (tools) que le LLM (côté VS Code) décide d'appeler pendant la conversation — c'est ce qu'on appelle du **RAG agentique**.

- **`search_khiops_concept(query, limit)`** : l'outil principal, celui décrit ci-dessus (embed la question → recherche Qdrant → renvoie les chunks + leurs métadonnées). C'est toujours le premier appelé.
- **`read_full_document(filepath)`** : un outil de "zoom", utile quand un chunk seul est trop court pour répondre correctement (contexte tronqué, besoin de voir tout le fichier autour).

Le 2e outil **dépend** du premier. Chaque résultat de `search_khiops_concept` transporte, dans ses métadonnées, le champ `source_file` (le chemin du fichier d'origine du chunk) ainsi que sa hiérarchie de titres (`heading_path`). C'est cette métadonnée que le LLM récupère et repasse en argument `filepath` à `read_full_document`. Il n'existe aucun autre moyen d'obtenir ce chemin. `read_full_document` n'a donc de sens qu'**après** un premier appel à `search_khiops_concept` (ou une connaissance préalable du chemin) ; il ne "devine" jamais un fichier, il ne fait que relire en entier un fichier déjà identifié comme pertinent.

## About the doc used...


```text
data
├──  khiops_docs
└──  python_lib_docs
```
khiops_docs : 
* kdic
* theory behind khiops
* scientific parper behind
* setup app, lib...
* tutorials
* doc for GUI
* etc

python_lib_docs : 
* docs of python methods
* tutorials
* api core code behind

### Khiops Doc

> version : 6 august 2026
#### Tree
```text
+---khiops_docs
|   +---actual_doc # latest doc used by RAG
|   |   |   contact.md
|   |   |   legalmatters.md
|   |   |   references.md
|   |   |   
|   |   +---kdic # details about khiops dictionary principles and rules
|   |   |       basic-sparse-rules.md
|   |   |       categorical-comparisons.md
|   |   |       coclustering-rules.md
|   |   |       data-copy-and-conversion.md
|   |   |       data-preparation-rules.md
|   |   |       database-files.md
|   |   |       date-rules.md
|   |   |       dictionary-files.md
|   |   |       entity-rules.md
|   |   |       hash-map-rules.md
|   |   |       interpretation-rules.md
|   |   |       intro-block.md
|   |   |       limits.md
|   |   |       logical-operators.md
|   |   |       math-rules.md
|   |   |       multi-table-rules-introduction.md
|   |   |       numerical-comparisons.md
|   |   |       predictor-rules.md
|   |   |       preparation-sparse-rules.md
|   |   |       recoding-rules.md
|   |   |       reinforcement-rules.md
|   |   |       string-rules.md
|   |   |       structures-introduction.md
|   |   |       table-block-rules.md
|   |   |       table-management-rules.md
|   |   |       table-partition-rules.md
|   |   |       table-rules.md
|   |   |       text-list-rules.md
|   |   |       text-rules.md
|   |   |       text-sparse-rules.md
|   |   |       time-rules.md
|   |   |       timestamp-rules.md
|   |   |       timestamp-tz-rules.md
|   |   |       vector-rules.md
|   |   |       
|   |   +---learn # Khiops theory and maths
|   |   |       autofeature_engineering.md
|   |   |       coclustering.md
|   |   |       coclustering_indi_var.md
|   |   |       hardware_adaptation.md
|   |   |       histograms.md
|   |   |       learning_models.md
|   |   |       modl.md
|   |   |       preprocessing.md
|   |   |       understand.md
|   |   |       
|   |   +---papers # scientific papers made, published on khiops concepts, pdf files
|   |   |       2409.11100v1.pdf
|   |   |       BoulleADAC09.pdf
|   |   |       BoulleEtAlML19.pdf
|   |   |       BoulleJMLR05.pdf
|   |   |       BoulleJMLR07.pdf
|   |   |       BoulleML06.pdf
|   |   |       HueEtAlJMLR07.pdf
|   |   |       VoisineEtAlAKDM09.pdf
|   |   |       
|   |   +---setup # khiops installation, depending os, for lib or GUI
|   |   |       conda.md
|   |   |       demovisualization.md
|   |   |       drivers-and-sdk-for-application.md
|   |   |       drivers-and-sdk-for-library.md
|   |   |       index.md
|   |   |       khiops-notebook.md
|   |   |       kni.md
|   |   |       nocode.md
|   |   |       pip.md
|   |   |       visualization.md
|   |   |       whatsnewV10.1.txt
|   |   |       
|   |   +---tutorials 
|   |   |   |   docker.md
|   |   |   |   introduction.md
|   |   |   |   k8s.md
|   |   |   |   kdic_intro.md
|   |   |   |   kdic_multi_table.md
|   |   |   |   kdic_single_table.md
|   |   |   |   kni.md
|   |   |   |   quickstart.md
|   |   |   |   scenario.md
|   |   |   |   storage.md
|   |   |   |   
|   |   |   \---sourced-notebooks # different khiops python tutorial, a lot of .ipynb files
|   |   |           multi_table_classifier.ipynb
|   |   |           multi_table_classifier_core.ipynb
|   |   |           No_data_Cleaning.ipynb
|   |   |           Optimal_Encoding.ipynb
|   |   |           single_table_classifier.ipynb
|   |   |           single_table_classifier_core.ipynb
|   |   |           Use_in_any_ML_pipeline.ipynb
|   |   |           
|   |   \---ui-docs # doc more focused on GUI apps of khiops
|   |           coclustering.md
|   |           covisualization.md
|   |           khiops.md
|   |           visualization.md
|   |           
|   \---old_doc_17_07_2026 # old version of doc
```


### Python Doc
> version : 6 august 2026

#### Tree
```text
\---python_lib_docs
    +---actual_doc # latest doc used by RAG
    |   |   CHANGELOG.md
    |   |   README.md
    |   |   
    |   +---doc # doc about python khiops lib 
    |   |   |   index.rst
    |   |   |   multi_table_primer.rst
    |   |   |   notes.rst
    |   |   |   README.md
    |   |   |   requirements.txt
    |   |   |   
    |   |   +---core # core API
    |   |   |       index.rst  
    |   |   |       
    |   |   +---samples # examples of code on core API and sklearn API
    |   |   |       samples.rst
    |   |   |       samples_sklearn.rst
    |   |   |       
    |   |   +---sklearn # sklearn API
    |   |   |       index.rst
    |   |   |       
    |   |   \---tutorials # a redirect page to other tutorials, however there are not url so maybe not relevant
    |   |           index.rst
    |   |           
              
    \---old_doc_xx_xx_xxxx # # old version of doc
```

## Serveur MCP

### 1. Construire l'index (une seule fois, ou après mise à jour de la doc)

```powershell
uv run python scripts/build_index.py
```

Crawl → parse → chunk → embed → upsert dans Qdrant (stockage persistant local sous `storage/qdrant_data/`). À relancer si le contenu de `data/` change.

### 2. Lancer le serveur

```powershell
uv run khiops-rag-mcp
# équivalent :
uv run python src/khiops_rag_mcp/mcp_server.py
uv run python -m khiops_rag_mcp.mcp_server
```

Le serveur communique en `stdio` (JSON-RPC) : c'est un serveur MCP "local", pas un serveur web. Une fois lancé, il affiche `Serveur khiops-rag-mcp lancé, Ctrl+C pour l'arrêter.` (sur stderr) puis **rend la main uniquement à l'arrêt** (Ctrl+C) — il attend qu'un client MCP (VS Code, MCP Inspector, etc.) lui parle sur son entrée/sortie standard. C'est le comportement attendu, pas un blocage anormal.

### 3. Tester le serveur

**Option A — MCP Inspector (rapide, sans configurer d'éditeur) :**

```powershell
uv run mcp dev src/khiops_rag_mcp/mcp_server.py
```

Ouvre une interface web locale permettant d'appeler `search_khiops_concept` et `read_full_document` à la main et d'inspecter les réponses.

**Option B — VS Code (usage réel) :** déclarer le serveur dans la configuration MCP de l'éditeur (ex: `.vscode/mcp.json`) avec une commande de type :

```json
{
  "servers": {
    "khiops-rag": {
      "command": "uv",
      "args": ["run", "khiops-rag-mcp"],
      "cwd": "${workspaceFolder}"
    }
  }
}
```

Les deux outils (`search_khiops_concept`, `read_full_document`) apparaissent alors dans le sélecteur d'outils du chat/agent.

## Évaluer la qualité de la recherche (Recall@k, Precision@k, MRR)

Construire le pipeline ne suffit pas à savoir s'il marche bien : il faut le mesurer. Pour ça, on utilise un petit jeu de questions dont on connaît déjà la bonne réponse ([evaluation/queries.json](evaluation/queries.json)), et on vérifie ce que `search_khiops_concept` retrouve réellement pour chacune ([scripts/evaluate_retrieval.py](scripts/evaluate_retrieval.py)).

### Lancer l'évaluation

```powershell
uv run python scripts/evaluate_retrieval.py
```

Attention, les embedings etant en local, il doivent d'abord etre rechargé, donc il faut attendre pas mal de temps(Plus de 1min au moins)

Le script interroge directement `QdrantProvider` (sans passer par le protocole MCP, donc pas besoin que le serveur soit lancé), pour chaque requête de `evaluation/queries.json`. Il affiche un tableau détaillé par requête (rang du premier document attendu trouvé, Recall, Precision) suivi des métriques agrégées et de la liste des requêtes en échec complet. Nécessite que l'index soit déjà construit (`uv run python scripts/build_index.py`, cf. plus haut).

Pour ajouter un cas de test : ajouter un objet `{"id": ..., "query": ..., "expected_source_files": [...]}` dans `evaluation/queries.json` (chemins relatifs à `data/`, à vérifier avec `Test-Path`) — pas besoin de toucher au script.

### Comment lire les métriques

Trois métriques standards du domaine du **retrieval** (recherche documentaire) sont calculées, chacune répond à une question différente :

- **Recall@k** — *"a-t-on trouvé le bon document ?"* : sur les `k` chunks renvoyés pour une question, quelle proportion des documents attendus a-t-on effectivement retrouvés ? Un Recall@10 de 1.0 signifie que le document attendu est bien quelque part dans les 10 premiers résultats. C'est la métrique **la plus critique** pour un RAG : si le bon document n'est même pas présent dans le contexte donné au LLM, celui-ci ne pourra jamais bien répondre — peu importe sa qualité par ailleurs.
  - ⚠️ Nuance : quand une requête liste **plusieurs** `expected_source_files` (ex: plusieurs pages qui répondraient toutes correctement), le Recall@k calcule une fraction (`trouvés / attendus`). Il peut donc rester bas même si le système a bien répondu, simplement parce que tous les documents "acceptables" n'ont pas été retrouvés en même temps. Pour ces requêtes-là, préférer le **Hit rate** et le **MRR** ci-dessous comme signal principal, et lire le Recall comme un indicateur secondaire de "couverture".
- **Hit rate** — *"pour combien de questions a-t-on au moins réussi ?"* : le pourcentage de requêtes pour lesquelles **au moins un** document attendu apparaît dans le top-k (succès binaire oui/non par requête, sans tenir compte du nombre exact de documents trouvés). C'est un résumé plus brutal et plus facile à lire que le Recall@k : "81.8%" veut dire directement "sur 22 questions test, 18 ont retrouvé le bon document, 4 ont complètement échoué". Ici les deux métriques sont très proches (0.818 vs 0.82) car la plupart des questions de test n'ont qu'un seul document attendu — dès qu'une question a plusieurs documents attendus, le Recall@k (qui compte la fraction trouvée) et le Hit rate (qui ne regarde que "au moins un") peuvent diverger.
- **Precision@k** — *"parmi ce qu'on a renvoyé, combien est réellement utile ?"* : sur les `k` résultats renvoyés, quelle proportion appartient au(x) document(s) attendu(s) ? Une precision basse (ex: 0.20) n'est pas forcément un problème pour un RAG : le LLM reçoit 10 chunks pour construire sa réponse, avoir 8 chunks "hors-sujet" à côté du bon coûte un peu de contexte inutile mais n'empêche pas de répondre correctement, tant que le Recall reste bon.
- **MRR (Mean Reciprocal Rank)** — *"à quelle position arrive la bonne réponse ?"* : la moyenne de `1 / rang du premier résultat pertinent`. Si le bon document est toujours en 1ère position, MRR = 1.0 (idéal) ; s'il arrive systématiquement en 10e position, MRR = 0.1. Cette métrique complète le Recall : deux recherches peuvent avoir le même Recall@10 (le bon doc est "quelque part" dans les 10), mais celle où il arrive en position 1 plutôt qu'en position 9 laisse moins de "bruit" à filtrer par le LLM.

**Pourquoi ces trois-là plutôt que d'autres (F1, NDCG, accuracy...)** : ce sont les métriques standards pour évaluer un moteur de **recherche**, pas la qualité d'une réponse générée. Elles jugent uniquement si le MCP tool `search_khiops_concept` remonte les bons documents, ce qui correspond exactement à son rôle dans le projet. Elles ont aussi l'avantage d'être simples à interpréter et à construire à la main : un document est soit celui attendu, soit non (pertinence binaire). Des métriques comme NDCG demandent en plus de noter chaque résultat avec un score de pertinence gradué (ex: 0 à 5), ce qui aurait rendu `evaluation/queries.json` bien plus coûteux à constituer sans bénéfice évident ici.

Résultats actuels (38 requêtes, k=10, recherche hybride dense+BM25 fusionnée en RRF, cf. [Recherche hybride](#recherche-hybride--dense--bm25) plus haut) : **hit rate 97.4%**, Recall@10 moyen 0.87, Precision@10 moyen 0.36, MRR 0.68 — détail des échecs et pistes d'amélioration dans [specifications.md](.github/agents/specifications.md).