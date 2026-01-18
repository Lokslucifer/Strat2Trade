from dataclasses import dataclass

@dataclass
class Strategy:
    id:int
    name:str
    overview:str
    identification_rule:str
    exit_rule:str
    exit_trigger_rule:str

s1 = Strategy(
    id=1,
    name="Trend Continuation Breakout",
    overview=(
        "Trades momentum expansion after price consolidates within an "
        "established trend. The edge comes from volatility expansion and "
        "participation after confirmation."
    ),
    identification_rule=(
        "A clear directional trend exists. Price consolidates near recent "
        "highs or lows with reduced volatility. A strong breakout beyond the "
        "consolidation range signals potential trend continuation."
    ),
    exit_rule=(
        "The strategy remains valid as long as price sustains acceptance "
        "beyond the breakout level and maintains trend structure. The "
        "strategy is considered invalid if price re-enters the consolidation "
        "range or breaks key trend structure."
    ),
    exit_trigger_rule=(
        "Initial stop-loss is placed at the breakout invalidation level, "
        "typically just inside the consolidation range or beyond the most "
        "recent swing point. Take-profit is set near areas of extension "
        "relative to recent volatility or prior structure, where momentum "
        "may weaken and continuation requires confirmation. As price moves "
        "in favor, stop-loss is trailed using higher lows or lower highs."
    )
)

s2 = Strategy(
    id=2,
    name="Pullback in Trend",
    overview=(
        "Enters during temporary counter-trend pullbacks within a strong "
        "directional trend, aiming to participate in trend continuation "
        "from favorable risk-reward locations."
    ),
    identification_rule=(
        "A clear directional trend is present. Price retraces against the "
        "trend in an orderly manner, respecting key structural levels such "
        "as prior swing highs/lows or trend support, indicating corrective "
        "price action rather than reversal."
    ),
    exit_rule=(
        "The strategy remains valid as long as the pullback holds above key "
        "trend structure and price continues to form higher lows or lower "
        "highs. The strategy is invalidated if the pullback breaks major "
        "structural levels or shifts market structure against the trend."
    ),
    exit_trigger_rule=(
        "Initial stop-loss is placed beyond the structural level that defines "
        "the pullback, where a break would invalidate the trend continuation "
        "thesis. Take-profit is set near prior swing highs/lows or areas of "
        "trend extension where momentum may slow and continuation requires "
        "confirmation. As price moves in favor, stop-loss is trailed using "
        "newly formed higher lows or lower highs in the direction of the trend."
    )
)

s3 = Strategy(
    id=3,
    name="Range Reversion",
    overview=(
        "Trades mean reversion within a balanced market where neither buyers "
        "nor sellers have sustained control. The edge comes from repeated "
        "failure of price to escape established boundaries."
    ),
    identification_rule=(
        "Price oscillates between well-defined range boundaries with no "
        "directional follow-through. Moves toward range extremes show "
        "rejection and diminishing momentum."
    ),
    exit_rule=(
        "The strategy remains valid as long as price continues to respect "
        "the established range boundaries and balance is maintained. The "
        "strategy is invalidated if price breaks and accepts beyond the "
        "range, signaling a transition to a trending regime."
    ),
    exit_trigger_rule=(
        "Initial stop-loss is placed just beyond the range boundary, where "
        "a sustained break would invalidate the mean reversion thesis. "
        "Take-profit is set near the opposite side of the range or around "
        "the range midpoint, where balance is typically restored. Stops may "
        "be tightened as price moves back toward equilibrium."
    )
)

s4 = Strategy(
    id=4,
    name="Trend Reversal",
    overview=(
        "Attempts to capture early regime changes after extended trends "
        "when the prevailing directional move begins to lose effectiveness."
    ),
    identification_rule=(
        "A mature trend shows signs of exhaustion, such as failure to make "
        "new extremes, increased volatility, or repeated rejection from "
        "key levels, suggesting weakening directional control."
    ),
    exit_rule=(
        "The strategy remains valid as long as price transitions into a new "
        "directional structure against the prior trend. The strategy is "
        "invalidated if price reasserts the original trend structure."
    ),
    exit_trigger_rule=(
        "Initial stop-loss is placed beyond the level that confirms reversal "
        "failure, typically above the last lower high or below the last "
        "higher low depending on direction. Take-profit is set as the new "
        "trend structure develops, near prior support or resistance zones "
        "where momentum may pause and confirmation is required."
    )
)


STRATEGIES=[s1,s2,s3,s4]

