### Document de Spécifications Techniques et Fonctionnelles : Serveur MCP Khiops RAG

**Résumé du projet**
Développement d'un serveur Model Context Protocol (MCP) en Python, s'exécutant localement via `stdio` pour l'éditeur VSCode. Ce serveur intègre un moteur RAG (Retrieval-Augmented Generation) 100% hors-ligne permettant aux assistants IA d'interroger précisément la documentation technique, les règles de dictionnaire et les exemples de code de la librairie Khiops, tout en garantissant la confidentialité des données.

**Stack technique choisie**

* **Langage & Serveur :** Python 3.10+ avec le SDK officiel `mcp`. Léger et standard.
* **Base Vectorielle :** `Qdrant` (mode persistant local). Facile à prototyper, ne nécessite aucun conteneur externe.
* **Vectorisation :** `SentenceTransformers` (modèle `paraphrase-multilingual-MiniLM-L12-v2`). Exécution locale, rapide sur CPU, aucun appel API externe. Modèle multilingue retenu car la documentation source est en anglais mais les requêtes utilisateur peuvent être posées en français ou en anglais (recherche cross-lingue FR/EN dans le même espace vectoriel).
* **Recherche :** Hybride dense + BM25 (`fastembed`, extra officiel `qdrant-client`), fusionnée nativement par Qdrant (RRF par défaut). Le dense capture le sens (paraphrases, cross-lingue) ; le BM25 (sparse) garantit la couverture des termes techniques exacts (noms de fonctions/classes de l'API Python, identifiants de règles `.kdic`) que le dense seul peut sous-classer. Cf. Module 8.
* **Parsing & Chunking :** Expressions régulières (`re`) et JSON natif. Aucune dépendance à LangChain pour maintenir un démarrage instantané et une empreinte mémoire minimale.
* **Architecture logicielle :** Principes SOLID avec des Classes de Base Abstraites (ABC) pour garantir l'interchangeabilité de la base vectorielle et du fournisseur LLM.

**Architecture globale**

* **Modèle de données (Chunk) :** `id` (UUID), `content` (Texte brut), `embedding` (Vecteur), `metadata` (Dict contenant `source_file`, `h1`, `h2`, `type`).
* **Flux d'ingestion (Script autonome) :** Filtrage de l'arborescence -> Parsing par extension (.md, .rst, .py, .ipynb) -> Chunking sémantique avec chevauchement -> Génération des embeddings -> Upsert dans Qdrant.
* **Flux MCP (Runtime) :** VSCode envoie une requête -> Exécution de l'outil MCP (`search_khiops_concept` ou `read_full_document`) -> Requête à l'interface abstraite de la DB -> Retour du contexte formaté au LLM.

---

### Spécifications fonctionnelles

**1. Module d'Abstraction (Interfaces)**

* [x] Créer une classe abstraite `VectorDBProvider` définissant les méthodes `upsert(chunks)` et `search(query, limit)`.
* [x] Implémenter `QdrantProvider` qui hérite de `VectorDBProvider` (mode persistant local, pas de conteneur externe).
* [x] Créer une classe abstraite `LLMProvider` définissant la méthode `generate_completion(prompt, context)`.
* [x] Implémenter un `LocalLLMProvider` (stub/mocké pour l'instant, prévu pour un futur modèle local type Ollama) et un `MistralLLMProvider` (héritant de `APILLMProvider`, utilisant l'API cloud gratuite Mistral via le SDK officiel `mistralai`, clé lue depuis la variable d'environnement `MISTRAL_API_KEY`).
* [x] Note : `LLMProvider`/`ask_to_llm` n'est pas appelé par les outils MCP actuels (`search_khiops_concept`, `read_full_document` renvoient du contexte brut au LLM appelant). Cette abstraction prépare une évolution future (ex: un outil de synthèse côté serveur).

**2. Module d'Ingestion & Filtrage (Data Pipeline)**

Périmètre concret (vérifié sur l'arborescence réelle du 06/08/2026) :

* [x] Inclure `data/khiops_docs/actual_doc/{kdic,learn,setup,tutorials,ui-docs}/**` (dont `tutorials/sourced-notebooks/*.ipynb`) ainsi que les fichiers `.md` à la racine (`contact.md`, `legalmatters.md`, `references.md`).
* [x] Inclure `data/python_lib_docs/actual_doc/doc/**` (`.rst` : `index`, `multi_table_primer`, `notes`, sous-dossiers `core/`, `samples/`, `sklearn/`, `tutorials/`) ainsi que `README.md` et `CHANGELOG.md` à la racine.
* [x] Inclure `data/python_lib_docs/actual_doc/khiops_python_lib_code/samples/` : ce sont les **vrais exemples de code** (`samples.py`, `samples.ipynb`, `samples_sklearn.py`, `samples_sklearn.ipynb`), à ne pas confondre avec `doc/samples/*.rst` (descriptifs uniquement, sans code).
* [x] Exclure explicitement `old_doc_*` (les deux arbres) et `data/khiops_docs/actual_doc/papers/` (PDF, aucun parseur PDF n'est prévu dans ce périmètre).
* [x] Exclure explicitement dans `khiops_python_lib_code/` : `core/`, `sklearn/`, `internals/`, `extras/`, `tools.py`, ainsi que tous les fichiers `__init__.py` (code source interne de la librairie, hors périmètre doc/exemples).
* [x] Parser les fichiers `.md` et `.rst` (texte brut).
* [x] Parser les fichiers `.py` (code brut).
* [x] Parser les fichiers `.ipynb` : Extraire uniquement le contenu des cellules où `"cell_type"` vaut `"markdown"` ou `"code"`.

Implémentation : [crawler.py](../../src/khiops_rag_mcp/ingestion/crawler.py) (whitelist de dossiers/fichiers, filtrage par extension) + [parsers.py](../../src/khiops_rag_mcp/ingestion/parsers.py) (`.md`/`.rst`/`.py` en texte brut, `.ipynb` via parsing JSON natif des cellules `source`). Vérifié sur les données réelles : 91 fichiers découverts (72 `.md`, 9 `.ipynb`, 8 `.rst`, 2 `.py`), aucune fuite de `core/`, `sklearn/`, `internals/`, `extras/`, `papers/`, `old_doc_*` ou `__init__.py`.

**3. Module de Chunking Sémantique**

* [x] Implémenter un découpeur par Regex ciblant les titres (ex: `#`, `##` en Markdown, et les équivalents RST).
* [x] Définir une taille cible de chunk d'environ 1200 caractères max avant découpe forcée d'un bloc trop long.
* [x] Ajouter une logique de chevauchement (*overlap*) de 10% à 15% (~120-180 caractères) du texte d'un chunk à l'autre en cas de bloc de texte trop long.
* [x] Injecter dans les métadonnées de chaque chunk le chemin d'accès relatif du fichier.
* [x] Injecter dans les métadonnées la hiérarchie sémantique en cours (ex: `{"parent_h1": "API Core", "current_h2": "Class Dictionary"}`).

Implémentation : [sections.py](../../src/khiops_rag_mcp/chunking/sections.py) (titres Markdown `#`/`##` avec détection de fences de code pour éviter les faux positifs sur les commentaires Python, et titres RST par détection overline/underline avec niveaux assignés dynamiquement par ordre d'apparition des caractères d'adornment, en exigeant une ligne vide avant le titre pour éviter les faux positifs dans les blocs `code-block`), [python_code.py](../../src/khiops_rag_mcp/chunking/python_code.py) (découpage par fonction/classe de premier niveau pour les `.py`, plus pertinent sémantiquement que des titres inexistants), [text_utils.py](../../src/khiops_rag_mcp/chunking/text_utils.py) (repli par taille avec chevauchement quand une section dépasse 1200 caractères), [chunker.py](../../src/khiops_rag_mcp/chunking/chunker.py) (dispatch par extension + métadonnées `source_file`/`type`/`h1`/`h2`/`heading_path`). Validé sur des fichiers réels (`.rst` avec hiérarchie de titres, `.ipynb` avec cellules markdown/code, `.py` avec fonctions).

**4. Module de Vectorisation**

* [x] Intégrer `SentenceTransformers` pour convertir le contenu texte des chunks en vecteurs.
* [x] Mettre en place un script de build (`build_index.py`) pour exécuter l'ingestion, le chunking et la sauvegarde persistance dans Qdrant en une seule commande.

Implémentation : [embeddings.py](../../src/khiops_rag_mcp/embeddings.py) (wrapper `SentenceTransformer`, dimension 384 vérifiée) + [scripts/build_index.py](../../scripts/build_index.py) (pipeline complet crawl → parse → chunk → embed par lots de 64 → upsert Qdrant). Exécuté sur les données réelles : 91 fichiers → 1510 chunks indexés en ~60s. Recherche testée de bout en bout, y compris cross-lingue FR→EN (requête "Qu'est-ce que le co-clustering ?" retrouve bien `learn/coclustering.md`, `ui-docs/covisualization.md`, `ui-docs/coclustering.md`). Note : un warning inoffensif (`ModuleNotFoundError: msvcrt` dans `QdrantClient.__del__`) apparaît parfois à la fermeture du script sous Windows — propre à l'ordre de déchargement des modules à la sortie de l'interpréteur, sans impact sur les données ni sur les exécutions suivantes (vérifié par ré-exécution). Fix (07/08/2026, remonté en testant le serveur MCP dans VS Code) : `SentenceTransformer` vérifiait par défaut une mise à jour du modèle sur huggingface.co à chaque démarrage (appels réseau HEAD/GET visibles dans les logs), ce qui contredisait l'objectif 100% hors-ligne — `HF_HUB_OFFLINE=1` est désormais forcé par défaut dans `embeddings.py` (le cache local rempli par `build_index.py` suffit) et l'import de `sentence_transformers` (lourd, torch) est différé au premier appel réel pour ne pas ralentir le handshake `initialize` du serveur MCP.

**5. Module Serveur MCP**

* [x] Initialiser le serveur `mcp.server.FastMCP` (ou architecture standard MCP).
* [x] Exposer l'outil `search_khiops_concept(query: str, limit: int = 5)`. Il doit vectoriser la `query`, interroger le `VectorDBProvider`, et retourner une string formatée combinant le contenu et les métadonnées des chunks trouvés.
* [x] Exposer l'outil `read_full_document(filepath: str)`. Il doit ouvrir le fichier exact (identifié via les métadonnées du chunk précédent) et retourner son contenu intégral.

Implémentation : [mcp_server.py](../../src/khiops_rag_mcp/mcp_server.py). Le SDK `mcp` installé (2.0.0) a renommé `FastMCP` en `MCPServer` (`from mcp.server import MCPServer`) ; l'API reste identique (décorateur `@mcp.tool()`, `mcp.run(transport="stdio")`). `search_khiops_concept` retourne un Markdown listant, par résultat, `source_file`, la hiérarchie de titres (`heading_path`) et le score de similarité, suivis du contenu du chunk. `read_full_document` résout le `filepath` (identifiant `source_file` d'un chunk) strictement relatif à `DATA_DIR`, rejette tout chemin absolu ou contenant `..`, et vérifie qu'il appartient au périmètre whitelisté (`INCLUDE_DIRS`/`INCLUDE_FILES` de `crawler.py`) avant de lire le fichier — protection contre le path traversal. Le `QdrantProvider` est instancié une seule fois (singleton paresseux) au premier appel d'outil. Point d'entrée : `khiops_rag_mcp:main` (délègue à `mcp_server.main()`), exécutable via `uv run khiops-rag-mcp` ou `uv run python src/khiops_rag_mcp/mcp_server.py`. Le serveur ne produit aucune sortie et reste bloqué en attente sur `stdio` tant qu'aucun client MCP ne s'y connecte — comportement attendu, testable via `uv run mcp dev src/khiops_rag_mcp/mcp_server.py` (MCP Inspector). Instructions de lancement/test détaillées dans le [README](../../README.md#serveur-mcp).

**6. Évaluation du RAG (non prioritaire, à faire en fin de projet)**

* [x] Constituer un petit jeu de questions/réponses de référence sur le domaine Khiops (query -> chunk(s)/document(s) attendus).
* [x] Mesurer les métriques de retrieval standards (ex: Recall@k, Precision@k, MRR) sur ce jeu de référence pour valider la pertinence de `search_khiops_concept`.
* [x] Priorité basse : cette étape intervient une fois l'ingestion, le chunking, le vector store et le serveur MCP validés fonctionnellement.

Implémentation : [evaluation/queries.json](../../evaluation/queries.json) (22 requêtes de référence, FR/EN mélangées, couvrant `kdic`/`learn`/`setup`/`tutorials`/`ui-docs` et `python_lib_docs` doc/samples, avec `expected_source_files` par requête) + [scripts/evaluate_retrieval.py](../../scripts/evaluate_retrieval.py) (interroge `QdrantProvider` directement, sans passer par le protocole MCP, et calcule Recall@10, Precision@10, MRR).

Résultats (10/08/2026, k=10, 22 requêtes) : **hit rate 81.8%** (≥1 doc attendu retrouvé), Recall@10 moyen 0.82, Precision@10 moyen 0.20 (attendu : chaque document pertinent n'occupe que 1-2 chunks parmi les 10 renvoyés), MRR 0.47. 4 échecs identifiés (aucun doc attendu dans le top-10) :
- `q03`/`q18` : des fichiers au titre très proche existent dans le corpus (`coclustering.md` vs `coclustering_indi_var.md` ; `table-rules.md` vs `table-management-rules.md`/`table-block-rules.md`/`table-partition-rules.md`) et se disputent probablement les positions du top-10 avec le fichier strictement attendu.
- `q15` vs `q16` : même besoin (signature de `train_predictor`) formulé en FR (rang 4, succès) vs en EN (échec) — sensibilité à la formulation plus qu'à la langue en tant que telle.
- `q05` : la paraphrase FR ne matche pas bien le contenu technique de `hardware_adaptation.md`.

Pas de correctif appliqué à ce stade (priorité basse, cf. item ci-dessus) : ces échecs sont documentés comme pistes d'amélioration futures (ex: re-ranking par cross-encoder sur le top-k, cf. section 7) plutôt que corrigés immédiatement.

Mise à jour (12/08/2026, jeu de référence étendu à 38 requêtes + recherche hybride, cf. Module 8) : hit rate 92.1% en dense seul (3 échecs : `q05`, `q33`, `q40`) → **97.4%** après passage en hybride dense+BM25 (`q05` et `q33` corrigés, cf. détail Module 8). Seul `q40` reste en échec — vocabulaire générique ML ("discretization"/"grouping"/"supervised") absent du corps technique de `kdic/recoding-rules.md`, ni le dense ni BM25 ne comblent ce trou lexical/sémantique.

**8. Recherche Hybride (Dense + BM25)**

La recherche dense seule (Module 4) a un angle mort documenté par l'évaluation (Module 6) : un terme technique exact (`KhiopsClassifier`, `NBClassifier`...) peut apparaître mot pour mot dans un document sans que celui-ci remonte en tête, l'embedding privilégiant le sens global du texte à la correspondance exacte de mots-clés. La majorité des systèmes RAG modernes répondent à ça par une **recherche hybride**, combinant recherche dense (correspondances sémantiques) et recherche sparse/BM25 (couverture des termes techniques exacts) pour maximiser la probabilité de retrouver les passages pertinents.

* [x] Recherche Hybride : Dense (existant) + BM25 (lexical, mots-clés exacts).
* [x] Algorithme de fusion des deux classements.

Implémentation : `fastembed` (extra officiel `qdrant-client[fastembed]`, modèle `Qdrant/bm25`) ajouté comme dépendance. Collection Qdrant migrée vers deux vecteurs nommés (`dense` + `bm25` avec `Modifier.IDF`) dans [qdrant_provider.py](../../src/khiops_rag_mcp/vectordb/qdrant_provider.py) ; `search()` utilise `client.query_points` avec deux `Prefetch` (dense, sparse) et une `FusionQuery`, fusion native à Qdrant (pas de RRF/DBSF réimplémenté à la main). Fusion configurable via `HYBRID_FUSION` (`.env`, défaut `rrf`) pour comparer empiriquement. Interface `VectorDBProvider.search()` étendue avec un paramètre `query_text` (nécessaire pour dériver le vecteur BM25 côté requête). Ré-indexation complète nécessaire (changement de schéma de collection, non rétrocompatible avec l'ancien index à vecteur unique non nommé). Détails pédagogiques et schéma dans le [README](../../README.md#recherche-hybride--dense--bm25).

Comparaison RRF vs DBSF (12/08/2026, k=10, 38 requêtes) : hit rate identique (97.4% les deux), Precision@10 identique (0.36), Recall@10 légèrement supérieur en RRF (0.87 vs 0.85), MRR légèrement supérieur en DBSF (0.71 vs 0.68) — écarts dans la marge de bruit sur ce volume de requêtes. **RRF retenu par défaut** : standard de l'industrie (Elasticsearch, Weaviate...), ne fait aucune hypothèse sur la distribution des scores (pertinent ici vu la différence d'échelle entre cosinus `[0,1]` et BM25+IDF non borné), et performance mesurée équivalente à DBSF.

Fix (19/08/2026) : `build_index.py` n'était pas idempotent — chaque chunk reçoit un UUID aléatoire (`uuid.uuid4()`), et `QdrantProvider` ne créait la collection que si elle n'existait pas encore. Relancer le build sans supprimer `storage/qdrant_data` à la main accumulait donc les anciens et nouveaux points au lieu de les remplacer, diluant le top-k de doublons (observé : hit rate retombé à 84.2% après un rebuild, contre 97.4% attendu). Ajout de `QdrantProvider.reset_collection()` (drop + recreate), appelée en début de `build_index.py` — chaque exécution du script repart désormais d'une collection vide. Revalidé après fix : 1510 points (au lieu de 4530 accumulés), hit rate 97.4% retrouvé.

Tests (19/08/2026) : `tests/` ajouté (`uv run pytest`), 20 tests couvrant le chunking (`test_chunking.py`), le respect du périmètre du crawler (`test_crawler.py`), la protection contre le path traversal de `read_full_document` (`test_mcp_server_security.py`), et un test d'intégration léger de `QdrantProvider` en régression directe du bug `reset_collection()` ci-dessus (`test_qdrant_provider.py`).

**9. Améliorations futures (hors périmètre actuel)**

* [ ] Changer de mode de transport, StreamableHTTP, d'abord en localhost peut etre.
* [ ] Expansion de requête / synonymes métier pour BM25 (cf. note ci-dessous, piste pour corriger `q40`).

**Note (19/08/2026) — Stemming/stop-words BM25 : déjà actifs, pas une piste d'amélioration.** Vérifié dans le code source de `fastembed` (`sparse/bm25.py`) : le modèle `Qdrant/bm25` utilisé par `QdrantProvider` applique déjà, par défaut, un retrait des mots vides et un stemming (`SnowballStemmer`, `language="english"`) à l'indexation et à la recherche — cohérent puisque le corpus est entièrement en anglais. Aucune configuration explicite n'était nécessaire. Appliquer ce type de prétraitement au vecteur **dense** serait en revanche contre-productif : `SentenceTransformers` est pré-entraîné sur du texte naturel complet, lui donner un texte racininé/sans mots vides produirait une entrée hors distribution d'entraînement et dégraderait l'embedding.

**Piste retenue — expansion de requête par synonymes métier (BM25 uniquement).** Le stemming n'aurait de toute façon pas corrigé l'échec `q40` (`recoding-rules.md`) : ce n'est pas une variante morphologique du même mot, mais un vrai écart de vocabulaire ("recoding" dans le document vs "discretization"/"grouping"/"supervised" dans la requête). Piste plus ciblée : injecter, juste avant la tokenisation BM25, un petit dictionnaire de synonymes propre au vocabulaire Khiops.

```mermaid
flowchart LR
    subgraph ACTUEL["Aujourd'hui — aucune expansion"]
        Q1["Requête : 'recoding rules discretization grouping'"] --> T1["Tokenisation BM25<br/>(stopwords + stemming anglais)"]
        T1 --> S1["Vecteur sparse :<br/>{discretiz, group, supervis, rule, ...}"]
        S1 --> M1["Posting lists : 'discretiz'/'group' absents<br/>du corps de recoding-rules.md"]
        M1 --> R1["❌ recoding-rules.md hors top-10"]
    end

    subgraph PROPOSE["Piste future — expansion par synonymes"]
        Q2["Requête : 'recoding rules discretization grouping'"] --> EXP["Dictionnaire de synonymes Khiops<br/>discretization/grouping → recoding, interval, partition"]
        EXP --> T2["Tokenisation BM25<br/>(requête enrichie des synonymes)"]
        T2 --> S2["Vecteur sparse :<br/>{discretiz, group, recod, interval, partit, ...}"]
        S2 --> M2["Posting list 'recod' → contient recoding-rules.md"]
        M2 --> R2["✅ recoding-rules.md remonte dans le top-10"]
    end
```

Le dictionnaire de synonymes s'insérerait dans `QdrantProvider.search()`, juste avant l'appel à `self._sparse_model.embed([query_text])`, sans toucher au vecteur dense ni à l'indexation existante. Non implémenté à ce stade (un seul échec concerné sur 38 requêtes de référence — priorité basse tant qu'aucun autre cas similaire n'est identifié).