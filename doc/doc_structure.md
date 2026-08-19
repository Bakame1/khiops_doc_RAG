# 2 Docs
### Khiops Doc

> version : 6 août 2026
#### Tree
```text
+---khiops_docs
|   +---actual_doc # dernière version de la doc, utilisée par le RAG
|   |   |   contact.md
|   |   |   legalmatters.md
|   |   |   references.md
|   |   |   
|   |   +---kdic # règles et principes du dictionnaire Khiops (inclus)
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
|   |   +---learn # théorie et mathématiques Khiops (inclus)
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
|   |   +---papers # articles scientifiques Khiops, fichiers PDF — EXCLU du RAG (pas de parseur PDF, cf. specifications.md)
|   |   |       2409.11100v1.pdf
|   |   |       BoulleADAC09.pdf
|   |   |       BoulleEtAlML19.pdf
|   |   |       BoulleJMLR05.pdf
|   |   |       BoulleJMLR07.pdf
|   |   |       BoulleML06.pdf
|   |   |       HueEtAlJMLR07.pdf
|   |   |       VoisineEtAlAKDM09.pdf
|   |   |       
|   |   +---setup # installation Khiops (OS, librairie, interface graphique) (inclus)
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
|   |   +---tutorials # tutoriels Khiops (inclus)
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
|   |   |   \---sourced-notebooks # notebooks de tutoriels Khiops Python, fichiers .ipynb (inclus)
|   |   |           multi_table_classifier.ipynb
|   |   |           multi_table_classifier_core.ipynb
|   |   |           No_data_Cleaning.ipynb
|   |   |           Optimal_Encoding.ipynb
|   |   |           single_table_classifier.ipynb
|   |   |           single_table_classifier_core.ipynb
|   |   |           Use_in_any_ML_pipeline.ipynb
|   |   |           
|   |   \---ui-docs # doc de l'interface graphique Khiops (inclus)
|   |           coclustering.md
|   |           covisualization.md
|   |           khiops.md
|   |           visualization.md
|   |           
|   \---old_doc_17_07_2026 # ancienne version de la doc — EXCLU du RAG
```


### Python Doc
> version : 6 août

#### Tree
```text
\---python_lib_docs
    +---actual_doc # dernière version de la doc, utilisée par le RAG
    |   |   CHANGELOG.md
    |   |   README.md
    |   |   
    |   +---doc # doc de la librairie Python Khiops (inclus)
    |   |   |   index.rst
    |   |   |   multi_table_primer.rst
    |   |   |   notes.rst
    |   |   |   README.md
    |   |   |   requirements.txt
    |   |   |   
    |   |   +---core # API core (inclus)
    |   |   |       index.rst  
    |   |   |       
    |   |   +---samples # descriptifs d'exemples core/sklearn, sans code réel (inclus)
    |   |   |       samples.rst
    |   |   |       samples_sklearn.rst
    |   |   |       
    |   |   +---sklearn # API sklearn (inclus)
    |   |   |       index.rst
    |   |   |       
    |   |   \---tutorials # page de redirection vers d'autres tutoriels, sans URL (inclus quand même, cf. crawler.py)
    |   |           index.rst
    |   |           
    |   \---khiops_python_lib_code # code source de la lib ; seul samples/ est ingéré par le RAG
    |       +---core # code source interne — EXCLU du RAG
    |       +---extras # code source interne — EXCLU du RAG
    |       +---samples # vrais exemples de code (inclus, contrairement aux .rst descriptifs de doc/samples/)
    |       |       samples.ipynb
    |       |       samples.py
    |       |       samples_sklearn.ipynb
    |       |       samples_sklearn.py
    |       |       __init__.py # EXCLU du RAG (même dans un dossier inclus)
    |       \---sklearn # code source interne — EXCLU du RAG
    |           
    \---old_doc_xx_xx_xxxx # ancienne version de la doc — EXCLU du RAG
```