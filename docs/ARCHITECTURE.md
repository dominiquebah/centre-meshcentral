# Guide de maintenance du code source

[English](REFERENCE.en.md) · [Premiers pas](DEBUTER.md)

Cette page explique les coulisses aux développeurs. Vous pouvez utiliser le logiciel sans lire le code. Une transaction désigne ici les étapes qui vont de la vérification à la sauvegarde, puis au contrôle du résultat.


Le Centre est un client de bureau. Un profil désigne une installation MeshCentral existante et un seul domaine. Le code lancé par SSH s’exécute sur l’hôte Linux pendant la requête. Le Centre n’installe aucun démon supplémentaire et ne configure pas le serveur SSH.

## Parcours conseillé pour lire les sources

| Besoin | Point d’entrée | Invariant à préserver |
| --- | --- | --- |
| Comprendre le premier lancement | `app.py`, `portable.Manager` | La démo fonctionne sans serveur et n’écrit aucun réglage distant. |
| Comprendre le formulaire | `fields.add`, `modules.discover` | Une fiche décrit le libellé, la rubrique et les métadonnées officielles. |
| Suivre un changement | `app.Window.change`, `portable.Console.edit` | La saisie ne modifie que le brouillon de la fenêtre. |
| Contrôler une modification | `client.check`, `client.target_summary` | Validation puis récapitulatif de la portée avant envoi. |
| Lire ou appliquer | `client.request`, `client.transport` | Les données variables circulent dans le flux JSON. Aucun mot de passe n’est sauvegardé par le Centre. |
| Identifier la cible | `discovery.find_target`, `discovery.docker_port` | En cas d’ambiguïté, l’utilisateur doit désigner son installation. |
| Suivre l’écriture | `remote.main`, `remote.process`, `remote.write` | Vérification de l’empreinte, sauvegarde puis remplacement du fichier dans le même dossier. |
| Vérifier le retour en service | `remote.restart`, `remote.healthy` | Contrôle du service et de la réponse HTTP locale, puis relecture des valeurs demandées. |
| Étudier la compatibilité | `updates.analyse`, `updates.catalog` | Les champs inconnus ou incompatibles ne sont pas ajoutés automatiquement aux formulaires. |
| Maintenir les outils | `explorer.py`, `update_window.py`, `assistance.py`, `theme.py` | Les fenêtres secondaires utilisent Tk et des textes en français. |

## Exemple de bout en bout

Un opérateur modifie le mode clair ou sombre d’un domaine. Le champ `d.nightMode` provient de l’extension Apparence web. Le préfixe `d` indique le domaine du profil. Le préfixe `s` est réservé aux paramètres partagés par tous les domaines.

1. Le client lit le paramètre et conserve l’empreinte renvoyée par le serveur. Dans une fenêtre GTK, `values` contient ce relevé et `pending` commence vide.
2. Choisir « Sombre » place la valeur entière 1 dans le brouillon. Revenir à la valeur de départ retire la différence. La valeur 0 est un choix explicite. Elle est différente de la suppression d’une clé, représentée par `None` en Python.
3. Le récapitulatif indique le domaine et les valeurs avant et après. Le bouton Annuler abandonne le brouillon. La démo s’arrête au récapitulatif.
4. Après confirmation sur une cible réelle, la transaction vérifie que le fichier, le domaine, la cible et la version correspondent au dernier relevé. Un conflit nécessite une nouvelle lecture.
5. Les valeurs sont relues après redémarrage. Le redémarrage concerne le processus entier, y compris si le réglage ne concernait qu’un domaine.

## Profils et données persistantes

Les fichiers personnels résident dans le répertoire utilisateur, sous `~/.config/centre-mesh/`. Sur Windows, le tilde désigne le dossier personnel de l’utilisateur. Le dossier des sources peut ainsi être remplacé indépendamment.

| Emplacement | Rôle |
| --- | --- |
| `profiles/*.json` | Profils nommés du poste. Le fichier historique `server.json` reste reconnu. |
| `extensions/` et `modules.json` | Manifestes personnels et choix d’activation. |
| `updates/` | Préférences, cache des publications et catalogues activés. |
| Dossier de sauvegarde sur l’hôte | Copies complètes du JSON de configuration. Elles peuvent contenir des secrets. Ne les joignez pas à un signalement. |

Le modèle `server.example.json` est fictif. Le champ `ssh` désigne un alias local, `host` le nom DNS public, `public` le port HTTPS public et `port` celui du contrôle local. Sous Docker, `path` est un chemin de l’hôte et `package` un chemin dans le conteneur. Un chemin de sauvegarde personnalisé doit être distinct pour chaque installation. Les choix du domaine sont indépendants des chemins du serveur.

## Garanties et limites de la transaction

Le verrou de dossier coordonne les instances du Centre sur l’hôte. Un éditeur tiers peut ignorer ce verrou. La comparaison des octets juste avant l’écriture réduit cette fenêtre de concurrence sans l’éliminer. Le remplacement atomique conserve propriétaire, groupe et bits de permission ordinaires. Les ACL, attributs étendus et contextes spécifiques au système ne sont pas reproduits par le Centre. Vérifiez ce point sur les systèmes qui en dépendent.

En cas d’échec de reprise, le Centre tente de restaurer les octets précédents uniquement si la configuration correspond encore au fichier qu’il vient de produire. Si un autre programme a changé ce fichier, vérifiez l’état du service avant toute nouvelle écriture. Une rupture SSH ne permet pas de déduire le résultat de la transaction.

L’historique propose les vingt copies les plus récentes. Une prévisualisation ne remplace jamais tout le fichier. Elle calcule des différences sur les champs autorisés du domaine courant. Après une migration, contrôlez toujours la compatibilité avant de restaurer. Le nettoyage des anciennes copies reste à la charge de l’administrateur.

## Évolution du logiciel

- Pour personnaliser les rubriques, commencer par [le guide des extensions](../EXTENSIONS.md).
- Pour les modifications d’interface, vérifier GTK et Tk, en démo et avec un profil fictif. Ne pas effectuer d’opérations graphiques depuis les fils réseau.
- Pour une nouvelle version de MeshCentral, contrôler le schéma et les effets réels sur une instance isolée. `catalogue.py` est un utilitaire de maintenance qui télécharge les schémas puis régénère `versions.json`. Le lancement ordinaire ne l’exécute pas.
- Pour fabriquer une distribution, exécuter `python3 distribution.py`. Seuls les fichiers explicitement retenus sont emballés. Vérifier le contenu de l’archive et tester une installation propre avant diffusion.

## Dépannage

| Symptôme | Vérification |
| --- | --- |
| Le logiciel ne démarre pas | Lancer `python3 diagnostic.py` ou `py -3 diagnostic.py`. Contrôler Tk et la présence du bureau graphique. |
| Le profil reste inaccessible | Vérifier l’alias dans une session SSH normale, la clé d’hôte et les droits du compte. |
| Le service est détecté mais le contrôle échoue | Vérifier HTTP ou HTTPS, le port interne et la configuration de publication Docker. |
| Un champ manque | Examiner la version, les extensions actives et les exclusions du schéma. Relancer le Centre après activation d’un module. |
| Le catalogue et le serveur diffèrent | L’explorateur décrit la référence embarquée. La fenêtre du profil filtre les champs selon la version détectée. |
