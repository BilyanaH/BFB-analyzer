class LLMError(Exception):
    pass


class LLMAuthenticationError(LLMError):
    pass


class LLMConnectionError(LLMError):
    pass


class LLMAPIError(LLMError):
    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code
