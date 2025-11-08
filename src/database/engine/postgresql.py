from src.database.inteface import DatabaseInterface
import asyncpg, asyncio


class PostgresqlEngine(DatabaseInterface):
    """
    This class provides methods to connect to a PostgreSQL database, execute queries, and manage the connection.

    Attributes:
        url (str): The URL of the PostgreSQL database.
        host (str): The hostname of the PostgreSQL server.
        port (int): The port number of the PostgreSQL server.
        database (str): The name of the PostgreSQL database.
        username (str): The username for authentication.
        password (str): The password for authentication.
        schema (str): The default schema to use.
        kwargs (dict): Additional keyword arguments.
        connection: The connection object to the PostgreSQL database.

    Methods:
        connect: Connects to the PostgreSQL database.
        connected: Returns the connection object if it exists, otherwise establishes a new connection and returns it.
        disconnect: Disconnects from the PostgreSQL database.
        details: Retrieves details about the PostgreSQL database.
        get_model: Retrieves the model associated with the PostgreSQL database.
        execute_query: Executes a database query.
        table_exists: Checks if a table exists in the database.

    """

    def __init__(
        self,
        url: str = None,
        host: str = None,
        port: int = None,
        database: str = None,
        username: str = None,
        password: str = None,
        schema: str = None,
        **kwargs,
    ) -> None:
        self.url = url
        self.host = host or "localhost"
        self.port = port or 5432
        self.database = database or "postgres"
        self.username = username
        self.password = password
        self.schema = schema or "public"
        self.kwargs = kwargs
        self.connection = None  # its sets to none because we are not connected yet

    @property
    def db_type(self):
        """
        Returns the type of the database engine.
        """
        return "postgresql"

    async def connect(self):
        """
        Connects to the PostgreSQL database using the provided credentials.

        Returns:
            bool: True if the connection is successful, False otherwise.
        """
        credentials = {
            "database": self.database,
            "user": self.username,
            "password": self.password,
            "host": self.host,
            "port": self.port,
        }
        try:
            self.connection = await asyncpg.connect(**credentials)
        except asyncpg.exceptions.InvalidCatalogNameError:
            pg_credentials = credentials.copy()
            pg_credentials.pop("database")
            self.connection = await asyncpg.connect(**pg_credentials)
            await self.connection.execute(f"CREATE DATABASE {self.database}")
            await self.connection.close()
            self.connection = await asyncpg.connect(**credentials)
        except asyncpg.exceptions.PostgresError as e:
            print(f"Error connecting to database: {e}")
            return False

    async def connected(self):
        """
        Returns the connection if it exists, otherwise establishes a new connection and returns it.

        Returns:
            The connection object.
        """
        if self.connection:
            return self.connection
        else:
            await self.connect()
            return self.connection

    async def disconnect(self):
        """
        Disconnects from the PostgreSQL database.
        """
        if self.connection:
            await self.connection.close()

    async def details(self): ...

    async def get_model(self): ...

    async def execute_query(self, query: str, *args, many=False):
        """
        Execute a database query.

        Args:
            query (str): The SQL query to execute.
            *args: Optional arguments to be passed to the query.
            many (bool): Indicates whether the query should be executed multiple times.

        Returns:
            The result of the query execution.
        """
        try:
            if many:
                result = await self.connection.executemany(query, *args)
            else:
                result = await self.connection.fetch(query, *args)
            return result

        except Exception as e:
            print(f"Error executing query: {e}")
            return False

    @staticmethod
    async def table_exists(self, table_name):
        """
        Check if a table exists in the database.

        Args:
            table_name (str): The name of the table to check.

        Returns:
            bool: True if the table exists, False otherwise.
        """
        query = f"SELECT 1 FROM information_schema.tables WHERE table_name = '{table_name}' AND table_schema = '{self.schema}'"
        result = await self.execute_query(query)
        return result

    # @Query.find_generate_query
    # async def find(
    #     self,
    #     model_name: str = None,
    #     filters: dict = None,
    #     fields: list = None,
    #     exclude: list = None,
    #     limit: int = None,
    #     skip: int = None,
    #     schema: str = None,
    #     query: str = None,
    # ):
    #     data = await self.execute_query(query)
    #     return DataSerializer(data, schema)
