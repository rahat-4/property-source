from abc import ABC, abstractmethod

import asyncio

from src.utils.error_handlers.validations import ValidationError


class BaseField(ABC):
    """
    Base class for all fields.
    All fields should inherit from this class.

    Attributes:
        required (bool): Whether the field is required or not.
        nullable (bool): Whether the field can be null or not.
        unique (bool): Whether the field should be unique or not.
        choices (List): List of choices for the field.
        default (Any): Default value for the field.
        identifier (str): Identifier for the field.
        validators (List): List of validators for the field.
    """

    def __init__(
        self,
        *args,
        required: bool = True,
        nullable: bool = False,
        unique: bool = False,
        choices: iter = None,
        default: any = None,
        identifier: str = None,
        validators: list = None,
        **kwargs,
    ) -> None:
        self.required = required
        self.nullable = nullable
        self.unique = unique
        self.choices = choices
        self.default = default
        self.identifier = identifier or self.__class__.__name__
        self.validators = validators or []

        for key, value in kwargs.items():
            setattr(self, key, value)

        if unique:
            if not self.required:
                raise ValidationError("Unique fields must be required.")
            if self.default:
                raise ValidationError("Unique fields cannot have default values.")
            if self.nullable:
                raise ValidationError("Unique fields cannot be nullable.")

        if self.choices:
            asyncio.ensure_future(self._check_choices())

    # TODO: This function needs to be check again.
    def __setattr__(self, name: str, value: any) -> None:
        if name == "required" and value is True:
            self.nullable = False
        if name == "required" and value is False:
            self.nullable = True
        if name == "unique" and value is True:
            self.required = True
            self.nullable = False
        if name == "default" and value is True:
            self.unique = False
            self.required = False
            self.nullable = True

        super().__setattr__(name, value)

    def run_validators(self, value: any) -> None:
        """
        Run all the validators on the value and raise ValidationError if any of them fails.

        Args:
            value (Any): Value to be validated.
        """

        if self.choices:
            if value and value not in self.choices:
                self.errors.append(f"{value} not in {self.choices}")
        for validator in self.validators:
            errors = validator(value)
            if errors:
                self.errors.extend(errors)
        if self.errors:
            raise ValidationError(self.errors)

    @abstractmethod
    def validate(self, value: any) -> any:
        """
        Validate the value of the field. Return if it is valid or raise ValidationError.

        Args:
            value (Any): Value to be validated.
        """

        self.errors = []
        if self.default and value is None:
            return self.default
        if self.required and value is None:
            if not self.nullable:
                self.errors.append("This field is required.")
                return value

        self.run_validators(value)

        return value

    # TODO: This function needs to be modified.
    async def _check_choices(self, value=None) -> None:
        """
        Check if the value is in the choices list.

        Args:
            value (Any): Value to be checked.

        """
        if not isinstance(self.choices, list):
            if asyncio.iscoroutine(self.choices):
                self.choices = await self.choices()

                if not isinstance(self.choices, list):
                    raise TypeError("Final choices must be a list.")
            else:
                TypeError("Choices must be a list or a coroutine.")

        tasks = [self.validate(choice) for choice in self.choices]
        await asyncio.gather(*tasks)

        if value and value not in self.choices:
            self.errors.append(f"{value} not in {self.choices}")

    async def to_db_value(self, value: any, type: str) -> any:
        """
        Convert the value to a database value.

        Args:
            value (Any): Value to be converted.
            type (str): Type of the database.

        Returns:
            Any: Converted value.
        """
        return value

    async def from_db_value(self, value: any, type: str) -> any:
        """
        Convert the value from a database value.

        Args:
            value (Any): Value to be converted.
            type (str): Type of the database.

        Returns:
            Any: Converted value.
        """
        return value
