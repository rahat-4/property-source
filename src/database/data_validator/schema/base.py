from src.database.data_validator.fields.base import BaseField
from src.database.data_validator.fields.common import *
from src.database.data_validator.fields.relation_manager import ForeignFieldManager
from copy import copy
from src.utils.error_handlers.validations import ValidationError

from src.database.connector import database
from src.database.dispatch.signal import PRE_CREATE, POST_CREATE

EXCLUDE = "exclude"
INCLUDE = "include"
RAISE_ERROR = "raise_error"
UNKNOWN = {EXCLUDE, INCLUDE, RAISE_ERROR}


class MetaSchema(type):
    def __new__(cls, name, bases, attrs):
        meta = attrs.pop("Meta", type("Meta", (), {}))
        fields = {k: v for k, v in attrs.items() if isinstance(v, BaseField)}
        attrs["fields"] = fields
        attrs["Meta"] = meta
        return super().__new__(cls, name, bases, attrs)


# * Migration mixing class,
# ? Description: This class will use all of migration related methods like Create Table and Change fields name, type etc
class MigrationMixin:
    async def create_table(self, **kwargs):
        db = await self.get_db()
        schema = await self.clone()
        return await db.create_table(
            self.__class__.__name__, self.fields, schema, **kwargs
        )


class DBActionMixin:
    async def get_db(self):
        try:
            return await database.get_db(self.Meta.db)
        except AttributeError:
            return await database.get_db("postgres")
            raise AttributeError("Database not found in Meta")

    # *Event trigger using Signal
    async def trigger_event(self, event, **kwargs):
        return await event.send(sender=self.__class__, **kwargs)

    async def create(self, data, only: list = None):
        await self.trigger_event(PRE_CREATE, data=data)
        db = await self.get_db()
        data = await self.to_db_value(data, db.db_type)
        schema = await self.clone()
        new_data = await db.create(schema, data, only=only)
        await self.trigger_event(POST_CREATE, data=new_data)
        return new_data

    async def update(self, filter: dict, data: dict, only: list = None):
        db = await self.get_db()
        data = await self.to_db_value(data, db.db_type, True)
        return await db.update(self.__class__.__name__, filter, data, upsert=False)

    async def delete(self, filter: dict):
        db = await self.get_db()
        return await db.delete(self.__class__.__name__, filter)

    async def find(
        self,
        filter: dict = None,
        fields: list = None,
        exclude: list = None,
        limit: int = None,
        skip: int = None,
    ):
        db = await self.get_db()
        print("DB ---------> ", db)
        schema = await self.clone()
        attrs = {}
        if fields:
            attrs["fields"] = fields
        if exclude:
            attrs["exclude"] = exclude
        if limit:
            attrs["limit"] = limit
        if skip:
            attrs["skip"] = skip
        if filter:
            attrs["filter"] = filter
        return await db.find(model_name=self.__class__.__name__, schema=schema, **attrs)


class Schema(DBActionMixin, MigrationMixin, metaclass=MetaSchema):
    def __init__(self):
        self.identifier = (
            self.Meta.identifier
            if hasattr(self.Meta, "identifier")
            else self.__class__.__name__
        )
        for field_name, field_value in self.get_fields().items():
            if field_value.__class__.__name__ == "Relation":
                if field_value.reference == "self":
                    field_value.reference = self.__class__
                    ForeignFieldManager().add_relation(
                        self.__class__, field_name, field_value, self.__class__
                    )
                else:
                    if (
                        self.__class__.__name__ == "Models"
                        or self.__class__.__name__ == "Fields"
                    ):
                        ForeignFieldManager().add_relation(
                            field_value.reference,
                            field_name,
                            field_value,
                            self.__class__,
                        )

    def get_fields(self):
        return copy(self.fields)

    async def get_outer_fields(self):
        return ForeignFieldManager().get_relations(self.__class__)

    async def clone(self):
        new_class = self.__class__.__new__(self.__class__)
        return new_class

    async def unknown_fields(self, data, fields=None) -> list[str]:
        fields = fields or self.fields
        _unknown_fields = []
        for field_name, value in data.items():
            if field_name not in fields:
                _unknown_fields.append(field_name)
        return _unknown_fields

    async def validate(self, data, fields=None):
        if fields is None:
            fields = self.fields
        unknown_fields = await self.unknown_fields(data, fields)
        errors = {}
        for field_name, field in fields.items():
            if field_name == "attributes":
                print(field.reference.type)
            try:
                data[field_name] = await field.validate(data.get(field_name))
                # if field.unique:
                #     filter = {field_name: data[field_name]}
                #     if await (await self.find(filter)).first() is not None:
                #         errors.update({field_name: [f"{field_name} already exists."]})
            except ValidationError as e:
                errors.update({field_name: e.get_error()})
        for unknown_field in unknown_fields:
            unknown_action = getattr(self.Meta, "unknown_action", RAISE_ERROR)
            if unknown_action:
                if EXCLUDE in unknown_action:
                    data.pop(unknown_field, None)
                elif INCLUDE in unknown_action:
                    continue
                elif RAISE_ERROR in unknown_action:
                    errors.update({unknown_field: [f"Unknown field."]})
        if errors:
            print(errors)
            errors = ValidationError(errors)
        return data, errors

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
        if isinstance(data, list):
            datas = []
            for item in data:
                datas.append(await self.from_db_value(item, type))
            return datas
        for field_name, value in data.items():
            try:
                value = await fields[field_name].from_db_value(value, type)
                data[field_name] = value
            except KeyError:
                data[field_name] = value
        return data
