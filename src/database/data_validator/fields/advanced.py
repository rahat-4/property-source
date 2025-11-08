from typing import Union

from .base import BaseField
from src.utils.error_handlers.validations import ValidationError

from src.database.data_validator.fields.relation_types import (
    RelationType,
    OnDelete,
    OnUpdate,
)
import inspect, asyncpg, json


class Embedded(BaseField):
    """
    Field for string values
    Inherits from BaseField class and implements the validate method

    Args:
        max_length (int): Maximum length of the string
        pk (bool): If the field is a primary key
    """

    def __init__(self, reference: "EmbeddedSchema", **kwargs) -> None:
        super().__init__(**kwargs)  # Call the __init__ method of the BaseField class
        from src.database.data_validator.schema.embedded import EmbeddedSchema

        self.errors = []

        if not issubclass(reference, EmbeddedSchema):
            self.errors.append("Reference must be an EmbeddedSchema")
        self.reference = reference

    async def validate(self, value: dict | None) -> dict | None:
        """
        Validate the value of the field

        Args:
            value (dict): Value of the field. It should be a dictionary with the fields of the embedded schema as keys
        """
        value = super().validate(
            value
        )  # Call the validate method of the BaseField class for common validations
        if not isinstance(value, dict) and value is not None:
            self.errors.append("Field value must be a dictionary")
        if value is None:
            if self.errors:
                raise ValidationError(self.errors[0])
            return value
        schema = self.reference()
        validated_value, errors = await schema.validate(value)
        if errors:
            self.errors.append(errors)
        if self.errors:
            raise ValidationError(self.errors[0])
        return validated_value

    async def to_db_value(self, value: dict | None, db_type: str) -> dict | None:
        schema = self.reference()
        data = await schema.to_db_value(value, db_type)
        for field_name, field_value in schema.get_fields().items():
            if field_name not in data:
                data[field_name] = None
            else:
                data[field_name] = data[field_name]
        return data

    async def from_db_value(self, value: dict | None, db_type: str) -> dict | None:
        if isinstance(value, asyncpg.Record):
            value = dict(value)
        datas = {}
        fields = self.reference().get_fields()
        for field_name, field_value in fields.items():
            try:
                data = await field_value.from_db_value(value.get(field_name), db_type)
                datas[field_name] = data
            except:
                datas[field_name] = value
        return datas


class Json(BaseField):
    """
    Field for string values
    Inherits from BaseField class and implements the validate method

    Args:
        max_length (int): Maximum length of the string
        pk (bool): If the field is a primary key
    """

    def __init__(self, reference: "EmbeddedSchema", **kwargs) -> None:
        super().__init__(**kwargs)  # Call the __init__ method of the BaseField class
        from src.database.data_validator.schema.embedded import EmbeddedSchema

        self.errors = []

        if not issubclass(reference, EmbeddedSchema):
            self.errors.append("Reference must be an EmbeddedSchema")
        self.reference = reference

    async def validate(self, value: dict | None) -> dict | None:
        """
        Validate the value of the field

        Args:
            value (dict): Value of the field. It should be a dictionary with the fields of the embedded schema as keys
        """
        value = super().validate(
            value
        )  # Call the validate method of the BaseField class for common validations
        if not isinstance(value, dict) and value is not None:
            self.errors.append("Field value must be a dictionary")
        if value is None:
            if self.errors:
                raise ValidationError(self.errors[0])
            return value
        schema = self.reference()
        validated_value, errors = await schema.validate(value)
        if errors:
            self.errors.append(errors)
        if self.errors:
            raise ValidationError(self.errors[0])
        return validated_value

    async def to_db_value(self, value: dict | None, db_type: str) -> dict | None:
        if value is None:
            return value
        return json.dumps(value)

    async def convert_to_dict(self, value: str) -> dict:
        if isinstance(value, dict):
            return value
        value = json.loads(value)
        if isinstance(value, str):
            value = await self.convert_to_dict(value)
        return value

    async def from_db_value(self, value: dict | None, db_type: str) -> dict | None:
        if value is None:
            return value
        if isinstance(value, asyncpg.Record):
            value = dict(value)
        if isinstance(value, str):
            value = await self.convert_to_dict(value)
        values = {}
        for field_name, field in self.reference().get_fields().items():
            data = await field.from_db_value(value.get(field_name, ""), db_type)
            values[field_name] = data
        return values


class Relation(BaseField):
    def __init__(
        self,
        reference: "Schema",
        relation_type,
        on_delete=None,
        on_update=None,
        **kwargs
    ) -> None:
        super().__init__(**kwargs)
        from src.database.data_validator.schema.base import Schema

        self.errors = []

        if reference == "self":
            self.reference = "self"
        else:
            if not inspect.isclass(reference) or not issubclass(reference, Schema):
                self.errors.append("Reference must be a schema")
            self.reference = reference
        if relation_type not in RelationType:
            raise ValueError("Invalid relation type")
        if on_delete and on_delete not in OnDelete:
            raise ValueError("Invalid on delete action")
        if on_update and on_update not in OnUpdate:
            raise ValueError("Invalid on update action")
        self.on_delete = on_delete
        self.on_update = on_update
        self.type = relation_type.value
        if self.type == "one_to_one":
            self.unique = True

    async def validate(self, value: Union[str, int, None]) -> Union[str, int, None]:
        value = super().validate(value)
        if value is None:
            if self.errors:
                raise ValidationError(self.errors)
            return value
        if type(value) not in [int, str]:
            self.errors.append("Invalid value for relation")
        # instances = await self.reference().find(filter={"_id": value})
        # get_instance = await instances.first()
        # if not get_instance:
        #     self.errors.append("Instance not found")
        if self.errors:
            raise ValidationError(self.errors[0])
        return value

    async def to_db_value(
        self, value: Union[str, int, None], db_type: str
    ) -> Union[str, int, None]:
        return value

    async def from_db_value(
        self, value: Union[str, int, None], db_type: str
    ) -> Union[str, int, None]:
        return value
