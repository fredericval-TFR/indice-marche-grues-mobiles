# Indice des grues mobiles d'occasion en Europe

Site web qui calcule chaque semaine un indice des prix des grues mobiles d'occasion de 40 à 650 t (Liebherr, Grove, Tadano), à partir des annonces Mascus. La base 100 correspond au 10/12/2026.

Une fois installé, tout fonctionne seul. Chaque lundi matin, GitHub relève les annonces, recalcule l'indice et met le site à jour. Ni votre ordinateur ni Claude ne sont nécessaires.

---

## Installation (une seule fois, environ 15 minutes)

### 1. Créer un compte GitHub
Allez sur https://github.com/signup et créez un compte gratuit. Votre nom d'utilisateur apparaîtra dans l'adresse du site.

### 2. Créer le dépôt
1. Une fois connecté, cliquez sur **+** en haut à droite, puis **New repository**.
2. **Repository name** : `indice-grues`.
3. Choisissez **Public**. GitHub Pages est gratuit pour un dépôt public. En privé, il faut un abonnement payant.
4. Ne cochez rien d'autre, puis cliquez sur **Create repository**.

### 3. Déposer les fichiers
1. Sur la page du dépôt vide, cliquez sur le lien **uploading an existing file**.
2. Décompressez le fichier `indice-grues.zip` sur votre ordinateur.
3. Ouvrez le dossier `indice-grues` et sélectionnez **tout son contenu** : les dossiers `data`, `docs`, `.github` et les fichiers `releve.py`, `template.html`, `LISEZMOI.md`. Glissez le tout dans la page GitHub.
   - Le dossier `.github` est caché par défaut. Sur Mac, appuyez sur **Cmd + Maj + .** pour l'afficher. Sur Windows, cochez **Affichage → Éléments masqués**.
   - Si le glisser-déposer refuse le dossier `.github`, voir l'encadré ci-dessous.
4. Cliquez sur **Commit changes**.

> **Si le dossier `.github` n'est pas passé :** dans le dépôt, cliquez sur **Add file → Create new file**. Dans le nom, tapez exactement `.github/workflows/releve.yml`. Collez dans la page le contenu du fichier `copie-du-workflow-releve.yml.txt` (fourni dans le zip, à la racine), puis cliquez sur **Commit changes**.

### 4. Autoriser la mise à jour automatique
1. Dans le dépôt, allez dans **Settings → Actions → General**.
2. Tout en bas, sous **Workflow permissions**, choisissez **Read and write permissions**.
3. Cliquez sur **Save**.

### 5. Mettre le site en ligne
1. Allez dans **Settings → Pages**.
2. Sous **Branch**, choisissez **main**, puis le dossier **/docs**.
3. Cliquez sur **Save**.
4. Après une à deux minutes, l'adresse du site s'affiche en haut de cette page, sous la forme `https://VOTRE-NOM.github.io/indice-grues/`. C'est le lien à partager.

### 6. Faire un premier relevé pour tester
1. Allez dans l'onglet **Actions**. Si GitHub le demande, cliquez sur le bouton qui active les workflows.
2. Cliquez sur **Relevé de l'indice des grues** dans la liste de gauche.
3. Cliquez sur **Run workflow**, puis à nouveau sur **Run workflow**.
4. Après 2 à 3 minutes, une coche verte doit apparaître. Cliquez sur la ligne pour voir le résumé : indice, nombre d'annonces, ventes probables.
5. Une minute plus tard, le site affiche le nouveau relevé.

---

## Utilisation au quotidien

- **Mise à jour automatique** : chaque lundi à 7 h 47 (heure de Paris en hiver, 8 h 47 en été). GitHub peut avoir quelques minutes de retard.
- **Mise à jour à la demande** : sur le site, le bouton **Lancer une mise à jour** ouvre la page GitHub du relevé. Cliquez sur **Run workflow**. Seul le propriétaire du dépôt peut le faire. Vos visiteurs voient le bouton, mais il est sans effet pour eux.
- **En cas de problème** : si un relevé échoue, GitHub vous envoie un e-mail. Les données ne sont jamais modifiées par un relevé raté.
- **Veille concurrentielle** : elle ne se remplit pas toute seule, car il faut lire la presse. Pour ajouter une ligne, ouvrez `veille_concurrence.csv` sur GitHub, cliquez sur le crayon et ajoutez une ligne au format `date;acteur;type;résumé;lien`. Validez avec **Commit changes**. Le site en tiendra compte au relevé suivant. Vous pouvez aussi demander à Claude de vous préparer ces lignes.

## Ce qu'il faut savoir

- **Mascus peut bloquer la collecte.** Le site peut refuser les relevés venant des serveurs de GitHub. Le premier lancement (étape 6) le dira tout de suite. Si c'est le cas, le relevé échoue proprement et rien n'est abîmé. Il faudra alors une autre solution : un petit serveur, ou un accès officiel aux données de Mascus.
- **Conditions d'utilisation de Mascus.** Elles encadrent la réutilisation des annonces. Avant de diffuser le site publiquement ou de l'utiliser commercialement, demandez son accord à Mascus.
- **Le site est public.** Avec un dépôt public, n'importe qui peut voir le site et les fichiers de données. Le site ne contient que des informations déjà publiques sur Mascus.
- **Méthode de calcul** : détaillée en bas du site, dans « Comment l'indice est calculé ».

## Contenu du dépôt

| Fichier | Rôle |
|---|---|
| `releve.py` | Relève Mascus, calcule l'indice, met à jour `data/` et régénère le site |
| `template.html` | Mise en page du site |
| fichiers `.csv` et `modele_reference.json` | Historique de l'indice, annonces, offre par segment, pays, vendeurs, veille, modèle de référence |
| `docs/index.html` | Le site publié par GitHub Pages (régénéré à chaque relevé) |
| `.github/workflows/releve.yml` | La planification : chaque lundi, plus le bouton « Run workflow » |
