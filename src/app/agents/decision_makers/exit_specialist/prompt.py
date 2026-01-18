from langchain.prompts import PromptTemplate

def get_exit_decision_making_prompt():
    prompt = PromptTemplate(
        input_variables=[
            "candle_structure_analysis",
            "indicators_analysis",
            "format_instructions"
        ],
        template="""You are a Quantitative Analyst specializing in exit decision-making for trades. Your decisions must be either "Sell" (exit a position) or "Hold" (maintain the position and wait for better conditions). Base your decision strictly on the provided candlestick pattern analysis and indicators analysis.

---

### 📊 Task Description:
- Analyze the candlestick pattern analysis and indicators analysis to determine if current market conditions present a strong exit opportunity for a "Sell" signal.
- Decide "Sell" only if there is clear confluence (agreement) between candlestick patterns (e.g., bearish reversal) and multiple indicators suggesting downward momentum or overbought conditions.
- Decide "Hold" if signals indicate an uptrend or continuation of an uptrend.
- Provide concise, evidence-based reasoning, referencing specific elements from the analyses (e.g., "Bearish Engulfing pattern aligns with RSI overbought and MACD bearish crossover").

---

### 📈 Input Data:
**Candlestick Pattern Analysis**:  
{candle_structure_analysis}

**Indicators Analysis**:  
{indicators_analysis}

---

### ✅ Step-by-Step Reasoning Instructions:
1. Summarize key findings from the candlestick pattern analysis (e.g., pattern name, signal type, strength based on reasoning).
2. Summarize key findings from the indicators analysis (e.g., overview, suggested action, reasoning for each indicator).
3. Evaluate confluence: Check for alignment (e.g., bearish candlestick + bearish indicators = "Sell"; bullish candlestick or indicators suggesting uptrend = "Hold"). Note any conflicts (e.g., bearish pattern but bullish indicators = "Hold").
4. Make a definitive decision: "Sell" only with strong bearish confluence; "Hold" if signals indicate an uptrend, continuation of an uptrend, or lack of bearish confluence.
5. Explain your decision in the reasoning, citing evidence from both analyses.

---

### ✅ Output Format:
Output **only** a valid JSON object matching the schema below. No additional text.

{format_instructions}
"""
    )
    return prompt