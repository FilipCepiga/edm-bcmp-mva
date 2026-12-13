"""Generuje raport/dane.tex: wszystkie liczby do sprawozdania liczone przez mva.py.

Wyniki eksperymentów są czytane z results/wyniki.json (uruchom wcześniej `python3 mva.py`),
reszta liczona tu na bieżąco, żeby sprawozdanie zawsze zgadzało się z programem.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from mva import IS, edm_network, mva_exact, mva_schweitzer  # noqa: E402
from test_mva import lecture_example  # noqa: E402


def n(x, d=3):
    """Liczba z przecinkiem dziesiętnym."""
    return f"{x:.{d}f}".replace(".", "{,}")


def vec(k):
    return "(" + ",\\,".join(str(v) for v in k) + ")"


net = edm_network()
res = mva_exact(net)
rho, T, Ki = res.rho(net), res.T(net), res.Ki()
NN, RR = len(net.nodes), len(net.classes)
demand = [sum(net.e[r][i] * net.s[r][i] for i in range(NN) if net.types[i] != IS) for r in range(RR)]
with open(os.path.join(ROOT, "results", "wyniki.json"), encoding="utf-8") as f:
    J = json.load(f)

out = []
w = out.append
w("% Plik generowany przez generuj_dane.py – nie edytować ręcznie.")

# ---------------------------------------------------------------- makra
nstates = 1
for k in net.K:
    nstates *= k + 1
w(f"\\newcommand{{\\Nstanow}}{{{nstates}}}")
w(f"\\newcommand{{\\Nlekarzy}}{{{sum(net.K)}}}")
b = max(range(1, NN), key=lambda i: rho[i])
w(f"\\newcommand{{\\WaskieGardlo}}{{{net.nodes[b]}}}")
w(f"\\newcommand{{\\RhoMax}}{{{n(rho[b] * 100, 1)}\\,\\%}}")
for r in range(RR):
    L = "ABCD"[r]
    w(f"\\newcommand{{\\T{L}}}{{{n(T[r], 1)}}}")
    w(f"\\newcommand{{\\D{L}}}{{{n(demand[r], 0)}}}")
    w(f"\\newcommand{{\\Narzut{L}}}{{{n((T[r] / demand[r] - 1) * 100, 1)}}}")
for i in range(1, NN):
    w(f"\\newcommand{{\\Rho{'ABCDEF'[i]}}}{{{n(rho[i] * 100, 1)}}}")
w(f"\\newcommand{{\\PacsUdzial}}{{{n(res.R[3][5] / T[3] * 100, 0)}}}")
w(f"\\newcommand{{\\PacsCzas}}{{{n(res.R[3][5], 1)}}}")

# ---------------------------------------------------------------- tabele wyników
w("\\newcommand{\\TabWezly}{%")
for i in range(NN):
    rh = n(rho[i], 4) if net.types[i] != IS else "--"
    w(f"{net.nodes[i]} & {net.types[i]} & {rh} & {n(Ki[i], 4)} \\\\")
w("}")

w("\\newcommand{\\TabKlasy}{%")
for r in range(RR):
    w(f"{net.classes[r]} & {n(res.X[r] * 1000, 4)} & {n(T[r], 3)} & {n(demand[r], 0)} & "
      f"{n(sum(res.Kir[r]), 6)} \\\\")
w("}")

w("\\newcommand{\\TabR}{%")
for r in range(RR):
    cells = [n(res.R[r][i], 3) if net.e[r][i] else "--" for i in range(NN)]
    w(f"K{r+1} & " + " & ".join(cells) + " \\\\")
w("}")

w("\\newcommand{\\TabKir}{%")
for r in range(RR):
    cells = [n(res.Kir[r][i], 4) if net.e[r][i] else "--" for i in range(NN)]
    w(f"K{r+1} & " + " & ".join(cells) + f" & {n(sum(res.Kir[r]), 4)} \\\\")
w("}")

# ---------------------------------------------------------------- iteracje: jedna klasa (jak w instrukcji)
w("\\newcommand{\\TabJednaKlasa}{%")
for m in range(1, net.K[0] + 1):
    rr = mva_exact(net, [m, 0, 0, 0])
    w(f"{m} & " + " & ".join(n(rr.R[0][i], 3) for i in (1, 2, 3))
      + " & " + " & ".join(n(rr.Kir[0][i], 4) for i in (1, 2, 3))
      + f" & {n(rr.X[0] * 1000, 4)} & {n(rr.T(net)[0], 3)} \\\\")
w("}")

# ---------------------------------------------------------------- iteracje: ścieżka do K
w("\\newcommand{\\TabSciezka}{%")
prev = None
for t in range(1, 11):
    k = [round(t * K / 10) for K in net.K]
    if k == prev:
        continue
    prev = k
    rr = mva_exact(net, k)
    Q = rr.Ki()
    w(f"${vec(k)}$ & " + " & ".join(n(x * 1000, 4) if x else "--" for x in rr.X)
      + " & " + " & ".join(n(Q[i], 4) for i in (1, 2, 3, 4, 5)) + " \\\\")
w("}")

# ---------------------------------------------------------------- krok ręczny k = (1,1,0,0)
a = mva_exact(net, [0, 1, 0, 0]).Ki()   # k − 1_1
c = mva_exact(net, [1, 0, 0, 0]).Ki()   # k − 1_2
s11 = mva_exact(net, [1, 1, 0, 0])
w(f"\\newcommand{{\\QaW}}{{{n(a[1], 5)}}}\\newcommand{{\\QaC}}{{{n(a[2], 5)}}}\\newcommand{{\\QaD}}{{{n(a[3], 5)}}}")
w(f"\\newcommand{{\\QbW}}{{{n(c[1], 5)}}}\\newcommand{{\\QbC}}{{{n(c[2], 5)}}}\\newcommand{{\\QbD}}{{{n(c[3], 5)}}}")
for r, L in ((0, "a"), (1, "b")):
    for i, M in ((1, "W"), (2, "C"), (3, "D")):
        w(f"\\newcommand{{\\R{L}{M}}}{{{n(s11.R[r][i], 3)}}}")
    w(f"\\newcommand{{\\Cykl{L}}}{{{n(sum(net.e[r][i] * s11.R[r][i] for i in range(NN)), 3)}}}")
    w(f"\\newcommand{{\\Lam{L}}}{{{n(s11.X[r] * 1000, 5)}}}")
w(f"\\newcommand{{\\SumaKa}}{{{n(sum(s11.Kir[0]), 6)}}}")

# ---------------------------------------------------------------- weryfikacja
w("\\newcommand{\\TabJeden}{%")
for r in range(RR):
    k = [0] * RR
    k[r] = 1
    one = mva_exact(net, k)
    w(f"K{r+1} & {n(one.T(net)[r], 3)} & {n(demand[r], 3)} \\\\")
w("}")

lec = lecture_example()
pub = {(1, 0): ([0.4167, None], {(0, 0): 0.4167, (0, 1): 0.5, (0, 2): 0.0833}),
       (1, 1): ([0.3443, 0.3934], {(0, 0): 0.5082, (1, 0): 0.5574, (1, 2): 0.1279}),
       (0, 2): ([None, 0.7636], {(1, 0): 1.1273, (1, 1): 0.6109, (1, 2): 0.2618}),
       (1, 2): ([0.2794, 0.6197], {(0, 0): 0.5943, (1, 0): 1.28, (1, 1): 0.4957})}
w("\\newcommand{\\TabPrzyklad}{%")
for k, (lam, kir) in pub.items():
    rr = mva_exact(lec, list(k))
    for r in range(2):
        if lam[r] is not None:
            w(f"$({k[0]},{k[1]})$ & $\\lambda_{r+1}$ & {n(lam[r], 4)} & {n(rr.X[r], 4)} \\\\")
    for (r, i), v in kir.items():
        w(f"$({k[0]},{k[1]})$ & $K_{{{i+1}{r+1}}}$ & {n(v, 4)} & {n(rr.Kir[r][i], 4)} \\\\")
w("}")

ap = mva_schweitzer(net, net.K)
w("\\newcommand{\\TabSchweitzer}{%")
for e in J["eksperyment_populacja"]:
    if e.get("approx"):
        continue
    w(f"{n(e['m'], 1)} & ${vec(e['K'])}$ & " + " & ".join(
        f"{n(a_, 1)} / {n(s_, 1)}" for a_, s_ in zip(e["T"], e["T_schweitzer"]))
      + f" & {n(max(abs(s_ / a_ - 1) for a_, s_ in zip(e['T'], e['T_schweitzer'])) * 100, 2)} \\\\")
w("}")

# ---------------------------------------------------------------- eksperymenty
w("\\newcommand{\\TabPopulacja}{%")
for e in J["eksperyment_populacja"]:
    star = "$^{*}$" if e.get("approx") else ""
    w(f"{n(e['m'], 1)}{star} & {sum(e['K'])} & " + " & ".join(n(e["rho"][i], 3) for i in (1, 3, 5))
      + " & " + " & ".join(n(t, 1) for t in e["T"]) + " \\\\")
w("}")


def coords(xs, ys):
    return " ".join(f"({x},{y:.6g})" for x, y in zip(xs, ys))


pop = J["eksperyment_populacja"]
ms = [e["m"] for e in pop]
for i, L in ((1, "A"), (2, "C"), (3, "D"), (4, "E"), (5, "F")):
    w(f"\\newcommand{{\\PlotRho{L}}}{{{coords(ms, [e['rho'][i] for e in pop])}}}")
for r, L in enumerate("ABCD"):
    w(f"\\newcommand{{\\PlotT{L}}}{{{coords(ms, [e['T'][r] for e in pop])}}}")

for node, tag in (("W6 PACS", "P"), ("W2 Aplikacja", "W")):
    for m, mt in ((1, "j"), (3, "t")):
        rows = [e for e in J["eksperyment_przyspieszenie"] if e["node"] == node and e["m"] == m]
        for r, L in enumerate("ABCD"):
            w(f"\\newcommand{{\\Plot{tag}{mt}{L}}}{{{coords([e['factor'] for e in rows], [e['T'][r] for e in rows])}}}")
    rows = sorted((e for e in J["eksperyment_przyspieszenie"] if e["node"] == node), key=lambda e: (e["m"], e["factor"]))
    w(f"\\newcommand{{\\TabSpeed{tag}}}{{%")
    for e in rows:
        w(f"{e['m']} & $\\times${n(e['factor'], 1)} & " + " & ".join(n(t, 1) for t in e["T"])
          + f" & {n(max(e['rho'][1:]), 3)} \\\\")
    w("}")

# wartości do wniosków o przyspieszeniu
def speed(node, f, m=1):
    return next(e for e in J["eksperyment_przyspieszenie"] if e["node"] == node and e["factor"] == f and e["m"] == m)


w(f"\\newcommand{{\\TPacsDwa}}{{{n(speed('W6 PACS', 2)['T'][3], 1)}}}")
w(f"\\newcommand{{\\TWDwa}}{{{n(speed('W2 Aplikacja', 2)['T'][1], 1)}}}")
w(f"\\newcommand{{\\TWDwaK}}{{{n(speed('W2 Aplikacja', 2)['T'][0], 1)}}}")
m4 = next(e for e in pop if e["m"] == 4)
m7 = next(e for e in pop if e["m"] == 7)
w(f"\\newcommand{{\\RhoMcztery}}{{{n(m4['rho'][1] * 100, 1)}}}\\newcommand{{\\TbMcztery}}{{{n(m4['T'][1], 1)}}}")
w(f"\\newcommand{{\\RhoMsiedem}}{{{n(m7['rho'][1] * 100, 1)}}}\\newcommand{{\\TbMsiedem}}{{{n(m7['T'][1], 1)}}}")
w(f"\\newcommand{{\\NMcztery}}{{{sum(m4['K'])}}}\\newcommand{{\\NMsiedem}}{{{sum(m7['K'])}}}")

with open(os.path.join(HERE, "dane.tex"), "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
print("Zapisano raport/dane.tex")
