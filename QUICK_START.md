# ⚡ Quick Start - BI RH en 10 Minutes

**Vous êtes pressé? Voici l'essentiel pour démarrer.**

---

## 🚀 Installation Express (5-10 min)

### Step 1: Créer Base (1 min)

```bash
psql -U postgres -c "CREATE DATABASE recruitment_db;"
```

### Step 2: Charger Structure (3 min)

```bash
cd bi_rh_project/sql_facts_dimensions
bash ../install_bi_rh.sh  # ← Automatique

# OU manuel:
psql -U postgres -d recruitment_db -f dim_time.sql
psql -U postgres -d recruitment_db -f dim_candidate.sql
psql -U postgres -d recruitment_db -f dim_hr.sql
psql -U postgres -d recruitment_db -f dim_job_offer.sql
psql -U postgres -d recruitment_db -f dim_skill.sql
psql -U postgres -d recruitment_db -f fact_candidature.sql
psql -U postgres -d recruitment_db -f fact_interview.sql

cd ../sql_views
for f in *.sql; do psql -U postgres -d recruitment_db -f "$f"; done
```

### Step 3: Démarrer Dashboard (1 min)

```bash
cd dashboard
python -m venv venv
source venv/bin/activate  # (Windows: venv\Scripts\activate)
pip install -r requirements.txt
streamlit run dashboard_rh.py
```

### Step 4: Accéder (< 1 min)

```
Navigateur: http://localhost:8501
```

---

## 📊 Vous Êtes Connecté! Que Faire?

### 🎯 Voir les KPIs

Dashboard affiche 4 cartes principales:
1. **👤 Total Candidats** - Nombre candidats en base
2. **📢 Offres Ouvertes** - Nombre offres actives
3. **✅ Taux Acceptation** - % candidats acceptés
4. **⏱️ Délai Moyen** - Jours pour décision

### 📈 Voir les Graphiques

Scroll down pour voir 6 visualisations:
1. **Top 10 Offres** - Offres + populaires
2. **Taux A/R** - Acceptation vs Rejet
3. **Entretiens/RH** - Charge par recruteur
4. **Distribution Délais** - Courbe temps
5. **Top 15 Skills** - Compétences demandées
6. **CV/Domaine** - Répartition candidats

### 📋 Voir les Données Brutes

Cliquez sur tabs en bas pour détails:
- Offres
- Candidats  
- Entretiens
- Compétences

---

## 💡 Premiers Usages

### Recruiter: "Quelle offre attire le plus?"

→ Voir graphique **Top 10 Offres**  
→ Cliquer pour détails  
→ Comparer acceptance rates

### HR Manager: "Charge mon équipe?"

→ Voir section **Charge RH**  
→ Identifier RH surchargés  
→ Rééquilibrer interviews

### Sourcing: "Où trouver Python devs?"

→ Aller tab **Compétences**  
→ Scroll → Voir **Top Skills**  
→ Ou filtrer dans tab données

### Executive: "State du recrutement?"

→ Lire **4 KPI cards en haut**  
→ Elles résument tout!

---

## 📚 Documentation Rapide

| Doc | Lire si... | Temps |
|-----|-----------|-------|
| README.md | Vous voulez aperçu | 5 min |
| EXECUTIVE_SUMMARY.md | Vous présentez direction | 10 min |
| BI_RH_DOCUMENTATION.md | Vous voulez détails | 30 min |
| DATA_DICTIONARY.md | Vous modifiez vues | 30 min |
| INSTALLATION_GUIDE.md | Ça ne marche pas | 20 min |

---

## 🆘 Ça Ne Marche Pas?

### ❌ "Permission denied"

```bash
# Assurez-vous dans le bon dossier:
cd bi_rh_project
ls  # Doit voir: sql_views/, sql_facts_dimensions/, dashboard/
```

### ❌ "Cannot connect to database"

```bash
# Vérifier PostgreSQL lancé:
psql -U postgres -c "SELECT 1;"
# Si erreur → Relancer PostgreSQL (voir tâche système)

# Vérifier .env:
cat dashboard/.env
# Doit avoir:
# DB_HOST=localhost
# DB_PORT=5432
# DB_NAME=recruitment_db
# DB_USER=postgres
# DB_PASSWORD=...
```

### ❌ "Table doesn't exist"

```bash
# Re-charger structure SQL:
bash install_bi_rh.sh
# Ou si manuel, vérifier ordre (dims before facts)
```

### ❌ "Streamlit won't start"

```bash
# Vérifier virtualenv activé:
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run dashboard_rh.py
```

**Pas de solution?** → Voir INSTALLATION_GUIDE.md section Troubleshooting

---

## 📊 6 KPIs Expliqués (30 sec each)

### KPI #1: Candidats par Offre
```
Quoi: Nombre candidatures par offre
Pourquoi: Identifier offres attractives
Action: Améliorer description des offres peu demandées
```

### KPI #2: Taux Acceptation
```
Quoi: % candidats acceptant offre
Pourquoi: Mesurer qualité recrutement
Action: > 50% bon | < 30% problème
```

### KPI #3: Délai Recrutement
```
Quoi: Jours entre publication et décision
Pourquoi: Optimiser processus
Action: < 30j bon | > 45j bottleneck
```

### KPI #4: Entretiens/RH
```
Quoi: Charge par recruteur par jour
Pourquoi: Équilibrer travail
Action: 5-8 entretiens/jour optimal
```

### KPI #5: Top Skills
```
Quoi: Compétences les + demandées
Pourquoi: Market intelligence
Action: Ajuster sourcing/formation
```

### KPI #6: CV/Domaine
```
Quoi: Offre candidats par domaine
Pourquoi: Identifier talents disponibles
Action: Où recruter? Où hard to fill?
```

---

## 🔧 Personnalisation (Advanced)

### Ajouter New KPI

1. Créer `sql_views/v_kpi_new_metric.sql`
2. Inclure header (grain, formule)
3. Tester: `psql -d recruitment_db -f ...`
4. Ajouter au dashboard:

```python
df_new = fetch_kpi_data("SELECT * FROM v_kpi_new_metric LIMIT 10")
st.dataframe(df_new)
```

### Modifier Couleurs

```python
# Dans dashboard_rh.py, ligne ~100:
color_continuous_scale='Blues'  # Changer à 'Reds', 'Greens', etc
```

### Ajouter Filtre

```python
# Ajouter sidebar:
selected_domain = st.sidebar.selectbox("Domain", ["All", "Tech", "Sales"])

# Utiliser dans query:
query = f"SELECT * FROM v_kpi_* WHERE domain = '{selected_domain}'"
```

---

## 📞 Besoin d'Aide?

| Question | Réponse |
|----------|--------|
| Où trouver KPI spécifique? | Scroll dashboard ou tab "Compétences" |
| Comment exporter données? | Click droit sur table → Copy |
| Peut-on ajouter plus de KPIs? | Oui! Voir Personnalisation |
| Peut-on utiliser Power BI? | Oui, Phase 2 (connecter DB directement) |
| Comment mettre à jour données? | Données viennent de source DB (automatic) |

---

## ⚡ Commandes Utiles

```bash
# Redémarrer dashboard (si changement code)
# Appuyer 'R' dans terminal Streamlit

# Vider cache
streamlit run dashboard_rh.py --logger.level=debug

# Vérifier santé base
psql -U postgres -d recruitment_db -c "SELECT COUNT(*) FROM dim_time;"

# Sauvegarder base
pg_dump -U postgres recruitment_db > backup.sql

# Restaurer base
psql -U postgres recruitment_db < backup.sql
```

---

## 📈 Métriques de Succès

Après déploiement, vérifiant:

- ✅ Dashboard charge (< 5 sec)
- ✅ KPI cards affichent nombres
- ✅ 6 graphs se dessinent
- ✅ Tables remplissent
- ✅ Pas d'erreurs rouges

Si tout ✅ → **Succès!** 🎉

---

## 🎓 Ressources

- **Architecture:** TECHNICAL_DEEP_DIVE.md
- **Déploiement complet:** DEPLOYMENT_CHECKLIST.md
- **Données détaillées:** DATA_DICTIONARY.md
- **Troubleshooting:** INSTALLATION_GUIDE.md

---

## 🚀 Prochaine Étape

Une fois dashboard fonctionnel:

1. **Adapter** pour vos besoins (modifier vues, ajouter KPIs)
2. **Former** votre équipe RH
3. **Monitorer** régulièrement
4. **Planifier Phase 2** (alertes, ML, Power BI)

---

**C'est tout! Vous êtes maintenant sur BI RH! 🎊**

Questions? Voir documentation/ ou email bi-rh@company.com

---

**Version:** 1.0 | **Status:** ✅ Ready | **Time:** Jan 2025
