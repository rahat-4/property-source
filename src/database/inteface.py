from abc import ABC, abstractmethod, abstractclassmethod


class DatabaseInterface(ABC):
    """
    This class defines the common methods that any database interface should implement.

    Methods:
        connect: Connects to the database.
        disconnect: Disconnects from the database.
        details: Returns details about the database interface.
        create_table: Creates a table in the database.
        drop_table: Drops a table from the database.
        list_tables: Lists all the tables in the database.
        get_model: Returns the model associated with the database interface.
    """

    @abstractmethod
    def connect(self): ...

    @abstractmethod
    def disconnect(self): ...

    @abstractmethod
    def details(self): ...

    def create_table(self): ...

    def drop_table(self): ...

    def list_tables(self): ...

    @abstractmethod
    def get_model(self): ...
