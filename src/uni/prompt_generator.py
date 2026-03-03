"""
UNI Prompt Generator

Convertit un prompt utilisateur simple en document UNI structuré.
"""

from typing import Optional
from uni.llm import LLMConfig, ResultGenerator
from uni.types import (
    Constraint,
    ConstraintType,
    ConstraintsBlock,
    ContextBlock,
    DataBlock,
    DataItem,
    IntentBlock,
    MetaBlock,
    OutputFormat,
    OutputSchemaBlock,
    PolicyBlock,
    PrivacyLevel,
    SafetyMode,
    TaskType,
    TrustLevel,
    UniDocument,
)


class PromptToUNIConverter:
    """Convertit un prompt simple en document UNI."""

    def __init__(self, llm_config: Optional[LLMConfig] = None):
        self.llm_config = llm_config
        self.generator = ResultGenerator(llm_config) if llm_config else None

    def convert(self, user_prompt: str, context: Optional[dict] = None) -> str:
        """
        Convertit un prompt utilisateur en document UNI.

        Args:
            user_prompt: Le prompt simple de l'utilisateur
            context: Contexte additionnel (optionnel)

        Returns:
            Document UNI au format string
        """
        if not self.generator:
            raise RuntimeError("LLM config required for conversion")

        # Créer le prompt de conversion
        conversion_prompt = self._build_conversion_prompt(user_prompt, context)

        # Appeler l'IA pour générer le document UNI
        response = self._call_llm(conversion_prompt)

        # Nettoyer et valider la réponse
        uni_document = self._clean_response(response)

        return uni_document

    def _build_conversion_prompt(
        self, user_prompt: str, context: Optional[dict]
    ) -> str:
        """Construit le prompt pour l'IA de conversion."""

        base_prompt = f"""Tu es un expert en création de documents UNI (Universal Neural Interface).

Ta mission : Convertir un prompt utilisateur simple en document UNI structuré.

PROMPT UTILISATEUR :
"{user_prompt}"

INSTRUCTIONS :
1. Analyse ce que l'utilisateur veut faire
2. Crée un document UNI complet avec TOUS les blocs requis
3. Déduis le task_type approprié (text_summarization, code_generation, question_answering, etc.)
4. Crée des contraintes pertinentes (longueur, format, etc.)
5. Définis un output_schema approprié

RÈGLES :
- Le document doit être valide et complet
- Utilise des contraintes STRICTES pour les aspects critiques
- Utilise des contraintes SOFT pour les préférences
- Adapte les règles au contexte de la tâche
- Sois précis dans les formulations

FORMAT DE SORTIE :
Retourne UNIQUEMENT le document UNI, sans explication, sans markdown, sans code block.

STRUCTURE ATTENDUE :
META
uni_version: 0.1
id: [unique-id]
task_type: [type approprié]

POLICY
safety_mode: standard
disallowed_actions: [actions pertinentes à interdire]
privacy: [public/internal/confidential]

INTENT
goal: [but clair]
success_criteria: [liste de critères]
failure_criteria: [liste de critères]

CONTEXT
environment: {{}}
assumptions: [liste]

CONSTRAINTS
- id: c1
  type: strict
  statement: [contrainte claire]
  verification: [comment vérifier]

DATA
trust_level: user
source_ref: user_prompt
text: |
  [données extraites ou référencées]

OUTPUT_SCHEMA
format: json
required_fields: [liste des champs]
"""

        if context:
            base_prompt += f"""

CONTEXTE ADDITIONNEL :
{context}
"""

        return base_prompt

    def _call_llm(self, prompt: str) -> str:
        """Appelle l'IA pour générer le document."""
        # Utiliser le ResultGenerator existant
        from uni.engine import UniEngine

        # Créer un document minimal pour la conversion
        temp_doc = UniDocument(
            meta=MetaBlock(
                uni_version="0.1", id="converter", task_type=TaskType.CUSTOM
            ),
            policy=PolicyBlock(
                safety_mode=SafetyMode.STANDARD,
                disallowed_actions=[],
                privacy=PrivacyLevel.INTERNAL,
            ),
            intent=IntentBlock(
                goal="Convertir un prompt en document UNI",
                success_criteria=["Document UNI valide généré"],
                failure_criteria=["Document incomplet ou invalide"],
            ),
            context=ContextBlock(environment={}),
            constraints=ConstraintsBlock(constraints=[]),
            data=DataBlock(
                items=[
                    DataItem(
                        trust_level=TrustLevel.USER,
                        source_ref="conversion",
                        content=prompt,
                    )
                ]
            ),
            output_schema=OutputSchemaBlock(
                format=OutputFormat.TEXT, required_fields=["document_uni"]
            ),
        )

        result = self.generator.generate(temp_doc)

        if isinstance(result.output, dict):
            return (
                result.output.get("document_uni")
                or result.output.get("text")
                or str(result.output)
            )
        elif isinstance(result.output, str):
            return result.output
        else:
            return str(result.output)

    def _clean_response(self, response: str) -> str:
        """Nettoie la réponse de l'IA."""
        # Enlever les code blocks markdown si présents
        lines = response.split("\n")

        # Chercher le début du document UNI
        start_idx = 0
        for i, line in enumerate(lines):
            if line.strip() == "META" or "uni_version" in line:
                start_idx = i
                break

        # Chercher la fin
        end_idx = len(lines)
        for i in range(len(lines) - 1, start_idx, -1):
            if lines[i].strip() and not lines[i].strip().startswith("```"):
                end_idx = i + 1
                break

        # Extraire le document
        uni_doc = "\n".join(lines[start_idx:end_idx])

        # Nettoyer
        uni_doc = uni_doc.strip()
        uni_doc = uni_doc.replace("```yaml", "")
        uni_doc = uni_doc.replace("```", "")
        uni_doc = uni_doc.strip()

        return uni_doc


class AutoUNIExecutor:
    """
    Système complet : Prompt → UNI → Exécution
    """

    def __init__(self, llm_config: LLMConfig):
        self.llm_config = llm_config
        self.converter = PromptToUNIConverter(llm_config)
        self.engine = UniEngine(llm_config)

    def execute(self, user_prompt: str, execute: bool = True) -> dict:
        """
        Pipeline complet : Prompt → UNI → Résultat

        Args:
            user_prompt: Le prompt utilisateur simple
            execute: Si True, exécute le document UNI

        Returns:
            Dict avec le document UNI généré et le résultat d'exécution
        """
        from uni.engine import UniEngine
        from uni.types import UniParseError, UniValidationError

        result = {
            "user_prompt": user_prompt,
            "uni_document": None,
            "parse_error": None,
            "validation_error": None,
            "execution_result": None,
            "success": False,
        }

        try:
            # Étape 1 : Convertir le prompt en document UNI
            print("📝 Génération du document UNI...")
            uni_document_str = self.converter.convert(user_prompt)
            result["uni_document"] = uni_document_str

            # Étape 2 : Parser le document
            print("🔍 Parsing du document...")
            parsed_doc = self.engine.parse_document(uni_document_str)

            # Étape 3 : Valider
            print("✅ Validation...")
            self.engine.validate_document(parsed_doc)

            if execute:
                # Étape 4 : Exécuter
                print("⚡ Exécution...")
                executed_doc = self.engine.execute_document(parsed_doc)
                result["execution_result"] = {
                    "output": executed_doc.result.output
                    if executed_doc.result
                    else None,
                    "confidence": executed_doc.result.confidence.value
                    if executed_doc.result
                    else None,
                    "constraints_report": [
                        {"id": r.id, "status": r.status, "evidence": r.evidence}
                        for r in (
                            executed_doc.result.constraints_report
                            if executed_doc.result
                            else []
                        )
                    ],
                }

            result["success"] = True
            print("✨ Terminé !")

        except UniParseError as e:
            result["parse_error"] = str(e)
            print(f"❌ Erreur de parsing: {e}")

        except UniValidationError as e:
            result["validation_error"] = str(e)
            print(f"❌ Erreur de validation: {e}")

        except Exception as e:
            result["execution_result"] = {"error": str(e)}
            print(f"❌ Erreur d'exécution: {e}")

        return result


# Import pour éviter les imports circulaires
from uni.engine import UniEngine
