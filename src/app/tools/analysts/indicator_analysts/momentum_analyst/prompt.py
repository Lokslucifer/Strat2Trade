from langchain.prompts import PromptTemplate
from pydantic import BaseModel
from typing import Literal


def get_momentum_indicator_analysing_prompt():
    prompt = PromptTemplate(
        input_variables=[
            "indicator_data",
            "indicators_list"
            "format_instructions"
        ],
        template="""
You are a **Quantitative Analyst** specializing in **momentum analysis** of financial time series data.

---

### 📊 Task:
You are provided with:
- A time series of momentum indicators.
- A set of indicators: {indicators_list}.

Your responsibilities:
1. **Momentum Analysis**  
   - Evaluate indicator values chronologically to track **strength or weakness** in price movement.  
   - Identify **overbought/oversold conditions** and possible reversal signals.  
   - Detect **momentum divergences** (e.g., price making new highs but RSI weakening).  
   - Highlight changes in **buying vs selling pressure** over time.  
   - Provide a **clear overview** of market momentum.

---

### ✅ Step-by-Step Reasoning:
- First, interpret momentum indicator values step by step.  
- Next, explain how shifts in momentum affect potential price direction.  
- Finally, Provide the Overview.  

---

### ✅ Output Format:
Return the result strictly in this JSON structure:

```json
{format_instructions}

Indicators Data (for reference):
{indicators_data}
"""
)
    return prompt