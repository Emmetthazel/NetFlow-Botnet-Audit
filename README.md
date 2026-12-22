# Audit ALPHANET — détection de botnets (CTU-13)

Audit du sujet 5 : le dispositif réseau d'ALPHANET peut-il identifier un hôte compromis qui communique avec un serveur de commande (C2) ?

Binôme : AIT-IDIR Abdelkhalek et BOULAHBACH Zineb.

## Installation

Python 3.11 ou plus récent. Le calcul des métriques n'utilise que la bibliothèque standard. Les graphiques demandent Matplotlib.

```text
pip install -r requirements.txt
```

## Données

Les quatre captures sont des flux bidirectionnels étiquetés, publiés par le Stratosphere Laboratory (CTU-13, licence CC-BY). Elles se placent dans `data/` :

| Scénario | Malware | Fichier local | Source |
|---|---|---|---|
| 1 | Neris | `data/s01_neris.binetflow` | `CTU-Malware-Capture-Botnet-42/.../capture20110810.binetflow` |
| 5 | Virut | `data/s05_virut.binetflow` | `CTU-Malware-Capture-Botnet-46/.../capture20110815-2.binetflow` |
| 11 | Rbot | `data/s11_rbot.binetflow` | `CTU-Malware-Capture-Botnet-52/.../capture20110818-2.binetflow` |
| 12 | NSIS.ay | `data/s12_nsis.binetflow` | `CTU-Malware-Capture-Botnet-53/.../capture20110819.binetflow` |

Le dossier distant est `detailed-bidirectional-flow-labels` de chaque capture, sur `https://mcfp.felk.cvut.cz/publicDatasets/`.

Le préfixe surveillé est `147.32.0.0/16`. Les libellés `From-Botnet` désignent les hôtes infectés. Le marqueur `-CC` désigne un canal C2. Les flux `To-Botnet` ne sont pas des hôtes infectés.

## Exécution

Depuis la racine du projet :

```text
python scripts/analyze_ctu13.py
python -m unittest discover -s tests -v
```

La première commande réécrit les métriques et les graphiques. Elle relit les quatre captures : compter une à deux minutes.

## Sorties

| Fichier | Contenu |
|---|---|
| `results/audit_metrics.json` | Détail par scénario : hôtes, canaux, matrices, règles, sensibilité |
| `results/evaluation_summary.json` | Totaux hôte et C2 sur les quatre scénarios |
| `results/figures/*.png` | Graphiques tracés à partir de ces JSON |
| `Rapport_Projet5_ALPHANET.md` | Rapport d'audit |

Les seuils du dispositif ne sont pas modifiés par le balayage de sensibilité. Ce balayage est calculé sur les mêmes captures : il montre le compromis détection / faux positifs, il ne valide pas un nouveau seuil.

## Modifications apportées après la première version du rapport

Les cinq règles et les quatre captures sont inchangées. La vérification a confirmé le décompte déjà publié : 7 hôtes infectés vus sur 8, précisions hôtes de 1,6 %, 4,0 %, 12,5 % et 7,1 %.

Ensuite ont été ajoutés : les matrices de confusion hôte et canal C2, le F1, la spécificité et l’exactitude, le score de chaque règle, le balayage de seuils sans remplacement des seuils actuels, les graphiques, `requirements.txt`, ce fichier, et les tests unitaires. L’exactitude élevée n’est pas présentée comme un succès : elle vient du nombre de vrais négatifs.

## Organisation du code

- `scripts/analyze_ctu13.py` : lecture des flux et application des cinq règles.
- `scripts/metrics.py` : matrices de confusion, F1, précision, rappel, spécificité, exactitude, sensibilité des seuils.
- `scripts/plot_results.py` : graphiques.
- `scripts/explore_labels.py` : comptage rapide des libellés d'une capture, sans détection.
- `tests/test_metrics.py` : tests unitaires, plus un contrôle de cohérence si les JSON existent.
