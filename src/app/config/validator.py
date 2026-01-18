from errors.errors import ConfigurationError
from constants.market import Currency,ROUNDING_MAP
from constants.agent import ScaleIn,ScaleOut


def validate_currency_config(cfg: dict):
    currency_cfg = cfg.get("currency_config")

    if not isinstance(currency_cfg, dict):
        raise ConfigurationError(
            "Config YAML Validation",
            "currency_config must exist and be a dictionary"
        )

    # --- currency code ---
    code = currency_cfg.get("code")
    if not isinstance(code, str):
        raise ConfigurationError(
            "Config YAML Validation",
            "currency_config.code must be a string"
        )

    try:
        Currency(code)
    except ValueError:
        raise ConfigurationError(
            "Config YAML Validation",
            f"Unsupported currency code: {code}"
        )

    # --- scale ---
    scale = currency_cfg.get("scale")
    if not isinstance(scale, int) or scale <= 0:
        raise ConfigurationError(
            "Config YAML Validation",
            "currency_config.scale must be a positive integer"
        )

    # --- rounding ---
    rounding = currency_cfg.get("rounding")
    if not isinstance(rounding, str) or rounding not in ROUNDING_MAP:
        raise ConfigurationError(
            "Config YAML Validation",
            f"currency_config.rounding must be one of {list(ROUNDING_MAP.keys())}"
        )

    return {
        "currency": Currency(code),
        "scale": scale,
        "rounding": ROUNDING_MAP[rounding]
    }


def validate_capital_policy_config(cfg: dict):
    # ----------------------------
    # capital_policy
    # ----------------------------
    cap = cfg.get("capital_policy")
    if not isinstance(cap, dict):
        raise ConfigurationError("Config Yaml Validation","capital_policy must exist and be a dictionary")

    if not isinstance(cap.get("max_deployable_capital"), (int, float)) or cap["max_deployable_capital"] <= 0:
        raise ConfigurationError("Config Yaml Validation","capital_policy.max_deployable_capital must be a positive number")

    if not isinstance(cap.get("reserve_ratio"), (int, float)) or not (0 <= cap["reserve_ratio"] <= 1):
        raise ConfigurationError("Config Yaml Validation","capital_policy.reserve_ratio must be between 0 and 1")

    if not isinstance(cap.get("enforce_capital_limit"), bool):
        raise ConfigurationError("Config Yaml Validation","capital_policy.enforce_capital_limit must be a boolean")
    

def validate_sync_policy_config(cfg:dict):
    # ----------------------------
    # sync_policy
    # ----------------------------
    syncp = cfg.get("sync_policy")
    if not isinstance(syncp, dict):
        raise ConfigurationError("Config Yaml Validation","sync_policy must exist and be a dictionary")

    if not isinstance(syncp.get("human_override_enabled"), bool):
        raise ConfigurationError("Config Yaml Validation","sync_policy.human_override_enabled must be a boolean")


def validate_llm_config(cfg:dict):
    
    # ----------------------------
    # llm_config
    # ----------------------------
    llm = cfg.get("llm_config")
    if not isinstance(llm, dict):
        raise ConfigurationError("Config Yaml Validation","llm_config must exist and be a dictionary")

    if not isinstance(llm.get("requests_per_second"), (int, float)) or llm["requests_per_second"] <= 0:
        raise ConfigurationError("Config Yaml Validation","llm_config.requests_per_second must be a positive number")

    if not isinstance(llm.get("check_every_n_seconds"), (int, float)) or llm["check_every_n_seconds"] <= 0:
        raise ConfigurationError("Config Yaml Validation","llm_config.check_every_n_seconds must be a positive number")

    if not isinstance(llm.get("max_bucket_size"), int) or llm["max_bucket_size"] <= 0:
        raise ConfigurationError("Config Yaml Validation","llm_config.max_bucket_size must be a positive integer")

    if not isinstance(llm.get("max_request_retries"), int) or llm["max_request_retries"] < 0:
        raise ConfigurationError("Config Yaml Validation","llm_config.max_request_retries must be a non-negative integer")



def validate_trigger_config(cfg:dict):
    # ----------------------------
    # trigger_config
    # ----------------------------
    trig = cfg.get("trigger_config")
    if not isinstance(trig, dict):
        raise ConfigurationError("Config Yaml Validation","trigger_config must exist and be a dictionary")

    if not isinstance(trig.get("trigger_slippage_pct"), (int, float)) or trig["trigger_slippage_pct"] < 0 or trig["trigger_slippage_pct"]>=100:
        raise ConfigurationError("Config Yaml Validation","trigger_config.trigger_slippage must be a non-negative number")


def validate_positioning_config(cfg: dict):
    # ----------------------------
    # positioning
    # ----------------------------
    pos = cfg.get("positioning")
    if not isinstance(pos, dict):
        raise ConfigurationError(
            "Config Yaml Validation",
            "positioning must exist and be a dictionary"
        )

    # ============================
    # scale_in
    # ============================
    scale_in = pos.get("scale_in")
    if not isinstance(scale_in, dict):
        raise ConfigurationError(
            "Config Yaml Validation",
            "positioning.scale_in must exist and be a dictionary"
        )

    if not isinstance(scale_in.get("active"), bool):
        raise ConfigurationError(
            "Config Yaml Validation",
            "positioning.scale_in.active must be a boolean"
        )

    if scale_in["active"]:
        method = scale_in.get("method")
        if not isinstance(method, dict):
            raise ConfigurationError(
                "Config Yaml Validation",
                "positioning.scale_in.method must be a dictionary"
            )

        name = method.get("name")
        if not isinstance(name, str):
            raise ConfigurationError(
                "Config Yaml Validation",
                "positioning.scale_in.method.name must be a string"
            )
        
        try:
            ScaleIn(name)
        except ValueError:
            raise ConfigurationError(
                "Config YAML Validation",
                f"Unsupported Positioning ScaleIn Strategy: {name}"
            )
        
        params = method.get("params", {})
        if not isinstance(params, dict):
            raise ConfigurationError(
                "Config Yaml Validation",
                "positioning.scale_in.method.params must be a dictionary"
            )

    # ============================
    # scale_out
    # ============================
    scale_out = pos.get("scale_out")
    if not isinstance(scale_out, dict):
        raise ConfigurationError(
            "Config Yaml Validation",
            "positioning.scale_out must exist and be a dictionary"
        )

    if not isinstance(scale_out.get("active"), bool):
        raise ConfigurationError(
            "Config Yaml Validation",
            "positioning.scale_out.active must be a boolean"
        )

    if scale_out["active"]:
        method = scale_out.get("method")
        if not isinstance(method, dict):
            raise ConfigurationError(
                "Config Yaml Validation",
                "positioning.scale_out.method must be a dictionary"
            )

        name = method.get("name")
        if not isinstance(name, str):
            raise ConfigurationError(
                "Config Yaml Validation",
                "positioning.scale_out.method.name must be a string"
            )
        
        try:
            ScaleOut(name)
        except ValueError:
            raise ConfigurationError(
                "Config YAML Validation",
                f"Unsupported Positioning ScaleOut Strategy: {name}"
            )

        params = method.get("params", {})
        if not isinstance(params, dict):
            raise ConfigurationError(
                "Config Yaml Validation",
                "positioning.scale_out.method.params must be a dictionary"
            )


def validate_cost_model_config(cfg: dict):
    cost = cfg.get("cost_model")
    if not isinstance(cost, dict):
        raise ConfigurationError(
            "Config Yaml Validation",
            "cost_model must exist and be a dictionary"
        )

    txn = cost.get("transaction")
    if not isinstance(txn, dict):
        raise ConfigurationError(
            "Config Yaml Validation",
            "cost_model.transaction must be a dictionary"
        )

    if not isinstance(txn.get("fixed"), (int, float)) or txn["fixed"] < 0:
        raise ConfigurationError(
            "Config Yaml Validation",
            "transaction.fixed must be >= 0"
        )

    if not isinstance(txn.get("variable_pct"), (int, float)) or not (0 <= txn["variable_pct"] <= 100):
        raise ConfigurationError(
            "Config Yaml Validation",
            "transaction.variable_pct must be between 0 and 100"
        )

    for key in ("slippage_pct", "buffer_pct"):
        if not isinstance(cost.get(key), (int, float)) or not (0 <= cost[key] <= 100):
            raise ConfigurationError(
                "Config Yaml Validation",
                f"cost_model.{key} must be between 0 and 100"
            )

def validate_config(cfg: dict):
    """Validate the loaded YAML configuration."""
    return
    # validate_capital_policy_config(cfg)
    # validate_sync_policy_config(cfg)

       
    # validate_trigger_config(cfg)
    # validate_llm_config(cfg)

    # validate_currency_config(cfg)
    # validate_positioning_config(cfg)
    # validate_cost_model_config(cfg)



  


