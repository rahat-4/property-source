from aiohttp import web

from ...database.data_validator.schema import Schema
from ...database.data_validator.fields.common import EmailField, String

from .views import CrudView


class User(Schema):
    name = String(required=True, unique=True, min_length=3, max_length=10)
    email = EmailField(required=True, unique=True)


class UserView(CrudView):
    schema = User
    key = "id"

    async def get(self, *args, **kwargs):
        data = {"name": "test", "email": "test@test.com"}
        data, errors = await self.schema().validate(data)
        if errors:
            return web.json_response({"error": errors.get_error()}, status=422)
        return web.json_response(data, status=200)
