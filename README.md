# costadoat.fr — Django REST + React

Refonte du site `django_education` : **front React (Vite)**, **API REST homogène** (`/api/v1/`),
logique métier et tables de base de données conservées.

```
backend/    Django 5.2 + DRF  (config/, api/, django_education/, django_quiz/ ; django_questionnaire/ ne garde que sa migration de suppression)
frontend/   React 18 + Vite + React Router + Bootstrap 5 + Recharts
```

## ⚠️ À faire en premier : régénérer vos secrets

L'archive d'origine contenait en clair, dans `settings.py` / `local_settings.py~`, **le mot de passe de la base,
le mot de passe SMTP et la `SECRET_KEY`**. Considérez-les comme compromis : changez-les (et purgez l'historique Git
si le dépôt a été publié). Ils sont désormais lus dans l'environnement (`backend/.env.example`).

## Démarrage en développement

```bash
# Backend
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=1            # SQLite locale par défaut, e-mails dans la console
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver       # http://127.0.0.1:8000

# Frontend (autre terminal)
cd frontend
npm install
npm run dev                      # http://localhost:5173 (proxy vers Django : cookies/CSRF identiques à la prod)
```

Tests : `python manage.py test api` (71 tests) et `npm test` (calculs des TP).

## Mise en production

```bash
cd frontend && npm ci && npm run build          # -> frontend/dist
cd ../backend && cp .env.example .env           # puis renseigner TOUTES les variables, et l'exporter
python manage.py collectstatic --noinput
gunicorn config.wsgi
```
* Django sert l'application React (toute URL hors `/api`, `/admin`, `/static`, `/media`, `/legacy`) et les fichiers
  statiques via WhiteNoise. **`/media/` (fichiers téléversés) doit être servi par nginx/Apache** (`DJANGO_MEDIA_ROOT`).
* Derrière un proxy HTTPS : `DJANGO_BEHIND_PROXY=1` et en-tête `X-Forwarded-Proto`.
* Les PDF des fiches de synthèse exigent `pdflatex` sur le serveur.

## Groupes et import des élèves

`Admin-tools › Importer élèves et groupes` (menu enseignant) lit le CSV `Id;Nom;Prénom;Mail;Groupe;Classe;IdGroupe`
(séparateur « ; », colonnes lues par leur nom, UTF-8 ou Windows-1252) et fonctionne en deux temps : **aperçu**
(rien n'est enregistré) puis **confirmation**.

* `Id` → `Etudiant.id_externe` ; l'élève est retrouvé par cet `Id`, sinon par son **e-mail** (identifiant de connexion).
  Un conflit (Id et e-mail de deux élèves différents) est signalé et la ligne ignorée.
* `IdGroupe` identifie de façon stable une composition de groupe ; `Groupe` n'est que la lettre (mise à jour si elle change).
  Quand une composition change, créez un **nouvel IdGroupe** : l'élève conserve ses anciens groupes, et son **groupe actuel est
  le plus récent** (`date`). La date d'un nouveau groupe est la « date d'effet » saisie à l'import.
* Jamais de suppression d'élève ni de changement de mot de passe d'un compte existant ; les nouveaux comptes reçoivent un
  mot de passe aléatoire, affiché **une seule fois** (téléchargeable en CSV).
* Les groupes sont aussi éditables dans l'administration Django.

## Comptes rendus de TP (PDF)

Un groupe dépose **un PDF par ilot** (TP + système) depuis « Mes comptes rendus de TP ». Règles appliquées par le serveur :

* Seul le **groupe actuel** d'un élève peut déposer ; les membres de n'importe quel groupe historique gardent la main sur *leurs* CR.
* Les CR des **autres groupes** sont masqués (fichier, liste, existence) jusqu'au **lundi suivant leur création**. Seule la date de
  création compte : modifier ou corriger un CR ne le masque pas à nouveau. Réservé aux utilisateurs connectés ; les enseignants voient tout.
  Ils apparaissent sur la page du système concerné.
* Le groupe peut remplacer ou supprimer son PDF **tant qu'il n'est pas verrouillé**. Une note ou un commentaire le verrouille
  automatiquement ; seul un enseignant peut le déverrouiller (et supprimer un CR verrouillé).
* Correction (`/corrections`) : PDF à gauche ; à droite note **sur 20 par groupe**, commentaire global, nom du dernier enseignant
  ayant modifié la correction. Note et commentaire ne sont visibles que du groupe concerné. Une case « prévenir le groupe » envoie un
  e-mail individuel à chaque membre (sans la note). Une panne SMTP n'empêche jamais d'enregistrer la correction.
* Fichiers : PDF uniquement (signature `%PDF-` vérifiée), 20 Mo max., renommés, stockés **hors de `MEDIA_ROOT`**
  (`DJANGO_PRIVATE_ROOT`) et **jamais servis sans passer par Django**.

### nginx (envoi des PDF) — non testé ici

Avec `CR_XACCEL=1`, Django contrôle l'accès puis répond `X-Accel-Redirect` ; nginx envoie le fichier :

```nginx
client_max_body_size 25m;                       # un peu plus que CR_MAX_MEGABYTES

location /protected-cr/ {                       # interne : inaccessible directement par URL
    internal;
    alias /srv/costadoat/private/comptes_rendus/;   # = DJANGO_PRIVATE_ROOT/comptes_rendus/
    add_header X-Frame-Options SAMEORIGIN;
}
location /media/  { alias /srv/costadoat/media/; }
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```
Vérifiez ensuite qu'un PDF n'est pas joignable directement (`/protected-cr/…` → 404) ni sans être connecté (→ 401).
Sans nginx, laissez `CR_XACCEL=0` : Django envoie lui-même les fichiers.

### Récapitulatif du vendredi 14 h (cron)

```cron
CRON_TZ=Europe/Paris
0 14 * * 5  cd /srv/costadoat/backend && set -a && . ./.env && set +a && .venv/bin/python manage.py envoyer_recap_cr
```
Un seul mail par enseignant : les CR **créés ou dont le fichier a été modifié** depuis le dernier envoi réussi (une simple
correction n'est pas signalée). Rien n'est envoyé s'il n'y a rien de neuf. Si la Raspberry était éteinte ou si le SMTP a échoué,
l'envoi suivant rattrape tout (l'envoi n'est mémorisé qu'après succès ; code de sortie ≠ 0 en cas d'échec).
Essai sans envoi : `python manage.py envoyer_recap_cr --dry-run`. Réglez l'heure du Raspberry : `sudo timedatectl set-timezone Europe/Paris`.

### Sauvegardes

Sauvegardez **la base ET `DJANGO_PRIVATE_ROOT`** (les PDF), de préférence vers un autre support que le NVMe.
Avec Gunicorn, prévoyez `--timeout 120` (la création de nombreux comptes calcule un hachage par élève).

## Classement des DS

Dans « Résultats › DS », chaque élève voit **son rang et la moyenne de la classe** (ex æquo = même rang). L'API ne renvoie que ces
agrégats : jamais les notes ni le rang des autres, et rien du tout pour les enseignants. Un DS sans paramétrage (coefficients,
parties) est exclu du classement.

## Migrer une base existante

L'archive ne contenait **aucune migration** pour `django_education` ni `django_questionnaire`. Elles ont été générées
depuis les modèles d'origine (noms de tables conservés). Sur une base déjà en production :

1. **Sauvegardez la base**, et essayez d'abord sur une copie.
2. `python manage.py migrate --fake-initial` — marque les migrations initiales comme appliquées sans toucher aux tables, puis applique les suivantes :
   * `django_education.0002` : **ajouts** (`Etudiant.id_externe`, groupes, comptes rendus, suivi des envois) ;
   * `django_questionnaire.0002` : ⚠️ **supprime définitivement** les tables des questionnaires de TP (sauvegarde obligatoire).
     Les images téléversées par les élèves restent sur le disque (supprimez-les à la main si besoin).
3. Vérifiez que `python manage.py makemigrations --check` ne propose rien.

`MEDIA_URL`/`MEDIA_ROOT` n'étaient pas définis : les fichiers téléversés étaient écrits relativement au dossier
de lancement. Déplacez-les sous `DJANGO_MEDIA_ROOT` en gardant leurs sous-dossiers (`uploads/…`, `systemes/…`).
Les anciennes URLs `/uploads/…` redirigent vers `/media/uploads/…`.

## API `/api/v1/`

Conventions : ressources au pluriel en kebab-case · identifiants = clé primaire · JSON en snake_case · listes sans
pagination · erreurs toujours `{"error": {"code", "message", "details"}}` · session Django + en-tête `X-CSRFToken`
(`GET auth/csrf/`) · 401 si non connecté, 403 si interdit. **Tout est privé par défaut** : les routes publiques
déclarent explicitement `AllowAny`.

| Domaine | Routes | Accès |
|---|---|---|
| Auth | `auth/csrf/` `auth/login/` `auth/logout/` `auth/me/` `auth/password-change/` `config/` | public / connecté |
| Catalogue | `sequences/` `sequences/{id}/` `sequences/{id}/videos/` `ressources/{id}/videos/` `informatique/` `familles-competences/[{id}/]` `competences/{id}/` `systemes/[{id}/]` `types-fichiers/` `ds/` `progression/` | public |
| Élèves | `etudiants/` (prof) · `etudiants/{id}/resultats/{general,competences,ds}/` · `etudiants/{id}/autoevaluation/[{competence_id}/]` · `etudiants/{id}/suivi/` (prof) | l'élève concerné ou un prof |
| Fiches | `fiches/` `fiches/suivi/` (prof) `fiches/{id}/[reponses/\|pdf/]?etudiant=` | connecté |
| Quiz | `quiz/` `quiz/categories/` `quiz/{url}/` `quiz/{url}/sitting/` `quiz/{url}/answer/` `quiz/progress/` `quiz/results/[me/]` `quiz/marking/[{id}/]` | public (passage) / connecté / prof |
| Comptes rendus | `comptes-rendus/mes/` `comptes-rendus/` (POST élève, GET prof) `comptes-rendus/{id}/[fichier/\|correction/\|verrou/]` `systemes/{id}/comptes-rendus/` | connectés (règles ci-dessous) |
| Outils | `contact/` `admin-tools/import-eleves/` (aperçu avec `apercu=1`) | public (limité à 5/min) / prof |

Les URLs du site restent celles de l'ancien (`/si/3`, `/systeme/12`, `/competence/2/7`, `/q/<slug>`…), donc liens et
`sitemap.xml` continuent de fonctionner. Le lecteur SysML (application ExtJS) reste rendu par Django
(`/legacy/systeme/{id}/sysml`) et s'affiche dans React via une `<iframe>`.

## Bugs corrigés

**Bloquants**
* `manage.py check`/`migrate` plantaient sur une base vide : `filters.py` et `views.py` interrogeaient la base **à
  l'import** ; `gunicorn` figurait dans `INSTALLED_APPS` ; aucune migration.
* `STATIC_ROOT = os.path.join(BASE_DIR, '/static')` (chemin absolu), en-tête proxy `X-Forwarded-Protocol` erroné,
  cookies « secure » forcés même en HTTP local, `MEDIA_ROOT` absent.
* La page « résultats des quiz » levait une `FieldError` (`select_related('progress')` sur un modèle sans cette relation).
* `render(request, '/index')` (gabarit inexistant) à la place d'un 403/redirection.

**Sécurité**
* `upload_eleves` n'exigeait **aucune authentification** et créait des comptes avec des mots de passe **dérivés du nom** →
  réservé aux enseignants, mots de passe aléatoires affichés une seule fois.
* `autoevaluationsave` (CSRF désactivé, sans authentification) permettait d'écrire dans l'auto-évaluation de n'importe quel élève.
* La fiche de suivi (notes des enseignantes sur les élèves) était lisible et modifiable par **tout élève connecté**.
* Le corrigé des fiches de synthèse n'est plus envoyé aux élèves.
* Quiz : une réponse appartenant à une autre question était acceptée ; réponse inexistante = erreur 500.
* Formulaire de contact : l'expéditeur saisi servait d'adresse `From` (rejet SPF/DKIM, usurpation) → `Reply-To` ;
  limitation 5/min ; pot de miel ; reCAPTCHA optionnel. Connexion limitée à 10/min.
* Endpoints de calcul `@csrf_exempt` supprimés (calculs faits dans le navigateur).

**Fonctionnel**
* Le lecteur SysML et l'affichage des PDF dans une page auraient été **bloqués par le navigateur** : Django envoyait `X-Frame-Options: DENY` même pour la même origine → `SAMEORIGIN`.
* Les images d'illustration étaient en **JPEG 2000** (uniquement lisible sous Safari) → WebP.
* Réponse indicielle d'un 2ᵉ ordre sur-amorti (ξ > 1) fausse (facteur ω₀ manquant, la courbe ne partait pas de 0).
* Identification aléatoire : `randrange(1, 2)` renvoyait toujours « ordre 1 ».
* Diagramme de Bode 1er ordre : τ saisi en ms mais utilisé comme des secondes.
* Notes « non traité » (valeur 9) comptées dans le graphique d'évolution d'une compétence.
* Moyennes : division par zéro (DS sans note), `IndexError` (`dss[0]`, `.values()[0]`), `UnboundLocalError`
  (fiche vide), `.get()` → 500 au lieu de 404, requêtes N+1 massives (ressources, DS, fiches).
* `tp.url_git` (faute « gilotit »), `ilot()` qui référençait un attribut inexistant, champ orphelin `max_discount`.
* Quiz brouillons visibles dans les listes de séquences ; `six`, `score is 0`, regex non brutes (Python ≥ 3.12).
* `progression.html` était une copie statique figée de l'année 2023 → calculée depuis les séances et réglages de dates.

## Changements de comportement à connaître

* **Les questionnaires de TP sont supprimés**, remplacés par le dépôt de comptes rendus PDF (voir ci-dessous).
* **Connexion par e-mail** (l'ancien identifiant reste accepté).
* Un superutilisateur Django est traité comme un enseignant pour les permissions.
* `TIME_ZONE = Europe/Paris` (avant UTC) — la semaine des comptes rendus commence le lundi à 00 h, heure de Paris. Aucune requête n'utilise `__date` : pas besoin des tables de fuseaux MySQL.
* `.env` obligatoire en production (`DJANGO_SECRET_KEY` absent ⇒ refus de démarrer).
* Le rendu est désormais côté navigateur : le référencement dépend de l'indexation JavaScript.
* Dans une ressource sans fiche, l'icône « fiche » n'apparaît plus (avant : lien cassé vers `/fiche_ressource/`).

## Ce qui n'a pas pu être vérifié ici

* **MySQL/MariaDB** (tests sur SQLite) et `migrate --fake-initial` sur votre vraie base.
* La génération **PDF LaTeX**, **reCAPTCHA**, l'envoi réel de mails via **smtp.free.fr** et la configuration **nginx** ci-dessus
  (non disponibles dans l'environnement de test ; le mode `X-Accel-Redirect` n'est testé que côté Django).
* Le **dépôt d'un PDF depuis le navigateur** : l'API est couverte par des tests automatiques, mais pas le formulaire d'envoi lui-même.
* Le **rendu visuel** dans un vrai navigateur (Chromium indisponible) : les pages ont été montées sous jsdom contre le
  serveur réel sans erreur, mais pas inspectées à l'œil ; le lecteur SysML en `<iframe>` non plus.
* Les applications interactives sont reliées aux `application.numero` 1 (temporelle) et 2 (Bode) ; à adapter si vos
  numéros diffèrent (`frontend/src/pages/Application.jsx`).

## Renommer les modèles ?

Les classes (`sequence`, `cours`, `DS`, `Etudiant`, `note_suivi`…) mélangent minuscules, PascalCase et snake_case.
Je n'y ai **pas touché** : les renommer change les noms de tables et exige une migration de données risquée sur la
base de production. L'homogénéisation s'est faite au niveau de l'API (nommage, identifiants, permissions, erreurs).
