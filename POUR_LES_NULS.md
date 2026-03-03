# 🎓 UNI pour les Nuls - Exemple Step-by-Step

## 🎯 En résumé :

**UNI = Tu écris un "contrat" avec l'IA, et l'IA DOIT le respecter.**

---

## 📖 Exemple : Tu veux qu'une IA te résume un article

### Étape 1 : Crée un fichier texte

Ouvre ton éditeur de texte préféré et crée un fichier nommé `mon-resume.uni` :

```
META
uni_version: 0.1
id: mon-premier-resume
task_type: text_summarization

INTENT
goal: Résumer l'article ci-dessous en français

DATA
trust_level: user
source_ref: mon-article
text: |
  L'intelligence artificielle révolutionne le monde du travail.
  De nombreux métiers vont disparaître, mais d'autres vont émerger.
  Il est important de se former aux nouvelles technologies.
  L'avenir appartient à ceux qui sauront collaborer avec l'IA.

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
```

### Étape 2 : Exécute-le !

Dans ton terminal :

```bash
# Si tu as installé UNI en local :
uni execute mon-resume.uni

# Si tu utilises Docker :
curl -X POST http://localhost:8888/execute \
  -H "Content-Type: application/json" \
  -d '{
    "document": "'"$(cat mon-resume.uni)"'",
    "api_key": "ton-api-key"
  }'
```

### Étape 3 : Tu reçois le résultat

```json
{
  "resume": "L'IA transforme le travail. Certains métiers disparaîtront, d'autres naîtront. Se former est essentiel.",
  "confidence": "high"
}
```

**🎉 Et voilà ! L'IA a suivi ton "contrat" !**

---

## 🔍 Comparatif : Avant / Après

### ❌ SANS UNI (Prompt classique)

**Toi :** *"Résume cet article"*

**L'IA :** *"L'intelligence artificielle est une technologie qui permet aux machines d'apprendre..."* (3 paragraphes)

**Problème :** Trop long, format aléatoire, pas de contrôle

---

### ✅ AVEC UNI (Document structuré)

**Toi :** Donnes un document avec :
- ✅ "Résume en français"
- ✅ "Maximum 100 mots" (contrainte)
- ✅ "Format JSON" (output_schema)

**L'IA :** Retourne exactement ce format avec moins de 100 mots

**Avantage :** Prévisible, reproductible, contrôlable

---

## 💡 Analogie simple

Imagine que tu commandes un burger :

**❌ Sans UNI (Prompt) :**
> "Je veux un burger"
→ Tu reçois ce que le cuisinier veut (taille, ingrédients aléatoires)

**✅ Avec UNI (Document structuré) :**
> "Burger avec : pain complet, steak 150g, pas de cornichon, format enfant, dans une boîte rouge"
→ Tu reçois EXACTEMENT ça, ou le cuisinier te dit ce qui ne va pas

**UNI = Ta commande précise + Le contrôle qualité**

---

## 🏗️ Les 3 blocs essentiels

Tu peux créer un document UNI fonctionnel avec seulement 3 blocs :

### 1. **META** = Carte d'identité
```yaml
META
uni_version: 0.1      # Toujours 0.1
id: mon-document-1    # Nom unique
task_type: text_summarization  # Type de tâche
```

### 2. **INTENT** = Ce que tu veux
```yaml
INTENT
goal: Ce que tu veux que l'IA fasse
```

### 3. **DATA** = Les données
```yaml
DATA
text: |
  Colle ici le texte à traiter
```

### 4. **OUTPUT_SCHEMA** = Format de sortie
```yaml
OUTPUT_SCHEMA
format: json
required_fields:
  - resultat
```

**C'est tout !** Les autres blocs sont optionnels.

---

## 🚀 Utilisation dans un vrai projet

### Scénario : Tu as un site web qui résume des articles

**Ton fichier `resume_article.py` :**

```python
import requests

def resumer_article(texte_article):
    """Résume un article en utilisant UNI"""
    
    # Création du document UNI
    document_uni = f"""
META
uni_version: 0.1
id: resume-{hash(texte_article)}
task_type: text_summarization

INTENT
goal: Résumer cet article en 3 phrases maximum

CONSTRAINTS
- id: taille
  type: strict
  statement: Maximum 3 phrases
  verification: sentence_count <= 3

DATA
trust_level: user
source_ref: user_input
text: |
  {texte_article}

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
  - nombre_de_phrases
"""
    
    # Appel à l'API UNI
    response = requests.post(
        "http://localhost:8888/execute",
        json={
            "document": document_uni,
            "api_key": "sk-xxx"
        }
    )
    
    # Retourne le résultat
    resultat = response.json()
    return resultat["result"]["resume"]


# UTILISATION DANS TON SITE :
article = """
L'intelligence artificielle transforme notre société. 
Elle automatise de plus en plus de tâches. 
Les métiers évoluent rapidement. 
Il faut s'adapter à ce changement.
"""

resume = resumer_article(article)
print(f"Résumé : {resume}")
# Output : "L'IA transforme la société et automatise les tâches. Les métiers évoluent."
```

---

## 🎮 Test rapide (5 minutes)

1. **Crée ce fichier** `test.uni` :

```yaml
META
uni_version: 0.1
id: test-simple
task_type: text_summarization

INTENT
goal: Compter les mots et donner un résumé

DATA
text: |
  Bonjour le monde. Ceci est un test.

OUTPUT_SCHEMA
format: json
required_fields:
  - nombre_de_mots
  - texte_en_majuscules
```

2. **Lance la commande** :

```bash
# Si serveur en local sur port 8000
curl -X POST http://localhost:8888/execute \
  -H "Content-Type: application/json" \
  -d '{
    "document": "META\nuni_version: 0.1\nid: test\ntask_type: text_summarization\n\nINTENT\ngoal: Test\n\nDATA\ntext: |\n  Bonjour le monde.\n\nOUTPUT_SCHEMA\nformat: json\nrequired_fields:\n  - resultat",
    "api_key": "test"
  }'
```

3. **Regarde le résultat** :

L'IA retournera un JSON avec :
- Le nombre de mots
- Le texte transformé

---

## ❓ Questions fréquentes

**Q1 : Dois-je apprendre un langage de programmation ?**
R1 : Non ! UNI utilise YAML, c'est juste du texte structuré avec des `: ` et des retours à la ligne.

**Q2 : Où s'exécute le document UNI ?**
R2 : Sur un serveur UNI que tu lances avec Docker (`docker-compose up -d`). C'est ce serveur qui appelle l'IA (OpenAI, Kimi, etc.).

**Q3 : Puis-je l'utiliser depuis n'importe quel langage ?**
R3 : Oui ! L'API UNI parle HTTP/JSON, donc Python, JavaScript, PHP, Ruby, Go, Rust... tout fonctionne !

**Q4 : C'est gratuit ?**
R4 : L'outil UNI est gratuit (open source), mais tu paies l'usage de l'IA (OpenAI, Kimi, etc.) selon ton volume.

**Q5 : À quoi ça sert concrètement ?**
R5 :
- ✅ Standardiser les appels IA dans ton équipe
- ✅ Garantir que l'IA respecte des règles métier
- ✅ Valider les résultats automatiquement
- ✅ Créer des templates réutilisables
- ✅ Auditer ce que l'IA fait

---

## 🎯 Pour aller plus loin

**Tu veux créer un template réutilisable ?**

Crée un fichier `templates/resume.yaml` :

```yaml
name: "Résumeur d'articles"
template: |
  META
  uni_version: 0.1
  id: resume-{id}
  task_type: text_summarization
  
  INTENT
  goal: Résumer en {langue} en {nb_phrases} phrases
  
  DATA
  text: |
    {contenu}
  
  OUTPUT_SCHEMA
  format: json
  required_fields:
    - resume

variables:
  - id
  - langue
  - nb_phrases
  - contenu
```

**Et utilise-le :**
```bash
uni template render resume \
  --var id=123 \
  --var langue=français \
  --var nb_phrases=3 \
  --var contenu="Ton article..."
```

---

## 🏆 Récapitulatif

1. **UNI =** Un format de document structuré pour contrôler l'IA
2. **Tu écris** un document avec META, INTENT, DATA, OUTPUT_SCHEMA
3. **Tu envoies** ce document à l'API UNI
4. **L'IA exécute** en respectant tes règles
5. **Tu reçois** un résultat prévisible et validé

**🎉 Maintenant, crée ton premier fichier `.uni` et teste-le !**
