"""Testy MVA: przykład z materiałów (PrzykładBCMP_zadanie_MVA.pdf) + własności modelu EDM."""
import unittest

from mva import FIFO, IS, Network, edm_network, mva_exact, mva_schweitzer


def lecture_example() -> Network:
    # 3 systemy: FIFO (1 min), IS (2 min), FIFO (0,5 min); 2 klasy: 1 i 2 zgłoszenia
    e = [[1, 0.6, 0.4], [1, 0.4, 0.6]]
    s = [[1, 2, 0.5], [1, 2, 0.5]]
    return Network(["S1", "S2", "S3"], [FIFO, IS, FIFO], ["k1", "k2"], e, s, [1, 2])


class LectureExample(unittest.TestCase):
    """Wartości opublikowane w przykładzie prowadzącego (4 miejsca po przecinku)."""

    def check(self, k, lam, Kir=None):
        net = lecture_example()
        res = mva_exact(net, k)
        for r, v in lam.items():
            self.assertAlmostEqual(res.X[r], v, places=4)
        for (r, i), v in (Kir or {}).items():
            self.assertAlmostEqual(res.Kir[r][i], v, places=3)

    def test_10(self):
        self.check([1, 0], {0: 0.4167}, {(0, 0): 0.4167, (0, 1): 0.5, (0, 2): 0.0833})

    def test_11(self):
        self.check([1, 1], {0: 0.3443, 1: 0.3934}, {(0, 0): 0.5082, (1, 0): 0.5574, (1, 2): 0.1279})

    def test_02(self):
        self.check([0, 2], {1: 0.7636}, {(1, 0): 1.1273, (1, 1): 0.6109, (1, 2): 0.2618})

    def test_12(self):
        self.check([1, 2], {0: 0.2794, 1: 0.6197}, {(0, 0): 0.5943, (1, 0): 1.28, (1, 1): 0.4957})


class EDM(unittest.TestCase):
    def setUp(self):
        self.net = edm_network()
        self.res = mva_exact(self.net)

    def test_population_conserved(self):
        for r, k in enumerate(self.net.K):
            self.assertAlmostEqual(sum(self.res.Kir[r]), k, places=9)

    def test_single_customer_no_queueing(self):
        for r in range(4):
            k = [0] * 4
            k[r] = 1
            res = mva_exact(self.net, k)
            for i in range(6):
                self.assertAlmostEqual(res.R[r][i], self.net.s[r][i])

    def test_utilization_below_one(self):
        self.assertTrue(all(0 <= x < 1 for x in self.res.rho(self.net)[1:]))

    def test_schweitzer_close(self):
        ap = mva_schweitzer(self.net, self.net.K)
        for a, b in zip(ap.X, self.res.X):
            self.assertLess(abs(a - b) / b, 0.02)

    def test_fifo_rule(self):
        self.net.s[0][3] = 31
        with self.assertRaises(ValueError):
            self.net.check_bcmp()


if __name__ == "__main__":
    unittest.main()
