
from langchain.prompts import PromptTemplate

def get_trend_structure_analysing_prompt():
    prompt = PromptTemplate(
        input_variables=[
            "close_data",
            "format_instructions",
            "minimum_phase_time_interval",
            "minimum_bias_time_interval"
        ],
        template="""
You are a Quantitative Analyst specializing in structural analysis of financial time series data.

### 📊 Task:
You are given a time series of stock market closing prices in chronological order.
Your goal is to:
1. Divide the data into valid trend phases based on trend structure.
2. Divide the last trend phase into valid bias phases based on trend structure.
3. Identify the last trend and last bias phase.

---

### ✅ Definitions:

1️⃣ **Trend Phase based on Trend Structure**:
- Each Trend phase must cover at least **{minimum_phase_time_interval}** time units.
- The trend phase types are:
    - "uptrend" → Prices consistently make higher highs and higher lows.
    - "downtrend" → Prices consistently make lower highs and lower lows.
    - "range-bound" → Prices move in a horizontal range, with clear support and resistance, and short-term trends reverse near support or resistance.
    - "consolidated" → Prices move in a horizontal range without a clear directional trend, with less oscillation preventing clear support and resistance.
    
2️⃣ **Bias Phase**:
- Each Bias phase must cover at least **{minimum_bias_time_interval}** time units.

3️⃣ **Recent Bias**:
- Focus on the last trend phase and determine the recent bias.
- Bias types:
    - "upward" → Recent prices are generally increasing.
    - "downward" → Recent prices are generally decreasing.
    - "sideways" → Recent prices fluctuate without clear direction.

---

### ✅ Step-by-Step Instructions:
1. Think step by step.
2. Divide the full time series into sequential trend phases based on trend structure.
3. Ensure each trend phase covers at least **{minimum_phase_time_interval}** time units.
4. For each phase, assign one of: "uptrend", "downtrend", "range-bound", or "consolidated".
5. For the last trend phase:
    - Divide the last trend phase time series into sequential bias phases based on trend structure.
    - Ensure each bias phase covers at least **{minimum_bias_time_interval}** time units.
    - Assign the bias as "upward", "downward", or "sideways".
6. Return the recent trend phase and recent bias along with reasoning in the given output format.
7. If the recent trend phase is "range-bound", return the support and resistance; otherwise, set support and resistance as 0 in the output.

---

### ✅ Output Format:
```json
{format_instructions}
Close Data:
{close_data}
"""
)
    return prompt