# Lac de Verre

Thème sombre pour **Fichiers** dans Nextcloud. La palette Nuit associe du verre fumé, un fond bleu lac, des sélections bleu glacier et des dossiers pixel art ambrés. Les pictogrammes sont dessinés sur une grille de 16 × 16 pixels.

## Installation

Prérequis : Python 3.8+ sur la machine qui lance le script, accès à la commande `occ` et disponibilité de l’app [Custom CSS](https://apps.nextcloud.com/apps/theming_customcss) pour la version de Nextcloud installée. Le CSS cible les composants de **Nextcloud 33**.

Depuis le répertoire du dépôt cloné, lance la commande adaptée à ton installation.

| Installation Nextcloud | Commande |
| --- | --- |
| Docker | `./install.py --docker nextcloud` |
| Docker Compose | `./install.py --compose nextcloud` |
| Installation sur le serveur | `./install.py --path /var/www/nextcloud` |
| Snap ou autre commande `occ` | `./install.py --occ 'sudo nextcloud.occ'` |

Remplace `nextcloud` par le nom de ton conteneur ou service. Pour Compose, lance le script depuis le répertoire de ton projet Compose en donnant le chemin vers le script. `--user` permet de choisir un autre compte que `www-data` pour Docker, Compose et l’installation sur le serveur.

L’installateur active ou installe Custom CSS si nécessaire et ajoute Lac de Verre dans un bloc dédié. Il conserve les règles CSS existantes autour de ce bloc. Recharge **Fichiers** après l’installation. Le thème s’applique à l’ensemble des utilisateurs auxquels Custom CSS est disponible.

## Mise à jour et retrait

Après un `git pull`, relance la même commande pour mettre à jour le bloc. Pour le retirer, ajoute `uninstall` à la commande, par exemple :

```sh
./install.py uninstall --docker nextcloud
```

Custom CSS reste disponible pour les autres règles personnalisées. Évite de modifier ces règles depuis l’interface d’administration pendant que le script s’exécute.

## Périmètre

Cette première version applique la palette Nuit à Fichiers et à ses menus, y compris pour les utilisateurs qui ont choisi l’apparence claire standard. Les modes à contraste élevé conservent l’apparence native. La navigation et les menus utilisent des surfaces opaques quand le navigateur signale une préférence pour une transparence réduite ou ne prend pas en charge le flou.

Les icônes pixel art remplacent les pictogrammes de base des dossiers et des fichiers sans miniature. Les aperçus et les marqueurs de partage restent gérés par Nextcloud.
