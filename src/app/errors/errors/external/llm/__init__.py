from errors.errors.external.base_errors import ExternalNonCrashError
from constants.external import ExternalSource

class LLMSemanticValidationError(ExternalNonCrashError):
    def __init__(self,message:str):
        super().__init__(ExternalSource.LLM,"Invalid Semantic",message,0)
  

class LLMSyntaxValidationError(ExternalNonCrashError):
    def __init__(self,message:str):
        super().__init__(ExternalSource.LLM,"Invalid Syntax",message,0)