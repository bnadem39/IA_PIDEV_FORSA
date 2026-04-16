# 📊 Guide des Graphiques dans les Rapports PDF

## Vue d'ensemble

Les rapports PDF incluent maintenant **4 graphiques interactifs** qui visualisent les données de risque de manière claire et professionnelle.

---

## 📊 Graphique 1: Jauge de Score de Risque

**Type**: Jauge semi-circulaire  
**Localisation**: Juste après la synthèse executive

### Caractéristiques:
- **Zones colorées**:
  - 🟢 **Vert (0-40%)**: Risque FAIBLE
  - 🟠 **Orange (40-75%)**: Risque MOYEN
  - 🔴 **Rouge (75-100%)**: Risque CRITIQUE

- **Aiguille noire**: Indique le score exact du client
- **Titre**: Affiche le score et la classification

### Utilité:
Vision immédiate du niveau de risque global

---

## 📊 Graphique 2: Comparaison Métriques vs Seuils

**Type**: Graphique en barres comparatif  
**Localisation**: Sous la jauge de score

### Métriques visualisées:
1. **Retard Paiement (jours)**: Délai moyen de paiement
2. **Instabilité (0-1)**: Volatilité des comportements
3. **Utilisation Crédit (%)**: Taux d'utilisation du crédit disponible
4. **Transactions/mois**: Fréquence d'activité

### Couleurs:
- 🔴 **Rouge**: Valeur dépasse le seuil (risque)
- 🟢 **Vert**: Valeur dans la norme
- 🟠 **Orange**: Valeur limite

### Éléments:
- **Barre colorée**: Valeur réelle du client
- **Barre grise**: Seuil de référence
- **Valeurs numériques**: Au-dessus des barres

### Utilité:
Compare rapidement chaque métrique aux standards de l'industrie

---

## 📊 Graphique 3: Profil Radar Multi-Dimensionnel

**Type**: Graphique radar (toile d'araignée)  
**Localisation**: Nouvelle page après les barres

### Dimensions analysées:
1. **Retard Paiement**: Normalisation des délais (0-100)
2. **Instabilité Financière**: Score de volatilité
3. **Utilisation Crédit**: Pourcentage d'usage
4. **Activité Transactions**: Fréquence inversée (peu = risque)
5. **Modifications Profil**: Nombre de changements suspects

### Interprétation:
- **Zone rouge remplie**: Profil du client
- **Ligne grise pointillée**: Seuil moyen (50%)
- **Plus la zone est grande**: Plus le risque est élevé
- **Forme équilibrée**: Risque homogène
- **Forme déséquilibrée**: Risques concentrés

### Utilité:
Vision holistique du profil de risque sur toutes les dimensions

---

## 📊 Graphique 4: Distribution Alertes & Score Global

**Type**: Graphique combiné (camembert + barre horizontale)  
**Localisation**: Sous le graphique radar

### Partie Gauche - Camembert:
**Répartition des signaux**:
- 🔴 **Alertes**: Signaux critiques
- 🟠 **Anomalies**: Comportements suspects
- 🟢 **Points Forts**: Indicateurs positifs

### Partie Droite - Barre Horizontale:
**Score Global avec zones**:
- Fond coloré par zones (vert/orange/rouge)
- Barre indiquant le score exact
- Labels des zones (FAIBLE/MOYEN/CRITIQUE)

### Utilité:
- **Gauche**: Équilibre entre signaux positifs/négatifs
- **Droite**: Positionnement précis dans les zones de risque

---

## 🎨 Palette de Couleurs

### Signification des couleurs:
- **🔴 Rouge (#e74c3c)**: Danger, Critique, Rejet
- **🟠 Orange (#f39c12)**: Attention, Moyen, Investigation
- **🟢 Vert (#27ae60)**: Sécurisé, Faible, Approbation
- **⚫ Noir**: Valeurs neutres, texte
- **⚪ Gris**: Seuils, références, fond

---

## 📄 Organisation dans le PDF

```
Page 1:
├── En-tête & Info Client
├── Synthèse Executive
├── Données Système (alertes, anomalies)
├── 📊 Graphique 1: Jauge Score
└── 📊 Graphique 2: Comparaison Métriques

Page 2:
├── 📊 Graphique 3: Radar Profil
├── 📊 Graphique 4: Distribution
├── Analyse Détaillée (LLM)
├── Recommandations
└── Décision Finale
```

---

## 🚀 Génération des Rapports

### Commandes:

```powershell
# Client HAUT risque (nombreux graphiques critiques)
python main.py high

# Client FAIBLE risque (graphiques favorables)
python main.py low

# Test rapide
python test_quick.py
```

### Fichiers générés:
- **rapport_[ID]_[DATE].pdf** ← Contient les graphiques
- **rapport_[ID]_[DATE].txt** ← Version texte
- **analyse_[ID]_[DATE].json** ← Données brutes

---

## 💡 Tips d'Interprétation

### Client à HAUT risque:
- Jauge dans la zone rouge
- Barres de comparaison dépassent les seuils (rouges)
- Radar avec grande surface rouge
- Camembert dominé par alertes/anomalies

### Client à FAIBLE risque:
- Jauge dans la zone verte
- Barres en-dessous des seuils (vertes)
- Radar avec petite surface proche du centre
- Camembert dominé par points forts

### Client à risque MOYEN:
- Jauge dans la zone orange
- Mix de barres vertes et oranges
- Radar avec surface moyenne
- Camembert équilibré

---

## 🔧 Personnalisation

Les graphiques sont générés automatiquement dans `src/report_generator.py`:

- `_create_risk_gauge_chart()` - Jauge
- `_create_metrics_comparison_chart()` - Barres
- `_create_risk_radar_chart()` - Radar
- `_create_alert_distribution_chart()` - Distribution

Vous pouvez modifier:
- Seuils de risque
- Couleurs
- Métriques affichées
- Taille des graphiques
- Résolution (DPI)

---

## 📊 Exemples de Cas

### Cas 1: Fraudeur Probable
```
Jauge: 92% (Rouge)
Barres: Toutes rouges, dépassent seuils
Radar: Grande zone rouge déséquilibrée
Distribution: 90% alertes, 10% anomalies
```

### Cas 2: Client Sûr
```
Jauge: 12% (Vert)
Barres: Toutes vertes, sous seuils
Radar: Petite zone verte équilibrée
Distribution: 80% points forts, 20% anomalies mineures
```

### Cas 3: Surveillance Nécessaire
```
Jauge: 58% (Orange)
Barres: Mix vert/orange/rouge
Radar: Zone moyenne avec pics
Distribution: 40% alertes, 30% anomalies, 30% points forts
```

---

## ✅ Avantages des Graphiques

1. **Clarté visuelle**: Compréhension instantanée
2. **Professionnalisme**: Présentation soignée
3. **Comparaison**: Benchmarks visuels
4. **Communication**: Facilite les décisions
5. **Traçabilité**: Visualisation des données brutes

---

**Note**: Les graphiques sont générés automatiquement à chaque création de rapport PDF. Aucune action manuelle requise!
