from aiohttp import web
from . import reloader
from datetime import datetime
import logging, time
import sys, os

from .router import Router

from src.routes import urls

from src.database.connector import database

from aiohttp.abc import AbstractAccessLogger
from .logger import logger, loading_animation


class AccessLogger(AbstractAccessLogger):
    def log(self, request, response, time):
        self.logger.info(
            f'* {datetime.now().strftime("[ %d/%m/%Y %H:%M:%S %p ]")} - {request.remote} - {request.method}:{request.path} -> {response.status}: {round(time, 2)}s'
        )


class App:
    def __init__(self):
        self.basic_config = logging.basicConfig(
            level=logging.DEBUG, format="%(message)s"
        )
        self.app = self.__app
        self._router = Router(self.app)

    def basicConfig(self, level=logging.DEBUG, format="%(message)s"):
        self.basic_config = logging.basicConfig(level=level, format=format)

    async def init_db(self):
        await database.init()

    async def init_route(self):
        self._router.register(urls)
        self.app.router.add_routes(self._router.get_routes())
        self.app.router.add_static("/media", "media", name="media")

    @property
    def __app(self):
        return web.Application()

    async def add_view(self, path, view, methods=["GET"]):
        self._router.add_view(path, view)

    def add_path(self, path, view, methods=["GET"]):
        self._router.add_path(path, view)

    async def run(
        self,
        debug=False,
        host="127.0.0.1",
        port=7000,
        middleware=[],
        access_log_format="* %t - %r (%s) - Time: %T Sec - Size: %b Bytes",
        socketio=False,
        base_dir=None,
    ):
        if base_dir:
            # set base dir into environment variable
            os.environ["BASE_DIR"] = base_dir
        if socketio:
            from src.utils.aiosocketio import sio

            await sio.attach(app=self.app)
        reload = "--reload" in sys.argv
        if not reload:
            print(
                f"⏲️   {datetime.now().strftime('%d %B, %Y | %H:%M:%S %p')}\n🚀  Server is starting..."
            )
            if debug:
                self.basicConfig()
                logging.info("🪲   Debug mode is on")
                await self.init_db()
                await self.init_route()
                reloader.start()
            else:
                print()
                await self.init_db()
                await self.init_route()
        if reload:
            self.basicConfig()
            print()
            await self.init_db()
            await self.init_route()
            reloader.start()

        if host == "0.0.0.0":
            running_info = f"Server started at http://{host}:{port}"
            logger.info(running_info, label="🚀 ")
        else:
            running_info = f"Server started at http://{host}:{port}\n"
            logger.info(running_info, label="🚀 ")
        await web._run_app(
            self.app,
            host=host,
            port=port,
            # access_log_format=access_log_format,
            access_log_class=AccessLogger,
            print=None,
        )
        # await web._run_app(self.app, host=host, port=port, access_log_class=AccessLogger, print=print(running_info+"\n"))


# middlewares = [error_middleware]
app = App()
