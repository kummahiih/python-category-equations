"""
   @copyright: 2010 - 2026 by Pauli Rikula <pauli.rikula@gmail.com>
   @license: MIT <https://opensource.org/license/mit>
"""

import abc
from typing import Set, Callable

from .operation import OperationsSet


# Identity contains itself in its endpoint sets; hashing it must not recurse.
_IDENTITY_HASH = hash(('category-equations', 'identity'))

class Category(metaclass=abc.ABCMeta):
    def __init__(
            self,
            operator: Callable = None,
            sources: Set = None,
            sinks: Set = None,
            operations: OperationsSet = None):

        if None in [operator, sources, sinks, operations]:
            raise ValueError("These should not be none: {}".format(
                [operator, sources, sinks, operations]))
        if not isinstance(operations, OperationsSet):
            raise ValueError("expected OperationsSet, got {}".format(type(operations)))
        self._operator = operator
        self._sources = sources
        self._sinks = sinks
        self._operations = operations

    @property
    def operator(self) -> Callable:
        return self._operator

    @property
    def sources(self) -> Set:
        return self._sources

    @property
    def sinks(self) -> Set:
        return self._sinks

    @property
    def operations(self) -> OperationsSet:
        return self._operations

    def __hash__(self):
        """Hash graph semantics, not the spelling of an expression.

        Do not mutate endpoints or operations while a term is a hash key.
        Identity is hashed before its endpoint sets have been initialized.
        The same hash is used for any graph-equivalent identity expression.
        """
        if self.is_identity():
            return _IDENTITY_HASH
        if (not self.operations and len(self.sources) == len(self.sinks) == 1
                and hash(next(iter(self.sources))) == _IDENTITY_HASH
                and hash(next(iter(self.sinks))) == _IDENTITY_HASH):
            return _IDENTITY_HASH
        return hash((frozenset(self.sinks), frozenset(self.sources),
                     frozenset(self.operations)))

    def __lt__(self, other):
        return str(self).__lt__(str(other))

    def __eq__(self, other):
        if self is other:
            return True
        if other is None:
            return False
        if not isinstance(other, Category):
            return False
        if self.operator != other.operator:
            return False
        # Distinct Identity instances with the same connector contain
        # themselves; comparing their endpoint sets would recurse.
        if self.is_identity() and other.is_identity():
            return True
        return self.sinks == other.sinks and \
            self.sources == other.sources and \
            self.operations == other.operations

    @classmethod
    @abc.abstractmethod
    def is_identity(self) -> bool:
        raise NotImplementedError

    @classmethod
    @abc.abstractmethod
    def is_zero(self)  -> bool:
        raise NotImplementedError

    def evaluate(self):
        for frozen in self.operations.as_sorted_list:
            frozen.evaluate()

    @classmethod
    @abc.abstractmethod
    def __str__(self) -> str:
        raise NotImplementedError

    def __repr__(self):
        return str(self)