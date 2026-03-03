# 🎉 UNI - Workflow Prompt → UNI → Résultat

## ✅ IMPLÉMENTÉ !

Tu as raison, j'avais mal compris. Maintenant c'est CORRIGÉ !

---

## 🔄 Workflow Complet

```
PROMPT (Texte simple)
    ↓
[GENERATEUR UNI] ← IA convertit en document structuré
    ↓
DOCUMENT UNI (YAML structuré)
    ↓
[EXECUTEUR UNI] ← Parse, valide, exécute
    ↓
RÉSULTAT (JSON validé)
```

---

## 💻 Comment utiliser

### 1. CLI - Nouvelle commande

```bash
# Générer un document UNI
uni generate "Résume cet article en 3 phrases"

# Générer ET exécuter
uni generate "Résume cet article" --execute

# Générer et sauvegarder
uni generate "Résume cet article" -o mon-doc.uni
```

### 2. API - Nouvel endpoint

```bash
curl -X POST http://localhost:8888/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Résume cet article en 3 phrases",
    "api_key": "sk-xxx",
    "execute": true
  }'
```

### 3. Python

```python
from uni.prompt_generator import AutoUNIExecutor
from uni.llm import LLMConfig

executor = AutoUNIExecutor(LLMConfig(api_key="sk-xxx"))
result = executor.execute("Résume cet article", execute=True)

print(result["uni_document"])  # Document UNI généré
print(result["execution_result"])  # Résultat
```

---

## 📁 Nouveaux fichiers créés

1. **`src/uni/prompt_generator.py`**
   - `PromptToUNIConverter` : IA qui convertit prompt → UNI
   - `AutoUNIExecutor` : Pipeline complet

2. **Commande CLI** : `uni generate`

3. **Endpoint API** : `POST /generate`

4. **Documentation** : `WORKFLOW_PROMPT_TO_UNI.md`

---

## 🎯 Exemple concret

**Input :**
```
"Résume l'actualité tech de la semaine"
```

**Génération automatique :**
```yaml
META
uni_version: 0.1
id: auto-gen-tech-001
task_type: text_summarization

INTENT
goal: Résumer l'actualité tech de la semaine
success_criteria:
  - Points clés inclus
  - Langage accessible

CONSTRAINTS
- id: longueur
  type: strict
  statement: Maximum 200 mots
  verification: word_count <= 200

DATA
trust_level: user
source_ref: actualite_tech
text: |
  [Le contenu serait ici]

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
  - sources
```

**Exécution :**
```json
{
  "resume": "Cette semaine : nouveau modèle IA, faille de sécurité corrigée...",
  "sources": ["TechCrunch", "The Verge"],
  "constraints_report": [
    {"id": "longueur", "status": "pass"}
  ]
}
```

---

## ✅ C'est prêt !

Tu peux maintenant :
1. Écrire un prompt simple
2. L'IA crée automatiquement le document UNI
3. Le système l'exécute avec validation

**Le workflow Prompt → UNI → Résultat est complet !** 🎉
