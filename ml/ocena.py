"""Z6 — szablon: końcowy test, model bazowy, bootstrap, test McNemara, results.json.

JAK UŻYĆ
1. Skopiuj ten plik do swojego repozytorium jako  ml/ocena.py
   a plik sprawdz_results.py jako  ml/sprawdz_results.py
   (obok ml/dane.csv, ml/podzial.json, ml/model.joblib i ml/model_info.json z Z4–Z5).
2. Uzupełnij TYLKO sekcję „UZUPEŁNIJ” poniżej.
3. Uruchom z katalogu głównego repozytorium:   python ml/ocena.py
4. Wyniki trafią do ml/results.json, a tabele do README do ml/raport_z6.md.

UWAGA: ten skrypt OTWIERA ZBIÓR TESTOWY. Test oceniasz raz: po zobaczeniu wyniku
nie zmieniasz już parametrów modelu ani danych. Wynik opisujesz, nie poprawiasz.
"""
import json
import runpy
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, classification_report,
                             confusion_matrix, f1_score)

# =====================================================================================
# UZUPEŁNIJ  (tylko ten blok)
# =====================================================================================
NAZWA_PROJEKTU = "kawa"                                        # ← nazwa Twojej dziedziny
CECHY = ["temperatura", "pora_dnia", "dodatek", "kofeina_ok"]  # ← te same atrybuty wejściowe co w Z4 i Z5
KOLUMNA_DECYZJI = "decyzja"                                    # ← kolumna z klasą (etykietą)
KOLUMNA_ID = "sample_id"                                       # ← identyfikator przypadku (jak w podzial.json)
KOLUMNA_CZYSTA = "decyzja_czysta"                              # ← czysta etykieta, jeśli dodawałeś/aś szum (brak kolumny = pomijane)

OGRANICZENIA = [                                               # ← ograniczenia oceny; dopisz własne
    "Ocena odtwarzania reguł, bez niezależnych etykiet eksperta",
]
LICZBA_LOSOWAN = 1000                                          # bootstrap: minimum 1000
ZIARNO = 42                                                    # ziarno losowania bootstrapu
# =====================================================================================
# Poniżej nic nie musisz zmieniać.
# =====================================================================================

KATALOG = Path(__file__).resolve().parent.parent
ML = KATALOG / "ml"


def tabela_md(df, index):
    """Tabela Markdown; bez pakietu tabulate — zwykły tekst w bloku kodu."""
    try:
        return df.to_markdown(index=index)
    except ImportError:
        return "```\n" + df.to_string(index=index) + "\n```"


def naglowek(tekst):
    print("\n" + "=" * 70 + "\n" + tekst + "\n" + "=" * 70)


# ---------- 1. Dane, podział i zamrożony model --------------------------------------
naglowek("1. Dane testowe i zamrożony model z Z5")
for plik in ["dane.csv", "podzial.json", "model.joblib", "model_info.json"]:
    if not (ML / plik).exists():
        raise SystemExit(f"Brak pliku ml/{plik}. Najpierw dokończ Z4 i Z5.")
if (ML / "results.json").exists():
    print("UWAGA: ml/results.json już istnieje — test był już oceniany. Ponowne uruchomienie\n"
          "jest w porządku tylko wtedy, gdy model i dane się NIE zmieniły (wynik będzie ten sam).")

df = pd.read_csv(ML / "dane.csv")
podzial = json.loads((ML / "podzial.json").read_text(encoding="utf-8"))
info = json.loads((ML / "model_info.json").read_text(encoding="utf-8"))

brakujace = [k for k in CECHY + [KOLUMNA_DECYZJI, KOLUMNA_ID] if k not in df.columns]
if brakujace:
    raise SystemExit(f"Brak kolumn w dane.csv: {brakujace}. Dostępne: {list(df.columns)}")
if "test_ids" not in podzial:
    raise SystemExit("W ml/podzial.json brak listy 'test_ids' (identyfikatory przypadków testowych z Z4).")
if "klasy" not in info:
    raise SystemExit("W ml/model_info.json brak listy 'klasy' (zapisuje ją szablon Z5).")
if info.get("cechy") and list(info["cechy"]) != list(CECHY):
    raise SystemExit(f"CECHY różnią się od zapisanych w model_info.json: {info['cechy']}. Użyj tych samych co w Z5.")

KLASY = [str(k) for k in info["klasy"]]                           # stała kolejność klas z Z5
czy_test = df[KOLUMNA_ID].isin(podzial["test_ids"])
if int(czy_test.sum()) == 0:
    raise SystemExit(f"Żaden wiersz dane.csv nie pasuje do test_ids — sprawdź KOLUMNA_ID (= '{KOLUMNA_ID}').")
if int(czy_test.sum()) != len(set(podzial["test_ids"])):
    print(f"UWAGA: test_ids ma {len(set(podzial['test_ids']))} identyfikatorów, a w dane.csv znaleziono "
          f"{int(czy_test.sum())}. Czy dane.csv nie zostało wygenerowane ponownie po podziale?")

X_train, y_train = df.loc[~czy_test, CECHY], df.loc[~czy_test, KOLUMNA_DECYZJI].astype(str)
X_test = df.loc[czy_test, CECHY]
y_test = df.loc[czy_test, KOLUMNA_DECYZJI].astype(str).to_numpy()

spoza = sorted(set(y_test) - set(KLASY))
if spoza:
    raise SystemExit(f"W teście są klasy, których model nie zna: {spoza}. Lista klas z Z5: {KLASY}")

drzewo = joblib.load(ML / "model.joblib")                         # tylko własny, zaufany plik!
bazowy = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
pred = {"drzewo": np.asarray(drzewo.predict(X_test)).astype(str),
        "dummy": np.asarray(bazowy.predict(X_test)).astype(str)}

print(f"Trening: {int((~czy_test).sum())} przypadków | test: {int(czy_test.sum())} przypadków")
print("Parametry zamrożonego drzewa:", info.get("parametry"))
print("Model bazowy przewiduje zawsze:", pred["dummy"][0])
support_test = pd.Series(y_test).value_counts().reindex(KLASY, fill_value=0)
male = support_test[support_test < 5]
if len(male):
    print("UWAGA: klasy z supportem < 5 w teście (ich metryki są bardzo niepewne — napisz o tym w README):")
    print(male.to_string())

# ---------- 2. Metryki obu modeli na tym samym teście -------------------------------
naglowek("2. Metryki na zbiorze testowym (te same przypadki dla obu modeli)")


def f1_macro(y, p):
    return f1_score(y, p, average="macro", labels=KLASY, zero_division=0)


def metryki(p):
    return {"accuracy": float(accuracy_score(y_test, p)),
            "balanced_accuracy": float(balanced_accuracy_score(y_test, p)),
            "f1_macro": float(f1_macro(y_test, p))}


for nazwa, p in pred.items():
    print(f"{nazwa:8s}", {k: round(v, 3) for k, v in metryki(p).items()})
raport_txt = classification_report(y_test, pred["drzewo"], labels=KLASY, zero_division=0, digits=3)
print("\nRaport klas — drzewo:")
print(raport_txt)
macierz = pd.DataFrame(confusion_matrix(y_test, pred["drzewo"], labels=KLASY),
                       index=[f"prawda: {k}" for k in KLASY], columns=KLASY)
print("Macierz pomyłek drzewa (wiersze: prawda, kolumny: predykcja):")
print(macierz.to_string())

zgodnosc_czysta = None
if KOLUMNA_CZYSTA in df.columns:
    czyste = df.loc[czy_test, KOLUMNA_CZYSTA].astype(str).to_numpy()
    zgodnosc_czysta = float(accuracy_score(czyste, pred["drzewo"]))
    print(f"\nZgodność drzewa z czystymi etykietami (bez szumu): {zgodnosc_czysta:.3f}")

if metryki(pred["drzewo"])["accuracy"] > 0.999:
    print("\nUWAGA: drzewo ma na teście 1,0. Przy danych bez szumu to oczekiwane (model odtwarza reguły),\n"
          "ale przedział ufności i test nic wtedy nie różnicują — opisz to w ograniczeniach.")

# ---------- 3. Bootstrap: przedziały 95% i sparowana różnica ------------------------
naglowek(f"3. Bootstrap percentylowy ({LICZBA_LOSOWAN} losowań, ziarno {ZIARNO})")
rng = np.random.default_rng(ZIARNO)
n = len(y_test)
proby = {"drzewo": [], "dummy": [], "roznica": []}
for _ in range(LICZBA_LOSOWAN):
    idx = rng.integers(0, n, n)                                   # losowanie ze zwracaniem, TE SAME indeksy dla obu modeli
    a, b_ = f1_macro(y_test[idx], pred["drzewo"][idx]), f1_macro(y_test[idx], pred["dummy"][idx])
    proby["drzewo"].append(a); proby["dummy"].append(b_); proby["roznica"].append(a - b_)
przedzial = {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in proby.items()}
roznica = metryki(pred["drzewo"])["f1_macro"] - metryki(pred["dummy"])["f1_macro"]
for k, (lo, hi) in przedzial.items():
    print(f"macro-F1 {k:8s} 95%: {lo:.3f} – {hi:.3f}")
print(f"Różnica macro-F1 (drzewo − dummy): {roznica:.3f}")
if przedzial["roznica"][0] <= 0 <= przedzial["roznica"][1]:
    print("UWAGA: przedział różnicy zawiera 0 — dane nie pozwalają stwierdzić przewagi drzewa nad modelem bazowym.")

# ---------- 4. Dokładny test McNemara ------------------------------------------------
naglowek("4. Dokładny test McNemara (poprawność predykcji w parach)")
ok_a, ok_b = pred["drzewo"] == y_test, pred["dummy"] == y_test
b = int(np.sum(ok_a & ~ok_b))                                     # tylko drzewo poprawnie
c = int(np.sum(~ok_a & ok_b))                                     # tylko model bazowy poprawnie
p_value = 1.0 if b + c == 0 else float(binomtest(b, b + c, p=0.5).pvalue)
print(f"b (tylko drzewo dobrze) = {b} | c (tylko dummy dobrze) = {c} | p = {p_value:.3g}")
if b + c == 0:
    print("UWAGA: b + c = 0 (modele mylą się na tych samych przypadkach) → p = 1; dodaj komentarz w README.")

# ---------- 5. results.json zgodny ze standardem kursu ------------------------------
naglowek("5. Zapis ml/results.json")


def opis_modelu(nazwa, p, parametry):
    rep = classification_report(y_test, p, labels=KLASY, zero_division=0, output_dict=True)
    cm = confusion_matrix(y_test, p, labels=KLASY)
    per_class = []
    for i, k in enumerate(KLASY):
        tn = int(cm.sum() - cm[i, :].sum() - cm[:, i].sum() + cm[i, i]); fp = int(cm[:, i].sum() - cm[i, i])
        per_class.append({"class": k, "support": int(rep[k]["support"]), "precision": float(rep[k]["precision"]),
                          "recall": float(rep[k]["recall"]), "specificity": tn / (tn + fp) if tn + fp else None,
                          "f1": float(rep[k]["f1-score"])})
    lo, hi = przedzial[nazwa]
    return {"name": nazwa, "parameters": parametry, "evaluation_set": "test",
            "metrics": {**metryki(p), "auc_ovr_macro": None},
            "per_class": per_class, "confusion_matrix": cm.tolist(),
            "confidence_intervals": {"f1_macro": {"low": lo, "high": hi, "level": 0.95,
                                     "method": "paired_percentile_bootstrap",
                                     "n_resamples": LICZBA_LOSOWAN, "seed": ZIARNO}},
            "missing_reasons": {"metrics.auc_ovr_macro": "Nie liczono AUC na teście w tej wersji"}}


for pole in ("seed", "test_size", "grouped"):
    if pole not in podzial:
        print(f"UWAGA: w podzial.json brak pola '{pole}' — w results.json będzie null. Dopisz je w podzial.json (Z4).")

wyniki = {
    "schema_version": "1.0", "project": NAZWA_PROJEKTU,
    "label_source": "rule_engine",
    "limitations": list(OGRANICZENIA),
    "split": {"seed": podzial.get("seed"), "test_size": podzial.get("test_size"), "grouped": podzial.get("grouped"),
              "n_train": int((~czy_test).sum()), "n_test": int(czy_test.sum()), "id_file": "ml/podzial.json"},
    "classes": KLASY,
    "models": [opis_modelu("drzewo", pred["drzewo"], info.get("parametry", {})),
               opis_modelu("dummy", pred["dummy"], {"strategy": "most_frequent"})],
    "comparisons": [{"model_a": "drzewo", "model_b": "dummy", "evaluation_set": "test", "metric": "f1_macro",
                     "difference": roznica,
                     "difference_ci": {"low": przedzial["roznica"][0], "high": przedzial["roznica"][1], "level": 0.95,
                                       "method": "paired_percentile_bootstrap", "n_resamples": LICZBA_LOSOWAN},
                     "test": {"name": "exact_mcnemar", "b": b, "c": c, "p_value": p_value, "alpha": 0.05}}],
}
(ML / "results.json").write_text(json.dumps(wyniki, ensure_ascii=False, indent=1), encoding="utf-8")
print("Zapisano ml/results.json")

struktura_ok = None
if (ML / "sprawdz_results.py").exists():
    try:
        runpy.run_path(str(ML / "sprawdz_results.py"))
        struktura_ok = True
    except AssertionError as blad:
        struktura_ok = False
        print("results.json NIE przechodzi sprawdzenia struktury:", blad)
else:
    print("Brak ml/sprawdz_results.py — skopiuj go z materiałów spotkania 6 i uruchom: python ml/sprawdz_results.py")

# ---------- 6. Fragment do README ---------------------------------------------------
tab = pd.DataFrame([{"model": nazwa, **{k: f"{v:.3f}" for k, v in metryki(p).items()},
                     "95% CI macro-F1": f"{przedzial[nazwa][0]:.3f} – {przedzial[nazwa][1]:.3f}"}
                    for nazwa, p in pred.items()])
najslabsza = min(wyniki["models"][0]["per_class"], key=lambda w: (w["recall"], w["support"]))
linia_czysta = (f"\nZgodność drzewa z czystymi etykietami (bez szumu): {zgodnosc_czysta:.3f}.\n"
                if zgodnosc_czysta is not None else "")
p_txt = f"{p_value:.3f}" if p_value >= 0.001 else f"{p_value:.1e}"

md = f"""## Z6 — końcowy test, niepewność i porównanie z modelem bazowym

Zbiór testowy: {int(czy_test.sum())} przypadków (trening: {int((~czy_test).sum())}), oceniony raz, po zamrożeniu parametrów w Z5 (`{info.get("parametry")}`). Etykiety pochodzą z silnika reguł (`label_source: "rule_engine"`).

### Wyniki na teście
{tabela_md(tab, False)}
{linia_czysta}
### Raport klas — drzewo
```
{raport_txt}
```
Macierz pomyłek (wiersze: prawda, kolumny: predykcja):

{tabela_md(macierz, True)}

Najsłabsza klasa w teście: **{najslabsza["class"]}** (recall {najslabsza["recall"]:.3f}, support {najslabsza["support"]}).

### Porównanie w parach: drzewo − dummy
- różnica macro-F1: {roznica:.3f}, 95% CI {przedzial["roznica"][0]:.3f} – {przedzial["roznica"][1]:.3f} (sparowany bootstrap percentylowy, {LICZBA_LOSOWAN} losowań, ziarno {ZIARNO}, te same indeksy dla obu modeli),
- dokładny test McNemara: b = {b}, c = {c}, p = {p_txt} (α = 0,05).

Pełne wyniki: `ml/results.json`.

### DO UZUPEŁNIENIA (własnymi słowami)
- Co znaczy przedział 95% macro-F1 mojego drzewa? (niepewność wynikająca z tego, które przypadki trafiły do testu)
- Co mówi przedział różnicy i wynik testu McNemara o przewadze drzewa nad modelem bazowym? (p-value to nie prawdopodobieństwo hipotezy; duże p nie dowodzi równości)
- Ograniczenia: źródło etykiet (silnik reguł mierzy odtwarzanie reguł, nie trafność w świecie), mały support klasy {najslabsza["class"]} i innych rzadkich klas.
"""
(ML / "raport_z6.md").write_text(md, encoding="utf-8")

# ---------- 7. Lista kontrolna Z6 ---------------------------------------------------
naglowek("Lista kontrolna Z6")
for plik in ["ocena.py", "sprawdz_results.py", "results.json", "raport_z6.md"]:
    print(("  [OK]  " if (ML / plik).exists() else "  [--]  ") + "ml/" + plik)
print(("  [OK]  " if struktura_ok else "  [--]  ") + "results.json przechodzi sprawdz_results.py")
print(("  [OK]  " if LICZBA_LOSOWAN >= 1000 else "  [--]  ") + "bootstrap: co najmniej 1000 losowań")
print("\nTeraz: wklej ml/raport_z6.md do README i uzupełnij sekcję „DO UZUPEŁNIENIA”.")
print("Po tym wyniku NIE zmieniasz już modelu ani danych.")
