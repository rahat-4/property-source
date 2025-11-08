# TODO: Add documentation to this file
class ForeignFieldManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.relations = {}
        return cls._instance

    def add_relation(self, schema, field_name, field, reference):
        reference_name = reference
        if schema not in self.relations:
            self.relations[schema.__name__] = []
        self.relations[schema.__name__].append(
            {
                "field": field,
                "field_name": field_name,
                "reference": reference_name,
                "schema": schema,
            }
        )

    def get_relations(self, schema):
        return self.relations.get(schema.__name__, [])
