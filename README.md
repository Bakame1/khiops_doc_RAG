# RAG for Khiops documentation 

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