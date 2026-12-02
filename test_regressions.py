import unittest
from category_equations import Equal
from category_equations import from_operator, EquationMap, Get, simplify, get_route


class SearchRegressions(unittest.TestCase):
    def setUp(self):
        self.connect = lambda a, b: None
        self.I, self.O, self.C = from_operator(self.connect)
        self.m = EquationMap(self.I, self.O, self.C)

    def test_hash_matches_semantics(self):
        I, O, C = self.I, self.O, self.C
        pairs = [(C(1) + C(2), C(1, 2)),
                 (C(1) * C(3) + C(2) * C(3), C(1, 2) * C(3)),
                 (I, I * I), (I, C(I)), (O, C(1) - C(1)),
                 (C(1), C(1) * I)]
        for a, b in pairs:
            self.assertEqual(a, b)
            self.assertEqual(hash(a), hash(b))
            self.assertEqual({a: 'value'}[b], 'value')

    def test_distinct_identities_same_connector(self):
        other, _, _ = from_operator(self.connect)
        self.assertEqual(self.I, other)
        self.assertEqual(hash(self.I), hash(other))

    def test_structural_cache_keeps_equivalent_spellings(self):
        C, m = self.C, self.m
        a, b = C(1) + C(2), C(1, 2)
        self.assertEqual(a, b)
        self.assertNotEqual(m.get_cached(a), m.get_cached(b))
        self.assertIs(m.get_cached(a), m.get_cached(C(1) + C(2)))
        self.assertNotEqual(m.get_cached(C(1) + (C(2) + C(3))),
                            m.get_cached((C(1) + C(2)) + C(3)))

    def test_neighbors_are_unique_and_sound(self):
        C, m = self.C, self.m
        a = C(1) + C(2)
        neighbors = list(m.neighbor_nodes(a))
        self.assertEqual(len(neighbors), len(set(neighbors)))
        self.assertNotIn(m.get_cached(a), neighbors)
        self.assertTrue(all(n.term == a for n in neighbors))
        self.assertIn(m.get_cached(C(1, 2)), neighbors)

    def test_custom_unequal_rewrites_are_rejected(self):
        C = self.C
        m = EquationMap(self.I, self.O, C, [lambda t: C(99)])
        self.assertEqual(list(m.neighbor_nodes(C(1) * C(2))), [])

    def test_replacers_can_be_collected_and_recompute_semantics(self):
        C = self.C
        a = C(1) * C(2)
        replacers = list(Get.replacers(a))
        results = [r(lambda t: C(9) if t == C(1) else None)
                   for r in replacers]
        self.assertIn(C(9) * C(2), results)
        self.assertNotIn(a, [r for r in results if r is not None])

    def test_search_reaches_simple_target(self):
        C, m = self.C, self.m
        a, b = C(1) + C(2), C(1, 2)
        result, path = get_route(a, b, 10, m)
        self.assertEqual(m.get_cached(result), m.get_cached(b))
        self.assertEqual(m.get_cached(path[0]), m.get_cached(a))
        self.assertEqual(m.get_cached(path[-1]), m.get_cached(b))
        self.assertTrue(all(t == a for t in path))

    def test_zero_budget_returns_start(self):
        a = self.C(1)
        result, path = simplify(a, 0, self.m)
        self.assertIs(result, a)
        self.assertEqual(path, [a])

    def test_budget_counts_unique_expansions(self):
        C = self.C
        class DuplicateMap(EquationMap):
            def __init__(self, I, O, C):
                super().__init__(I, O, C)
                self.expanded = []
            def neighbor_nodes(self, x):
                self.expanded.append(x)
                for n in super().neighbor_nodes(x):
                    yield n
                    yield n
        m = DuplicateMap(self.I, self.O, C)
        simplify(C(1) + C(2), 20, m)
        self.assertEqual(len(m.expanded), len(set(m.expanded)))
        self.assertLessEqual(len(m.expanded), 20)




class StructuralDiagramTests(unittest.TestCase):
    def test_subtraction_and_optional_refinement(self):
        I,O,C = from_operator(lambda a,b: None)
        term = C(1)*(C(2,3)+I)*C(4)-C(1)*(C(3)+I)*C(4)+C(1)*O+O*C(4)
        target = C(1)*C(2)*C(4)
        m = EquationMap(I,O,C,structural=True)
        self.assertIn(m.get_cached(target),list(m.neighbor_nodes(term)))
        result,path = simplify(term,1,m)
        self.assertEqual(m.get_cached(result),m.get_cached(target))
        self.assertTrue(all(p == term for p in path))
        self.assertEqual(Equal.factor_diagram(term*O,I,O,C),target*O)
        self.assertEqual(Equal.factor_diagram(O*term,I,O,C),O*target)
        self.assertEqual(Equal.factor_diagram(C(1)*C(2)*C(4)+C(1)*C(4),I,O,C), C(1)*(C(2)+I)*C(4))

    def test_reject_incompatible_boundaries_and_disconnected_graph(self):
        I,O,C = from_operator(lambda a,b: None)
        for term in (I,O,C(1)*C(2)+C(2)*C(3),C(1)*C(2)+C(3)*C(4),C(1)*C(2)*C(1),C(I)*C(1)):
            self.assertIsNone(Equal.factor_diagram(term,I,O,C))

if __name__ == '__main__':
    unittest.main()
