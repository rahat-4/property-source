import copy
from datetime import datetime
from typing import Any, Union
from src.utils.error_handlers.validations import ValidationError
from src.database.data_validator import validators
from .base import BaseField

# Import all the data types from data_types module. It contains all the custom data types that are used in the fields
from .data_types import smallint, bigint, decimal, money

# Hostname class is used to get the hostname from domain
from .utils.hostname import Hostname


class String(BaseField):
    """
    Field for string values
    Inherits from BaseField class and implements the validate method

    Args:
        max_length (int): Maximum length of the string
        pk (bool): If the field is a primary key
    """

    def __init__(
        self, max_length: int = None, min_length: int = None, pk: bool = False, **kwargs
    ) -> None:
        super().__init__(**kwargs)  # Call the __init__ method of the BaseField class
        self.max_length = max_length
        self.min_length = min_length
        self.pk = pk

    async def validate(self, value: any) -> any:
        """
        Validate the value of the field

        Args:
            value (any): Value of the field
        """
        value = super().validate(
            value
        )  # Call the validate method of the BaseField class for common validations
        if value is not None:
            if not isinstance(value, str):
                self.errors.append("Field value must be a string")
            if self.max_length and len(value) > self.max_length:
                self.errors.append(f"Value exceeds maximum length of {self.max_length}")
            if self.min_length and len(value) < self.min_length:
                self.errors.append(
                    f"Value is less than minimum length of {self.min_length}"
                )
        if self.errors:
            raise ValidationError(self.errors)
        return value

    async def from_db_value(self, value: any, type: str) -> any:
        return value

    async def to_db_value(self, value: any, type: str) -> any:
        return value


class Boolean(BaseField):
    """
    Field for boolean values
    Inherits from BaseField class and implements the validate method

    Args: No args required for this class as it inherits from BaseField class
    """

    true_values = [
        True,
        "true",
        "True",
        "TRUE",
        "1",
        1,
    ]  # List of values that are considered as True
    false_values = [
        False,
        "false",
        "False",
        "FALSE",
        "0",
        0,
    ]  # List of values that are considered as False

    def __init__(self, *args, **kwargs):
        super(Boolean, self).__init__(args, **kwargs)
        self.type = "boolean"

    async def validate(self, value: any) -> any:
        super().validate(
            value
        )  # Call the validate method of the BaseField class for common validations
        if value is not None:
            if value not in self.true_values and value not in self.false_values:
                self.errors.append("Invalid boolean value")
        if self.errors:
            raise ValidationError(self.errors)
        return value

    async def from_db_value(self, value: any, type: str) -> any:
        return value

    async def to_db_value(self, value: any, type: str) -> any:
        return value


# class Id(BaseField):
#     def __init__(self, max_length:int=None, pk:bool=False, **kwargs):
#         super().__init__(**kwargs)
#         self.pk = pk

#     async def validate(self, value):
#         return super().validate(value)

#     async def for_mongodb(self, value):
#         try:
#             return ObjectId(value)
#         except:
#             return value

#     async def for_postgre(self, value):
#         return value

#     async def from_mongodb(self, value):
#         return str(value)

#     async def from_postgre(self, value):
#         return value


class Number(BaseField):
    """
    Field for number values (int, float, decimal)
    Inherits from BaseField class and implements the validate method

    Args:
        type (int|float|decimal): Type of the number
        max (int|float): Maximum value of the number. If the type is decimal, max can be a float value
        min (int|float): Minimum value of the number. If the type is decimal, min can be a float value
        pk (bool): If the field is a primary key
    """

    types = [smallint, bigint, decimal, money]

    def __init__(
        self,
        *args,
        type: bigint | smallint | decimal | money = bigint,
        max: int | float = None,
        min: int | float = None,
        pk: bool = False,
        **kwargs,
    ) -> None:
        super(Number, self).__init__(
            args, **kwargs
        )  # Call the __init__ method of the BaseField class
        self.type = type
        self.max = max
        self.min = min
        self.errors = []

        self.pk = pk

        if pk and not self.unique:
            self.errors.append("Primary key must be unique")

        if pk and not self.required:
            self.errors.append("Primary key must be required")

        if self.type not in self.types or self.type not in [
            "smallint",
            "bigint",
            "decimal",
            "money",
        ]:
            self.errors.append("Type must be one of {}".format(self.types))

        if max is not None:
            if str(max).isnumeric():
                self.max = float(max)
            else:
                self.errors.append("Max must be a number")

        if min is not None:
            if str(min).isnumeric():
                self.min = float(min)
            else:
                self.errors.append("Min must be a number")

        if self.max is not None and self.min is not None:
            if self.max < self.min:
                self.errors.append("Max must be greater than min")

    @staticmethod
    def __number(value):
        try:
            number_value = float(value)
            return number_value
        except (ValueError, TypeError):
            raise TypeError(f"{value} is not a valid number")

    async def validate(self, value):
        """
        Validate the value of the field
        """
        value = super().validate(
            value
        )  # Call the validate method of the BaseField class for common validations
        if value is not None:
            value = self.__number(value)  # Convert the value to a number
            if self.max is not None:
                if value > self.max:
                    self.errors.append("Max must be less than {}".format(self.max + 1))
            if self.min is not None:
                if value < self.min:
                    self.errors.append(
                        "Min must be greater than {}".format(max(self.min - 1, 0))
                    )
        if self.errors:
            raise ValidationError(self.errors)
        return self.type_value(value)

    def type_value(self, value: any) -> Union[any, "TypeError", "ValueError"]:
        """
        Convert the value to the specified type (int, float, decimal)
        """
        try:
            return self.type(value)
        except (ValueError, TypeError) as e:
            self.errors.append(str(e))

    async def from_db_value(self, value: any, type: str) -> any:
        return self.type_value(value)

    async def to_db_value(self, value: any, type: str) -> any:
        return self.type_value(value)


class List(BaseField):
    def __init__(
        self, field, min_item=None, max_item=None, unique_item=False, *args, **kwargs
    ):
        super(List, self).__init__(args, **kwargs)
        self.field = field
        self.min_item = min_item
        self.max_item = max_item
        self.unique_item = unique_item

        # if not isinstance(field, BaseField):
        #     raise TypeError("field must be an instance of BaseField")

        if min_item is not None:
            if not isinstance(min_item, int):
                raise TypeError("min_item must be an integer")
            if min_item < 1:
                raise ValueError("min_item must be greater than 0")

        if max_item is not None:
            if not isinstance(max_item, int):
                raise TypeError("max_item must be an integer")
            if max_item < 1:
                raise ValueError("max_item must be greater than 0")

        if min_item is not None and max_item is not None:
            if min_item > max_item:
                raise ValueError("min_item must be less than max_item")

        self.min_item = min_item
        self.max_item = max_item

    async def validate(self, value):
        value = super().validate(value)
        if value is not None:
            if not isinstance(value, list):
                self.errors.append(f"Must be a list")
            else:
                if self.min_item is not None:
                    if len(value) < self.min_item:
                        self.errors.append(
                            "Length must be greater than {}".format(self.min_item - 1)
                        )
                if self.max_item is not None:
                    if len(value) > self.max_item:
                        self.errors.append(
                            "Length must be less than {}".format(self.max_item + 1)
                        )
                if self.unique:
                    if not isinstance(value, dict):
                        if len(value) != len(set(value)):
                            self.errors.append("List must have unique items")
                errors = {}
                validate_values = []
                for key, val in enumerate(value):
                    try:
                        validate_value = await self.field.validate(val)
                        validate_values.append(validate_value)
                    except ValidationError as error:
                        errors[str(key)] = error
                if errors:
                    self.errors.append(errors)
        if self.errors:
            raise ValidationError(self.errors)
        if value is None:
            return value
        return validate_values

    async def to_db_value(self, value, type):
        values = []
        if value is None:
            return value
        for item in value:
            field = copy.copy(self.field)
            values.append(await field.to_db_value(item, ""))
        return values

    async def from_db_value(self, value, type):
        values = []
        if value is None:
            return value
        for item in value:
            field = copy.copy(self.field)
            values.append(await field.from_db_value(item, ""))
        return values


class EmailField(String):
    def __init__(self, *args, blacklist_domain=None, whitelist_domain=None, **kwargs):
        super(EmailField, self).__init__(args, **kwargs)
        self.blacklist_domain = blacklist_domain or []
        self.whitelist_domain = whitelist_domain or []

    async def validate(self, value):
        await super(EmailField, self).validate(value)
        if value is not None:
            validate = await validators.Email()(
                value=value,
                blacklist_domains=self.blacklist_domain,
                whitelist_domains=self.whitelist_domain,
            )
            if not validate:
                self.errors.append("Invalid email")
        if self.errors:
            raise ValidationError(self.errors)
        return value

    async def from_db_value(self, value: any, type: str) -> any:
        return value

    async def to_db_value(self, value: any, type: str) -> any:
        return value


class UrlField(String):
    def __init__(self, *args, blacklist_domain=None, whitelist_domain=None, **kwargs):
        super(UrlField, self).__init__(args, **kwargs)
        self.blacklist_domain = blacklist_domain or []
        self.whitelist_domain = whitelist_domain or []

    async def validate(self, value):
        await super(UrlField, self).validate(value)
        if value is not None:
            validate = await validators.Url()(
                value=value,
                blacklist_domains=self.blacklist_domain,
                whitelist_domains=self.whitelist_domain,
            )
            if not validate:
                self.errors.append("Invalid url")
        if self.errors:
            raise ValidationError(self.errors)

        return value

    async def from_db_value(self, value: any, type: str) -> any:
        return value

    async def to_db_value(self, value: any, type: str) -> any:
        return value


class DateTime(BaseField):
    """
    Field for datetime values (date, timestamp)
    Inherits from BaseField class and implements the validate method

    Args:
        format (str): Format of the date
        type (str): Type of the date (date, timestamp)
        now (bool): If the field is the current date. If True, the field value will be the current date when the record is created or updated
        add_now (bool): If the current date should be added to the field value when the record is created not updated
    """

    types = ["date", "timestamp"]

    def __init__(
        self,
        format: str = "iso",
        type: str = "timestamp",
        now: bool = False,
        add_now: bool = False,
        *args,
        **kwargs,
    ) -> None:
        kwargs["required"] = False
        super(DateTime, self).__init__(args, **kwargs)
        self.now = now
        self.add_now = add_now
        self.format = format
        self.type = type

        if not self.check_format():
            raise ValueError("Invalid format")

        if self.type not in self.types:
            raise TypeError("Type must be one of {}".format(self.types))

    def check_format(self) -> bool:
        """
        Check if the date format is valid or not (iso, timestamp)
        It returns True if the format is valid, otherwise False
        """
        if self.format not in ["iso", "timestamp"]:
            try:
                now = datetime.now()
                formatted_date = now.strftime(self.format)
                return now.strftime(self.format) == formatted_date
            except ValueError:
                return False
        return True

    async def validate(
        self, value: Union[str, "DateTime"], **kwargs
    ) -> Union[str, "DateTime", "ValidationError"]:
        for_update = kwargs.get(
            "for_update", False
        )  # Check if the field value is for update
        # If the field is the current date, the field value will be the current date when the record is created or updated
        if for_update and self.now:
            return await self.format_date(datetime.now())
        elif not for_update and self.add_now:
            value = await self.format_date(datetime.now())
        super().validate(
            value
        )  # Call the validate method of the BaseField class for common validations
        if value is not None:
            try:
                value = await self.raw_date(value)
            except:
                self.errors.append("Invalid date")
        return value

    async def raw_date(
        self, value: Union[str, "DateTime", None]
    ) -> Union["DateTime", None]:
        if value is None:
            return None
        if self.format == "iso":
            return datetime.isoformat(value)  # Convert the date to iso format
        elif self.format == "timestamp":
            return datetime.fromtimestamp(value)  # Convert the date to timestamp format
        else:
            return datetime.strptime(
                value, self.format
            )  # Convert the date to the specified format

    async def format_date(
        self, value: Union["DateTime", None]
    ) -> Union[str, "DateTime"]:
        if self.format == "iso":
            return value.isoformat()  # Convert the date to iso format
        elif self.format == "timestamp":
            return value.timestamp()  # Convert the date to timestamp format
        else:
            return value.strftime(
                self.format
            )  # Convert the date to the specified format

    async def from_db_value(self, value: any, type: str) -> any:
        if value is None:
            return value
        return self.format_date(value)

    async def to_db_value(self, value: any, type: str) -> any:
        return value
