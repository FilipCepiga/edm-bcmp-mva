"""Model kolejkowy systemu Elektronicznej Dokumentacji Medycznej (EDM).

Zamknięta wieloklasowa sieć BCMP rozwiązywana dokładną metodą wartości
średnich (MVA) oraz — dla dużych populacji — przybliżeniem Schweitzera-Barda.

Tylko biblioteka standardowa Pythona. Uruchomienie:
    python3 mva.py            # wyniki + eksperymenty + pliki w results/
    python3 -m unittest test_mva
"""
from __future__ import annotations

import csv
import json
import os
from array import array
from dataclasses import dataclass, field

IS, FIFO, PS = "IS", "FIFO", "PS"


@dataclass
class Network:
    nodes: list[str]          # nazwy węzłów
    types: list[str]          # IS / FIFO / PS
    classes: list[str]        # nazwy klas
    e: list[list[float]]      # e[r][i]  – średnia liczba wizyt klasy r w węźle i
    s: list[list[float]]      # s[r][i]  – średni czas obsługi [ms] (0 gdy brak wizyty)
    K: list[int]              # liczność klas
    routes: list[list[int]] = field(default_factory=list)  # trasy (do rysunku / symulacji)

    def check_bcmp(self) -> None:
        """W węźle FIFO czas obsługi musi być jednakowy dla wszystkich klas (BCMP typ 1)."""
        for i, t in enumerate(self.types):
            if t != FIFO:
                continue
            vals = {self.s[r][i] for r in range(len(self.classes)) if self.e[r][i] > 0}
            if len(vals) > 1:
                raise ValueError(f"Węzeł FIFO {self.nodes[i]}: różne czasy obsługi {vals} – narusza BCMP")


def edm_network() -> Network:
    """Parametry z projektu (sekcja 3.4 szkicu)."""
    nodes = ["W1 Lekarze", "W2 Aplikacja", "W3 Autoryzacja", "W4 Pacjenci", "W5 Laboratorium", "W6 PACS"]
    types = [IS, PS, FIFO, FIFO, FIFO, PS]
    classes = ["K1 Wyszukanie pacjenta", "K2 Historia leczenia", "K3 Wyniki lab.", "K4 Obrazy DICOM"]
    e = [
        [1, 1, 1, 1, 0, 0],
        [1, 2, 1, 1, 0, 0],
        [1, 1, 1, 0, 1, 0],
        [1, 1, 1, 1, 0, 1],
    ]
    s = [
        [5000, 20, 10, 30, 0, 0],
        [8000, 40, 10, 30, 0, 0],
        [6000, 25, 10, 0, 35, 0],
        [15000, 30, 10, 30, 0, 400],
    ]
    routes = [[0, 1, 2, 3], [0, 1, 2, 3, 1], [0, 1, 2, 4], [0, 1, 2, 3, 5]]
    net = Network(nodes, types, classes, e, s, [10, 6, 8, 4], routes)
    # spójność tras z macierzą wizyt
    for r, route in enumerate(routes):
        for i in range(len(nodes)):
            assert route.count(i) == e[r][i], (r, i)
    net.check_bcmp()
    return net


@dataclass
class Result:
    k: list[int]
    R: list[list[float]]      # R[r][i] – czas przebywania na jedną wizytę [ms]
    X: list[float]            # X[r]    – przepustowość klasy [1/ms] (w odniesieniu do cyklu)
    Kir: list[list[float]]    # Kir[r][i] – średnia liczba zgłoszeń

    def rho(self, net: Network) -> list[float]:
        return [sum(self.X[r] * net.e[r][i] * net.s[r][i] for r in range(len(self.X)))
                for i in range(len(net.nodes))]

    def T(self, net: Network) -> list[float]:
        """Czas odpowiedzi klasy (bez węzła IS – czasu namysłu)."""
        return [sum(net.e[r][i] * self.R[r][i] for i in range(len(net.nodes)) if net.types[i] != IS)
                for r in range(len(self.X))]

    def Ki(self) -> list[float]:
        return [sum(col) for col in zip(*self.Kir)]


def _step(net: Network, k: list[int], Qprev: list[list[float] | None]) -> Result:
    """Jedno równanie MVA dla wektora k; Qprev[r][i] = Σ_s K_is(k − 1_r)."""
    R_, N = len(net.classes), len(net.nodes)
    R = [[0.0] * N for _ in range(R_)]
    X = [0.0] * R_
    Kir = [[0.0] * N for _ in range(R_)]
    for r in range(R_):
        if k[r] == 0:
            continue
        for i in range(N):
            if net.e[r][i] == 0:
                continue
            if net.types[i] == IS:
                R[r][i] = net.s[r][i]
            else:
                R[r][i] = net.s[r][i] * (1.0 + Qprev[r][i])
        X[r] = k[r] / sum(net.e[r][i] * R[r][i] for i in range(N))
        for i in range(N):
            Kir[r][i] = X[r] * net.e[r][i] * R[r][i]
    return Result(list(k), R, X, Kir)


def mva_exact(net: Network, K: list[int] | None = None, log: list | None = None) -> Result:
    """Dokładne wieloklasowe MVA po wszystkich wektorach 0 ≤ k ≤ K.

    Pamiętamy tylko Q_i(k) = Σ_r K_ir(k) dla każdego stanu (tablice array('d')),
    bo tylko tego wymaga równanie czasu przebywania. Stany są indeksowane
    systemem mieszanym, więc indeks stanu k − 1_r = idx − stride_r jest zawsze
    wcześniejszy – wystarczy jedna pętla rosnąca po indeksie.
    """
    K = list(net.K if K is None else K)
    R_, N = len(K), len(net.nodes)
    stride = [1] * R_
    for r in range(R_ - 2, -1, -1):
        stride[r] = stride[r + 1] * (K[r + 1] + 1)
    total = stride[0] * (K[0] + 1)
    Q = [array("d", bytes(8 * total)) for _ in range(N)]
    k = [0] * R_
    res = None
    for idx in range(total):
        if idx:
            Qprev = [[Q[i][idx - stride[r]] for i in range(N)] if k[r] else None for r in range(R_)]
            res = _step(net, k, Qprev)
            for i in range(N):
                Q[i][idx] = sum(res.Kir[r][i] for r in range(R_))
            if log is not None:
                log.append(res)
        # następny wektor k (licznik mieszany, ostatnia klasa najszybciej)
        r = R_ - 1
        while r >= 0:
            k[r] += 1
            if k[r] <= K[r]:
                break
            k[r] = 0
            r -= 1
    if res is None:
        raise ValueError("pusta populacja")
    return res


def mva_schweitzer(net: Network, K: list[int], tol: float = 1e-10, it: int = 100000) -> Result:
    """Przybliżone MVA (Bard–Schweitzer): K_is(k − 1_r) ≈ K_is(k)·(k_s − δ_rs)/k_s."""
    R_, N = len(K), len(net.nodes)
    Kir = [[K[r] / sum(1 for i in range(N) if net.e[r][i] > 0) if net.e[r][i] > 0 else 0.0
            for i in range(N)] for r in range(R_)]
    for _ in range(it):
        Qprev = [[sum(Kir[s][i] * ((K[s] - (s == r)) / K[s] if K[s] else 0.0) for s in range(R_))
                  for i in range(N)] if K[r] else None for r in range(R_)]
        res = _step(net, K, Qprev)
        diff = max(abs(a - b) for ra, rb in zip(res.Kir, Kir) for a, b in zip(ra, rb))
        Kir = res.Kir
        if diff < tol:
            return res
    return res


def scaled(net: Network, m: float) -> list[int]:
    return [round(x * m) for x in net.K]


def with_speed(net: Network, node: int, factor: float) -> Network:
    s = [row[:] for row in net.s]
    for r in range(len(s)):
        s[r][node] /= factor
    return Network(net.nodes, net.types, net.classes, net.e, s, net.K, net.routes)


# ------------------------------------------------------------------ raport
def fmt(x: float, d: int = 3) -> str:
    return f"{x:.{d}f}"


def report(net: Network, res: Result) -> str:
    lines = []
    rho, T, Ki = res.rho(net), res.T(net), res.Ki()
    lines.append(f"Populacja K = {tuple(res.k)}")
    lines.append("\nWęzeł                 typ    ρ_i      K_i")
    for i, n in enumerate(net.nodes):
        lines.append(f"{n:<20} {net.types[i]:<5} {fmt(rho[i], 4):>7}  {fmt(Ki[i], 4):>7}")
    b = max(range(1, len(net.nodes)), key=lambda i: rho[i])
    lines.append(f"Wąskie gardło: {net.nodes[b]} (ρ = {rho[b]:.4f})")
    lines.append("\nKlasa                     λ_r [1/s]   T_r [ms]   Σ_i K_ir")
    for r, c in enumerate(net.classes):
        lines.append(f"{c:<25} {res.X[r] * 1000:>9.4f}  {T[r]:>9.3f}   {sum(res.Kir[r]):.6f}")
    lines.append("\nR_ir [ms] (czas przebywania na jedną wizytę)")
    for r, c in enumerate(net.classes):
        lines.append(c[:3] + "  " + "  ".join(f"{res.R[r][i]:>9.3f}" for i in range(len(net.nodes))))
    return "\n".join(lines)


def main() -> None:
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "results")
    os.makedirs(out, exist_ok=True)
    net = edm_network()

    log: list[Result] = []
    res = mva_exact(net, log=log)
    print(report(net, res))

    # weryfikacja: 1 lekarz w klasie → brak kolejek, R_ir = s_ir
    print("\nWeryfikacja – pojedynczy lekarz (T_r powinno = Σ e_ir s_ir):")
    for r in range(len(net.classes)):
        k = [0] * len(net.classes)
        k[r] = 1
        one = mva_exact(net, k)
        demand = sum(net.e[r][i] * net.s[r][i] for i in range(1, len(net.nodes)))
        print(f"  {net.classes[r][:2]}: T = {one.T(net)[r]:.3f} ms, Σ e·s = {demand:.3f} ms")

    # iteracje MVA (wszystkie 3465 wektorów)
    with open(os.path.join(out, "mva_iteracje.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["k1", "k2", "k3", "k4"] + [f"lambda{r+1}_1_s" for r in range(4)]
                   + [f"K_W{i+1}" for i in range(6)])
        for x in log:
            w.writerow(x.k + [f"{v*1000:.6f}" for v in x.X] + [f"{v:.6f}" for v in x.Ki()])

    # eksperymenty
    exp_pop = []
    for m in [1, 1.5, 2, 2.5, 3, 3.5, 4]:
        Km = scaled(net, m)
        ex = mva_exact(net, Km)
        ap = mva_schweitzer(net, Km)
        exp_pop.append({"m": m, "K": Km, "rho": ex.rho(net), "T": ex.T(net),
                        "X": [v * 1000 for v in ex.X], "T_schweitzer": ap.T(net)})
    for m in range(5, 11):
        Km = scaled(net, m)
        ap = mva_schweitzer(net, Km)
        exp_pop.append({"m": m, "K": Km, "rho": ap.rho(net), "T": ap.T(net),
                        "X": [v * 1000 for v in ap.X], "approx": True})
    print("\nEksperyment – wzrost liczby lekarzy (mnożnik m; m>4 przybliżenie Schweitzera):")
    print("  m   K                  ρ_W2   ρ_W4   ρ_W6    T1     T2     T3     T4 [ms]")
    for e_ in exp_pop:
        print(f"  {e_['m']:<3} {str(tuple(e_['K'])):<18} " + " ".join(f"{e_['rho'][i]:.3f}" for i in (1, 3, 5))
              + "  " + " ".join(f"{t:6.1f}" for t in e_["T"]) + (" *" if e_.get("approx") else ""))

    exp_speed = []
    for node in (1, 5):
        for f_ in (0.5, 1, 1.5, 2, 3, 4):
            n2 = with_speed(net, node, f_)
            for m in (1, 3):
                r2 = mva_exact(n2, scaled(net, m))
                exp_speed.append({"node": net.nodes[node], "factor": f_, "m": m,
                                  "rho": r2.rho(n2), "T": r2.T(n2)})

    with open(os.path.join(out, "wyniki.json"), "w", encoding="utf-8") as f:
        json.dump({"K": res.k, "nodes": net.nodes, "types": net.types, "classes": net.classes,
                   "rho": res.rho(net), "Ki": res.Ki(), "T_ms": res.T(net),
                   "lambda_1_s": [v * 1000 for v in res.X], "R_ms": res.R, "Kir": res.Kir,
                   "eksperyment_populacja": exp_pop, "eksperyment_przyspieszenie": exp_speed},
                  f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "wyniki.txt"), "w", encoding="utf-8") as f:
        f.write(report(net, res) + "\n")
    print(f"\nZapisano: {out}/wyniki.txt, wyniki.json, mva_iteracje.csv ({len(log)} wektorów)")


if __name__ == "__main__":
    main()
