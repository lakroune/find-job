# Find Job — Bot Discord

Bot Discord en Python qui recherche des offres de stage au Maroc et envoie les nouvelles annonces par message privé.

## Fonctionnalités

- Recherche manuelle avec la commande `/jobs`.
- Recherche automatique toutes les cinq minutes sur un site différent.
- Un seul site est interrogé à chaque cycle afin de limiter les requêtes.
- La rotation commence par Rekrute par défaut. `MONITOR_SOURCE` permet de choisir le premier site.
- Envoi des nouvelles offres en DM.
- Détection des doublons avec `seen_jobs.json`.
- Lecture des fiches individuelles pour récupérer le titre, l'entreprise, la ville et le contrat quand ils sont disponibles.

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
Connecté à Discord en tant que find-job#0115
```

## Recherche manuelle

Dans Discord :

```text
/jobs keyword:Python location:Casablanca contract:stage
```

Les résultats sont envoyés en message privé. Les messages privés doivent être autorisés sur le serveur Discord.

## Surveillance automatique

Toutes les cinq minutes, le bot passe au site suivant et revient au premier après le dernier. Il parcourt jusqu'à huit pages et ouvre jusqu'à 80 fiches non envoyées, selon la pagination disponible. Chaque lien est enregistré après l'envoi du DM. La commande `/jobs` continue de rechercher sur plusieurs sites.

Avec `DEEPSEEK_API_KEY`, chaque DM inclut un résumé court en français, les technologies citées, le contrat, la ville et un point à vérifier. L'e-mail est ajouté uniquement s'il figure dans le texte de l'annonce. Le lien direct est toujours inclus.

Les journaux sont écrits dans `bot.log` et les erreurs dans `bot-error.log`. Ces fichiers ne sont pas suivis par Git.

## Sources et limites

Les sources publiques peuvent modifier leur HTML, limiter les requêtes ou bloquer les robots. Les sites bloqués ou sans fiche lisible ne produisent pas d'alerte ; un lien de recherche n'est pas présenté comme une offre.

LinkedIn est inclus via ses pages d'offres publiques pour le Maroc, sans connexion à un compte. Si LinkedIn bloque ou limite les requêtes, le bot ignore la source pour ce cycle.

## Arrêter le bot

Fermez le processus Python ou arrêtez-le depuis le Gestionnaire des tâches de Windows. Le bot doit être relancé après un redémarrage de l'ordinateur.
