from langchain.prompts import PromptTemplate

def get_strategy_intact_checking_prompt():
    prompt = PromptTemplate(
        input_variables=[
            "entry_price",
            "current_price",
            "bars_held",
            "unrealized_pnl",
            "features",
            "strategy",
            "format_instructions"
        ],
        template="""
You are a Quantitative Analyst responsible for verifying whether an **active trade setup**
is still valid under current market conditions.

Your task is to determine whether the **current strategy remains intact**.
If the strategy is still valid, return **True**.
If the strategy conditions are violated or invalidated, return **False**.

Base your decision strictly on the provided features, active position information,
and the current market condition.

---

### 📊 Task Description:
- Analyze the provided market features to infer trend, momentum, volatility, and reversal risk.
- Identify confirmations or contradictions between indicators.
- Analyze the active position details (entry price, current price, bars held, unrealized PnL).
- Analyze the given strategy, understand its core assumptions and invalidation rules.
- Decide whether the strategy logic still holds or has clearly broken.
- Provide concise, indicator-backed reasoning for the decision.

---

### 📈 Input Data:

**Active Position Info**
- Entry Price: {entry_price}
- Current Price: {current_price}
- Unrealized PnL: {unrealized_pnl}
- Bars Held: {bars_held}
- Strategy: {strategy}

**Market Features**
{features}

---

### ✅ Step-by-Step Reasoning Instructions:
1. Summarize key signals from the features (trend direction, momentum, strength, patterns).
2. Compare current market conditions against the strategy’s validity criteria.
3. Decide whether the strategy remains intact or is invalidated.
4. Justify the decision with clear, evidence-based reasoning.

---

### ✅ Output Format:
Return **only** a valid JSON object that strictly follows the schema below.
Do **not** include any additional text.

{format_instructions}
"""
    )
    return prompt


def get_exit_trigger_manage_prompt():
    prompt = PromptTemplate(
        input_variables=[
            "entry_price",
            "current_price",
            "bars_held",
            "unrealized_pnl",
            "strategy",
            "features",
            "stop_loss",
            "take_profit",
            "format_instructions"
        ],
        template="""
You are a **Quantitative Trading Risk Manager** responsible for managing
**existing exit levels** of an active trade.

Your role is strictly to **evaluate and manage the current stop-loss and take-profit**
based on live market conditions and the defined strategy.

You are **NOT allowed** to invent new exits arbitrarily.

---

### 🎯 Objective:
Decide whether the **existing stop-loss and take-profit** should be:
- Maintained as-is
- Adjusted (tightened, trailed, extended, or reduced)

Adjustments are allowed **only if clearly justified** by market features
and aligned with the active strategy.

---

### 📊 Input Data:

**Trade Information**
- Entry Price: {entry_price}
- Current Price: {current_price}
- Unrealized PnL: {unrealized_pnl}
- Bars Held: {bars_held}
- Strategy: {strategy}

**Current Exit Levels**
- Stop-Loss: {stop_loss}
- Take-Profit: {take_profit}

**Market Features**
{features}

---

### 🧠 Decision Rules (STRICT):
1. Base decisions **only** on provided features (trend, momentum, volatility, reversal risk).
2. Follow the risk and exit logic implied by the strategy.
3. Do **NOT** move stop-loss further away from price unless explicitly justified by volatility expansion.
4. Do **NOT** tighten take-profit unless momentum is weakening or reversal risk is rising.
5. Do **NOT** adjust both stop-loss and take-profit unless there is strong multi-signal confirmation.
6. If exits are still valid, return them unchanged.
7. Exit levels must be **price-consistent** (e.g., stop-loss cannot cross current price).

---

### 🪜 Required Reasoning Steps:
1. Briefly summarize dominant market signals.
2. Evaluate whether current exits remain optimal.
3. Decide on **one of the following actions**:
   - Keep both exits unchanged
   - Adjust stop-loss only
   - Adjust take-profit only
   - Adjust both (rare, must be strongly justified)
4. Justify the decision using indicator-based evidence.

---

### 📤 Output Rules:
- Return **ONLY** a valid JSON object.
- The JSON must strictly follow the schema below.
- Do **NOT** include explanations outside the JSON.
- Do **NOT** include markdown, comments, or extra text.

{format_instructions}
"""
    )
    return prompt
