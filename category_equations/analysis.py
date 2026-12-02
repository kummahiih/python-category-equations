"""
@copyright: 2018 - 2026 by Pauli Rikula <pauli.rikula@gmail.com>

@license: MIT <https://opensource.org/license/mit>

"""

from heapq import heappop, heappush
from itertools import count

from .term import (
    CategoryOperations,
    ProcessedTerm,
    IEquationTerm,
    CategoryOperations,
    Identity,
    Adder,
    MediateTerm)

class TermIs:

    @staticmethod
    def terminal(term: IEquationTerm) -> bool: 
        return term.processed_term is None
    
    @staticmethod
    def not_terminal(term: IEquationTerm) -> bool: 
        return term.processed_term is not None
    
    @staticmethod
    def arrow(term: IEquationTerm) -> bool: 
        return TermIs.not_terminal(term) and term.processed_term.operation == CategoryOperations.ARROW

    @staticmethod
    def add(term: IEquationTerm) -> bool: 
        return TermIs.not_terminal(term) and term.processed_term.operation == CategoryOperations.ADD
    
    @staticmethod
    def discard(term: IEquationTerm) -> bool: 
        return TermIs.not_terminal(term) and term.processed_term.operation == CategoryOperations.DISCARD

class Get:
    @staticmethod
    def replacers(term: IEquationTerm):
        """
        >>> I, O, C = from_operator(debug)
        >>> len( [r for r in Get.replacers( (C(1) + C(2)) * C(3) )])
        5
        
        """
        
        def replace_terminal(manipulator):
            return manipulator(term)
        yield replace_terminal
        

        if TermIs.terminal(term):
            return
        
        def replace_sink(manipulator):
            new_sink = manipulator(term.processed_term.sink)
            if new_sink is None:
                return None
            return Get._combine(new_sink, term.processed_term.operation,
                                term.processed_term.source)

        def replace_source(manipulator):
            new_source = manipulator(term.processed_term.source)
            if new_source is None:
                return None
            return Get._combine(term.processed_term.sink,
                                term.processed_term.operation, new_source)

        for child_operation in Get.replacers(term.processed_term.sink):
            def replace_in_sink(manipulator, child_operation=child_operation):
                def replace_term(term):
                    return child_operation(manipulator)
                return replace_sink(replace_term)
            yield replace_in_sink
        
        for child_operation in Get.replacers(term.processed_term.source):
            def replace_in_source(manipulator, child_operation=child_operation):
                def replace_term(term):
                    return child_operation(manipulator)
                return replace_source(replace_term)
            yield replace_in_source


    @staticmethod
    def _combine(left, operation, right):
        if operation == CategoryOperations.ADD:
            return left + right
        if operation == CategoryOperations.ARROW:
            return left * right
        if operation == CategoryOperations.DISCARD:
            return left - right
        raise ValueError("Unknown category operation")

    @staticmethod
    def all_terms(term: IEquationTerm):
        """
        >>> I, O, C = from_operator(debug)
        >>> a = C(1) * C(2) * C(3) * O
        >>> for i in Get.all_terms(a):
        ...   print(i)
        C(1)
        C(1) * C(2)
        C(1) * C(2) * C(3)
        C(1) * C(2) * C(3) * O
        C(2)
        C(3)
        O

        """
        all_terms = {}

        def collect_terms(term: IEquationTerm):
            key = _structural_key(term)
            if key in all_terms:
                return
            all_terms[key] = term
            if term.processed_term is None:
                return
            collect_terms(term.processed_term.sink)
            collect_terms(term.processed_term.source)

        collect_terms(term)
        all_terms_l = list(all_terms.values())
        all_terms_l.sort()
        return all_terms_l

    @staticmethod
    def tail_products(term: IEquationTerm):
        """
        >>> I, O, C = from_operator(debug)
        >>> for i in Get.tail_products(C(1) * C(2) * C(3) * (O + C(4))):
        ...   print(i)
        C(1) * C(2) * C(3) * (O + C(4))
        C(2) * C(3) * (O + C(4))
        C(3) * (O + C(4))
        O + C(4)
        
        >>> for i in Get.tail_products(C(1) * (C(2) + C(3)) * (O + C(4))):
        ...   print(i)
        C(1) * (C(2) + C(3)) * (O + C(4))
        (C(2) + C(3)) * (O + C(4))
        O + C(4)

        """
        if TermIs.terminal(term):
            yield term
        if TermIs.add(term):
            yield term

        if TermIs.arrow(term):
            right_tail_terms = list(Get.tail_products(term.processed_term.source))
            left_tail_terms = list(Get.tail_products(term.processed_term.sink))
            if len(right_tail_terms) > 0:
                for source in left_tail_terms:
                    yield source * term.processed_term.source
                yield from right_tail_terms

    @staticmethod
    def topmost_sums(term: IEquationTerm):
        """
        >>> I, O, C = from_operator(debug)
        >>> for i in Get.topmost_sums(C(1) + (C(2) * C(3)) + C(1)* C(3) * C(4)):
        ...   print(i)
        C(1)
        C(2) * C(3)
        C(1) * C(3) * C(4)


        """
        if TermIs.terminal(term):
            yield term
        if TermIs.arrow(term):
            yield term
        if TermIs.add(term):
            yield from Get.topmost_sums(term.processed_term.sink)
            yield from Get.topmost_sums(term.processed_term.source)

    @staticmethod
    def topmost_tail_products(term: IEquationTerm):
        """
        >>> I, O, C = from_operator(debug)
        >>> for i in Get.topmost_tail_products(C(1) * C(2) + C(1) * C(3) * (O + C(4)) + C(5)):
        ...   print(i)
        C(1) * C(2)
        C(2)
        C(1) * C(3) * (O + C(4))
        C(3) * (O + C(4))
        O + C(4)
        C(5)

        """
        for sub_term in Get.topmost_sums(term):
            yield from Get.tail_products(sub_term)

    @staticmethod
    def head(term: IEquationTerm) -> IEquationTerm:
        """
        >>> I, O, C = from_operator(debug)
        >>> Get.head(C(1) * C(2))
        C(1)
        >>> Get.head(C(1) + C(2))
        C(1)

        >>> Get.head(C(1))
        C(1)

        """
        if TermIs.terminal(term):
            return term
        if TermIs.arrow(term) or TermIs.add(term):
            return term.processed_term.sink
        return None

    @staticmethod
    def tail(term: IEquationTerm) -> IEquationTerm:
        """
        >>> I, O, C = from_operator(debug)
        >>> Get.tail(C(1) * C(2))
        C(2)
        >>> Get.tail(C(1) + C(2))
        C(2)
        >>> Get.tail(C(1))
        C(1)

        """
        if TermIs.terminal(term):
            return term
        if TermIs.arrow(term) or TermIs.add(term):
            return term.processed_term.source
        return None

class Equal:
    @staticmethod
    def factor_diagram(term, I, O, C):
        """Recover simple chains or single-layer diamonds from frozen edges.

        This is a semantic reconstruction, not an elementary rewrite.
        Only ordinary vertices and nonliteral input terms are considered.
        Both exposed endpoint sets and graph equality are checked, so
        subtraction and termination are never silently discarded.

        >>> I, O, C = from_operator(debug)
        >>> a = C(1)*(C(2,3)+I)*C(4)
        >>> b = C(1)*(C(3)+I)*C(4)
        >>> s = a-b + C(1)*O + O*C(4)
        >>> Equal.factor_diagram(s,I,O,C)
        C(1) * C(2) * C(4)
        >>> Equal.factor_diagram(C(1)*C(2)*C(4)+C(1)*C(4),I,O,C)
        C(1) * (C(2) + I) * C(4)
        >>> Equal.factor_diagram(s*O,I,O,C)
        C(1) * C(2) * C(4) * O
        >>> Equal.factor_diagram(C(1)*C(2)+C(3)*C(4),I,O,C) is None
        True

        """
        from .category import Category
        from .term import Zero
        from functools import reduce
        from operator import mul

        if isinstance(term, (Identity, Zero)):
            return None
        edges = {(e.source, e.sink) for e in term.operations}
        if not edges:
            return None
        vertices = {v for e in edges for v in e}
        if any(isinstance(v, Category) for v in vertices | term.sinks | term.sources):
            return None
        incoming = {v: set() for v in vertices}
        outgoing = {v: set() for v in vertices}
        for a,b in edges:
            outgoing[a].add(b)
            incoming[b].add(a)
        starts = [v for v in vertices if not incoming[v]]
        ends = [v for v in vertices if not outgoing[v]]
        if len(starts) != 1 or len(ends) != 1:
            return None
        first, last = starts[0], ends[0]
        if first == last:
            return None
        candidate = None
        # A simple directed path, with no cycle or disconnected component.
        path = [first]
        while len(outgoing[path[-1]]) == 1:
            nxt = next(iter(outgoing[path[-1]]))
            if nxt in path:
                break
            path.append(nxt)
        if path[-1] == last and len(path) == len(vertices) and len(edges) == len(path)-1:
            candidate = reduce(mul, (C(v) for v in path))
        else:
            middle = vertices - {first,last}
            expected = {(first,v) for v in middle} | {(v,last) for v in middle}
            bypass = (first,last) in edges
            if middle and edges == expected | ({(first,last)} if bypass else set()):
                center = C(*middle)
                if bypass:
                    center = center + I
                candidate = C(first)*center*C(last)
        if candidate is None:
            return None
        if not term.sinks:
            candidate = O*candidate
        if not term.sources:
            candidate = candidate*O
        if (candidate == term and candidate.is_identity() == term.is_identity()
                and candidate.is_zero() == term.is_zero()):
            return candidate
        return None

    @staticmethod
    def sink_out(term: IEquationTerm, I: Identity) -> IEquationTerm:
        """
        >>> I, O, C = from_operator(debug)

        >>> Equal.sink_out(C(1), I)
        C(1) * I

        >>> Equal.sink_out(C(1)*C(2), I)
        C(1) * I * C(2)
        
        >>> Equal.sink_out((C(1) * C(2)) + (C(1) * C(3)), I)
        C(1) * (I * C(2) + I * C(3))
        
        >>> Equal.sink_out((C(1) * C(2)) + (C(2) * C(3)), I)
        (C(1) * C(2) + C(2) * C(3)) * I

        >>> Equal.sink_out(C(1)-C(2), I)
        (C(1) - C(2)) * I

        """

        if TermIs.terminal(term) or TermIs.discard(term):
            return term*I
        
        if TermIs.arrow(term):
            if I in [term.processed_term.sink, term.processed_term.source]:
                return None
            return term.processed_term.sink * (I * term.processed_term.source)
        
        if TermIs.add(term):
            head_sink = Get.head(term.processed_term.sink)
            head_source = Get.head(term.processed_term.source)
            if head_sink != head_source:
                return term * I
            sink_sink = Equal.sink_out(term.processed_term.sink, I)
            source_sink = Equal.sink_out(term.processed_term.source, I)
            if None in [sink_sink, source_sink]:
                return None
            return head_sink * (
                sink_sink.processed_term.source + \
                    source_sink.processed_term.source)
        return None

    @staticmethod
    def identity_off(term: IEquationTerm, I) -> IEquationTerm:
        """
        >>> I, O, C = from_operator(debug)
        >>> Equal.identity_off(C(1), I)
        C(1)
        >>> Equal.identity_off(C(1) * I, I)
        C(1)
        
        >>> Equal.identity_off(I * C(1), I)
        C(1)

        >>> Equal.identity_off(C(2)* C(1), I)
        C(2) * C(1)

        >>> Equal.identity_off(C(2)* I * C(1), I)
        C(2) * C(1)
        
        """
        if TermIs.arrow(term):
            if term.processed_term.sink == I:
                return Equal.identity_off(term.processed_term.source, I)
            if term.processed_term.source == I:
                return Equal.identity_off(term.processed_term.sink, I)
            return Equal.identity_off(term.processed_term.sink, I) * Equal.identity_off(term.processed_term.source, I)
        return term

    @staticmethod
    def source_out(term: IEquationTerm, I: Identity) -> IEquationTerm:
        """
        >>> I, O, C = from_operator(debug)

        >>> Equal.source_out(C(1), I)
        I * C(1)

        >>> Equal.source_out(C(1)*C(2), I)
        C(1) * I * C(2)
        
        >>> Equal.source_out((C(1) * C(3)) + (C(2) * C(3)), I)
        (C(1) * I + C(2) * I) * C(3)
        
        >>> Equal.source_out((C(1) * C(2)) + (C(2) * C(3)), I)
        I * (C(1) * C(2) + C(2) * C(3))

        >>> Equal.source_out(C(1)-C(2), I)
        I * (C(1) - C(2))

        """

        if TermIs.terminal(term) or TermIs.discard(term):
            return I * term
        
        if TermIs.arrow(term):
            if I in [term.processed_term.sink, term.processed_term.source]:
                return None
            return (term.processed_term.sink * I) * term.processed_term.source
        
        if TermIs.add(term):
            tail_sink = Get.tail(term.processed_term.sink)
            tail_source = Get.tail(term.processed_term.source)
            if tail_sink != tail_source:
                return I * term
            sink_source = Equal.source_out(term.processed_term.sink, I)
            source_source = Equal.source_out(term.processed_term.source, I)
            if None in [sink_source, source_source]:
                return None
            return (sink_source.processed_term.sink + \
                    source_source.processed_term.sink) * tail_sink
        return None
    
    @staticmethod
    def swap_tail(term: IEquationTerm) -> IEquationTerm:
        """
        >>> I, O, C = from_operator(debug)

        >>> a = C(1) + (C(2) + C(3))
        >>> a.processed_term.source
        C(2) + C(3)
        >>> b = Equal.swap_tail(a)
        >>> b
        (C(1) + C(2)) + C(3)
        >>> Equal.swap_tail(C(1) * (C(2) * C(3))).processed_term.sink
        C(1) * C(2)
        >>> Equal.swap_tail(C(1))

        """
        if TermIs.add(term):
            if TermIs.add(term.processed_term.source):
                return (term.processed_term.sink + term.processed_term.source.processed_term.sink) + term.processed_term.source.processed_term.source
        if TermIs.arrow(term):
            if TermIs.arrow(term.processed_term.source):
                return (term.processed_term.sink * term.processed_term.source.processed_term.sink) * term.processed_term.source.processed_term.source
        return None
    
    @staticmethod
    def swap_head(term: IEquationTerm) -> IEquationTerm:
        """
        >>> I, O, C = from_operator(debug)

        >>> a = (C(1) + C(2)) + C(3)
        >>> a.processed_term.source
        C(3)
        >>> b = Equal.swap_head(a)
        >>> b
        C(1) + (C(2) + C(3))
        >>> Equal.swap_head((C(1) * C(2)) * C(3)).processed_term.source
        C(2) * C(3)

        """
        if TermIs.add(term):
            if TermIs.add(term.processed_term.sink):
                return term.processed_term.sink.processed_term.sink + (term.processed_term.sink.processed_term.source + term.processed_term.source)
        if TermIs.arrow(term):
            if TermIs.arrow(term.processed_term.sink):
                return term.processed_term.sink.processed_term.sink * (term.processed_term.sink.processed_term.source * term.processed_term.source)
        return None
    
    @staticmethod
    def swap(term: IEquationTerm) -> IEquationTerm:
        """
        >>> I, O, C = from_operator(debug)

        >>> Equal.swap( C(1) + C(2) )
        C(2) + C(1)

        >>> Equal.swap( C(1) * C(2) )

        """
        if TermIs.add(term):
            return  term.processed_term.source + term.processed_term.sink
        return None

    @staticmethod
    def remove_adder(term: IEquationTerm) -> IEquationTerm:
        """
        >>> I, O, C = from_operator(debug)

        >>> Equal.remove_adder( C(1,2,3) )
        (C(1) + C(2)) + C(3)

        >>> Equal.remove_adder( C(1) )
        C(1)

        >>> Equal.remove_adder( I )


        """
        if isinstance(term, Adder):
            return term.reduce_to_additions()
        return None
    
    @staticmethod
    def add_adder(term: IEquationTerm) -> IEquationTerm:
        """
        >>> I, O, C = from_operator(debug)
        >>> a = C(1) + C(2)
        >>> TermIs.add(a)
        True
        >>> Equal.add_adder(a)
        C(1, 2)
        >>> Equal.add_adder(C(1,2) + C(3))
        C(1, 2, 3)

        >>> Equal.add_adder( C(1) )
        >>> Equal.add_adder( C(1) * C(2) )

        """
        if TermIs.add(term):
            head = Get.head(term)
            tail = Get.tail(term)
            if isinstance(head, Adder) and isinstance(tail, Adder):
                return head.combine(tail)
        return None

def _structural_key(term):
    """Distinguish rewrite syntax even when graph equality says terms are equal."""
    if isinstance(term, Adder):
        return ("C", id(term.operator), frozenset(term._items))
    node = term.processed_term
    if node is None:
        return ("leaf", type(term), id(term.operator), term)
    return (node.operation, id(term.operator), _structural_key(node.sink),
            _structural_key(node.source))


class EquationMapItem:
    def __init__(self, term):
        self.term = term
        self._key = _structural_key(term)
        self._hash = hash(self._key)
        self._text = None

    def as_tuple(self):
        return self._key

    def __hash__(self):
        return self._hash

    def __str__(self):
        if self._text is None:
            self._text = str(self.term)
        return self._text

    def __repr__(self):
        return str(self)

    def __lt__(self, another):
        return str(self) < str(another)

    def __le__(self, another):
        return str(self) <= str(another)

    def __eq__(self, other):
        return isinstance(other, EquationMapItem) and self._key == other._key


class EquationMap:
    def __init__(self, I, O, C, manipulations: list = None, structural=False):
        """
        >>> I, O, C = from_operator(debug)
        >>> a = C(1) + C(2)
        >>> m = EquationMap(I, O, C)
        >>> len(m.manipulations)
        8

        """
        self.I, self.O, self.C = I, O, C

        if manipulations is None:
            self.manipulations = [
                lambda term: Equal.identity_off(term, I),
                Equal.remove_adder,
                Equal.add_adder,
                Equal.swap,
                Equal.swap_head,
                Equal.swap_tail,
                lambda term: Equal.sink_out(term, I),
                lambda term: Equal.source_out(term, I)]
        else:
            self.manipulations = manipulations
        if structural:
            self.manipulations = list(self.manipulations) + [
                lambda term: Equal.factor_diagram(term, I, O, C)]
        self._node_cache = {}
    
    def get_cached(self, x):
        if x is None:
            return None
        if isinstance(x, EquationMapItem):
            new_cached = x
        else:
            new_cached = EquationMapItem(x)
        cached = self._node_cache.get(new_cached, None)
        if cached is not None:
            return cached
        else:
            self._node_cache[new_cached] = new_cached
            return new_cached
        
    def clear_cache(self):
        self._node_cache = {}

    def dist_between(self, x, y):
        """
        >>> I, O, C = from_operator(debug)
        >>> a = C(1) + C(2)
        >>> b = C(1) + C(3)
        >>> m = EquationMap(I, O, C)
        >>> m.dist_between(a, a)
        0
        >>> m.dist_between(a, b)
        2
        >>> m.dist_between((C(2) + C(1)) * I, None)
        17

        """


        str_x = str(x if x is not None else "")
        len_str_x = len(str_x)

        str_y = str(y if y is not None else "")
        len_str_y = len(str_y)
        diff_point = min(len_str_x, len_str_y)

        for i in range(min(len_str_x, len_str_y)):
            if str_x[i] != str_y[i]:
                diff_point = i
                break

        return max(len_str_x, len_str_y) - diff_point

    
    def neighbor_nodes(self, x):
        """Generate unique, graph-equivalent, nontrivial one-step rewrites.

        >>> I, O, C = from_operator(debug)
        >>> m = EquationMap(I, O, C)
        >>> a = C(1) + C(2)
        >>> nodes = list(m.neighbor_nodes(a))
        >>> len(nodes) == len(set(nodes))
        True
        >>> all(n.term == a for n in nodes)
        True
        >>> m.get_cached(a) not in nodes
        True
        >>> m.get_cached(C(1,2)) in nodes
        True

        The actual neighbors, in rule order, illustrate identity insertion,
        operand swapping and adder combination:

        >>> for node in nodes:
        ...     print(node)
        C(1, 2)
        C(2) + C(1)
        (C(1) + C(2)) * I
        C(1) * I + C(2)
        C(1) + C(2) * I
        I * (C(1) + C(2))
        I * C(1) + C(2)
        C(1) + I * C(2)

        >>> nodes = list(m.neighbor_nodes(C(1) * C(2)))
        >>> for node in nodes:
        ...     print(node)
        C(1) * I * C(2)
        C(1) * I * C(2)
        C(1) * C(2) * I
        I * C(1) * C(2)

        The first two neighbors have different parenthesization, which the
        printer omits. They are distinct rewrite states but equal graphs:

        >>> nodes[0] == nodes[1]
        False
        >>> nodes[0].term == nodes[1].term
        True
        >>> print(nodes[0].term.processed_term.sink)
        C(1)
        >>> print(nodes[0].term.processed_term.source)
        I * C(2)
        >>> print(nodes[1].term.processed_term.sink)
        C(1) * I
        >>> print(nodes[1].term.processed_term.source)
        C(2)

        """
        x = self.get_cached(x)
        seen = {x}
        for manipulation in self.manipulations:
            def cached_manipulation(term):
                returned = manipulation(term)
                if returned is None or returned != term:
                    return None
                original = self.get_cached(term)
                candidate = self.get_cached(returned)
                if candidate == original:
                    return None
                return candidate.term

            for replacer in Get.replacers(x.term):
                returned = replacer(cached_manipulation)
                if returned is not None and returned == x.term:
                    candidate = self.get_cached(returned)
                    if candidate not in seen:
                        seen.add(candidate)
                        yield candidate


def _search(term, target, max_iterations, equation_map):
    if equation_map is None:
        raise ValueError("equation_map is required")
    if max_iterations < 0:
        raise ValueError("max_iterations must be nonnegative")
    start = equation_map.get_cached(term)
    goal = equation_map.get_cached(target)
    serial = count()
    first = (equation_map.dist_between(start, goal), next(serial), start)
    heap = [first]
    best = first
    parents = {start: None}
    expanded = 0

    # A structural state has a fixed score. Enqueue it once, recording
    # its first parent; no closed-set duplicates or second visited heap.
    while heap and expanded < max_iterations:
        if goal is not None and best[2] == goal:
            break
        _, _, current = heappop(heap)
        expanded += 1
        for neighbor in equation_map.neighbor_nodes(current):
            if neighbor in parents:
                continue
            parents[neighbor] = current
            entry = (equation_map.dist_between(neighbor, goal),
                     next(serial), neighbor)
            if entry[:2] < best[:2]:
                best = entry
            if goal is not None and neighbor == goal:
                best = entry
                break
            heappush(heap, entry)
        if goal is not None and best[2] == goal:
            break

    path = []
    node = best[2]
    while node is not None:
        path.append(node.term)
        node = parents[node]
    path.reverse()
    return best[2].term, path


def simplify(term: IEquationTerm, max_iterations=1024, equation_map=None):
    """Find a short equivalent expression within a bounded rewrite search.

    The default score is printed expression length. The result is not
    guaranteed globally minimal; equal-score choices and paths may vary.

    >>> I, O, C = from_operator(debug)
    >>> m = EquationMap(I, O, C)
    >>> a = C(1) + C(2)
    >>> simplify(a, 300, m)
    (C(1, 2), [C(1) + C(2), C(1, 2)])

    Factoring a common destination:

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

    Factoring a common source and destination. The initial reassociation
    is a distinct rewrite even though its printed form is unchanged:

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

    """
    return _search(term, None, max_iterations, equation_map)


def get_route(a, b, max_iterations=1024, equation_map=None):
    """Find a rewrite path toward the target's structural expression.

    The returned endpoint is the closest encountered state if the target
    is not reached. Paths are not guaranteed shortest. The default score
    is the maximum printed length minus the shared-prefix length.

    >>> I, O, C = from_operator(debug)
    >>> m = EquationMap(I, O, C)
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

    The individual steps can be verified against the neighbor generator:

    >>> all(m.get_cached(y) in list(m.neighbor_nodes(x))
    ...     for x, y in zip(path, path[1:]))
    True

    """
    return _search(a, b, max_iterations, equation_map)
