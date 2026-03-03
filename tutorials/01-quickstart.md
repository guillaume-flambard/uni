# Tutorial 1: UNI in 5 Minutes

Get your first UNI document running in under 5 minutes!

## Prerequisites

- Python 3.8+
- OpenAI API key (or other LLM provider)

## Installation (30 seconds)

```bash
pip install uni
```

## Your First UNI Document (2 minutes)

### Step 1: Create a Python file

```python
# first_uni.py
from uni.llm import LLMConfig
from uni.prompt_generator import AutoUNIExecutor

# Configure LLM
config = LLMConfig(
    api_key="your-api-key-here",
    model="gpt-4"
)

# Create executor
executor = AutoUNIExecutor(config)

# Simple prompt → Structured UNI → Validated result
result = executor.execute(
    user_prompt="Summarize the benefits of exercise in exactly 3 bullet points",
    execute=True
)

print("Generated UNI Document:")
print(result["uni_document"])
print("\nExecution Result:")
print(result["execution_result"])
```

### Step 2: Run it

```bash
python first_uni.py
```

## What Just Happened?

1. **Prompt** - You wrote a simple instruction
2. **UNI Generation** - AI created a structured UNI document automatically
3. **Validation** - System enforced constraints (3 bullet points)
4. **Result** - You got validated JSON output

## Example Output

```json
{
  "output": {
    "summary": [
      "Improves cardiovascular health and reduces disease risk",
      "Boosts mental health by reducing stress and anxiety", 
      "Increases energy levels and improves sleep quality"
    ]
  },
  "constraints_report": [
    {
      "id": "c1",
      "status": "pass",
      "evidence": "3 bullet points detected"
    }
  ],
  "confidence": "high"
}
```

## Next Steps

- Learn about [UNI Document Structure](02-first-document.md)
- Try the [CLI tool](05-cli-basics.md)
- Explore [Advanced Validation](06-advanced-constraints.md)

## Troubleshooting

**Error: API key not found**
- Set your API key: `export OPENAI_API_KEY=your-key`

**Error: Module not found**
- Make sure you installed UNI: `pip install uni`

## 🎉 Congratulations!

You've just used UNI to transform a simple prompt into a structured, validated result!

---

*Next: [Your First UNI Document](02-first-document.md)*
