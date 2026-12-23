class DatabaseError(Exception):
    def __init__(self, message: str, details: str = "") -> None:
        super().__init__(f"{message} ({details})" if details else message)
        self.details = details


class DatabaseConnectionError(DatabaseError):
    pass


class SqlExecutionError(DatabaseError):
    pass
