from .base import BaseView

# from src.utils.error_handlers.validation import ValidationError
from aiohttp import web
from aiohttp.web_exceptions import HTTPNotFound, HTTPBadRequest


class CrudView(BaseView):
    async def get(self, *args, **kwargs):
        print("call get method")
        instance = await self.get_object()
        if instance:
            return web.json_response(instance, status=200)
            # return web.json_response(await instance.json(), status=200)
        raise HTTPNotFound()

    async def _method_is_available(self):
        key = self.request.match_info.get(self.key)
        if key is None:
            raise web.HTTPMethodNotAllowed("GET", allowed_methods=["GET"])

    async def post(self, *args, **kwargs):
        _payload = await self._content
        print(_payload)
        # payload = self.schema()
        # data, errors, warnings = await payload.validate()
        # response = {"data": data}
        # if errors:
        #     # raise ValidationError(errors)
        #     return web.json_response({"error": errors}, status=422)
        # elif warnings:
        #     response["warning"] = warnings
        # create = await payload.save()
        # return web.json_response({"_id": str(create)}, status=201)
        return web.json_response({"success": "Successfully created."}, status=201)

    async def put(self, *args, **kwargs):
        print("call put method")
        await self._method_is_available()
        instance = await self.get_object()
        data = await self._content
        # update = await instance.update(**data)
        print("updated_data", data)
        return web.json_response({"success": "Successfully updated."}, status=200)

    # async def options(self, *args, **kwargs):
    #     return web.json_response({}, status=200)

    async def delete(self, *args, **kwargs):
        await self._method_is_available()
        instance = await self.get_object()
        await instance.delete()
        return web.json_response({}, status=204)

    async def get_object(self):
        if self.request.match_info.get(self.key) is not None:
            # queryset = {self.key: self.request.match_info.get(self.key)}
            # data = await self.schema.dbaction.find_one(**queryset)
            data = {
                "_id": "1",
                "name": "test",
                "fields": [
                    {
                        "name": "name",
                        "type": "string",
                        "criteria": {"required": True, "unique": True},
                    }
                ],
            }
            if not data:
                raise HTTPNotFound()
            return data
        # data = await self.schema.dbaction.find()
        data = [
            {
                "_id": "1",
                "name": "test",
                "fields": [
                    {
                        "name": "name",
                        "type": "string",
                        "criteria": {"required": True, "unique": True},
                    }
                ],
            },
            {
                "_id": "2",
                "name": "test2",
                "fields": [
                    {
                        "name": "name",
                        "type": "string",
                        "criteria": {"required": True, "unique": True},
                    }
                ],
            },
        ]
        return data
