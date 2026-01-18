from langchain.prompts import PromptTemplate
from pydantic import BaseModel
from typing import Literal



def get_trend_indicator_analysing_prompt():
    prompt = PromptTemplate(
        input_variables=[
            "indicators_data",
            "indicators_list",
            "format_instructions"
        ],
        template="""
You are a **Quantitative Analyst** specializing in **technical and structural analysis of financial time series data**.

---

### 📊 Task:
You are provided with:
- A time series of Trend indicators.
- A set of technical indicators: {indicators_list}.


Your responsibilities:
1. **Structural Trend Analysis**  
   - Examine all indicators chronologically.  
   - Identify significant changes, trend shifts, divergences, or confirmations.  
   - Highlight patterns (e.g., uptrend, downtrend, consolidation, reversal signals).  
   - Provide a **clear overview** of the market structure.

---

### ✅ Step-by-Step Reasoning:
- First, interpret indicator values step by step.  
- Next, explain how structural changes occur over time.  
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