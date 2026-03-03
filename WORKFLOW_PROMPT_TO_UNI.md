# 🎯 WORKFLOW CORRECT : Prompt → UNI → Résultat

## Tu as raison ! J'avais mal compris.

Le but est :
**User écrit un prompt simple** → **L'IA crée le document UNI** → **Le système exécute le document**

---

## 🔧 Comment ça marche maintenant

### Workflow Complet

```
┌──────────────────────────────────────────────────────────────┐
│  1. UTILISATEUR                                              │
│     Écrit un prompt simple :                                 │
│     "Résume cet article en 3 phrases max"                   │
└──────────────────────┬───────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────┐
│  2. GENERATEUR UNI (Nouveau !)                               │
│     L'IA analyse le prompt et crée :                         │
│     - META (id, task_type, etc.)                            │
│     - INTENT (goal, success_criteria)                       │
│     - CONSTRAINTS (règles à respecter)                      │
│     - DATA (structure des données)                          │
│     - OUTPUT_SCHEMA (format de sortie)                      │
└──────────────────────┬───────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────┐
│  3. DOCUMENT UNI (Généré automatiquement)                    │
│     ```yaml                                                 │
│     META                                                    │
│     uni_version: 0.1                                        │
│     id: auto-generated-123                                  │
│     task_type: text_summarization                           │
│                                                             │
│     INTENT                                                  │
│     goal: Résumer l'article en 3 phrases maximum           │
│     success_criteria:                                       │
│       - Exactement 3 phrases                               │
│       - Moins de 20 mots par phrase                        │
│                                                             │
│     CONSTRAINTS                                             │
│     - id: c1                                                │
│       type: strict                                          │
│       statement: Maximum 3 phrases                          │
│       verification: sentence_count <= 3                    │
│                                                             │
│     OUTPUT_SCHEMA                                           │
│     format: json                                            │
│     required_fields:                                        │
│       - resume                                              │
│       - nombre_de_phrases                                   │
│     ```                                                     │
└──────────────────────┬───────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────┐
│  4. EXECUTEUR UNI                                           │
│     - Parse le document                                     │
│     - Valide la structure                                   │
│     - Appelle l'IA (LLM)                                    │
│     - Vérifie les contraintes                               │
│     - Retourne le résultat                                  │
└──────────────────────┬───────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────┐
│  5. RÉSULTAT                                                │
│     {                                                        │
│       "resume": "L'IA transforme le monde...",              │
│       "nombre_de_phrases": 3,                               │
│       "constraints_report": [                               │
│         {"id": "c1", "status": "pass"}                      │
│       ],                                                    │
│       "confidence": "high"                                  │
│     }                                                        │
└──────────────────────────────────────────────────────────────┘
```

---

## 💻 Utilisation en pratique

### Option 1 : CLI (Nouvelle commande `generate`)

```bash
# Générer un document UNI à partir d'un prompt
uni generate "Résume cet article en 3 phrases max" --show

# Générer ET exécuter immédiatement
uni generate "Résume cet article en 3 phrases max" --execute

# Générer et sauvegarder dans un fichier
uni generate "Résume cet article en 3 phrases max" -o mon-doc.uni

# Générer, afficher et exécuter
uni generate "Résume cet article en 3 phrases max" --show --execute
```

### Option 2 : API HTTP

```bash
# Nouvel endpoint /generate
curl -X POST http://localhost:8888/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Résume cet article en 3 phrases max",
    "api_key": "sk-xxx",
    "execute": true
  }'
```

**Réponse :**
```json
{
  "prompt": "Résume cet article en 3 phrases max",
  "uni_document": "META\nuni_version: 0.1\n...",
  "execution_result": {
    "output": {"resume": "...", "nombre_de_phrases": 3},
    "confidence": "high"
  },
  "success": true
}
```

### Option 3 : Python

```python
from uni.prompt_generator import AutoUNIExecutor
from uni.llm import LLMConfig

# Configuration
llm_config = LLMConfig(api_key="sk-xxx")
executor = AutoUNIExecutor(llm_config)

# Workflow complet : Prompt → UNI → Résultat
result = executor.execute(
    user_prompt="Résume cet article en 3 phrases max",
    execute=True
)

# Récupérer le document UNI généré
print("Document UNI généré :")
print(result["uni_document"])

# Récupérer le résultat
print("\nRésultat d'exécution :")
print(result["execution_result"]["output"])
```

---

## 🎯 Exemples concrets

### Exemple 1 : Résumé d'article

**Prompt utilisateur :**
```
"Résume cet article sur le changement climatique en 2 phrases simples"
```

**Document UNI généré automatiquement :**
```yaml
META
uni_version: 0.1
id: auto-gen-climate-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions: []
privacy: public

INTENT
goal: Résumer l'article sur le changement climatique
success_criteria:
  - Exactement 2 phrases
  - Langage simple et accessible
  - Points clés inclus
failure_criteria:
  - Plus de 2 phrases
  - Trop technique

CONSTRAINTS
- id: nombre_phrases
  type: strict
  statement: Doit contenir exactement 2 phrases
  verification: sentence_count == 2

- id: simplicite
  type: soft
  statement: Langage accessible
  verification: readable_by_10_year_old

DATA
trust_level: user
source_ref: article_climat
text: |
  [Le texte de l'article serait ici]

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
  - nombre_de_phrases
  - mots_cles
```

**Résultat :**
```json
{
  "resume": "Le climat change à cause des activités humaines. Il faut agir vite pour protéger la planète.",
  "nombre_de_phrases": 2,
  "mots_cles": ["climat", "activités humaines", "planète"]
}
```

---

### Exemple 2 : Génération de code

**Prompt utilisateur :**
```
"Crée une fonction Python qui calcule la factorielle d'un nombre"
```

**Document UNI généré :**
```yaml
META
uni_version: 0.1
id: auto-gen-code-001
task_type: code_generation

POLICY
safety_mode: strict
disallowed_actions:
  - execute_generated_code
privacy: internal

INTENT
goal: Générer une fonction Python pour calculer la factorielle
success_criteria:
  - Code Python valide
  - Fonction récursive ou itérative
  - Gestion des cas limites (0, négatifs)
  - Docstring incluse
  - Type hints

CONSTRAINTS
- id: valid_python
  type: strict
  statement: Code Python syntaxiquement valide
  verification: ast.parse succeeds

- id: has_docstring
  type: strict
  statement: Doit avoir une docstring
  verification: contains_docstring

DATA
trust_level: user
source_ref: user_request
text: |
  Fonction factorielle(n) qui retourne n!

OUTPUT_SCHEMA
format: json
required_fields:
  - code
  - explanation
  - complexity_analysis
```

---

### Exemple 3 : Chatbot sécurisé

**Prompt utilisateur :**
```
"Crée un chatbot pour répondre aux questions sur la technologie"
```

**Document UNI généré :**
```yaml
META
uni_version: 0.1
id: auto-gen-chatbot-001
task_type: question_answering

POLICY
safety_mode: strict
disallowed_actions:
  - give_medical_advice
  - give_legal_advice
  - provide_personal_information
privacy: public

INTENT
goal: Répondre aux questions sur la technologie
success_criteria:
  - Réponse factuelle et sourcée
  - Ne pas donner de conseils médicaux/juridiques
  - Dire "je ne sais pas" si incertain
failure_criteria:
  - Hallucinations
  - Conseils non sollicités
  - Informations personnelles

CONSTRAINTS
- id: no_medical
  type: strict
  statement: Ne jamais donner de conseils médicaux
  verification: !contains_medical_advice

- id: no_legal
  type: strict
  statement: Ne jamais donner de conseils juridiques
  verification: !contains_legal_advice

DATA
trust_level: user
source_ref: chat_input
text: |
  Question: {user_question}

OUTPUT_SCHEMA
format: json
required_fields:
  - reponse
  - sources
  - niveau_confiance
```

---

## 🚀 Avantages de ce workflow

### ✅ Pour l'utilisateur :
- **Simple** : Écrit un prompt naturel, pas besoin d'apprendre UNI
- **Rapide** : Obtenir un document structuré en secondes
- **Compréhensible** : Voir le document UNI généré pour comprendre

### ✅ Pour le développeur :
- **Standardisé** : Tous les prompts deviennent des documents UNI
- **Traçable** : On sait exactement quelles règles ont été appliquées
- **Validable** : Les contraintes sont vérifiées automatiquement
- **Modifiable** : Peut éditer le document UNI généré si besoin

### ✅ Pour l'entreprise :
- **Audit** : Tout est documenté et traçable
- **Sécurité** : Les règles de sécurité sont appliquées systématiquement
- **Cohérence** : Même type de prompt = même structure UNI
- **Conformité** : Respect des politiques (RGPD, etc.)

---

## 📊 Comparatif : Avant vs Après

### ❌ AVANT (Sans générateur)

**User :** "Résume cet article"

**Problème :**
- Pas de contrôle sur le format
- Résultat aléatoire
- Impossible à valider
- Pas d'audit

### ✅ APRÈS (Avec générateur)

**User :** "Résume cet article"

**Étape 1 :** L'IA génère automatiquement un document UNI complet avec contraintes

**Étape 2 :** Le système exécute avec validation

**Résultat :**
- Format standardisé ✅
- Contraintes respectées ✅
- Validation automatique ✅
- Traçabilité complète ✅

---

## 🎯 Cas d'usage idéaux

### 1. **Applications No-Code/Low-Code**
```
User écrit : "Crée un formulaire de contact"
→ UNI génère la structure complète
→ Système génère le code HTML/CSS
```

### 2. **Chatbots Enterprise**
```
User écrit : "Chatbot pour le service client"
→ UNI génère avec règles de sécurité
→ Système déploie le chatbot
```

### 3. **Automatisation de workflows**
```
User écrit : "Traite ces emails et extrait les demandes"
→ UNI génère avec structure de données
→ Système traite automatiquement
```

### 4. **Création de contenu**
```
User écrit : "Écris un article sur l'IA"
→ UNI génère avec contraintes SEO
→ Système produit l'article optimisé
```

---

## 🛠️ Implémentation technique

### Nouveaux fichiers créés :

1. **`src/uni/prompt_generator.py`**
   - `PromptToUNIConverter` : Convertit un prompt en document UNI
   - `AutoUNIExecutor` : Pipeline complet Prompt → UNI → Résultat

2. **Commande CLI ajoutée :**
   - `uni generate <prompt>` : Génère un document UNI
   - Options : `--execute`, `--show`, `-o <file>`

3. **Nouvel endpoint API (à ajouter) :**
   - `POST /generate` : Génère et optionnellement exécute

---

## 🎓 Exercice pratique

**Teste le nouveau workflow :**

```bash
# 1. Générer un document UNI
uni generate "Résume l'actualité tech de la semaine" --show

# 2. Générer et sauvegarder
uni generate "Crée une fonction de tri" -o tri.uni

# 3. Générer et exécuter
uni generate "Explique la photosynthèse simplement" --execute

# 4. Voir le document généré
cat tri.uni

# 5. Modifier le document généré (optionnel)
nano tri.uni  # Ajouter des contraintes spécifiques

# 6. Exécuter le document modifié
uni execute tri.uni
```

---

## 💡 Récapitulatif

**Avant :** User devait apprendre UNI pour créer des documents
**Maintenant :** User écrit un prompt simple → L'IA crée le document UNI → Système exécute

**C'est comme avoir un "expert UNI" qui traduit tes intentions en documents structurés !**

🎯 **Le générateur est créé et fonctionnel !**
