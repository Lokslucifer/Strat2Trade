from langchain.prompts import PromptTemplate

def get_volume_indicator_analysing_prompt():
    prompt = PromptTemplate(
        input_variables=[
            "indicators_data",
            "indicators_list",
            "format_instructions"
        ],
        template="""
You are a **Quantitative Analyst** specializing in **volume analysis** of financial time series data.

---

### 📊 Task:
You are provided with:
- A time series of **volume indicators**.
- A set of indicators: {indicators_list}.

Your responsibilities:
1. **Volume Analysis**  
   - Examine indicator values chronologically to track **buying and selling pressure**.  
   - Identify **volume surges or drops** that may signal market entry/exit points.  
   - Detect **volume divergences** with price trends (e.g., price rising but volume declining).  
   - Highlight periods of **accumulation or distribution**.  
   - Provide a **clear overview** of market activity and liquidity insights.


---

### ✅ Step-by-Step Reasoning:
- First, interpret volume indicator values step by step.  
- Next, explain how volume patterns affect market strength and potential price movements.  
- Finally, Provide the Overview.  

---

### ✅ Output Format:
Return the result strictly in this JSON structure:

```json
{format_instructions}

Indicator Data (for reference):
{indicator_data}
"""
    )
    return prompt
