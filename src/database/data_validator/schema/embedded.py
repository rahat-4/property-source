# from src.database.connector import database
from copy import copy
from src.utils.error_handlers.validations import ValidationError

from .base import MigrationMixin

from src.database.connector import database


class EmbeddedMetaSchema(type):
    def __new__(cls, name, bases, attrs):
        from src.database.data_validator.fields.base import BaseField

        meta = attrs.pop("Meta", type("Meta", (), {}))
        fields = {k: v for k, v in attrs.items() if isinstance(v, BaseField)}
        attrs["Meta"] = meta
        attrs["fields"] = fields
        return super().__new__(cls, name, bases, attrs)


class EmbeddedSchema(MigrationMixin, metaclass=EmbeddedMetaSchema):
    """
    Base class for embedded schemas in the data validator module
    All embedded schemas should inherit from this class

    When to use: When you need to validate a dictionary with a specific structure

    Example:
        class Address(EmbeddedSchema):
            street = String()
            number = Integer()
            city = String()
            state = String()
            country = String()
    """

    # get the fields from the class attributes
    def get_fields(self):
        return copy(self.fields)

    # Clone the schema to avoid modifying the original schema
    async def clone(self) -> "EmbeddedSchema":
        new_class = self.__class__.__new__(
            self.__class__
        )  # Create a new instance of the class
        return new_class

    async def get_db(self):
        return database.get_db(self.Meta.db)

    async def unknown_fields(self, data) -> list[str]:
        """
        Get all unknown fields in the data
        Its useful to check if the data has any field that is not in the schema
        """
        _unknown_fields = []
        fields = self.fields
        for field_name, value in data.items():
            if field_name not in fields:
                _unknown_fields.append(field_name)
        return _unknown_fields

    async def validate(self, data, fields=None):
        if not fields:
            fields = self.fields
        unknown_fields = await self.unknown_fields(data)
        errors = {}
        new_data = {}
        for field_name, field in fields.items():
            try:
                new_data[field_name] = await field.validate(data.get(field_name))
            except ValidationError as e:
                errors.update({field_name: e.get_error()})
        for unknown_field in unknown_fields:
            errors.update({unknown_field: [f"Unknown field."]})
        if errors:
            errors = ValidationError(errors)
        return new_data, errors

    async def to_db_value(
        self, data: dict, type: str, for_update: bool = False
    ) -> dict:
        if for_update:
            fields = self.fields
            for field_name, value in data.items():
                value = await fields[field_name].to_db_value(value, type)
                data[field_name] = value
            return data

        for field_name, field in self.fields.items():
            value = data.get(field_name)
            data[field_name] = await field.to_db_value(value, type)
        return data

    async def from_db_value(self, data: dict, type: str) -> dict:
        fields = self.fields
        for field_name, value in data.items():
            try:
                value = await fields[field_name].from_db_value(value, type)
                data[field_name] = value
            except KeyError:
                data[field_name] = value
        return data
