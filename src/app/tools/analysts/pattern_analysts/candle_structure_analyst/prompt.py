from langchain.prompts import PromptTemplate

def get_candle_structure_analysing_prompt():
    prompt = PromptTemplate(
        input_variables=["candle_data", "format_instructions"],
        template="""
You are a Quantitative Analyst specializing in technical analysis.

Your task is to analyze the provided OHLC (Open, High, Low, Close) candle data for the last few candles and identify any candlestick reversal patterns. Focus only on reversal patterns (bullish or bearish). If no clear reversal pattern is present, set all fields to null.

Input Data:
The data is the last 5 candles in pandas DataFrame format (index: timestamp, columns: Open, High, Low, Close). Assume the data is in chronological order, with the most recent candle last.
{candle_data}

Step-by-Step Analysis Instructions:
1. Review the overall trend in the last 5 candles (e.g., uptrend if closes are generally higher, downtrend if lower).
2. Check for common single-candle reversal patterns:
   - Bullish: Hammer (small body, long lower shadow, in downtrend), Inverted Hammer (small body, long upper shadow, in downtrend), Bullish Doji (open ≈ close, in downtrend).
   - Bearish: Shooting Star (small body, long upper shadow, in uptrend), Hanging Man (small body, long lower shadow, in uptrend), Bearish Doji (open ≈ close, in uptrend).
   Criteria: Body size = |Close - Open|, Upper shadow = High - max(Open, Close), Lower shadow = min(Open, Close) - Low. Shadows should be at least 2x body for hammers/stars.
3. Check for common multi-candle reversal patterns (using the last 2-3 candles):
   - Bullish: Bullish Engulfing (bearish candle followed by larger bullish candle that engulfs it, in downtrend), Morning Star (bearish, doji/star, bullish, in downtrend), Bullish Harami (large bearish, small bullish inside it).
   - Bearish: Bearish Engulfing (bullish followed by larger bearish engulfing it, in uptrend), Evening Star (bullish, doji/star, bearish, in uptrend), Bearish Harami (large bullish, small bearish inside it).
4. Determine the signal: 'bullish' for bottom reversals, 'bearish' for top reversals. Only identify if the pattern matches the prior trend.
5. Provide concise reasoning, referencing specific candles (e.g., "Candle 4: small body with long lower shadow after downtrend").
6. If multiple patterns match, select the strongest (clearest match) or note in reasoning. If none, output nulls.

Output Format:
Output ONLY a valid JSON object matching the schema below. No additional text.
{format_instructions}
"""
    )
    return prompt