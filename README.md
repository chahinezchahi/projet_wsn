# Projet WSN — Théorie des jeux & Réseaux de capteurs sans fil

---

## 📖 Glossaire — Termes importants

Avant de lire le reste, voici les 3 termes clés à comprendre :

| Terme | Signification | Rôle |
|-------|--------------|------|
| **BS** | Base Station (Station de base) | Reçoit toutes les données, énergie illimitée |
| **CH** | Cluster Head (Chef de cluster) | Chef d'un groupe, collecte et transmet à la BS |
| **Membre** | Capteur normal | Envoie ses données au CH le plus proche |

---

## ⭐ C'est quoi la BS (Base Station) ?

La **BS** c'est le **quartier général** du réseau. C'est le point
central qui **reçoit toutes les données** collectées par les capteurs.

```
🌡️ Capteur 1 ──┐
🌡️ Capteur 2 ──┼──► 📡 BS (Base Station) ──► 💻 Serveur/Internet
🌡️ Capteur 3 ──┘
```

**Caractéristiques :**
- Elle a une **énergie illimitée** (branchée sur secteur)
- Elle ne bouge pas → dans notre projet elle est au **centre** (50m, 50m)
- Elle ne capture pas de données, elle **reçoit et stocke** seulement
- C'est elle qui communique avec l'extérieur

**Exemples réels :**
- 🏥 Hôpital : les capteurs sur les patients envoient leur rythme
  cardiaque à la BS (infirmière)
- 🌾 Agriculture : les capteurs dans le champ envoient l'humidité
  du sol à la BS (fermier)
- 🏭 Usine : les capteurs sur les machines envoient la température
  à la BS (ingénieur)

---

## 👑 C'est quoi le CH (Cluster Head) ?

Le **CH** c'est le **chef de groupe** parmi les capteurs. C'est un
capteur ordinaire qui est **élu** pour représenter son groupe.

```
        🌡️ Membre 3
        🌡️ Membre 1
              ↓
🌡️ Membre 2 → 👑 CH → 📡 BS
              ↑
        🌡️ Membre 4
        🌡️ Membre 5
```

**Rôle du CH :**

```
Étape 1 : Recevoir les données de ses membres
          🌡️ M1 → "temp = 25°C"
          🌡️ M2 → "temp = 24°C"  →  👑 CH reçoit tout
          🌡️ M3 → "temp = 26°C"

Étape 2 : Agréger (résumer) les données
          👑 CH calcule : moyenne = 25°C

Étape 3 : Envoyer UN seul paquet résumé à la BS
          👑 CH → 📡 BS : "zone A = 25°C"
```

**Pourquoi c'est utile ?**

Sans CH (transmission directe) — chaque capteur envoie loin :
```
🌡️ M1 ──────────────────────► 📡 BS  (longue distance = beaucoup énergie ❌)
🌡️ M2 ──────────────────────► 📡 BS  (longue distance = beaucoup énergie ❌)
🌡️ M3 ──────────────────────► 📡 BS  (longue distance = beaucoup énergie ❌)
```

Avec CH — les membres font une courte distance :
```
🌡️ M1 ──► 👑 CH ────────────► 📡 BS  (M1 fait courte distance ✅)
🌡️ M2 ──► 👑 CH                       (M2 fait courte distance ✅)
🌡️ M3 ──► 👑 CH                       (M3 fait courte distance ✅)
                                        (CH fait 1 seul long trajet)
```

→ **Résultat : les batteries durent beaucoup plus longtemps !**

---

## 🏘️ C'est quoi un Cluster ?

Un **cluster** c'est simplement un **groupe de capteurs** avec leur CH.

```
  Cluster 1        Cluster 2        Cluster 3
  ──────────       ──────────       ──────────
  🌡️M1  🌡️M2      🌡️M6  🌡️M7      🌡️M11 🌡️M12
     ↘  ↙             ↘  ↙              ↘   ↙
    👑 CH1           👑 CH2            👑 CH3
       ↓                ↓                 ↓
       └────────────────┴─────────────────┘
                        ↓
                     📡 BS ⭐ (centre)
```

---

## 🌐 C'est quoi un WSN ?

Un **WSN (Wireless Sensor Network)** est un réseau de petits capteurs
sans fil déployés dans une zone pour collecter des données
(température, humidité, mouvement, etc.).

```
     [9]──────[10]
      |          |
    [1]──[CH7]──[13]──────📡 BS⭐
      |          |
     [3]──────[12]
```

Chaque capteur a une **batterie limitée** → quand elle est vide,
le capteur est mort → le réseau perd de la couverture.

**Problème principal :**
> Comment faire durer le réseau le plus longtemps possible
> en économisant l'énergie ?

**Notre solution :**
> Former des clusters intelligents grâce à la **théorie des jeux**
> pour que chaque capteur prenne la meilleure décision possible.

---

## 🎮 C'est quoi la théorie des jeux ?

La théorie des jeux est une branche des mathématiques qui étudie
comment des **agents rationnels** prennent des décisions quand
leurs choix s'influencent mutuellement.

### Exemple simple : Pierre-Feuille-Ciseaux

Chaque joueur choisit sa stratégie sans savoir ce que l'autre va faire,
mais en essayant de **maximiser ses chances de gagner**.

### Dans notre projet WSN

```
Joueurs    = les capteurs (20 nœuds)
Stratégies = devenir CH   OU   rester Membre
Utilité    = gain énergétique + couverture réseau
```

Chaque capteur se pose la question :
> "Est-ce que je gagne à devenir CH ou à rester simple membre,
>  en tenant compte de ce que font les autres capteurs ?"

---

## ⚖️ C'est quoi le Nash Equilibrium ?

Le **Nash Equilibrium (NE)** est le point d'équilibre du jeu.
C'est un état où **aucun joueur ne peut améliorer sa situation
en changeant seul sa stratégie**.

### Exemple concret dans notre réseau

```
État initial (pas NE) :
  Nœud 7  → Membre  😟 (veut devenir CH, a beaucoup d'énergie)
  Nœud 11 → Membre  😟 (veut devenir CH, proche de la BS)
  Nœud 19 → Membre  😟 (veut devenir CH, bien connecté)
  → Tout le monde est insatisfait → instable

État final (NE atteint ✅) :
  Nœud 7  → CH 😊  (content, personne ne veut prendre sa place)
  Nœud 11 → CH 😊  (content, aucun intérêt à changer)
  Nœud 19 → CH 😊  (content, aucun intérêt à changer)
  Autres  → Membres 😊 (rejoignent leur CH le plus proche)
  → Tout le monde est satisfait → STABLE = Nash Equilibrium
```

**Analogie :**
C'est comme une élection où tout le monde vote pour le meilleur
candidat dans son quartier. Quand tout le monde est content
de son représentant → l'élection est terminée → équilibre atteint.

---

## 📐 Modèle mathématique (simplifié)

### Fonction d'utilité d'un nœud

**Si je deviens CH :**
```
U_CH = 0.5 × (mon_énergie / énergie_initiale)   ← j'ai de l'énergie ?
     - 0.3 × (ma_distance_BS / distance_max)     ← je suis proche BS ?
     + 0.2 × (mes_voisins / total_nœuds)         ← j'ai des voisins ?
     - 0.3                                        ← coût d'être CH
```

**Si je reste Membre :**
```
U_M  = 0.5 × (mon_énergie / énergie_initiale)   ← j'ai de l'énergie ?
     + 0.3 × (1 - distance_CH / distance_max)    ← je suis proche CH ?
     - 0.1                                        ← petit coût comm.
```

→ Chaque nœud choisit la stratégie qui **maximise son utilité**.

### Prix de l'anarchie (PoA)

```
PoA = Meilleur résultat centralisé / Pire Nash Equilibrium
    = 1.1985
```

→ Les capteurs décentralisés perdent seulement **~20%** d'efficacité
vs un contrôleur central qui connaît tout le réseau.
C'est un **très bon résultat** pour un système décentralisé !

---

## 🔧 Nos algorithmes — Explication simple

### 1️⃣ `wsn_model.py` — Le réseau (la carte du jeu)

**Ce que ça fait :**
Crée le terrain de jeu. Place 20 capteurs aléatoirement dans une
zone de 100m×100m. Deux capteurs sont connectés si leur distance
est inférieure à leur portée radio (30m).

**Analogie :**
C'est comme placer des joueurs sur un terrain et tracer des lignes
entre ceux qui peuvent se passer le ballon (portée radio).

```
Entrée  → nombre de nœuds, taille zone, énergie initiale
Sortie  → graphe du réseau avec tous les nœuds et leurs liens
```

---

### 2️⃣ `game_theory.py` — Le cerveau du jeu

**Ce que ça fait :**
Implémente toute la logique de la théorie des jeux :
- Calcule l'utilité de chaque stratégie pour chaque nœud
- Trouve le Nash Equilibrium (avec nashpy pour 2 joueurs)
- Vérifie si un profil de stratégies est stable
- Calcule l'optimum de Pareto et le Prix de l'anarchie

**Analogie :**
C'est comme un arbitre qui dit :
> "Dans cette configuration, est-ce que quelqu'un a intérêt
>  à changer de position ?"

```
Entrée  → réseau WSN, profil de stratégies
Sortie  → Nash Equilibrium, utilités, PoA
```

---

### 3️⃣ `cluster_formation.py` — L'algorithme GTCF

**Ce que ça fait :**
Lance le jeu itératif de formation de clusters :

```
Étape 1 → Sélection initiale des CH (pondérée par énergie)
           Les nœuds avec le plus d'énergie ont plus de chances

Étape 2 → Chaque nœud calcule sa meilleure réponse
           "Est-ce que je gagne à changer de stratégie ?"

Étape 3 → Les membres rejoignent le CH le plus proche
           Chaque membre → CH voisin le plus proche

Étape 4 → Répéter jusqu'à stabilité (Nash Equilibrium)
           Quand personne ne veut plus changer → STOP ✅
```

**Analogie :**
C'est comme une élection de délégués de classe :
- Au début tout le monde vote aléatoirement
- Chacun ajuste son vote en fonction des autres
- Quand tout le monde est content de son délégué → fini !

```
Résultat → Convergence en ~2 itérations
           Taux de succès : 100% sur 10 runs
```

---

### 4️⃣ `energy_model.py` — La consommation d'énergie

**Ce que ça fait :**
Simule comment les capteurs consomment leur batterie à chaque
round de communication, basé sur le modèle LEACH classique.

**Un round = un cycle de communication :**
```
Round 1 :
  🌡️ M1 → transmet données au CH    (distance courte → peu d'énergie)
  🌡️ M2 → transmet données au CH    (distance courte → peu d'énergie)
  👑 CH  → reçoit, agrège, envoie BS (distance longue → plus d'énergie)

Round 2 : même chose...
Round N : un capteur tombe à 0J → il est mort ⚠️
```

**Formule d'énergie radio :**
```
Si distance < 87.7m → espace libre    (consomme moins)
Si distance ≥ 87.7m → multi-chemin   (consomme plus)
```

**Résultats :**
```
GTCF  : 1er mort au Round 1018  ✅
Direct: 1er mort beaucoup plus tôt car longue distance à chaque round
```

---

### 5️⃣ `best_response.py` — L'analyse de convergence

**Ce que ça fait :**
Analyse en détail comment le jeu converge vers le Nash Equilibrium :
- Trace la trajectoire de l'utilité à chaque itération
- Compte combien de nœuds changent de stratégie à chaque étape
- Mesure la stabilité finale (est-ce que quelqu'un veut encore changer ?)
- Lance 10 simulations différentes pour vérifier la robustesse

**Analogie :**
C'est comme filmer au ralenti comment les joueurs
se mettent progressivement d'accord sur leurs rôles.

```
Résultats :
  Convergence  → 100% des runs convergent
  Vitesse      → ~2 itérations seulement
  Stabilité    → 17/20 nœuds totalement stables
  PoA          → 1.1985 (proche de 1 = très efficace)
```

---

### 6️⃣ `optimization.py` — La comparaison finale

**Ce que ça fait :**
Compare notre algorithme GTCF avec 2 approches classiques pour
montrer que notre approche est meilleure.

**Les 3 méthodes comparées :**

```
┌─────────────────────────────────────────────────────────────┐
│ LEACH (classique)                                           │
│   → Chaque nœud devient CH avec probabilité p = 5%         │
│   → Complètement aléatoire, pas de théorie des jeux        │
│   → 1er mort : Round 894  ❌ (pire)                        │
├─────────────────────────────────────────────────────────────┤
│ GTCF (notre approche)                                       │
│   → Chaque nœud décide rationnellement via Nash Equilibrium │
│   → Décentralisé mais intelligent                          │
│   → 1er mort : Round 1018  ✅ (+14% vs LEACH)             │
├─────────────────────────────────────────────────────────────┤
│ Centralisé optimal (référence théorique)                    │
│   → Un contrôleur central voit TOUT le réseau              │
│   → Choisit les meilleurs CH de façon optimale             │
│   → 1er mort : Round 1076  🏆 (meilleur possible)         │
└─────────────────────────────────────────────────────────────┘
```

**Conclusion :**
```
GTCF est à seulement 5.7% de la solution optimale centralisée
SANS avoir besoin d'un contrôleur central
→ Décentralisation efficace grâce à la théorie des jeux ✅
```

---

## 📊 Résultats finaux

### Tableau comparatif complet

| Méthode | 1er mort | 50% mort | Conso/round | Verdict |
|---------|----------|----------|-------------|---------|
| LEACH | Round 894 | Round 913 | 10.88 mJ | ❌ Pire |
| **GTCF** | **Round 1018** | **Round 1175** | **7.88 mJ** | ✅ Bon |
| Centralisé | Round 1076 | Round 1242 | 6.05 mJ | 🏆 Optimal |

### Métriques théorie des jeux

| Métrique | Valeur | Signification |
|---------|--------|---------------|
| Convergence | 100% | L'algorithme trouve toujours une solution |
| Itérations moy. | 2.0 | Très rapide à converger |
| Prix de l'anarchie | 1.1985 | Faible perte vs solution centralisée |
| Nash Equilibrium | ✅ Vérifié | Chaque nœud est satisfait de son rôle |

### Interprétation simple

```
Sur 2000 rounds de simulation :

LEACH      ████████░░░░░░░░░░░░  1er mort Round 894
GTCF       ██████████░░░░░░░░░░  1er mort Round 1018  (+14% ✅)
Centralisé ██████████░░░░░░░░░░  1er mort Round 1076  (référence)
```

---

## ⚙️ Installation

### Prérequis
- Python 3.10 ou plus récent
- pip (installé avec Python)

### Étapes

```bash
# 1. Cloner le projet
git clone https://github.com/votre-equipe/projet_wsn.git
cd projet_wsn

# 2. Créer environnement virtuel (recommandé)
python -m venv venv

# Windows :
venv\Scripts\activate

# Linux/Mac :
source venv/bin/activate

# 3. Installer toutes les bibliothèques
pip install -r requirements.txt

# 4. Lancer tout le projet
python main.py
```

### Lancer un module spécifique

```bash
python engine/wsn_model.py        # Tester le réseau
python engine/game_theory.py      # Tester Nash Equilibrium
python algorithms/cluster_formation.py  # Tester GTCF
python algorithms/energy_model.py       # Tester l'énergie
python algorithms/best_response.py      # Tester la convergence
python engine/optimization.py           # Comparaison finale
```

---

## 📦 Bibliothèques utilisées (`requirements.txt`)

```
networkx>=3.0
numpy>=1.24
matplotlib>=3.7
nashpy>=0.0.17
scipy>=1.10
```

| Bibliothèque | À quoi ça sert |
|---|---|
| **networkx** | Créer le graphe du réseau WSN (nœuds, liens) |
| **numpy** | Calculs mathématiques (matrices, distances) |
| **matplotlib** | Afficher les graphiques et la topologie |
| **nashpy** | Calculer le Nash Equilibrium pour 2 joueurs |
| **scipy** | Calculs scientifiques avancés |

---

## 📁 Structure complète du projet

```
projet_wsn/
│
├── main.py                      ← Lancer TOUT le projet ici
├── README.md                    ← Documentation (ce fichier)
├── requirements.txt             ← Bibliothèques à installer
│
├── engine/                      ← Moteurs principaux
│   ├── __init__.py
│   ├── wsn_model.py             ← Réseau de capteurs (graphe)
│   ├── game_theory.py           ← Nash Equilibrium + Pareto + PoA
│   └── optimization.py          ← Comparaison GTCF/LEACH/Centralisé
│
└── algorithms/                  ← Algorithmes
    ├── __init__.py
    ├── cluster_formation.py     ← GTCF (algorithme principal)
    ├── energy_model.py          ← Modèle énergie First Order Radio
    └── best_response.py         ← Analyse convergence Nash
```

---

## 👥 Répartition de l'équipe

| Membre | Rôle | Responsabilités |
|--------|------|----------------|
| **M1** | Développeur Backend | `engine/` + `algorithms/` ✅ |
| **M2** | Développeur UI + Vidéo | `app.py` + interface Streamlit |
| **M3** | Rapport | Chapitres 1, 2, 7 + coordination |
| **M4** | Rapport | Chapitres 3, 4 + bibliographie |
| **M5** | Rapport | Chapitres 5, 6 + résultats |
| **M6** | Présentation | Slides intro, modélisation, conclusion |
| **M7** | Présentation | Slides architecture, résultats, mise en page |

---

## 📅 Planning (4 semaines)

| Semaine | M1+M2 | M3+M4+M5 | M6+M7 |
|---------|-------|-----------|-------|
| **S1** | ✅ Backend complet | Ch. 1, 2, 3 | Template PPT |
| **S2** | UI Streamlit | Ch. 4, 5 | Slides modélisation |
| **S3** | Tests + vidéo démo | Ch. 6, 7 | Slides résultats |
| **S4** | Finalisation | Relecture globale | PPT final |

---

## 📚 Références scientifiques

1. **GTIACO** — Game Theory-based Intelligent Ant Colony Optimization
   for WSN Clustering, *Telecommunication Systems*, 2024

2. **Intelligent Unequal Clustering** — WSN avec Coyote Optimization
   + Fuzzy Logic, *Scientific Reports*, 2025

3. **LEACH** — Heinzelman et al., Energy-Efficient Communication
   Protocol for WSN, *HICSS*, 2000

4. **Nash, J.** — Equilibrium Points in N-Person Games,
   *PNAS*, 1950

---

## 🔗 Outils de coordination

| Outil | Usage |
|-------|-------|
| **GitHub** | Code partagé (M1 & M2) |
| **Google Drive** | Rapport + PPT partagés |
| **Overleaf** | Rédaction rapport LaTeX |
| **Discord/WhatsApp** | Communication équipe |
| **Trello** | Suivi des tâches |


---

##  Interface Streamlit — Partie Membre 2

### 🌟 Lancer l'application interactive

Pour démarrer l'interface graphique web :

```bash
# Activer l'environnement virtuel
venv\Scripts\activate  # Windows

# Lancer Streamlit
streamlit run app.py
```

→ L'application s'ouvre automatiquement dans le navigateur à `http://localhost:8501`

---

### 🖥️ Fonctionnalités de l'interface

L'interface est divisée en **5 onglets principaux** :

| Onglet | Description |
| :--- | :--- |
| 🌐 **Réseau** | Générer la topologie WSN + visualisation **PyVis interactive** (drag & drop, zoom, info-bulles) |
|  **Théorie des jeux** | Lancer GTCF, voir la convergence vers Nash, visualiser les clusters formés |
| ⚡ **Simulation** | Simuler la consommation d'énergie sur N rounds avec graphiques **Plotly** animés |
| 📊 **Comparaison** | Comparer GTCF vs LEACH vs Centralisé avec tableaux de bord interactifs |
| 💾 **Export** | Télécharger les résultats bruts en CSV/JSON pour le rapport |

---

### 🧩 Architecture Frontend

```
projet_wsn/
├── app.py                      ← Application Streamlit principale (M2)
│
├── ui/                         ← Modules d'interface (M2)
│   ├── network_viz.py          ← Visualisation PyVis
│   ├── charts.py               ← Graphiques Plotly
│   └── params_editor.py        ← Widgets de configuration (sliders)
│
└── utils/                      ← Utilitaires (M2)
    └── export.py               ← Export CSV/JSON des résultats
```

---

###  Bibliothèques Frontend ajoutées

| Bibliothèque | À quoi ça sert |
| :--- | :--- |
| **streamlit** | Créer l'application web interactive sans HTML/CSS |
| **pyvis** | Visualisation réseau interactive (nœuds déplaçables) |
| **plotly** | Graphiques animés avec zoom et survol de données |
| **pandas** | Gestion des tableaux pour l'export CSV |

---

### 📤 Export des résultats

L'onglet **💾 Export** permet de télécharger :

| Fichier | Contenu | Format |
| :--- | :--- | :--- |
| `simulation_results.csv` | Historique round par round (nœuds vivants, énergie) | CSV |
| `comparison_results.csv` | Métriques comparatives (1er mort, conso/round) | CSV |
| `cluster_info.json` | Détails des clusters (CH, membres, tailles) | JSON |

---

> ✅ **Résumé Membre 2** : Développement d'une interface **Streamlit** interactive pour visualiser les simulations, analyser la convergence du jeu et exporter les résultats, en s'appuyant sur les algorithmes développés par Membre 1.

---

### 📁 Structure complète mise à jour

*(Remplace l'ancienne structure de dossiers par celle-ci)*

```
projet_wsn/
│
├── main.py                      ← Lancer TOUT le projet (console) — M1
├── app.py                       ← Lancer l'interface Streamlit — M2 ✅
├── README.md                    ← Documentation (ce fichier)
├── requirements.txt             ← Bibliothèques à installer
│
├── engine/                      ← Moteurs principaux — M1
│   ├── __init__.py
│   ├── wsn_model.py             ← Réseau de capteurs
│   ├── game_theory.py           ← Nash Equilibrium
│   ── optimization.py          ← Comparaison
│
├── algorithms/                  ← Algorithmes — M1
│   ├── __init__.py
│   ├── cluster_formation.py     ← GTCF
│   ├── energy_model.py          ← Modèle énergie
│   └── best_response.py         ← Convergence
│
├── ui/                          ← Interface — M2 ✅
│   ├── __init__.py
│   ├── network_viz.py           ← Visualisation PyVis
│   ├── charts.py                ← Graphiques Plotly
│   └── params_editor.py         ← Widgets
│
└── utils/                       ← Utilitaires — M2 ✅
    ├── __init__.py
    └── export.py                ← Export CSV
```