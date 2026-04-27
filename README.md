# Flux de Pensées — Description complète du projet

> Document de présentation destiné aux contributeurs potentiels
> Version : avril 2026

---

## Vision

**Flux de Pensées** est une application mobile pour capturer, organiser et sublimer ses pensées au quotidien. L'idée centrale : réduire au maximum la friction entre l'instant d'une pensée et sa mise en mémoire, dans une interface qui inspire autant qu'elle sert.

L'app se veut à la fois un carnet intime numérique, un outil de réflexion personnelle, et à terme une plateforme partageable entre utilisateurs. L'objectif est une application puissante, bien pensée et fonctionnelle — qui ne dégoûte pas l'utilisateur par son inefficacité ou son visuel.

---

## État actuel — v3.3 (fonctionnel, APK Android disponible)

L'application existe et est installable sur Android. Elle a été construite en HTML/CSS/JS vanilla avec Capacitor pour le packaging mobile. Elle constitue la base de travail sur laquelle la v4 sera construite.

### Ce qui fonctionne bien aujourd'hui

- Grille masonry à deux colonnes avec cartes animées
- Saisie texte libre
- Dictée vocale continue en français avec relance automatique
- Système de tags libres et prédéfinis personnalisables
- Filtrage par tag et recherche fulltext
- Ajout d'image par pensée
- Brouillon auto-sauvegardé avec badge et modal de reprise
- Reformulation locale embarquée (sans internet, sans clé API)
- Export .txt horodaté
- 100% offline, stockage local

### Limites actuelles à résoudre

- Tout le code est dans un seul fichier de 1500 lignes — impossible à maintenir à plusieurs
- Les images stockées en base64 saturent rapidement la mémoire locale (~5MB max)
- Aucune synchronisation cloud — perte des données si changement de téléphone
- Les transitions entre pages sont basiques
- La page de création est trop lourde — trop d'étapes pour une simple pensée
- La reformulation locale sonne artificielle — substitution de synonymes visible

---

## V4.0 — Ce qu'on construit

### Stack technique (refonte complète)

| Élément | Technologie | Pourquoi |
|---|---|---|
| Front-end | React | Composants réutilisables, code maintenable, ouvert aux contributeurs |
| Build | Vite | Rapide, léger, déjà utilisé |
| Mobile | Capacitor | Packaging Android et iOS, déjà en place |
| Cloud | Supabase | Base de données, stockage images, authentification |
| Auth | Google OAuth via Supabase | Connexion Google simple, multi-utilisateurs |
| Style | CSS Modules | Styles scopés par composant, pas de conflits |

Le passage à React permet de structurer le projet en composants indépendants, chacun dans son propre fichier. Un contributeur peut travailler sur la carte sans toucher à la navbar, sur le système audio sans toucher au stockage, etc.

---

### 1. Nouvelle expérience de capture — immersive et sans friction

La page de création dédiée disparaît complètement. La capture se fait directement depuis la page principale, sans changer d'écran.

**Déclenchement**
Un clic sur le bouton + central fait apparaître un petit menu flottant au-dessus avec deux icônes uniquement : écriture et dictée vocale.

**Mode écriture**
L'écran des pensées s'assombrit. Un overlay noir flouté recouvre les cartes existantes. Un texte animé apparaît — "Veuillez écrire votre idée ici..." — qui se déplace doucement pour inviter à écrire. Le clavier s'ouvre automatiquement. L'utilisateur est dans une bulle d'écriture, sans distraction.

Quand il valide, une transition s'anime : le texte se comprime et vient atterrir dans une nouvelle vignette qui apparaît dans la grille. L'overlay se dissout, on retrouve la page principale avec la nouvelle carte.

**Mode dictée vocale**
Même overlay immersif. Le micro s'active immédiatement, sans étape intermédiaire. Le visualiseur de volume est visible. L'utilisateur parle, arrête. Il choisit ensuite entre deux types de vignette : texte transcrit, ou pensée vocale avec audio intégré.

---

### 2. Navbar contextuelle — elle se transforme selon le contexte

La barre de navigation ne disparaît pas pendant la création — ses trois boutons changent de rôle selon ce que l'utilisateur est en train de faire.

**État normal — accueil**
- Gauche : vue / grille
- Centre : + ajouter une pensée
- Droite : paramètres de l'app

**État création — overlay actif**
- Gauche : ajouter une image ou vidéo à la pensée en cours
- Centre : valider et créer la vignette (le + se transforme)
- Droite : supprimer / annuler la saisie en cours

La transition entre les deux états est animée — les icônes se transforment, elles ne sautent pas.

---

### 3. Deux types de vignettes

Les pensées ne sont plus toutes identiques visuellement. Chaque type a son propre langage visuel.

**Vignette texte**
Carte épurée, texte lisible en taille confortable, un tag discret en bas. Pas de labels verticaux, pas de date superposée. La date est accessible dans le détail.

**Vignette vocale**
Indicateur visuel distinctif — forme d'onde ou icône micro. Si transcription disponible : premiers mots visibles. Si audio pur : durée et icône de lecture.

---

### 4. Grille épurée

On garde la grille 2 colonnes — c'est l'identité visuelle de l'app — mais on enlève ce qui nuit à la lisibilité :

- Suppression des labels en écriture verticale sur les côtés des cartes
- Suppression de la date superposée sur la carte
- Variation de hauteur entre colonnes plus subtile
- Police plus grande et plus lisible sur les cartes
- Fond dark avec légère variation de profondeur

---

### 5. Compte utilisateur & synchronisation cloud

Chaque utilisateur se connecte avec son compte Google. Ses pensées, tags et médias sont stockés dans son espace cloud personnel via Supabase.

- Sauvegarde automatique et continue
- Récupération complète sur un nouveau téléphone
- Accès possible depuis un navigateur PC
- Stockage des images dans Supabase Storage — plus de limite liée au localStorage
- Base multi-utilisateurs prête pour une distribution publique

---

## Architecture du projet (React)

```
src/
├── components/
│   ├── Grid/          — grille et cartes
│   ├── Capture/       — overlay de création, mode texte, mode vocal
│   ├── Navbar/        — barre de navigation contextuelle
│   ├── Modal/         — détail d'une pensée
│   └── Settings/      — paramètres
├── hooks/
│   ├── useThoughts    — gestion des pensées (CRUD)
│   ├── useAudio       — dictée vocale
│   └── useSupabase    — connexion cloud
├── lib/
│   ├── supabase.js    — client Supabase
│   └── storage.js     — logique de sauvegarde
└── styles/            — variables CSS globales, thème
```

---

## Ce qu'on cherche comme profils contributeurs

- **Développeur React / JS** — composants, hooks, logique métier
- **Intégration Supabase** — authentification, base de données, stockage
- **Animation & transitions** — CSS avancé, expérience de capture immersive
- **Build iOS** — portage Capacitor pour iPhone
- **Design & UX** — affiner l'identité visuelle, cohérence des détails

---

## Philosophie du projet

Une seule règle : chaque décision — technique ou visuelle — doit servir l'utilisateur qui veut capturer une pensée en 5 secondes. Si ça ralentit, ça dégage. Si ça inspire, ça reste.

---

*Projet personnel en cours de développement — ouvert à la collaboration.*
*Maître d'œuvre technique : Claude (Anthropic)*
[flux-de-pensees-description.md](https://github.com/user-attachments/files/27124505/flux-de-pensees-description.md)







# Flux de Pensées v4 — Guide d'installation

## Structure des fichiers à placer dans ton projet

```
flux-de-pensees-v4/
├── index.html                          ← remplace celui existant (racine)
├── vite.config.js                      ← remplace celui existant (racine)
├── .env.example                        ← copie en .env et remplis (racine)
└── src/
    ├── main.jsx                        ← remplace src/main.jsx
    ├── App.jsx                         ← remplace src/App.jsx
    ├── App.css                         ← nouveau fichier dans src/
    ├── styles/
    │   └── variables.css               ← nouveau dossier + fichier
    ├── lib/
    │   ├── supabase.js                 ← nouveau dossier + fichier
    │   └── storage.js
    ├── hooks/
    │   ├── useThoughts.js              ← nouveau dossier + fichier
    │   └── useAudio.js
    └── components/
        ├── Grid/
        │   ├── Grid.jsx                ← nouveau dossier + fichiers
        │   └── Grid.css
        ├── Capture/
        │   ├── Capture.jsx
        │   └── Capture.css
        ├── Navbar/
        │   ├── Navbar.jsx
        │   └── Navbar.css
        ├── Modal/
        │   ├── Modal.jsx
        │   └── Modal.css
        └── Settings/
            ├── Settings.jsx
            └── Settings.css
```

---

## Installation pas à pas

### 1. Copier tous les fichiers
Place chaque fichier dans le bon dossier selon la structure ci-dessus.

### 2. Supprimer les fichiers par défaut de Vite
Dans `src/`, supprime :
- `App.jsx` (remplacé par le nôtre)
- `App.css` (remplacé)
- `index.css` (plus nécessaire)
- `assets/` (dossier entier)

### 3. Tester en local
```powershell
cd C:\Users\antoi\Documents\flux-de-pensees-v4
npm run dev
```
Ouvre http://localhost:5173 dans Chrome.

### 4. Builder pour Android
```powershell
npm run build
npx cap sync
npx cap open android
```
Puis dans Android Studio → ▶ Run.

---

## Supabase (optionnel pour l'instant)

L'app fonctionne 100% en local sans Supabase.
Pour activer le cloud plus tard :

1. Crée un compte sur supabase.com
2. Nouveau projet → Settings → API
3. Copie l'URL et la clé anon dans un fichier `.env` :
   ```
   VITE_SUPABASE_URL=https://xxx.supabase.co
   VITE_SUPABASE_ANON_KEY=eyJ...
   ```
4. Crée la table `thoughts` dans Supabase SQL Editor :
   ```sql
   create table thoughts (
     id uuid default gen_random_uuid() primary key,
     user_id uuid references auth.users,
     text text not null,
     tags text[] default '{}',
     image text,
     type text default 'text',
     created_at date default current_date
   );
   alter table thoughts enable row level security;
   create policy "Users see own thoughts" on thoughts
     for all using (auth.uid() = user_id);
   ```

---

## Workflow quotidien

```
1. Modifie un fichier dans src/
2. npm run build
3. npx cap sync
4. Android Studio → ▶ Run
```
