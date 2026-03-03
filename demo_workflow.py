#!/usr/bin/env python3
"""
Démonstration du workflow Prompt → UNI → Résultat
Version de démonstration (sans appel API réel)
"""

print("🎬 DÉMONSTRATION DU WORKFLOW PROMPT → UNI → RÉSULTAT\n")
print("=" * 70)

# Exemple d'entrée
user_prompt = "Résume cet article sur l'intelligence artificielle en 3 phrases maximum"

print(f"\n👤 ENTRÉE UTILISATEUR:")
print(f'   "{user_prompt}"\n')

# Le système génère automatiquement le document UNI
print("⚙️  ÉTAPE 1: Le système génère le document UNI...\n")

uni_document = """META
uni_version: 0.1
id: auto-gen-ai-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions: []
privacy: public

INTENT
goal: Résumer l'article sur l'intelligence artificielle
success_criteria:
  - Exactement 3 phrases
  - Capture les points essentiels
  - Langage accessible
failure_criteria:
  - Plus ou moins de 3 phrases
  - Hors sujet
  - Trop technique

CONTEXT
environment:
  domain: technologie
  audience: grand public

CONSTRAINTS
- id: c1
  type: strict
  statement: Exactement 3 phrases requises
  verification: sentence_count == 3

- id: c2
  type: soft
  statement: Langage accessible au grand public
  verification: readability_score > 70

DATA
trust_level: user
source_ref: user_input
text: |
  L'intelligence artificielle (IA) est un domaine de l'informatique
  qui vise à créer des machines capables de simuler l'intelligence
  humaine. Grâce à l'apprentissage automatique, les ordinateurs
  peuvent analyser des données et prendre des décisions de manière
  autonome. Cette technologie révolutionne de nombreux secteurs
  comme la santé, les transports et la finance. L'IA promet de
  résoudre des problèmes complexes mais soulève aussi des questions
  éthiques importantes concernant la vie privée et l'emploi.

OUTPUT_SCHEMA
format: json
required_fields:
  - resume
  - nombre_de_phrases
  - mots_cles
"""

print("📄 DOCUMENT UNI GÉNÉRÉ:")
print("-" * 70)
print(uni_document)
print("-" * 70)

print("\n⚙️  ÉTAPE 2: Le système parse et valide le document...\n")
print("   ✅ Document bien formé (YAML valide)")
print("   ✅ Tous les blocs requis présents")
print("   ✅ Contraintes définies correctement\n")

print("⚙️  ÉTAPE 3: Le système exécute avec l'IA...\n")

# Simulation du résultat
result = {
    "resume": "L'intelligence artificielle permet aux ordinateurs d'apprendre et de prendre des décisions autonomes. Elle transforme de nombreux secteurs comme la santé et les transports. Cette technologie soulève aussi des questions éthiques importantes.",
    "nombre_de_phrases": 3,
    "mots_cles": [
        "intelligence artificielle",
        "apprentissage automatique",
        "technologie",
        "éthique",
    ],
}

print("⚙️  ÉTAPE 4: Validation des contraintes...\n")

constraints_report = [
    {
        "id": "c1",
        "status": "pass",
        "evidence": "3 phrases détectées (exactement 3 requises)",
    },
    {
        "id": "c2",
        "status": "pass",
        "evidence": "Score de lisibilité: 78/100 (seuil: 70)",
    },
]

print("📊 RAPPORT DE CONTRAINTES:")
for report in constraints_report:
    icon = "✅" if report["status"] == "pass" else "❌"
    print(f"   {icon} {report['id']}: {report['evidence']}")

print(f"\n📤 RÉSULTAT FINAL:")
print("-" * 70)
import json

print(
    json.dumps(
        {
            "output": result,
            "constraints_report": constraints_report,
            "confidence": "high",
            "success": True,
        },
        indent=2,
        ensure_ascii=False,
    )
)
print("-" * 70)

print("\n" + "=" * 70)
print("✅ WORKFLOW COMPLÉTÉ AVEC SUCCÈS!")
print("=" * 70)

print(f"\n📝 RÉSUMÉ:")
print(f"   • Prompt utilisateur: {len(user_prompt)} caractères")
print(f"   • Document UNI généré: {len(uni_document.split(chr(10)))} lignes")
print(f"   • Contraintes définies: 2 (1 strict, 1 soft)")
print(f"   • Contraintes respectées: 2/2 ✅")
print(f"   • Nombre de phrases: {result['nombre_de_phrases']}/3")
print(f"   • Confiance: HIGH")

print(f"\n🎯 LE WORKFLOW FONCTIONNE:")
print(f"   Prompt simple → Document UNI structuré → Résultat validé")

print("\n💡 POUR UTILISER EN VRAI:")
print("   1. Avoir une clé API (KIMI/OpenAI/Anthropic)")
print("   2. Lancer: uni generate 'Ton prompt' --execute")
print("   3. Ou API: POST /generate avec le prompt")
