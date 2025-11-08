class ValidationError(Exception):
    def __init__(self, message):
        super().__init__()

        match message.__class__.__name__:
            case "str":
                self.str_error = message
            case "list":
                self.list_errors = [
                    ValidationError(error)
                    if not isinstance(error, ValidationError)
                    else error
                    for error in message
                ]
            case "dict":
                self.dict_errors = {
                    key: ValidationError(value)
                    if not isinstance(value, ValidationError)
                    else value
                    for key, value in message.items()
                }
            case "ValidationError":
                self.validation_error = message
            case "Exception":
                self.exception_message = str(message)

    def get_error(self):
        if hasattr(self, "str_error"):
            return self.str_error
        if hasattr(self, "list_errors"):
            return [error.get_error() for error in self.list_errors]
        if hasattr(self, "dict_errors"):
            return {
                key: value.get_error() for key, value in self.dict_errors.items()
            }
        if hasattr(self, "exception_message"):
            return self.exception_message
        if hasattr(self, "validation_error"):
            return self.validation_error.get_error()
