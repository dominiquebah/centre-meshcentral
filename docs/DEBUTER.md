# Première utilisation, pas à pas

[English](START.md) · [Accueil](../README.fr.md)

Le Centre est une télécommande pour les réglages de MeshCentral. Vous l’installez sur votre ordinateur. Pour apprendre, vous n’avez besoin ni d’un serveur ni d’un compte. Pour travailler ensuite sur une vraie installation, il faut que MeshCentral soit déjà installé et que vous ayez le droit de l’administrer.

## 1. Ouvrir le programme

Décompressez le fichier ZIP avec « Extraire tout ». Ouvrez le dossier obtenu. Vous devez voir le fichier portable.py. Le programme utilise Python 3.10 ou plus récent et Tk, le composant qui affiche ses fenêtres.

- **Windows** — double-cliquez sur Windows.cmd. Si Python est introuvable, installez Python 3 avec Tcl/Tk, puis recommencez.
- **Mac** — faites un clic droit sur le dossier et ouvrez un terminal à cet emplacement. Tapez `python3 portable.py` puis appuyez sur Entrée.
- **Linux** — ouvrez un terminal dans le dossier et tapez `python3 portable.py`. Si le Centre est déjà dans votre barre de lancement, cliquez sur son icône.

Sur le premier écran, choisissez **English** pour passer à l’anglais ou **Français** pour revenir. Finissez ou annulez les modifications avant le changement. La fenêtre se rouvre. Les autres fenêtres déjà ouvertes gardent leur langue jusqu’à leur réouverture.

## 2. Essayer sans risque

1. Dans **Mes serveurs**, cliquez sur **Démo**. Si vous voyez déjà « Démonstration », vous êtes au bon endroit.
2. Tapez **qualite** dans la recherche. Repérez la ligne sur la qualité d’image.
3. Double-cliquez sur la ligne ou ouvrez le menu à droite. Choisissez une valeur différente. Dans la petite fenêtre, cliquez sur **Valider** si ce bouton apparaît.
4. Cliquez sur **Voir les changements**. Vous voyez l’ancienne et la nouvelle valeur. Aucun serveur n’a été modifié.
5. Fermez le résumé puis cliquez sur **Annuler**. Le compteur doit revenir à zéro.

En cas de doute, restez en démo. Le reste du guide concerne les personnes qui ont déjà un serveur.

## 3. Comprendre les mots de l’écran

| Mot | Ce qu’il désigne |
| --- | --- |
| Serveur | L’ordinateur qui fait fonctionner MeshCentral. |
| Agent | Le programme installé sur un poste à assister. |
| Profil | La fiche de connexion enregistrée sur votre ordinateur. |
| SSH | La connexion sécurisée utilisée pour communiquer avec le serveur. Son alias est un nom court déjà configuré sur votre poste. |
| DNS | Le nom du site, par exemple mesh.example.org, sans https://. |
| Port | Le numéro qui permet de joindre le bon service. Le port du site et celui du service interne peuvent être différents. |
| Domaine | Un espace de votre installation MeshCentral. Laissez ce champ vide pour l’espace principal. |
| Par défaut | Le réglage n’est pas écrit explicitement. MeshCentral choisit la valeur applicable. |

## 4. Brancher votre propre serveur

Demandez à la personne qui gère le serveur son alias SSH, son nom public, les deux ports et le protocole de contrôle. Ne devinez pas ces valeurs. Votre mot de passe du site ne remplace pas un accès SSH.

1. Cliquez sur **Serveurs** puis **Nouveau**. Donnez au profil un nom facile à reconnaître.
2. Complétez **Connexion** puis cliquez sur **Tester**. Ce test ne change aucun réglage.
3. Vérifiez le nom du service et les chemins dans **Service et chemins**. Si la détection échoue, consultez [le dépannage](ARCHITECTURE.md#dépannage).
4. Cliquez sur **Enregistrer et ouvrir**. Cela enregistre votre profil sur le PC.

**Sur un vrai serveur, confirmer avec « Sauvegarder et appliquer » coupe les sessions en cours.** Prévenez les utilisateurs. Relisez le nom du serveur, le domaine et chaque différence avant de confirmer. Une sauvegarde complète est créée sur le serveur avant modification.

## 5. Revenir en arrière

Avant de confirmer, cliquez sur **Annuler**. Après confirmation, ouvrez **Historique**, sélectionnez la copie qui précède le changement et relisez les différences. La restauration concerne les champs gérés par le Centre. La confirmer entraîne un nouveau redémarrage. Si le serveur ne répond plus, demandez à son administrateur de vérifier le service avant de recommencer.

Pour demander de l’aide, ouvrez **Aide et contact**. Décrivez le message affiché et votre système. Gardez vos mots de passe et vos fichiers de configuration privés.
