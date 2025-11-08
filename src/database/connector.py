import asyncio, os
from src.database.engine.postgresql import PostgresqlEngine
from src.utils.logger import logger, loading_animation
from dotenv import load_dotenv

load_dotenv()

DATABASES = {
    "postgres": {
        "engine_type": os.getenv("PGSQL_ENGINE_TYPE"),
        "database": os.getenv("PGSQL_DATABASE"),
        "username": os.getenv("PGSQL_USERNAME"),
        "password": os.getenv("PGSQL_PASSWORD"),
        "host": os.getenv("PGSQL_HOST"),
        "port": os.getenv("PGSQL_PORT"),
    }
}


def get_engine(engine_type: str):
    """
    Returns the engine based on the specified engine type.

    Returns:
        engine: The engine object based on the specified engine type.
    """
    match engine_type:
        case "postgresql":
            return PostgresqlEngine


class DatabaseConnector:
    """
    A singleton class that manages connections to multiple databases.

    Attributes:
        _instance (DatabaseConnector): The singleton instance of the class.
        _databases (dict): A dictionary mapping database names to their respective connection instances.

    Methods:
        __new__(cls): Overrides the default object creation method to implement the singleton pattern.
        connect_databases(): Connects to all databases specified in the DATABASES dictionary.
        __call__(): A callable instance method that triggers the connect_databases method.
        init(): Initializes the connection to databases. This method should be implemented in the subclass.
        disconnect_databases(): Disconnects from all connected databases.
        disconnect(name): Disconnects from a specific database given its name.
        get_db(name): Retrieves a specific database instance given its name.
        db_list(): Returns the list of connected databases.
    """

    _instance = None
    _databases = {}

    def __new__(cls):
        """
        Overrides the default object creation method to implement the singleton pattern.

        This method is called when an object is created. It checks if an instance of the class
        has already been created. If not, it creates and returns a new instance. If an instance
        already exists, it returns that instance instead.

        Returns:
            DatabaseConnector: The singleton instance of the class.
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def connect_databases(self):
        """
        Connects to the specified databases and logs the connection status.

        This method iterates over the DATABASES dictionary and attempts to connect to each database
        using the corresponding engine type and configuration. If the connection is successful, it
        logs a success message. If the connection is refused or encounters an error, it logs an error message.
        """
        if not self._databases:
            for name, config in DATABASES.items():
                try:
                    engine = get_engine(config.get("engine_type"))
                    if not engine:
                        logger.error(
                            f"Database engine not found for '{name}'.",
                            label="DB Connection Error",
                        )
                        continue
                    database = engine(**config)
                    connected = await database.connected()
                    if not connected:
                        logger.error(
                            f"Connection refused for '{name}'.",
                            label="DB Connection Error",
                        )
                        continue
                    else:
                        logger.success(
                            f"📦  Connected to '{name}' database", label=False
                        )
                        self._databases[name] = database

                except Exception as e:
                    logger.error(
                        f"Error Connecting to '{name}' database.",
                        label="DB Connection Error",
                    )
                    logger.error(e, label="Error Message :")

    async def __call__(self):
        """
        Connects to the databases.

        This method establishes connections to the databases and returns the result.
        """
        return await self.connect_databases()

    async def init(self):
        """
        Initializes the database connector and connects to the databases.

        This method connects to the databases and returns the database objects.

        Returns:
            dict: A dictionary containing the database objects.
        """
        with loading_animation("Connecting to databases"):
            await self.connect_databases()
            return self._databases

    async def disconnect_databases(self):
        """
        Disconnects all databases.
        This method iterates over the `_databases` dictionary and closes each database connection.
        """
        for name, database in self._databases.items():
            await database.close()

    async def disconnect(self, name):
        """
        Disconnects from a specific database given its name.
        """
        database = self._databases.get(name)
        if database:
            await database.close()
        else:
            raise ValueError(f"Database '{name}' not found.")

    async def get_db(self, name):
        """
        Retrieve a database by name.

        Args:
            name (str): The name of the database to retrieve.

        Returns:
            Database: The database object if found, None otherwise.
        """
        db = self._databases.get(name)
        if db:
            return db
        else:
            logger.error(f"Database '{name}' not found.")

    async def db_list(self):
        return self._databases


# if __name__ == "__main__":
#     database = DatabaseConnector()

database = DatabaseConnector()
