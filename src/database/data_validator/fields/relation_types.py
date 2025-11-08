from enum import Enum


class RelationType(Enum):
    ForeignKey = "foreign_key"
    OneToOne = "one_to_one"
    ManyToMany = "many_to_many"


class OnDelete(Enum):
    CASCADE = "CASCADE"
    RESTRICT = "RESTRICT"
    SET_NULL = "SET NULL"
    SET_DEFAULT = "SET DEFAULT"
    NO_ACTION = "NO ACTION"


class OnUpdate(Enum):
    CASCADE = "CASCADE"
