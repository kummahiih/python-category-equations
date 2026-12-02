"""
@copyright: 2010 - 2018 by Pauli Rikula <pauli.rikula@gmail.com>

@license: MIT <https://opensource.org/license/mit>


"""

from .operation import FreezedOperation, OperationsSet
from .category import Category
from .processed_term import IPrintableTerm, CategoryOperations, ProcessedTerm

from .term import(
    IEquationTerm,
    EquationTerm,
    Identity,
    Zero,
    Adder)



from .analysis import (
    TermIs,
    Get,
    Equal,
    EquationMap,
    simplify,
    get_route)

def debug(source, sink):
    print(source, '->', sink)

def get_I_and_O(operator): return Identity(operator), Zero(operator)

def from_operator(operation=debug):
    """
# python-category-equations

Category is way to represent and generate directed networks by using sinks, 
sources and connections from sources to sinks. With the tools provided here you can
create and simplify category like equations for the given connector operator.
On the equations the underlying `+` and `-` operations are basic set operations
called union and discard. The multiplication operator `*` connects sources to sinks.
The equation system also has a Identity `I` term and zerO -like termination term `O`.
For further details go https://en.wikipedia.org/wiki/Category_(mathematics)#Definition

## Usage


Here our connector operation is print function called `debug` which
prints an arrow between two objects:

    >>> debug('a', 'b')
    a -> b

    >>> debug('b', 'a')
    b -> a

    >>> debug('a', 'a')
    a -> a

Get I and O singletons and class C, which use previously defined `debug` -function.

    >>> I, O, C = from_operator(debug)
    >>> I == I
    True
    >>> O == I
    False
    >>> C(1)
    C(1)

The items do have differing sinks and sources:

    >>> I.sinks
    {I}
    >>> I.sources
    {I}

    >>> O.sinks
    set()
    >>> O.sources
    set()

    >>> C(1).sinks
    {1}
    >>> C(1).sources
    {1}


You can write additions also with this notation

    >>> C(1,2) == C(1) + C(2)
    True


The multiplication connects sources to sinks like this:

    >>> (C(1,2) * C(3,4)).evaluate()
    1 -> 3
    1 -> 4
    2 -> 3
    2 -> 4

    >>> (C(3,4) * C(1,2)).sinks
    {3, 4}

    >>> (C(3,4) * C(1,2)).sources
    {1, 2}

Or

    >>> C(1) * C(2, I) == C(1) + C(1) * C(2)
    True

    >>> (C(1) * C(2, I)).evaluate()
    1 -> 2

    >>> (C(1) * C(2, I)).sinks
    {1}

    >>> (C(1) * C(2, I)).sources
    {1, 2}

And writing `C(1,2)` instead of `C(1) + C(2)` works with multiplication too:

    >>> C(1,2) * C(3,4) == (C(1) + C(2)) * (C(3) + C(4))
    True

The order inside C(...) does not matter:

    >>> (C(1,2) * C(3,4)) == (C(2,1) * C(4,3))
    True

On the other hand you can not swap the terms like:

    >>> (C(1,2) * C(3,4)) == (C(3,4) * C(1,2))
    False

Because:

    >>> (C(3,4) * C(1,2)).evaluate()
    3 -> 1
    3 -> 2
    4 -> 1
    4 -> 2

The discard operation works like this:

    >>> (C(3,4) * C(1,2) - C(4) * C(1)).evaluate()
    3 -> 1
    3 -> 2
    4 -> 2

But

    >>> (C(3,4) * C(1,2) - C(4) * C(1)) == C(3) * C(1,2) + C(4) * C(2)
    False

Because sinks and sources differ:

    >>> (C(3,4) * C(1,2) - C(4) * C(1)).sinks
    {3}
    >>> (C(3) * C(1,2) + C(4) * C(2)).sinks
    {3, 4}

The right form would have been:

    >>> (C(3,4) * C(1,2) - C(4) * C(1)) == C(3) * C(1,2) + C(4) * C(2) - C(4) * O - O * C(1)
    True


The identity `I` and zero `O` work together like usual:

    >>> I * I == I
    True
    >>> O * I * O == O
    True


Identity `I` works as a tool for equation simplifying.
For example:

    >>> C(1,2) * C(3,4) * C(5) + C(1,2) * C(5) == C(1,2) * ( C(3,4) + I ) * C(5)
    True

Because:

    >>> (C(1,2) * C(3,4) * C(5) + C(1,2) * C(5)).evaluate()
    1 -> 3
    1 -> 4
    1 -> 5
    2 -> 3
    2 -> 4
    2 -> 5
    3 -> 5
    4 -> 5

and

    >>> (C(1,2) * ( C(3,4) + I ) * C(5)).evaluate()
    1 -> 3
    1 -> 4
    1 -> 5
    2 -> 3
    2 -> 4
    2 -> 5
    3 -> 5
    4 -> 5

If two terms have the same middle part you can simplify equations
via terminating loose sinks or sources with O:
For example:

    >>> (C(1) * C(2) * C(4) + C(3) * C(4)).evaluate()
    1 -> 2
    2 -> 4
    3 -> 4

    >>> (C(1) * C(2) * C(4) + O * C(3) * C(4)).evaluate()
    1 -> 2
    2 -> 4
    3 -> 4

    >>> (C(1) * ( C(2) + O * C(3) ) * C(4)).evaluate()
    1 -> 2
    2 -> 4
    3 -> 4

    >>> C(1) * C(2) * C(4) + O * C(3) * C(4) == C(1) * ( C(2) + O * C(3) ) * C(4)
    True


Note that the comparison won't work without the O -term because the sinks differ:

    >>> C(1) * C(2) * C(4) +  C(3) * C(4) == C(1) * ( C(2) + O * C(3) ) * C(4)
    False

## Equation solving and minimizations

The module contains a bounded best-first rewrite search called `simplify`.
It tries to minimize the printed length of a category expression while
preserving its sinks, sources and connections. It returns the best
expression encountered and the actual sequence of rewrites:

    >>> I, O, C = from_operator(debug)
    >>> m = EquationMap(I, O, C)
    >>> a = C(1) + C(2)
    >>> simplify(a, 300, m)
    (C(1, 2), [C(1) + C(2), C(1, 2)])

Factoring a shared destination uses identity terms to expose the common
factor. The identities are subsequently removed and the adders combined:

    >>> b = C(1) * C(3) + C(2) * C(3)
    >>> simplified, path = simplify(b, 100, m)
    >>> simplified
    C(1, 2) * C(3)
    >>> for p in path:
    ...     print(p)
    C(1) * C(3) + C(2) * C(3)
    (C(1) * I + C(2) * I) * C(3)
    (C(1) + C(2) * I) * C(3)
    (C(1) + C(2)) * C(3)
    C(1, 2) * C(3)
    >>> all(p == b for p in path)
    True

A more involved example factors both a shared source and a shared
destination, leaving an optional middle term represented by `I`:

    >>> c = C(1,2) * C(3,4) * C(5) + C(1,2) * C(5)
    >>> simplified, path = simplify(c, 300, m)
    >>> simplified
    C(1, 2) * (C(3, 4) + I) * C(5)
    >>> for p in path:
    ...     print(p)
    C(1, 2) * C(3, 4) * C(5) + C(1, 2) * C(5)
    C(1, 2) * C(3, 4) * C(5) + C(1, 2) * C(5)
    C(1, 2) * (I * C(3, 4) * C(5) + I * C(5))
    C(1, 2) * (C(3, 4) * C(5) + I * C(5))
    C(1, 2) * (C(3, 4) * C(5) + C(5))
    C(1, 2) * (C(3, 4) * I + I) * C(5)
    C(1, 2) * (C(3, 4) + I) * C(5)
    >>> m.get_cached(path[0]) == m.get_cached(path[1])
    False
    >>> all(p == c for p in path)
    True

The first two lines of that trace print identically, but they have different
expression trees: the second is a reassociation of the first. The printer
omits associative parentheses. The rewrite cache deliberately distinguishes
those trees, even though graph equality and the printed string agree.

For proofs use `get_route`, which returns the closest encountered expression
to the requested target and the actual intermediate steps:

    >>> a = C(1) * C(3) + C(2) * C(3)
    >>> b = C(1, 2) * C(3)
    >>> result, path = get_route(a, b, 100, m)
    >>> result
    C(1, 2) * C(3)
    >>> for p in path:
    ...     print(p)
    C(1) * C(3) + C(2) * C(3)
    (C(1) * I + C(2) * I) * C(3)
    (C(1) + C(2) * I) * C(3)
    (C(1) + C(2)) * C(3)
    C(1, 2) * C(3)
    >>> m.get_cached(result) == m.get_cached(b)
    True
    >>> all(p == a for p in path)
    True

The iteration budget counts distinct expanded expression trees. The default
heuristic for `simplify` is printed length; for `get_route` it is the
maximum printed length minus the shared-prefix length. Each state is queued
at most once, and its first parent is recorded. Reaching the exact target
tree stops `get_route`. A bounded search may return a different expression
if the budget is exhausted. Neither global minimality nor a shortest proof
is guaranteed; the examples above show the actual current rewrite paths.

Version 1.0 uses graph-semantic hashing and structural rewrite-state keys.
Treat terms and their endpoint/operation sets as immutable while cached or
used as dictionary keys. Distinct states with equal graphs remain available
to the search, since later rewrites can depend on their syntax.

## Structural diagram reconstruction (opt-in)

The default eight rewrite rules and their documented traces are unchanged.
Use `EquationMap(I, O, C, structural=True)` to add semantic reconstruction
of a simple chain or a one-layer refinement diamond. This is a checked
equivalence step, not a sequence of elementary algebraic rewrites. For
example, removing an optional branch and restoring the interfaces gives:

    >>> I, O, C = from_operator(debug)
    >>> a = C(1)*(C(2,3)+I)*C(4)
    >>> b = C(1)*(C(3)+I)*C(4)
    >>> s = a-b+C(1)*O+O*C(4)
    >>> Equal.factor_diagram(s,I,O,C)
    C(1) * C(2) * C(4)
    >>> m = EquationMap(I,O,C,structural=True)
    >>> result, path = simplify(s,1,m)
    >>> print(result)
    C(1) * C(2) * C(4)
    >>> len(path)
    2
    >>> print(path[-1])
    C(1) * C(2) * C(4)
    >>> result == s
    True

The rule uses frozen connections and verifies the actual sinks and sources,
including termination with O. It declines unsupported graph shapes and
category-valued vertices; it does not claim general graph minimization.

    """

    _I, _O = get_I_and_O(operation)


    def _C(*things):
        return Adder(operator=operation, items=set(things))

    return _I, _O, _C


__all__ = [
    'debug',
    'from_operator',
    'Category',
    'CategoryOperations',
    'IPrintableTerm',
    'ProcessedTerm',
    'IEquationTerm',
    'EquationTerm',
    'Identity',
    'Zero',
    'Adder',
    'TermIs',
    'Get',
    'Equal',
    'EquationMap',
    'simplify',
    'get_route',
    'OperationsSet',
    'FreezedOperation']
