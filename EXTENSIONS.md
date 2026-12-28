# Créer et maintenir une extension

[English](EXTENSIONS.en.md) · [Premiers pas](docs/DEBUTER.md)

Une extension ajoute une rubrique, comme une page supplémentaire dans un classeur. Cette étape est facultative. Pour commencer, suivez seulement le premier essai. La suite concerne les personnes qui créent leurs propres rubriques.


Une extension est un fichier JSON indépendant qui ajoute une rubrique aux deux interfaces. Aucun script externe n’est exécuté. Les formulaires réutilisent les contrôles, la comparaison, les sauvegardes et la confirmation du Centre. Un module ne reçoit ni mot de passe ni accès SSH.

## Premier essai sans serveur

1. Dans **Catalogue et extensions**, ouvrez **Extensions** puis **Ouvrir mon dossier**.
2. Copiez le fichier [exemple-session.json](exemple-session.json) dans ce dossier. Le dossier personnel est `~/.config/centre-mesh/extensions/`.
3. Cliquez sur **Actualiser**, sélectionnez **Session web** et cliquez sur **Activer / désactiver**. Une erreur de format ou de conflit apparaît sous le tableau.
4. Fermez et relancez le Centre. La démonstration GTK se lance avec `CENTRE_MESH_DEMO=1 python3 app.py`. Dans le client Tk, choisissez **Démo**.
5. Ouvrez **Session web**, saisissez une durée, observez le compteur puis cliquez sur **Annuler**. Aucun envoi en démo.
6. Pour retirer la rubrique, désactivez-la et relancez l’application. Les valeurs du serveur restent intactes.

## Format de l’API 1

| Attribut | Règle |
| --- | --- |
| api | Entier 1 |
| id | Identifiant stable de 1 à 41 caractères, commençant par une lettre minuscule, suivi de minuscules, chiffres ou tirets |
| title | Titre unique de 28 caractères au maximum |
| help | Explication de 1 à 400 caractères |
| fields | Liste non vide de clés distinctes du répertoire des options prises en charge |

Utilisez un fichier UTF-8 de 32 Kio au maximum. Les liens symboliques et les propriétés supplémentaires sont rejetés. Les modules intégrés sont prioritaires. Pour réorganiser leurs champs, désactivez auparavant les modules concernés. Les choix sont conservés dans `~/.config/centre-mesh/modules.json`. Les fichiers personnels sont désactivés à leur première découverte. Un champ marqué **Référence** est consultable dans le catalogue et ne constitue pas un contrôle éditable.

## Répartition du code

| Opération | Sous-routine |
| --- | --- |
| Vérifier le format et isoler les erreurs | `modules.parse`, `modules.discover` |
| Consulter une fiche et son type officiel | `modules.metadata` |
| Mémoriser l’activation locale | `modules.toggle`, `modules.preferences` |
| Construire les contrôles et les choix | `fields.py`, `app.Window`, `portable.Console` |
| Vérifier les valeurs du formulaire | `client.check` |
| Parcourir le schéma et produire le CSV | `explorer.inventory`, `explorer.rows`, `explorer.export` |
| Comparer les publications | `updates.analyse`, `updates.catalog` |

Les préfixes s et d représentent le serveur et le domaine sélectionné. Les modules de cette version gèrent des booléens et des entiers examinés, avec des listes de choix pour certains entiers. Le code disponible dans un manifeste reste limité au répertoire ci-dessous.

## Options des modules

- `d.siteStyle` — Style de la page de connexion

- `d.nightMode` — Mode clair ou sombre

- `d.showModernUIToggle` — Laisser choisir entre interface moderne et classique

- `d.scrollToTop` — Bouton de retour en haut de page

- `d.mobileSite` — Site adapté aux mobiles

- `d.welcomePictureFullScreen` — Image de bienvenue en plein écran

- `s.nice404` — Page personnalisée pour les adresses introuvables

- `d.maxDeviceView` — Nombre maximal de postes affichés

- `d.deviceSearchBarServerAndClientName` — Rechercher par nom affiché et nom système

- `d.deviceSearchBarGroupName` — Inclure le groupe dans la recherche

- `d.showNotesPanel` — Afficher les notes du poste

- `d.collapseGroups` — Replier les groupes à l’ouverture

- `s.browserPing` — Vérifier la réponse du navigateur (secondes)

- `s.browserPong` — Envoyer un signal au navigateur (secondes)

- `s.compression` — Compresser les pages HTTP avec GZIP

- `s.allowHighQualityDesktop` — Autoriser une qualité d’image supérieure à 60 %

- `s.desktopMultiplex` — Partager un flux de bureau entre plusieurs navigateurs

- `d.minify` — Réduire la taille des pages web

- `d.userQuota` — Espace par utilisateur (Ko)

- `d.meshQuota` — Espace par groupe (Ko)

- `d.limits.MaxDevices` — Nombre maximal de postes

- `d.limits.MaxUserAccounts` — Nombre maximal de comptes

- `d.limits.MaxUserSessions` — Sessions utilisateur simultanées

- `d.limits.MaxAgentSessions` — Connexions d’agents simultanées

- `d.limits.MaxSingleUserSessions` — Sessions simultanées par utilisateur

- `d.userSessionIdleTimeout` — Inactivité avant déconnexion (minutes)

- `d.logoutOnIdleSessionTimeout` — Fermer la session à l’expiration du délai

- `s.sessionTime` — Durée du cookie de session (minutes)
