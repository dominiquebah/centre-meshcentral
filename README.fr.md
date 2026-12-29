
**[English](README.md) · [Je débute, ouvrir le guide pas à pas](docs/DEBUTER.md)**

Pour changer de langue, cliquez sur **English** ou **Français** dans la fenêtre principale. Votre choix reste sur ce PC.

<p align="center"><img src="icon.svg" width="86" alt="Logo du Centre de contrôle"></p>

# Centre de contrôle MeshCentral

**Préparez vos changements de configuration, vérifiez le serveur et le domaine concernés et gardez une copie avant chaque redémarrage.**

Application de bureau en français créée par **[Dominique BAH](https://www.dominiquebah.fr/)**, professionnel de la télémaintenance et des réseaux à Bourg-en-Bresse. Projet indépendant sous [licence MIT](LICENCE-FR.md), destiné aux techniciens, aux petites équipes informatiques et aux administrateurs qui hébergent leur propre serveur MeshCentral.

[Essayer la démo](#démarrage) · [Voir la compatibilité](#compatibilité) · [Demander un accompagnement](https://www.dominiquebah.fr/contact.php) · [Documentation technique](docs/ARCHITECTURE.md)

![Démonstration sous Linux, choix des règles de connexion pour un domaine](apercu.png)

## Ce que vous pouvez faire

Imaginez deux installations MeshCentral, une pour les tests et une pour les clients. Vous voulez ajuster la qualité du bureau distant sur la première, sans toucher à la seconde.

1. Ouvrez le profil de test. Chaque fenêtre conserve sa propre cible.
2. Cherchez **qualite**. Le Centre retrouve le libellé « qualité » même sans accent.
3. Vérifiez le nom du serveur, le service détecté et le chemin de configuration. Le récapitulatif distingue les changements communs à tous les domaines de ceux du domaine sélectionné.
4. Confirmez uniquement pendant un créneau de maintenance. Le Centre sauvegarde la configuration, redémarre le service et relit les valeurs. Vous pouvez prévisualiser une ancienne copie depuis **Historique**.

### Un projet à installer ou à reprendre ?

Je suis **Dominique BAH**. Je propose une intervention à distance pour vérifier votre installation, préparer vos profils SSH ou accompagner une première modification avec sauvegarde et contrôle après redémarrage. Je peux aussi former votre équipe à l’utilisation du Centre.

**Le logiciel est libre. Les prestations sont facultatives et sur devis.** Précisez votre système, votre version de MeshCentral et votre objectif. Ne transmettez ni mot de passe, ni clé SSH, ni fichier de configuration.

| Contacter Dominique BAH | Coordonnées professionnelles |
| --- | --- |
| Téléphone | [+33 7 49 02 42 41](tel:+33749024241) · du lundi au samedi, de 9 h à 19 h, heure de Paris |
| WhatsApp | [Écrire à Dominique](https://wa.me/33749024241) |
| Courriel | [dominiquebah@orange.fr](mailto:dominiquebah@orange.fr) |
| Site et devis | [www.dominiquebah.fr](https://www.dominiquebah.fr/) · [Formulaire de contact](https://www.dominiquebah.fr/contact.php) |
| Adresse | Dominique BAH, entreprise individuelle · 55 avenue Jean Jaurès, 01000 Bourg-en-Bresse, France |

[Voir la fiche d’accompagnement dans le logiciel](docs/aide.png) · [Contribuer au projet](CONTRIBUTING.md)

## Catalogue et extensions

**Catalogue et extensions** permet de parcourir le schéma officiel 1.3.3 hors ligne et d’exporter les résultats filtrés en CSV. Il recense 807 propriétés nommées et 59 entrées de structure, dont les éléments de tableaux, les modèles dynamiques et les motifs. Une propriété partagée par plusieurs domaines est décrite une seule fois. Cette vue n’affiche aucune valeur du serveur.

Les cinq extensions intégrées ajoutent 27 champs pour l’apparence, le parc, les performances web, les limites et les sessions. Les formulaires proposent 557 champs de référence : 98 aux libellés français précis (dont 2 en lecture seule) et 459 générés automatiquement depuis le schéma officiel. Les valeurs confidentielles (mots de passe, clés, certificats) sont masquées à la saisie. La mention **Référence** indique une entrée documentaire. **Disponible** désigne une option de module inactive. Les rubriques supplémentaires sont accessibles en faisant défiler la colonne de gauche.

Consultez le [guide des extensions](EXTENSIONS.md) pour essayer le module personnel fourni. Le tableau suivant suppose les cinq extensions intégrées actives et aucune extension personnelle. Le dernier essai sous Docker a porté sur six changements, dont quatre champs des extensions. La totalité des combinaisons possibles n’a pas été testée.

## Compatibilité

| MeshCentral | Champs proposés | Vérifications |
| --- | ---: | --- |
| 1.3.3 | 557 | Serveur réel sous Docker en laboratoire, six changements, redémarrage, relecture et restauration |
| 1.3.2 | 553 | Lecture sur un serveur systemd, écriture simulée |
| 1.3.1 | 550 | Comparaison des schémas |
| 1.3.0 | 541 | Comparaison des schémas |
| 1.2.6 | 534 | Comparaison des schémas |
| 1.2.5 | 526 | Comparaison des schémas |
| 1.2.1 à 1.2.4 | 524 | Comparaison des schémas |
| 1.1.60 et 1.2.0 | 522 | Comparaison des schémas |
| Autres versions | Lecture seule | Interprétation indicative selon le schéma 1.3.3 |

La version de référence est [MeshCentral 1.3.3](https://github.com/MeshCentral-org/MeshCentral/releases/tag/1.3.3). Elle ajoute au catalogue le délai de partage d’écran iOS au niveau du serveur et du domaine, ainsi que la politique des comptes du terminal. Le logiciel ne met jamais MeshCentral à jour. La compatibilité du schéma ne garantit pas le comportement de chaque agent.

## Démarrage

Prérequis du poste : Python 3.10 ou plus récent et Tk. Pour une connexion réelle, installez aussi le client OpenSSH. Après extraction, ouvrez un terminal dans le dossier contenant ce fichier. Sur Linux ou macOS, lancez les commandes suivantes.

```sh
python3 diagnostic.py
python3 portable.py
```

Sous Windows, lancez `Windows.cmd`. Pour vérifier l’environnement, utilisez `py -3 diagnostic.py`. Choisissez **Démo** puis modifiez un champ et cliquez sur **Voir les changements**. Aucune connexion SSH n’est nécessaire pour ce parcours.

<details>
<summary>Voir le gestionnaire de connexions et le catalogue</summary>

![Créer un profil de serveur](docs/connexion.png)

![Explorer les réglages et exporter une sélection](docs/catalogue.png)

</details>

| Poste | Lancement | Validation |
| --- | --- | --- |
| Linux avec GTK 3 | `python3 app.py` | Testé sous Linux |
| Linux avec Tk | `python3 portable.py` | Interface testée sous Linux |
| Windows | `Windows.cmd` ou `py -3 portable.py` | À tester sur Windows |
| macOS | `python3 portable.py` ou `sh macOS.command` | À tester sur macOS |

Sous Debian, les paquets utiles sont `python3-tk`, `openssh-client` et, pour GTK, `python3-gi` et `gir1.2-gtk-3.0`. Sur GNOME, `python3 installer.py` crée le lanceur et l’ajoute au dock. Conservez ensuite le dossier à sa place. Pour la démo GTK hors ligne, lancez `CENTRE_MESH_DEMO=1 python3 app.py`.

## Connecter son premier serveur

1. Préparez un alias OpenSSH fonctionnel et vérifiez la clé d’hôte. L’accès doit fonctionner sans saisie interactive. Ne placez aucune clé ni aucun mot de passe dans le projet.
2. Ouvrez **Serveurs** dans GTK ou lancez l’interface portable. Nommez le profil, renseignez l’alias SSH et le nom DNS public sans préfixe. Indiquez le port HTTPS public et le protocole du contrôle local.
3. Pour systemd, saisissez le port interne sur l’hôte. Pour Docker, saisissez le port **dans le conteneur**. Le contrôle utilise le port publié sur la boucle locale IPv4, même si Docker le réattribue. En HTTPS, le certificat doit être valide pour le nom public.
4. Cliquez sur **Tester**. La détection cherche un service ou un conteneur actif dont le nom contient meshcentral. En cas d’ambiguïté, choisissez le mode et la cible. Vérifiez les chemins proposés. Laissez le domaine vide pour le domaine principal.
5. Cliquez sur **Enregistrer et ouvrir**. Ouvrez un autre profil pour administrer plusieurs serveurs dans des fenêtres séparées. Les profils résident dans `~/.config/centre-mesh/` sur le poste. Le fichier `server.example.json` illustre les champs.

### Serveur requis

Hôte Linux avec Python 3, curl, systemd ou Docker, port local accessible et fichier JSON standard contenant les objets settings et domains. Pour Docker, montez le dossier de données entier en écriture. Le chemin de config.json se trouve sur l’hôte et celui de package.json dans le conteneur. Les montages du seul fichier config.json et les images qui régénèrent le fichier au démarrage ne sont pas pris en charge.

Le compte SSH doit pouvoir lire les fichiers, créer des copies privées, préserver propriétaire et groupe, remplacer le JSON et redémarrer la cible. Le dossier des sauvegardes par défaut est un sous-dossier de `/var/backups/centre-mesh` propre au chemin du fichier. Utilisez un dossier distinct et privé par installation. Le code envoyé par SSH s’exécute avec les permissions du compte. Relisez-le avant de lui accorder un accès privilégié.

## Utilisation

Sur Linux avec GTK, cliquez sur **‹** près du nom MeshCentral pour replier la colonne de gauche. **☰ Menu** la rouvre. Dans une petite fenêtre, choisissez une rubrique ou appuyez sur **Échap** pour retrouver le formulaire. Vous pouvez redimensionner la fenêtre sans perdre vos saisies. Dans la version portable, utilisez les barres de défilement pour atteindre les boutons si le bureau est trop petit.

1. Vérifiez le nom du serveur en haut. Recherchez un paramètre ou choisissez une rubrique. « Par défaut » signifie que la clé est absente. La petite ligne indique sa portée et, si disponible, la valeur du schéma.
2. Ajustez les champs. Effacer un champ texte ou numérique retire la valeur explicite. « Annuler » abandonne toutes les modifications locales.
3. « Vérifier et appliquer » affiche les différences, le service détecté, le chemin du fichier et le nombre de modifications communes à tous les domaines. Après redémarrage, le Centre compare les valeurs relues aux changements demandés. Si un autre processus réécrit le fichier pendant un échec, il préserve cette intervention et signale le conflit. Confirmer provoque une sauvegarde de la configuration et un redémarrage qui interrompt les sessions. Prévoyez une fenêtre de maintenance.
4. « Historique » propose les vingt dernières copies. La prévisualisation recharge seulement les paramètres gérés et autorisés. Vérifiez les différences avant de confirmer. Les copies complètes restent privées sur le serveur sans purge automatique.

Les paramètres s’appliquent au serveur ou au domaine sélectionné. « Postes et groupes » ouvre la console officielle. Les règles individuelles peuvent compléter celles du domaine. Les agents existants ne sont pas réinstallés. Le nom du service et le dossier d’installation restent en lecture seule. Les demandes d’accord, les notifications et les accords automatiques sont modifiables librement. Aucun masquage d’adresse IP : l’anonymat réseau se règle côté agent, pas ici. Le catalogue couvre l’ensemble des réglages scalaires simples. Les structures non linéaires (tableaux, objets libres, clés dynamiques) restent accessibles dans la console web officielle.

## Mises à jour

Le bouton **Mises à jour** se trouve dans la colonne de gauche de GTK et dans le gestionnaire de serveurs Tk. Il ouvre le même outil sur chaque plateforme.

1. Cliquez sur **Rechercher les mises à jour**. Le logiciel vérifie les publications stables de MeshCentral, récupère le schéma officiel et compare les champs serveur et domaine à la version de référence livrée.
2. Consultez les ajouts, suppressions et modifications. **Activer le catalogue** ajoute la prise en charge locale d’une version plus récente pour les seuls champs déjà connus et inchangés. Les nouvelles options nécessitent un examen et une mise à jour des formulaires. Une comparaison de schémas ne remplace pas un essai sur une installation de test.
3. Actualisez chaque fenêtre de serveur. Une version inconnue reste en lecture seule tant que son catalogue n’est pas activé. Aucun redémarrage du serveur ni changement de configuration n’est nécessaire pour actualiser le catalogue.
4. **Restaurer le précédent** échange la sélection de catalogues avec sa sauvegarde. Les copies sont locales dans `~/.config/centre-mesh/updates/`. Cette action ne modifie ni le logiciel installé ni les sauvegardes du serveur.

### Confidentialité et fonctionnement hors ligne

Avec un profil configuré, la vérification des versions est active par défaut au démarrage, avec un cache de 24 heures. Décochez cette option pour limiter les appels aux seules recherches manuelles. Les demandes HTTPS de version vont à api.github.com et le schéma à raw.githubusercontent.com. Aucun profil SSH, nom de serveur administré ou contenu de configuration MeshCentral ne leur est transmis. En cas de panne réseau, les catalogues locaux restent disponibles.

### Publications de l’application

La version de cette distribution est **2.0.2**. Renseignez l’URL publique du dépôt GitHub dans **Mises à jour** et enregistrez-la. Le bouton **Voir la version GitHub** ouvre la dernière publication stable. Téléchargez et vérifiez la distribution, conservez l’ancienne et installez la nouvelle dans un dossier séparé. Les profils sont conservés dans le dossier utilisateur. Le programme ne télécharge et n’exécute aucun nouveau code automatiquement.

Pour distribuer le logiciel, indiquez `propriétaire/dépôt` dans le champ `repository` de `release.json` avant de créer l’archive. Actualisez le champ `version` à chaque publication et créez une GitHub Release stable portant le tag correspondant, par exemple `v2.0.0`. Un dépôt sans publication stable ne suffit pas pour le contrôle de version. Le dépôt de l’application est facultatif pour suivre MeshCentral.

## Architecture et tests

Consultez le [guide du code source](docs/ARCHITECTURE.md), le [guide des extensions](EXTENSIONS.md) et le [rapport de vérification](docs/VERIFICATIONS.md).

- portable.py fournit le gestionnaire de profils et le client Tk. client.py centralise le transport et la validation. discovery.py identifie la cible distante.
- updates.py compare les schémas et conserve les versions activées. update_window.py fournit l’interface de mise à jour.
- catalogue.py compare les schémas publics et reconstruit versions.json sur demande. Vérifiez les changements avant d’ajouter une version. Aucun téléchargement de schéma au démarrage.
- app.py construit les formulaires GTK, compare les valeurs et communique par SSH dans un fil séparé.
- fields.py associe les libellés français aux types du schéma. Pour ajouter un champ, vérifiez sa portée et sa validation puis ajoutez un cas de test.
- remote.py est exécuté en mémoire. Il vérifie l’empreinte du fichier, conserve les autres clés et remplace le JSON de façon atomique. Si le redémarrage échoue, il tente de restaurer la copie précédente. Une panne SSH impose de vérifier l’état avant de réessayer. Le contrôle HTTP ne garantit pas la reconnexion de chaque agent.
- tests.py simule le service dans un dossier temporaire. capture.py produit l’image du mode démo.

```sh
python3 -m unittest discover
xvfb-run -a /usr/bin/python3 tests.py
GDK_BACKEND=x11 xvfb-run -a /usr/bin/python3 test_interfaces.py
```

## 📖 Le livre — « MeshCentral en situations »

Un livre gratuit de **Dominique BAH** : un guide des **pré-paramétrages** du
Centre de contrôle, organisé par situations réelles — récupérer un portable
volé, assister une personne à mobilité réduite, protéger les sources d'un
journaliste. Écrit pour les non-informaticiens.

- 📥 [Télécharger le livre (PDF, anglais)](https://github.com/dominiquebah/centre-meshcentral/raw/main/livre/Centre-MeshCentral-Book.pdf)
- 📥 [Télécharger le livre (PDF, français)](https://github.com/dominiquebah/centre-meshcentral/raw/main/livre/Centre-MeshCentral-Livre.pdf)

## Licences

Le code original et sa documentation sont sous [licence MIT en français](LICENCE-FR.md). Le [texte original en anglais](LICENSE) fait foi. © 2026 Dominique BAH.

Le [schéma MeshCentral 1.3.3](https://github.com/MeshCentral-org/MeshCentral/blob/1.3.3/meshcentral-config-schema.json) est fourni sous [licence Apache 2.0](LICENSE-MeshCentral).
