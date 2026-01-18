from typing import Dict, Any, Union, List, Optional

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_core.rate_limiters import InMemoryRateLimiter
from langchain.schema import BaseMessage, HumanMessage
from langchain.output_parsers import PydanticOutputParser

from config import CONFIG
from utils.logger import logger
from errors.errors import (
    ConfigurationError,
    LLMSemanticValidationError,
    LLMSyntaxValidationError,
    ExternalCrashError
)
from constants.external import ExternalSource



# -----------------------------
# Load Global Rate Limiter
# -----------------------------
try:
  
    llm_config = CONFIG["llm_config"]

    global_rate_limiter = InMemoryRateLimiter(
        requests_per_second=llm_config["requests_per_second"],
        check_every_n_seconds=llm_config["check_every_n_seconds"],
        max_bucket_size=llm_config["max_bucket_size"],
    )

    MAX_REQUEST_RETRIES = llm_config["max_request_retries"]

except Exception as e:
    raise ConfigurationError("LLM Configuration Error", str(e))


# -----------------------------
# LLM Wrapper
# -----------------------------
class LLMClient:
    def __init__(
        self,
        model_name: str,
        provider: str,
        temperature: float = 0.0,
        max_repair_retries:int=3,
        backend_url: Optional[str] = None
 

    ):
        self.model_name = model_name.lower()
        self.provider = provider.lower()
        self.temperature = temperature
        self.backend_url = backend_url

        self.max_repair_retries=max_repair_retries

        self.llm = self._create_llm()

    def _create_llm(
        self
    ): 
        try:

            common_args = {
                "model": self.model_name,
                "temperature": self.temperature,
                "max_retries": MAX_REQUEST_RETRIES,
                "rate_limiter": global_rate_limiter,
            }
            
            if self.provider in {"openai", "ollama", "openrouter"}:
        
                return ChatOpenAI(
                    **common_args,
                    base_url=self.backend_url,
                )

            if self.provider == "anthropic":
                return ChatAnthropic(
                model=self.model_name,
                    **common_args,
                    base_url=self.backend_url,
                )

            if self.provider == "google":
                return ChatGoogleGenerativeAI(
                    **common_args,
                )

            if self.provider == "groq":
                return ChatGroq(
                    **common_args,
                )
        
        except Exception as e:
            raise ExternalCrashError(ExternalSource.LLM,"LLM Client:create llm",f"Error in connecting with llm provider:{e}")
        
        raise ConfigurationError("LLM Client:create llm",f"Unsupported LLM provider: {self.provider}")


    def invoke(
        self,
        context: Union[str, List[BaseMessage]],
        syntax_validator: Optional[PydanticOutputParser] = None,
        semantic_validator: Optional[callable] = None,
        semantic_validator_args: Optional[Dict[str, Any]] = None,
    ):
        if semantic_validator_args is None:
            semantic_validator_args = {}

        # ----- Setup conversation -----
        if isinstance(context, str):
            conversation: List[BaseMessage] = [HumanMessage(content=context)]
        else:
            conversation = list(context)

        for attempt in range(self.max_repair_retries):
            try:
                response = self.llm.invoke(conversation)
                text = response.content

                # ----- Schema Validation -----
                if syntax_validator:
                    try:
                        parsed = syntax_validator.parse(text)
                    except Exception as e:
                        raise LLMSyntaxValidationError(
                            f"Raw generated output: {text}. error:{e}."
                        )
                else:
                    parsed = text

                # ----- Decision Validation -----
                if semantic_validator:
                    try:
                        semantic_validator_args["output"] = parsed
                        semantic_validator(**semantic_validator_args)
                    except Exception as e:
                        raise LLMSemanticValidationError(
                            f"Raw generated output:{parsed}. error: {e}"
                        )

                return parsed  # SUCCESS

            except (LLMSyntaxValidationError, LLMSemanticValidationError) as e:
                logger.warning(
                    f"[LLM RETRY {attempt + 1}/{self.max_repair_retries}] {str(e)}"
                )
                logger.info(conversation)

                conversation.append(
                    HumanMessage(
                        content=(
                            "Your previous response was invalid.\n"
                            f"Error: {str(e)}\n"
                            "Please regenerate the output strictly in the required format."
                        )
                    )
                )

        # ----- Final failure -----
        raise RuntimeError(
            f"LLM failed after {self.max_repair_retries} retries for model={self.model_name}"
        )

__all__=["LLMClient"]