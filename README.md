# Model kolejkowy EDM — zamknięta sieć BCMP, MVA

- `mva.py` — wieloklasowe MVA (dokładne + Schweitzer), tylko biblioteka standardowa.
  `python3 mva.py` → `results/wyniki.txt`, `wyniki.json`, `mva_iteracje.csv` (~40 s, eksperymenty do 4×).
- `test_mva.py` — `python3 -m unittest test_mva`: przykład z materiałów (PrzykładBCMP_zadanie_MVA.pdf),
  zachowanie populacji Σ_i K_ir = k_r, przypadek 1 lekarza, warunek FIFO w BCMP.
- `web/index.html` — wizualizacja: żywa symulacja sieci, wyniki MVA, eksperymenty, MVA krok po kroku,
  weryfikacja (w tym symulacja vs MVA), model, wzory, wnioski. Otwiera się bezpośrednio w przeglądarce.
