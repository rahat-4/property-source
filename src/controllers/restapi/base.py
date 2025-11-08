from aiohttp import web
from aiohttp.web_exceptions import HTTPNotFound, HTTPBadRequest

class BaseView(web.View):
    key = "_id"  # default key which is used to find a document
    schema = (
        None  # schema for validation of data, if None then its give an error on init
    )
    queryset = None  # queryset for the view to perform operations on the database

    def __init__(self, *args, **kwargs):
        if self.schema is None:
            pass
            # raise NotImplementedError("Schema is not defined")
        super().__init__(*args, **kwargs)

    @property
    async def _content(self) -> dict:
        """
        Returns the payload data of the request
        """
        content_type = self.request.content_type
        try:
            match content_type:
                case "application/json":
                    data = await self.request.json()
                case "application/x-www-form-urlencoded":
                    data = dict(await self.request.post())
                case "multipart/form-data":
                    data = dict(await self.request.post())
                case "text/plain":
                    data = await self.request.text()
                case _:
                    raise HTTPBadRequest(text="Unsupported Media Type")
        except HTTPBadRequest:
            raise HTTPBadRequest(text="Unsupported Media Type")
        except Exception as e:
            print(e)
            raise HTTPBadRequest(text="Invalid data")

        return data

    async def get(self, *args, **kwargs):
        raise web.HTTPMethodNotAllowed("GET", allowed_methods=["GET"])

    async def post(self, *args, **kwargs):
        raise web.HTTPMethodNotAllowed("POST", allowed_methods=["POST"])

    async def put(self, *args, **kwargs):
        raise web.HTTPMethodNotAllowed("PUT", allowed_methods=["PUT"])

    async def patch(self, *args, **kwargs):
        raise web.HTTPMethodNotAllowed("PATCH", allowed_methods=["PATCH"])

    async def delete(self, *args, **kwargs):
        raise web.HTTPMethodNotAllowed("DELETE", allowed_methods=["DELETE"])