import unittest
from worldlab.sim.econ import Town, TownRules, gini


class Econ(unittest.TestCase):
    def test_money_only_moves_and_the_gift_is_equal(self):
        t = Town(3, TownRules(years=4, settle_years=5)).run(); o = 60
        before, gift, last = t.log[o - 1], t.log[o], t.log[-1]
        self.assertAlmostEqual(before["money"] / t.log[0]["money"], 1, 4); self.assertAlmostEqual(last["money"] / gift["money"], 1, 4); self.assertLess(gift["gini"], .02)

    def test_same_seed_same_town(self):
        a, b = (Town(5, TownRules(years=1, settle_years=2)).run().log[-1] for _ in range(2)); self.assertEqual(a, b)

    def test_gini(self): self.assertAlmostEqual(gini([1, 1, 1, 1]), 0); self.assertGreater(gini([0, 0, 0, 1]), .7)
