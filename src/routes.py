from src.utils.router import Path, Group
from src.controllers.restapi.views import CrudView
from src.controllers.restapi.test import UserView

urls = [Path("/crud/{_id}", CrudView), Path("/crud", CrudView), Path("/user", UserView)]
