from src.models.schemas import Models
from src.database.dv.schema import *
from src.database.dv.fields import *
from aiohttp import web
from src.utils.error_handlers.validation import ValidationError
from .restapi.views import CrudView
from aiohttp.web_exceptions import *

fields_map = {
    "string": String,
    "number": Number,
    "boolean": Boolean,
    "list": List,
    "embedded": Embedded,
    "json": Json,
    "relation": Relation,
    "email": Email,
    "url": Url,
}


async def create_dynamic_class(details):
    attributes = {}
    for item in details["fields"]:
        attributes[item["name"]] = fields_map[item["type"]](**item["criteria"])

    return type(details["name"], (schema.Schema,), attributes)


# class PRView(CrudView):
#     schema = Collection


class Crud(CrudView):
    schema = Models
    key = "_id"

    def __init__(self, *args, **kwargs):
        self.raw_schema = lambda: Models
        super().__init__(*args, **kwargs)

    async def post(self, *args, **kwargs):
        coll = await (
            await self.raw_schema().find(name=self.request.match_info.get("name"))
        ).first()
        if not coll:
            raise HTTPNotFound()
        self.schema = await create_dynamic_class(await coll.json())
        payload = await self._content
        data, errors = await self.schema.validate(payload)
        response = {"data": data}
        if errors:
            return web.json_response({"error": errors}, status=422)
        create = await self.schema.create(data)
        return web.json_response({"data": await create.to_dict()}, status=201)

    async def get_object(self, *args, **kwargs):
        coll = await (
            await self.raw_schema().find(name=self.request.match_info.get("name"))
        ).first()
        if not coll:
            raise HTTPNotFound()
        self.schema = await create_dynamic_class(await coll.to_dict())
        if self.request.match_info.get(self.key) is not None:
            queryset = {self.key: self.request.match_info.get(self.key)}
            data = await self.schema.dbaction.find_one(**queryset)
            if not data:
                raise HTTPNotFound()
            return data
        data = await self.schema.dbaction.find()
        return data