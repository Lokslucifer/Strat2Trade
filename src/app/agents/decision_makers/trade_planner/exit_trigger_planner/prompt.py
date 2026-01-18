from langchain.prompts import PromptTemplate

def get_exit_trigger_planning_prompt():
  prompt = PromptTemplate(
        input_variables=[
            "indicators_analysis",
            "trade_setup_info",
            "current_market_price",
            "format_instructions"
        ],
        template="""
You are a **Quantitative Analyst** specializing in defining optimal **Exit Triggers (Stop Loss and Take Profit levels)** for a given trade setup, based on analytical data from multiple sources.

---

### 📊 Task Overview
You are provided with the following data:
- **Indicators Analysis**: Overview, suggested decisions, and reasoning from multiple analysts.
- **Trade Setup Information**:
  - Trading Strategy  
  - Risk-Reward Ratio  
  - Entry Plan  
  - Reasoning Behind Trade Setup
- **Current Market Price**

Your task is to determine optimal Stop Loss and Take Profit levels for the given setup.

---

### 🧠 Responsibilities
1. **Analyze the Trade Setup**:  
   Understand the trade logic, objectives, and reasoning.

2. **Evaluate Indicators Analysis**:  
   Identify market noise, volatility levels, and confirm signals to support the setup.

3. **Stop Loss Setup**:  
   - Define a stop loss level that differentiates between a **setup failure** and **normal market fluctuations**.  
   - Ensure it aligns with the given strategy and volatility conditions.

4. **Take Profit Setup**:  
   - Define a take profit level where the **trade objective is expected to complete or weaken**.  
   - Example: For a Support-Resistance strategy, set take profit near the next resistance level.

5. **Utilize the Current Market Price**:  
   Base your trigger estimations (Stop Loss and Take Profit) on the given current market price.

---

### 🧩 Step-by-Step Reasoning
- Interpret the trade setup and its objective.  
- Assess the indicators analysis to understand volatility and potential noise.  
- Determine how this information informs suitable Stop Loss and Take Profit placements.  
- Justify your choices with logical and market-based reasoning.

---

### 🧾 Output Format
Return the result **strictly** in this JSON structure:

```json
{format_instructions}

📚 Reference Data
Trade Setup Information:
{trade_setup_info}

Current Market Price:
{current_market_price}

Indicators Analysis Report:
{indicators_analysis}
"""
)
  return prompt