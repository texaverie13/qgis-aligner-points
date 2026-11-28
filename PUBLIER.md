# Publier « Aligner les points superposés » — étapes

## 0. L'essayer d'abord (indispensable)
L'extension n'a pas encore tourné dans QGIS. Installe `aligner_points.zip`
(Extensions ▸ Installer depuis un ZIP), lance l'outil sur une vraie couche de
points superposés, en catégories, à deux échelles. Corrige avant de publier :
une première version cassée sur le dépôt officiel se voit longtemps.

## 1. GitHub
1. Sur github.com, compte texaverie13 : **New repository**, nom exact
   `qgis-aligner-points` (c'est celui inscrit dans metadata.txt), public, sans
   README (il est fourni).
2. Dépose le contenu de ce dossier (`depot-github-aligner-points/`) : soit
   « uploading an existing file » en glissant les fichiers et le dossier
   `aligner_points/`, soit en ligne de commande :
       cd depot-github-aligner-points
       git init && git add . && git commit -m "Version 1.0.0"
       git branch -M main
       git remote add origin https://github.com/texaverie13/qgis-aligner-points.git
       git push -u origin main
3. Onglet **Issues** : vérifier qu'il est activé (c'est le « tracker » de la fiche).

## 2. plugins.qgis.org
1. Se connecter avec le compte OSGeo (le même que pour « Liste d'espèces »).
2. https://plugins.qgis.org/plugins/add/ → téléverser **aligner_points.zip**
   (celui du dossier PLUGIN_QGIS, pas un zip refait à la main : il ne doit
   contenir ni __pycache__ ni .DS_Store).
3. La fiche se remplit depuis metadata.txt (description et about en anglais).
4. Attendre l'approbation (quelques jours). L'adresse sera alors
   https://plugins.qgis.org/plugins/aligner_points/ — c'est celle du bouton
   de la page du site.

## 3. Le site
Coller `bloc-plugins-qgis.html` (FR) et `bloc-plugins-qgis_EN.html` (EN) dans
le module Code de la page « Plugin QGIS ». Tant que la fiche n'est pas
approuvée, le bouton « Télécharger sur QGIS.org » d'Aligner les points mène à
une page vide : ne publier la page qu'après l'approbation, ou laisser
provisoirement le lien GitHub.
