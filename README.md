# Find Job — Bot Discord

Bot Discord en Python qui recherche des offres de stage au Maroc et envoie les nouvelles annonces par message privé.

## Fonctionnalités

- Recherche manuelle avec la commande `/jobs`.
- Recherche automatique toutes les 5 minutes.
- Un seul site est interrogé à chaque cycle afin de limiter les requêtes.
- Rotation entre Rekrute, Emploi.ma, Bayt, EmploiBoost, Dreamjob, MarocAnnonces, Indeed Maroc, ANAPEC et Emploi Public.
- Envoi des nouvelles offres en DM.
- Détection des doublons avec `seen_jobs.json`.
- Fallback vers le lien de recherche public lorsqu'un site bloque la lecture automatique.

## Installation

Prérequis : Python 3.11 ou une version plus récente.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configuration du token Discord

Copiez le fichier d'exemple :

```powershell
Copy-Item .env.example .env
```

Puis ouvrez `.env` et ajoutez votre token :

```env
DISCORD_TOKEN=votre_nouveau_token_discord
```

Ne publiez jamais `.env` ou votre token sur GitHub. Le fichier `.env` est ignoré par Git.

## Lancer le bot

```powershell
& ".\.venv\Scripts\python.exe" bot.py
```

Le bot doit afficher :

```text
Connected as find-job#0115
```

## Recherche manuelle

Dans Discord :

```text
/jobs keyword:Python location:Casablanca contract:stage
```

Les résultats sont envoyés en message privé. Les messages privés doivent être autorisés sur le serveur Discord.

## Surveillance automatique

Le bot recherche des offres `emploi Maroc` toutes les cinq minutes, notamment Stage, PFE, CDI, CDD, travail et poste. À chaque cycle, il sélectionne le site suivant dans la liste et n'envoie que les offres dont le lien n'a pas encore été enregistré.

Les journaux sont écrits dans `bot.log` et les erreurs dans `bot-error.log`. Ces fichiers ne sont pas suivis par Git.

## Sources et limites

Les sources publiques peuvent modifier leur HTML, limiter les requêtes ou bloquer les robots. Dans ce cas, le bot envoie le lien de recherche du site lorsqu'il est disponible.

LinkedIn n'est pas collecté par scraping direct. Une API officielle ou un accès autorisé est nécessaire pour une intégration LinkedIn conforme aux conditions d'utilisation.

## Arrêter le bot

Fermez le processus Python ou arrêtez-le depuis le Gestionnaire des tâches de Windows. Le bot doit être relancé après un redémarrage de l'ordinateur.
