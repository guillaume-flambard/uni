# 🎯 UNI - Guide Ultra Simple

## Qu'est-ce que UNI ? (En 1 phrase)

**UNI = Un format de document qui dit à une IA exactement quoi faire, avec des règles strictes.**

Imagine : au lieu d'écrire "Résume ce texte", tu écris un document structuré qui dit :
- "Voici le but"
- "Voici les règles à respecter"
- "Voici les données"
- "Voici le format de sortie attendu"

L'IA suit TON document à la lettre.

---

## 🚀 Exemple Concret (Ton premier document UNI)

### Problème : Tu veux résumer un article

**❌ Sans UNI (prompt classique) :**
```
"Résume cet article sur l'IA"
```
→ Résultat aléatoire, pas de contrôle

**✅ Avec UNI :**
```uni
META
uni_version: 0.1
id: mon-resume-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions: []
privacy: public

INTENT
goal: Résumer l'article en français
success_criteria:
  - Moins de 100 mots
  - Langage simple
  - Points clés inclus
failure_criteria:
  - Plus de 100 mots
  - Hors sujet

CONSTRAINTS
- id: regle-1
  type: strict
  statement: Maximum 100 mots
  verification: word_count <= 100

DATA
trust_level: user
source_ref: article.txt
text: |
  [COPIE-COLLE TON ARTICLE ICI]

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
  - nombre_de_mots
  - points_cles
```

**Résultat :** L'IA retourne EXACTEMENT ce format JSON avec un résumé de moins de 100 mots.

---

## 📋 Les 10 blocs expliqués simplement

### 1. **META** = Carte d'identité du document
```yaml
uni_version: 0.1      # Version du format
id: mon-document-123  # Identifiant unique
task_type: text_summarization  # Type de tâche
locale: fr            # Langue
```

### 2. **POLICY** = Règles de sécurité
```yaml
safety_mode: standard           # Niveau de sécurité
disallowed_actions:             # Ce qui est INTERDIT
  - execute_code                # Ne pas exécuter de code
  - delete_files               # Ne pas supprimer de fichiers
privacy: public                # Confidentialité
```

### 3. **INTENT** = Ce que tu veux faire
```yaml
goal: Résumer un article en français
success_criteria:              # Comment réussir
  - Moins de 100 mots
  - Comprehensible par un enfant
failure_criteria:             # Comment échouer
  - Plus de 100 mots
  - Trop technique
```

### 4. **CONTEXT** = Informations d'environnement
```yaml
environment:
  langue: fr
  domaine: technologie
assumptions:                   # Ce qu'on suppose vrai
  - L'article est en français
```

### 5. **CONSTRAINTS** = Contraintes à respecter
```yaml
- id: regle-1
  type: strict                # STRICT = Obligatoire
  statement: Maximum 100 mots
  verification: word_count <= 100

- id: regle-2
  type: soft                  # SOFT = Recommandé
  statement: Utiliser un ton amical
  verification: tone == friendly
```

### 6. **DATA** = Les données à traiter
```yaml
trust_level: user             # Niveau de confiance
source_ref: article.txt       # Source des données
text: |                      # Contenu (après le |)
  Colle ton texte ici...
  Sur plusieurs lignes si besoin
```

### 7. **PLAN** (optionnel) = Étapes à suivre
```yaml
steps:
  - Lire l'article
  - Identifier les points clés
  - Rédiger le résumé
```

### 8. **TOOLS** (optionnel) = Outils disponibles
```yaml
tools:
  - name: calculator
    description: Pour faire des calculs
```

### 9. **OUTPUT_SCHEMA** = Format de sortie
```yaml
format: json                  # json, yaml, text, markdown
required_fields:              # Champs obligatoires
  - resume
  - nombre_de_mots
```

### 10. **RESULT** = Généré automatiquement
```yaml
output:
  resume: "Le résumé ici..."
  nombre_de_mots: 45
constraints_report:
  - id: regle-1
    status: pass              # ✅ Respecté
    evidence: "45 mots"
confidence: high
```

---

## 💻 Comment l'utiliser dans ton projet ?

### Option 1 : CLI (Ligne de commande)

```bash
# 1. Créer un fichier .uni
cat > mon-document.uni << 'EOF'
META
uni_version: 0.1
id: test-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions: []
privacy: public

INTENT
goal: Résumer ce texte
success_criteria:
  - Court
failure_criteria:
  - Long

CONTEXT
environment: {}

CONSTRAINTS
- id: c1
  type: strict
  statement: Max 50 mots
  verification: word_count <= 50

DATA
trust_level: user
source_ref: stdin
text: |
  L'intelligence artificielle transforme notre monde.
  Elle permet d'automatiser des tâches complexes.
  Cependant, elle pose aussi des questions éthiques.

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
EOF

# 2. Valider le document
uni validate mon-document.uni

# 3. Exécuter (génère le résultat)
uni execute mon-document.uni

# 4. Voir la structure
uni parse mon-document.uni
```

### Option 2 : API HTTP (Depuis ton code)

**Python :**
```python
import requests

# Ton document UNI
document = """
META
uni_version: 0.1
id: resume-ia
task_type: text_summarization

INTENT
goal: Résumer ce texte
success_criteria:
  - Moins de 50 mots

DATA
trust_level: user
source_ref: api
text: |
  L'IA transforme notre monde...

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
"""

# Envoyer à l'API
response = requests.post(
    "http://localhost:8888/execute",
    json={
        "document": document,
        "api_key": "ton-api-key"
    }
)

# Récupérer le résultat
result = response.json()
print(result["result"]["resume"])
```

**JavaScript :**
```javascript
const response = await fetch('http://localhost:8888/execute', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    document: monDocumentUNI,
    api_key: 'ton-api-key'
  })
});

const result = await response.json();
console.log(result.result.resume);
```

**cURL :**
```bash
curl -X POST http://localhost:8888/execute \
  -H "Content-Type: application/json" \
  -d '{
    "document": "META\n...",
    "api_key": "ton-api-key"
  }'
```

### Option 3 : Docker (Dans un projet existant)

**Dans ton docker-compose.yml :**
```yaml
version: '3.8'

services:
  ton-app:
    build: .
    ports:
      - "3000:3000"
    environment:
      - UNI_API_URL=http://uni:8000
    depends_on:
      - uni
  
  uni:
    image: uni-api:latest
    ports:
      - "8000:8000"
    environment:
      - KIMI_API_KEY=sk-xxx
```

**Dans ton code :**
```python
import requests

UNI_URL = "http://uni:8000"  # Nom du service Docker

def generer_resume(texte):
    document = f"""
META
uni_version: 0.1
id: resume-auto
task_type: text_summarization

INTENT
goal: Résumer ce texte

DATA
trust_level: user
source_ref: app
text: |
  {texte}

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
"""
    
    response = requests.post(
        f"{UNI_URL}/execute",
        json={
            "document": document,
            "api_key": "sk-xxx"
        }
    )
    
    return response.json()["result"]["resume"]

# Utilisation
mon_texte = "L'IA est en train de changer..."
resume = generer_resume(mon_texte)
print(resume)
```

---

## 🎯 Cas d'usage réels

### 1. **Chatbot intelligent**
```yaml
META
task_type: question_answering

POLICY
disallowed_actions:
  - give_medical_advice    # Interdit : conseils médicaux
  - give_legal_advice      # Interdit : conseils juridiques

INTENT
goal: Répondre aux questions sur la technologie

CONSTRAINTS
- type: strict
  statement: Toujours dire si pas sûr
  
DATA
text: |
  Question: {{question_utilisateur}}
```

### 2. **Générateur de code**
```yaml
META
task_type: code_generation

POLICY
disallowed_actions:
  - execute_generated_code  # Ne pas exécuter le code

INTENT
goal: Générer du code Python
success_criteria:
  - Code fonctionnel
  - Avec docstring
  - Type hints inclus

CONSTRAINTS
- type: strict
  statement: Code Python valide uniquement
  
DATA
text: |
  Crée une fonction qui calcule la moyenne d'une liste

OUTPUT_SCHEMA
required_fields:
  - code
  - tests
```

### 3. **Validation de données**
```yaml
META
task_type: data_extraction

INTENT
goal: Extraire les informations d'un email

CONSTRAINTS
- type: strict
  statement: Ne pas modifier les données
  
DATA
text: |
  Email: client@entreprise.fr
  Date: 2024-03-15
  Montant: 1500€

OUTPUT_SCHEMA
required_fields:
  - email
  - date
  - montant
```

---

## 🎓 Exercice pratique

**Objectif : Créer ton premier document UNI**

1. **Ouvre un terminal**
2. **Crée ce fichier :**
```bash
cat > mon-premier.uni << 'EOF'
META
uni_version: 0.1
id: exo-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions: []
privacy: public

INTENT
goal: Résumer en exactement 3 phrases
success_criteria:
  - Exactement 3 phrases
  - En français
failure_criteria:
  - Plus ou moins de 3 phrases

DATA
trust_level: user
source_ref: exo
text: |
  Le changement climatique est un défi majeur.
  Les températures augmentent chaque année.
  Les glaciers fondent à une vitesse alarmante.
  Il est urgent d'agir pour limiter le réchauffement.
  Chaque geste compte pour préserver notre planète.

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
  - nombre_de_phrases
EOF
```

3. **Valide-le :**
```bash
uni validate mon-premier.uni
```

4. **Exécute-le :**
```bash
uni execute mon-premier.uni
```

**Tu devrais voir un résultat JSON avec un résumé de 3 phrases !**

---

## ❓ FAQ

**Q: Pourquoi utiliser UNI au lieu d'un simple prompt ?**
R: UNI garantit que l'IA respecte TES règles (contraintes, format, sécurité). Un prompt classique est aléatoire.

**Q: Puis-je utiliser UNI avec n'importe quelle IA ?**
R: Oui ! L'API UNI fonctionne avec Kimi, OpenAI, Anthropic, Groq, etc.

**Q: Est-ce compliqué à installer ?**
R: Non ! Avec Docker : `docker-compose up -d` et c'est prêt.

**Q: Puis-je l'intégrer dans mon site web ?**
R: Oui ! Appelle l'API depuis ton frontend JavaScript.

---

## 📞 Besoin d'aide ?

```bash
# Voir toutes les commandes
uni --help

# Voir la documentation API
open http://localhost:8888/docs

# Tester rapidement
curl http://localhost:8888/health
```

**🎉 Tu es prêt ! Commence par créer un fichier `.uni` et teste-le !**
