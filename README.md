# RAG pour documentation Khiops  

## Pourquoi utiliser un RAG ?

Un LLM seul ne connaît pas la documentation Khiops (trop spécifique, trop récente, ou absente de ses données d'entraînement) : sans aide, il risque de répondre à côté ou d'inventer. Le **RAG (Retrieval-Augmented Generation)** consiste à aller chercher, avant de répondre, les passages de doc réellement pertinents pour la question posée, et à les fournir au LLM comme contexte. Il ne "devine" plus, il **cite** la vraie doc.

## Les grandes étapes du RAG

Voici les grandes étapes de notre RAG : 
![Etapes globales de récupération des données du RAG Khiops](img/global_steps_RAG.png)

### Crawl

On parcourt l'arborescence de `data/` et on ne garde que les dossiers/fichiers pertinents (doc Khiops, doc Python, exemples de code réels), en excluant explicitement le hors-périmètre (PDF, code interne, anciennes versions).

### Parse

Chaque fichier gardé est converti en texte brut, selon son format (`.md`/`.rst`/`.py` lus tels quels, `.ipynb` où seules les cellules `markdown`/`code` sont extraites).

### Chunk

Un fichier entier est trop long et trop hétérogène pour être utile tel quel à un modèle d'embeddings ou à un LLM. On le découpe donc en petits morceaux cohérents (par titre `#`/`##`, par fonction/classe pour le code), avec un léger chevauchement entre morceaux pour ne pas couper une idée en deux.
![Etape Chunking](img/chunking.png)

### Embed

Chaque fragment fait l’objet d’une double vectorisation, produisant deux représentations complémentaires conservées côte à côte pour un même fragment :
— une représentation dense, vecteur de taille fixe (384 valeurs, toutes renseignées), obtenue à l’aide d’un modèle d’embeddings multilingue exécuté localement (paraphrase-multilingual-MiniLM-L12-v2), qui capture le
sens global du fragment indépendamment du vocabulaire exact employé.
— une représentation sparse, constituée d’une paire de vecteurs de taille variable (indices des termes présents et poids associés, la grande majorité des dimensions possibles restant implicitement nulles), obtenue via un score lexical BM25 (bibliothèque fastembed, modèle Qdrant/bm25), qui capture à l’inverse la correspondance exacte des termes techniques.
![2 chemins d'embed](img/2EmbedPaths.png)

### Upsert dans Qdrant

Tous ces vecteurs (+ leurs métadonnées : fichier source, titre, type) sont stockés dans `Qdrant`, une base de données spécialisée dans la recherche par similarité de vecteurs, persistée localement dans `storage/qdrant_data/`.
   - `Qdrant` est **open source**, et utilisé ici en **mode "embedded" / persistant local** (`QdrantClient(path=...)`) : ce n'est ni un serveur distant, ni un conteneur Docker, ni un appel réseau,  c'est une librairie Python qui lit/écrit directement des fichiers sur disque, un peu comme SQLite mais pour des vecteurs. Rien ne sort de la machine.
   - pour rechercher dans ces 2 types de vecteurs dans la base vectorielle (Qdrant, exécutée en mode persistant local) on utilise 2 techniques d’indexation. L’une des forces de notre BDD Qdrant est que chaque fragment y est stocké comme un point unique portant simultanément ses deux vecteurs. Respectivement indexés par un graphe HNSW (Pour plus d'infos : [➡️DOC HSNW](/doc/hnsw.md)) pour la recherche dense et par un index inversé (Pour plus d'infos : [➡️DOC index inversée](/doc/reversed_indexation.md)) pour la recherche sparse. Une fois cet index construit, l'usage réel (via le serveur MCP) est symétrique : la question de l'utilisateur est vectorisée de la même façon, comparée aux vecteurs stockés dans Qdrant, et les chunks les plus proches (donc les plus pertinents) sont renvoyés au LLM comme contexte pour répondre.

#### Comment les deux vecteurs sont stockés (à l'indexation)

Les deux vecteurs n'ont pas du tout la même structure, et Qdrant les stocke/indexe donc différemment sous le capot, bien qu'ils appartiennent au même `Point` (un `Point` par chunk) :

- **Vecteur dense** : un tableau **fixe** de 384 nombres flottants, toujours entièrement rempli (ex: `[0.023, -0.11, 0.087, ..., 0.004]`, 384 valeurs). Indexé par Qdrant via un graphe **HNSW** pour la recherche par similarité cosinus.
- **Vecteur sparse (BM25)** : une paire de listes de **longueur variable**, `indices` (quels mots/tokens sont présents, sous forme d'identifiants numériques) et `values` (leur poids BM25 dans ce chunk précis). Sur un vocabulaire de dizaines de milliers de tokens possibles, un chunk n'en contient réellement qu'une poignée (souvent 50-150 pour un chunk de ~1000 caractères). Tout le reste est implicitement zéro et n'est **jamais stocké**. Exemple pour un chunk qui mentionne "KhiopsClassifier" : `indices=[91234, 5023, 1872, ...], values=[2.3, 0.8, 1.1, ...]`. Indexé par Qdrant via un **index inversé** (comme un moteur de recherche classique : token → liste des chunks qui le contiennent), pas par HNSW.

Concrètement, dans [`QdrantProvider.upsert()`](../../src/khiops_rag_mcp/vectordb/qdrant_provider.py), chaque chunk produit **un seul `Point`** portant les deux vecteurs sous des noms distincts (`"dense"` et `"bm25"`) :

```mermaid
flowchart LR
    C["Chunk (texte + métadonnées)"]
    C --> DE["Encodage dense<br/>SentenceTransformers"]
    C --> SE["Tokenisation BM25<br/>fastembed (Qdrant/bm25)"]

    DE --> DV["vecteur dense<br/>[0.023, -0.11, ..., 0.004]<br/>384 valeurs, toujours pleines"]
    SE --> SV["vecteur sparse<br/>indices=[91234, 5023, ...]<br/>values=[2.3, 0.8, ...]<br/>~50-150 valeurs non nulles"]

    DV --> POINT["Un seul Point Qdrant<br/>id = UUID du chunk<br/>vector : dense=..., bm25=...<br/>payload = contenu + source_file/h1/h2/heading_path/type"]
    SV --> POINT

    POINT --> COLL["Collection 'khiops_docs'<br/>index HNSW (dense) + index inversé (bm25), en parallèle"]
```

### Recherche hybride + fusion

Une recherche par similarité sémantique seule présente un angle mort documenté :
un terme technique exact (par exemple KhiopsClassifier) peut ne pas remonter en tête des résultats, l’embedding privilégiant le sens global du texte à la correspondance exacte de vocabulaire. Une recherche hybride a donc été mise en place, combinant recherche dense (embeddings, similarité cosinus) et recherche lexicale BM25 (via fastembed), les deux classements étant fusionnés nativement par Qdrant selon deux algorithmes testés : Reciprocal Rank Fusion (RRF) et Distribution-Based Score Fusion (DBSF).

Les deux classements sont fusionnés **nativement par Qdrant**  via son *Query API* : chaque recherche lance un `Prefetch` dense et un `Prefetch` sparse en parallèle, puis une `FusionQuery` combine les deux classements. Deux algorithmes de fusion sont supportés :

- **RRF (Reciprocal Rank Fusion)**, retenu par défaut : ignore la valeur brute des scores, ne regarde que le **rang** de chaque document dans chaque classement (`1 / (60 + rang)`, sommé sur les deux listes). Un document bien classé par les deux signaux remonte en tête ; ignorer les scores bruts évite le problème de comparer des échelles incompatibles (cosinus borné `[0,1]` vs BM25 non borné).
- **DBSF (Distribution-Based Score Fusion)** : normalise les scores de chaque liste par leur moyenne/écart-type avant de les sommer, conservant plus d'information de magnitude.

### Exposition MCP

Concernant le lien du RAG avec un LLM nous avons mis en place un serveur qui expose au LLM deux outils MCP : 
* **`search_khiops_concept`** : vectorise une question et renvoie les fragments documentaires les plus pertinents. (embed la question → recherche Qdrant → renvoie les chunks + leurs métadonnées). C'est toujours le premier appelé..
* **`read_full_document`** : permet de relire l’intégralité d’un fichier source déjà identifié comme pertinent par le premier outil. C'est un outil de "zoom", utile quand un chunk seul est trop court pour répondre correctement (contexte tronqué, besoin de voir tout le fichier autour).
Cette organisation correspond à un usage dit de RAG agentique : le serveur ne rédige pas lui-même la réponse finale, mais fournit au LLM appelant le contexte nécessaire pour construire une réponse ancrée dans la documentation réelle.
Le 2e outil **dépend** du premier. Chaque résultat de `search_khiops_concept` transporte, dans ses métadonnées, le champ `source_file` (le chemin du fichier d'origine du chunk) ainsi que sa hiérarchie de titres (`heading_path`). C'est cette métadonnée que le LLM récupère et repasse en argument `filepath` à `read_full_document`. Il n'existe aucun autre moyen d'obtenir ce chemin. `read_full_document` n'a donc de sens qu'**après** un premier appel à `search_khiops_concept` (ou une connaissance préalable du chemin) ; il ne "devine" jamais un fichier, il ne fait que relire en entier un fichier déjà identifié comme pertinent.

### Évaluation

- **Recall@k** : parmi l’ensemble des documents attendus pour une requête donnée, quelle proportion a été retrouvée parmi les k premiers résultats ?
- **Precision@k** : parmi les k résultats renvoyés, quelle proportion appartient effectivement aux documents attendus ?
- **Hit rate** : sur l’ensemble des requêtes testées, quel pourcentage obtient au moins un document attendu dans ses k premiers résultats ?
- **MRR (Mean Reciprocal Rank)** : à quel rang moyen apparaît le premier résultat pertinent ?
Un jeu de 38 requêtes de référence, couvrant l’ensemble du périmètre documentaire, a été constitué à cet effet.
Cette évaluation a directement guidé les choix d’architecture : sur un premier jeu de 22 requêtes, la recherche dense seule obtenait un hit rate de 81,8 %. L’extension du jeu de test à 38 requêtes et le passage à une recherche hybride ont permis de porter ce taux à 97,4 %, confirmant l’apport de la composante lexicale pour les requêtes contenant des termes techniques exacts. 

Par ailleurs, l'évaluation a permis de choisir l'algorithme de fusion final, RRF. En effet, les deux méthodes obtiennent des résultats globalement équivalents, les écarts observés restant dans la marge de bruit statistique compte tenu du volume de requêtes testées. RRF a été retenu par défaut, en tant que standard de l’industrie ne faisant aucune hypothèse sur la distribution des scores. Un point particulièrement pertinent ici,
les échelles de score du cosinus (borné entre 0 et 1) et du BM25 (non borné) n’étant pas directement comparables.

## Périmètre documentaire

Arborescence complète et à jour de `data/` (dossiers/fichiers réellement ingérés vs exclus) : [doc/doc_structure.md](doc/doc_structure.md).

## Installation (prise en main pour un nouveau développeur)

Prérequis : [uv](https://docs.astral.sh/uv/) installé (gère lui-même la version de Python indiquée dans [.python-version](.python-version), pas besoin de l'installer séparément).

### 1. Cloner le dépôt

Le dossier `data/` (doc Khiops + doc Python) est versionné dans le dépôt : rien à télécharger séparément pour la documentation source.

```powershell
git clone <url-depot>
cd khiops_doc_RAG
```

### 2. Installer les dépendances

```powershell
uv sync
```

Crée automatiquement un environnement virtuel `.venv/` et installe toutes les dépendances figées dans `uv.lock` (dont `sentence-transformers` et `qdrant-client`).

### 3. Télécharger les modèles (une seule fois)

Le serveur force le mode hors-ligne de Hugging Face (`HF_HUB_OFFLINE=1`, voir [embeddings.py](src/khiops_rag_mcp/embeddings.py)) pour ne jamais dépendre du réseau une fois en place. Il faut donc télécharger, une première fois et en dehors de ce mode forcé, les **deux** modèles utilisés par la recherche hybride (dense + sparse BM25) :

```powershell
uv run python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"
uv run python -c "from fastembed import SparseTextEmbedding; SparseTextEmbedding(model_name='Qdrant/bm25', cache_dir='storage/fastembed_cache')"
```

La première commande met en cache le modèle dense (~470 Mo, `paraphrase-multilingual-MiniLM-L12-v2`) dans `~/.cache/huggingface/`. La seconde met en cache le modèle sparse (`Qdrant/bm25`, léger) dans `storage/fastembed_cache/` — sans cette étape, `build_index.py` échoue avec `Could not load model Qdrant/bm25 from any source.` puisque `local_files_only=True` est forcé par `HF_HUB_OFFLINE`. Nécessite une connexion internet, une seule fois. Ensuite, tout tourne 100% en local/hors-ligne.

### 4. Variables d'environnement (optionnel)

Copier `.env.example` en `.env` uniquement si besoin d'utiliser l'API cloud Mistral (`MISTRAL_API_KEY`) : cette brique (`llm/`) n'est **pas** utilisée par les outils MCP actuels (`search_khiops_concept`, `read_full_document` renvoient du contexte brut, sans appel LLM côté serveur). Elle prépare une évolution future. Aucune clé n'est donc requise pour l'usage standard décrit ci-dessous.

### 5. Construire l'index puis lancer le serveur

Voir la section [Serveur MCP](#serveur-mcp) ci-dessous (étapes 1 à 4).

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


### 4. Lancer l'évaluation

```powershell
uv run python scripts/evaluate_retrieval.py
```

Attention, les embedings etant en local, il doivent d'abord etre rechargé, donc il faut attendre pas mal de temps(Plus de 1min au moins)

Le script interroge directement `QdrantProvider` (sans passer par le protocole MCP, donc pas besoin que le serveur soit lancé), pour chaque requête de `evaluation/queries.json`. Il affiche un tableau détaillé par requête (rang du premier document attendu trouvé, Recall, Precision) suivi des métriques agrégées et de la liste des requêtes en échec complet. Nécessite que l'index soit déjà construit (`uv run python scripts/build_index.py`, cf. plus haut).

Pour ajouter un cas de test : ajouter un objet `{"id": ..., "query": ..., "expected_source_files": [...]}` dans `evaluation/queries.json` (chemins relatifs à `data/`, à vérifier avec `Test-Path`) — pas besoin de toucher au script.
