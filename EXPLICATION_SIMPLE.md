# 🎯 COMPRENDRE UNI EN 2 MINUTES

## C'est quoi exactement ?

**UNI = Un "contrat" que tu donnes à une IA**

Tu écris un document qui dit :
1. **Voici ce que je veux** (INTENT)
2. **Voici les règles** (CONSTRAINTS)
3. **Voici les données** (DATA)
4. **Voici le format de sortie** (OUTPUT_SCHEMA)

L'IA **DOIT** respecter ce contrat, ou elle te dit ce qui ne va pas.

---

## 🎬 Scénario concret

### Tu veux créer un résumé automatique pour ton blog

**Sans UNI :** Tu écris "Résume cet article" → Résultat aléatoire à chaque fois

**Avec UNI :** Tu écris un document qui dit :
```
- Résume en français
- Exactement 3 phrases
- Maximum 20 mots par phrase
- Format JSON avec 3 champs
```

→ Résultat **toujours identique**, **toujours valide**

---

## 🔧 Comment ça marche en pratique ?

```
┌─────────────────────────────────────────────────────┐
│  1. TU CRÉES UN FICHIER .uni                        │
│     (Texte avec structure YAML)                     │
│                                                      │
│  2. TU L'ENVOIES AU SERVEUR UNI                     │
│     (Via API HTTP ou CLI)                           │
│                                                      │
│  3. LE SERVEUR UNI :                                │
│     a. Lit ton document                             │
│     b. Valide la structure                          │
│     c. Appelle l'IA (OpenAI/Kimi/etc.)              │
│     d. Vérifie que l'IA respecte les règles         │
│     e. Retourne le résultat                         │
│                                                      │
│  4. TU REÇOIS UN JSON                               │
│     Avec le résultat + rapport de validation        │
└─────────────────────────────────────────────────────┘
```

---

## 💻 Exemple minimal (copie-colle ce fichier)

Crée un fichier `test.uni` :

```yaml
META
uni_version: 0.1
id: mon-test
task_type: text_summarization

INTENT
goal: Compter les mots dans ce texte

DATA
text: |
  Bonjour monde. Ceci est un test simple.

OUTPUT_SCHEMA
format: json
required_fields:
  - nombre_de_mots
```

**Pour l'exécuter :**

```bash
# Option 1 : CLI (si installé localement)
uni execute test.uni

# Option 2 : API (si Docker lancé)
curl -X POST http://localhost:8888/execute \
  -H "Content-Type: application/json" \
  -d '{
    "document": "META\nuni_version: 0.1\nid: test\ntask_type: text_summarization\n\nINTENT\ngoal: Test\n\nDATA\ntext: |\n  Bonjour.\n\nOUTPUT_SCHEMA\nformat: json\nrequired_fields:\n  - resultat",
    "api_key": "test"
  }'
```

**Résultat attendu :**
```json
{
  "result": {
    "nombre_de_mots": 4
  },
  "confidence": "high"
}
```

---

## 🏗️ Architecture dans un vrai projet

### Ton Site Web (React/Vue/Angular)
```javascript
// Quand l'utilisateur clique "Résumer"
async function resumerArticle(texte) {
  const documentUNI = `
META
uni_version: 0.1
id: resume-${Date.now()}
task_type: text_summarization

INTENT
goal: Résumer en 3 phrases

DATA
text: |
  ${texte}

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
`;

  const response = await fetch('http://localhost:8888/execute', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      document: documentUNI,
      api_key: 'sk-xxx'
    })
  });
  
  const data = await response.json();
  return data.result.resume;  // "Voici le résumé..."
}
```

### Ton Application Python
```python
import requests

class ResumeGenerator:
    def __init__(self, uni_url="http://localhost:8888"):
        self.uni_url = uni_url
    
    def generate(self, article_text):
        document = f"""
META
uni_version: 0.1
id: resume-auto
task_type: text_summarization

INTENT
goal: Résumer cet article

CONSTRAINTS
- id: taille
  type: strict
  statement: Max 100 mots

DATA
text: |
  {article_text}

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
  - word_count
"""
        
        response = requests.post(
            f"{self.uni_url}/execute",
            json={"document": document, "api_key": "sk-xxx"}
        )
        
        return response.json()["result"]

# Usage
generator = ResumeGenerator()
result = generator.generate("Ton article ici...")
print(result["resume"])  # Résumé généré
```

---

## 📊 Schéma simple

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   TON APP    │────▶│ SERVEUR UNI  │────▶│   IA (LLM)   │
│              │     │              │     │              │
│ Envoie doc   │     │ Valide       │     │ Exécute      │
│ .uni         │     │ Appelle LLM  │     │ Retourne     │
│              │     │ Vérifie      │     │ résultat     │
└──────────────┘     └──────────────┘     └──────────────┘
       │                    │                    │
       │◀───────────────────│◀───────────────────│
       │                                            │
       └──── Reçoit JSON avec résultat + validation
```

---

## ✅ Checklist pour démarrer

1. **Lancer le serveur UNI :**
   ```bash
   cd /Users/memo/projects/uni/uni
   docker-compose up -d
   ```

2. **Créer un fichier .uni :**
   ```bash
   cat > test.uni << 'EOF'
   META
   uni_version: 0.1
   id: test
   task_type: text_summarization
   
   INTENT
   goal: Résume ce texte
   
   DATA
   text: |
     Ton texte ici
   
   OUTPUT_SCHEMA
   format: json
   required_fields:
     - resultat
   EOF
   ```

3. **Valider :**
   ```bash
   uni validate test.uni
   ```

4. **Exécuter :**
   ```bash
   # Via CLI
   uni execute test.uni
   
   # Via API
   curl -X POST http://localhost:8888/execute \
     -H "Content-Type: application/json" \
     -d '{"document": "...", "api_key": "test"}'
   ```

---

## 🎯 Récap en 3 phrases

1. **UNI est un format** de document structuré pour donner des instructions précises à une IA
2. **Tu écris** un fichier .uni avec META, INTENT, DATA, OUTPUT_SCHEMA
3. **Tu envoies** ce fichier au serveur UNI qui appelle l'IA et valide le résultat

---

## 📚 Documentation créée

1. **GUIDE_ULTRA_SIMPLE.md** → Guide étape par étape
2. **POUR_LES_NULS.md** → Explications pour débutants
3. **exemple-facile.uni** → Fichier d'exemple prêt à l'emploi (✅ validé !)
4. **DOCKER_SUMMARY.md** → Comment déployer

**🎉 Prochaine étape : Lis `GUIDE_ULTRA_SIMPLE.md` et teste le fichier `exemple-facile.uni` !**
