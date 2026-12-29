# Vérifications de la distribution 2.0.0

[English](REFERENCE.en.md) · [Premiers pas](DEBUTER.md)

Vous n’avez aucune commande à exécuter pour lire ces résultats. Un test simulé imite le serveur. Un essai en laboratoire utilise un vrai serveur réservé aux essais.


Essais réalisés le 28 décembre 2026. Le tableau distingue les essais d’intégration, les contrôles de schéma et les plates-formes encore à tester.

| Périmètre | Essai et résultat |
| --- | --- |
| MeshCentral 1.3.3, Docker local | Lecture des 558 champs proposés. Modification du mode d’affichage, de la limite des postes, du bouton de retour en haut, de la compression HTTP, du délai iOS et du signal périodique agent. Redémarrage, relecture des six valeurs, aperçu de la première sauvegarde puis restauration. Les valeurs gérées ont retrouvé leur état initial et le contrôle HTTP a réussi. |
| Transport du laboratoire | Le test Docker a remplacé la session SSH par un lancement Python local de la même commande avec le même flux JSON. Le conteneur utilisait un port publié sur 127.0.0.1. |
| MeshCentral 1.3.2, systemd | Lecture SSH réelle lors de la validation antérieure. Les écritures et les défauts de redémarrage sont simulés sur fichiers temporaires. |
| Autres versions du tableau | Comparaison des propriétés avec les schémas publics de référence. Aucun essai exhaustif des agents sur chaque version. |
| Linux | Exercices GTK et Tk sous affichage virtuel, contrôle de la recherche, des valeurs proposées, du mode démo et des fenêtres annexes. |
| Redimensionnement | Sous Linux avec Xvfb, essais en français et en anglais de 1 024 × 768 à 3 840 × 2 160. Zoom simulé dans Tk à 125 %, 150 % et 200 %, échelle GTK à 100 % et 200 %. Vérification du retour au formulaire, de la conservation des saisies et du défilement. |
| Windows et macOS | Lanceurs fournis. Validation native à effectuer. Le serveur cible doit encore être un hôte Linux compatible. |

## Reproduire les tests locaux

Depuis un dossier extrait, sous Linux avec Python 3, GTK 3, Tk et Xvfb, exécuter les commandes suivantes.

```sh
python3 diagnostic.py
python3 -m unittest discover
GDK_BACKEND=x11 xvfb-run -a python3 tests.py
GDK_BACKEND=x11 xvfb-run -a python3 test_interfaces.py
```

Les 34 tests unitaires couvrent notamment les profils, les chemins, les collisions de sauvegarde, les conflits d’écriture, le contrôle des versions, les extensions et les exports. Les tests de copie et de verrouillage utilisent des fonctions POSIX. Exécuter cette suite sous Linux.

L’essai Docker ne fait pas partie de cette suite hors ligne. Pour le reproduire, utiliser exclusivement une installation de laboratoire sans données de production. Vérifier son état initial, effectuer une modification réversible, contrôler les valeurs après redémarrage, puis prévisualiser et appliquer la copie antérieure. Une réponse HTTP valide ne démontre pas à elle seule la reconnexion de chaque agent.

Les douze empreintes de versions.json ont été comparées aux schémas publics le 28 décembre 2026. Pour contrôler le ZIP fourni sous Linux, placez le fichier .sha256 à côté de l’archive et exécutez `sha256sum -c Centre-MeshCentral-GitHub.zip.sha256`. Cette vérification détecte une différence entre le fichier reçu et l’empreinte fournie. Elle ne prouve pas l’identité de l’éditeur.
