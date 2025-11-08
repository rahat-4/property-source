from aiohttp import web
import inspect


class Router:
    """
    Design Pattern: Singleton

    This class will store all the routes of our application.
    It will store all the routes in a single instance of the class.
    This will allow us to access all the routes from any part of the application.
    """

    _instance = None  # Store instance variable

    def __new__(cls, app, *args, **kwargs):
        """
        This method is called when we create an instance of the class.
        It will create a new instance of the class if it does not exist.
        If already exists, it will return the existing instance.
        This method we use to create a single instance.
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.route = list()  # List of routes
            cls._instance.app = app
        return cls._instance

    def register(self, routes) -> None:
        """
        This method will register the routes in the router.
        It will accept a list of routes or a single route.
        If a list is passed, it will iterate through the list and register the routes.
        If a single route is passed, it will register the route.

        :param routes: list or single route
        """
        if isinstance(routes, list):
            for route in routes:
                if isinstance(route, list):
                    self.register(route)
                    continue
                self.route.append(route)
        else:
            self.route.append(routes)

    def get_routes(self):
        """
        This method will return all the routes registered in the router.
        """
        routes = []
        for route in self.route:
            method, path, handler = (
                route.get("method", "GET").upper(),
                route.get("path"),
                route.get("handler"),
            )
            kwargs = {
                key: value
                for key, value in route.items()
                if key not in ["method", "path", "handler"]
            }
            if inspect.isclass(handler):
                routes.append(web.view(path, handler))
            else:
                match route.get("method", "GET").upper():
                    case "GET":
                        routes.append(web.get(path, handler, **kwargs))
                    case "POST":
                        routes.append(web.post(path, handler, **kwargs))
                    case "PUT":
                        routes.append(web.put(path, handler, **kwargs))
                    case "DELETE":
                        routes.append(web.delete(path, handler, **kwargs))
                    case _:
                        raise ValueError("Invalid method")
        return routes


def Group(prefix, routes):
    paths = []
    for route in routes:
        if isinstance(route, list):
            paths += Router.Group(prefix, route)
            continue
        route["path"] = prefix + route["path"]
        paths.append(route)
    return paths


def Path(path, handler, **kwargs):
    if inspect.isclass(handler):
        if issubclass(handler, web.View):
            return {"path": path, "handler": handler}
        else:
            raise TypeError("Invalid handler type")
    elif inspect.isfunction(handler):
        method = kwargs.get("method", "GET").upper()
        route = {"path": path, "handler": handler, "method": method, **kwargs}
        return route
    else:
        raise TypeError("Invalid handler type")


#! Example
# urls = [
#     Router.Path("/test", test),
#     Router.Group(
#         "/admin",
#         [
#             Router.Path("/test1", test1),
#             Router.Path("/test2", test2),
#             Router.Group(
#                 "/user",
#                 [Router.Path("/test3", test3)],
#             ),
#         ],
#     ),
#     Router.Path("/user", User),
# ]