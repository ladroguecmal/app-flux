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
