"""Z5 — szablon: walidacja krzyżowa, GridSearchCV, raport klas, ROC, zamrożenie modelu.

JAK UŻYĆ
1. Skopiuj ten plik do swojego repozytorium jako  ml/strojenie.py
   (obok ml/dane.csv i ml/podzial.json z Z4).
2. Uzupełnij TYLKO sekcję „UZUPEŁNIJ” poniżej.
3. Uruchom z katalogu głównego repozytorium:   python ml/strojenie.py
4. Wyniki trafią do katalogu ml/. Fragment raport_z5.md wklej do README i dopisz komentarz.

Zbiór testowy NIE jest tu używany. Otworzysz go dopiero na spotkaniu 6.
"""
import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")                     # zapis wykresów do plików, bez okien
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import (balanced_accuracy_score, classification_report, confusion_matrix,
                             f1_score, roc_auc_score, roc_curve)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

# =====================================================================================
# UZUPEŁNIJ  (tylko ten blok)
# =====================================================================================
CECHY = ["temperatura", "pora_dnia", "dodatek", "kofeina_ok"]  # ← atrybuty wejściowe z Twojego dane.csv
KOLUMNA_DECYZJI = "decyzja"                                    # ← kolumna z klasą (etykietą)
KOLUMNA_ID = "sample_id"                                       # ← identyfikator przypadku (jak w podzial.json)
KLASA_ROC = "espresso"                                         # ← klasa dodatnia do krzywej ROC (jedna z Twoich klas)

SIATKA = {                                                     # ← min. 3 wartości każdego parametru
    "drzewo__max_depth": [2, 3, 4, 5, 6, 8, None],             #   None = bez limitu głębokości
    "drzewo__min_samples_leaf": [1, 5, 10],                    #   zostaw 1 — z niej powstaje wykres głębokości
}
LICZBA_FOLDOW = 5                                              # zmniejszy się sama, jeśli najrzadsza klasa ma mniej przykładów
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
        return "```
" + df.to_string(index=index) + "
```"


def naglowek(tekst):
    print("\n" + "=" * 70 + "\n" + tekst + "\n" + "=" * 70)


# ---------- 1. Dane treningowe (ten sam podział co w Z4) ----------------------------
naglowek("1. Dane treningowe")
df = pd.read_csv(ML / "dane.csv")
podzial = json.loads((ML / "podzial.json").read_text(encoding="utf-8"))

brakujace = [k for k in CECHY + [KOLUMNA_DECYZJI, KOLUMNA_ID] if k not in df.columns]
if brakujace:
    raise SystemExit(f"Brak kolumn w dane.csv: {brakujace}. Dostępne: {list(df.columns)}")

trening = df[~df[KOLUMNA_ID].isin(podzial["test_ids"])]          # test pozostaje nietknięty
X_train, y_train = trening[CECHY], trening[KOLUMNA_DECYZJI].astype(str)
grupy_train = X_train.astype(str).agg("|".join, axis=1)           # identyczne wejścia = jedna grupa
SYMB = [c for c in CECHY if not pd.api.types.is_numeric_dtype(X_train[c])]

print(f"Przypadki treningowe: {len(trening)} (test odłożony: {len(df) - len(trening)})")
print("Liczebność klas w treningu:")
print(y_train.value_counts().to_string())

najrzadsza = int(y_train.value_counts().min())
n_foldow = min(LICZBA_FOLDOW, najrzadsza)
if n_foldow < 2:
    raise SystemExit("Najrzadsza klasa ma < 2 przykłady w treningu — dogeneruj dane tej klasy (Z4).")
if n_foldow < LICZBA_FOLDOW:
    print(f"UWAGA: najrzadsza klasa ma {najrzadsza} przykł. → używam {n_foldow} foldów zamiast {LICZBA_FOLDOW}.")

model = Pipeline([
    ("kod", ColumnTransformer([("sym", OneHotEncoder(handle_unknown="ignore"), SYMB)],
                              remainder="passthrough")),
    ("drzewo", DecisionTreeClassifier(random_state=42))])
cv = StratifiedGroupKFold(n_splits=n_foldow, shuffle=True, random_state=42)

# ---------- 2. GridSearchCV ---------------------------------------------------------
naglowek("2. GridSearchCV (metryka wyboru: macro-F1)")
szukaj = GridSearchCV(model, SIATKA, scoring="f1_macro", cv=cv, return_train_score=True)
szukaj.fit(X_train, y_train, groups=grupy_train)

kolumny = [f"param_{p}" for p in SIATKA] + ["mean_train_score", "mean_test_score", "std_test_score"]
wyniki = pd.DataFrame(szukaj.cv_results_)[kolumny]
wyniki.to_csv(ML / "wyniki_cv.csv", index=False)
print(wyniki.round(3).to_string(index=False))
print("\nNajlepsze ustawienie:", szukaj.best_params_, "| macro-F1 (CV):", round(szukaj.best_score_, 3))

if wyniki["mean_test_score"].min() > 0.999:
    print("\nUWAGA: wszystkie wyniki = 1,0. Dane są bez szumu, więc metryki nic nie różnicują.\n"
          "Dodaj jawny szum w generatorze (instrukcja 4, cz. 2) albo opisz to w README.")

# ---------- 3. Wykres głębokości ----------------------------------------------------
lisc = "param_drzewo__min_samples_leaf"
if lisc in wyniki and "param_drzewo__max_depth" in wyniki:
    najm_lisc = min(SIATKA["drzewo__min_samples_leaf"])
    krzywa = wyniki[wyniki[lisc] == najm_lisc]
    etykiety = [str(d) for d in krzywa["param_drzewo__max_depth"]]
    plt.figure(figsize=(7, 4))
    plt.plot(etykiety, krzywa["mean_train_score"], "o-", label="trening")
    plt.plot(etykiety, krzywa["mean_test_score"], "s-", label="walidacja (CV)")
    plt.xlabel(f"max_depth (min_samples_leaf = {najm_lisc})")
    plt.ylabel("macro-F1"); plt.legend(); plt.grid(alpha=0.3)
    plt.savefig(ML / "glebokosc.png", dpi=150, bbox_inches="tight"); plt.close()

# ---------- 4. Raport klas z predykcji out-of-fold ----------------------------------
naglowek("3. Raport klas (predykcje out-of-fold na treningu)")
najlepszy = szukaj.best_estimator_
klasy = list(najlepszy.classes_)                                   # stała, jawna kolejność klas
pred_oof = cross_val_predict(najlepszy, X_train, y_train, groups=grupy_train, cv=cv)
raport_txt = classification_report(y_train, pred_oof, labels=klasy, zero_division=0, digits=3)
macro_f1 = f1_score(y_train, pred_oof, average="macro", zero_division=0)
bal_acc = balanced_accuracy_score(y_train, pred_oof)
macierz = pd.DataFrame(confusion_matrix(y_train, pred_oof, labels=klasy),
                       index=[f"prawda: {k}" for k in klasy], columns=klasy)
print(raport_txt)
print(f"macro-F1: {macro_f1:.3f} | balanced accuracy: {bal_acc:.3f}")
print("\nMacierz pomyłek (wiersze: prawda, kolumny: predykcja):")
print(macierz.to_string())

raport = pd.DataFrame(classification_report(y_train, pred_oof, labels=klasy,
                                            zero_division=0, output_dict=True)).T
najslabsza = raport.loc[klasy, "recall"].idxmin()
mylona = macierz.loc[f"prawda: {najslabsza}"].drop(najslabsza).idxmax()
print(f"\nNajsłabsza klasa (recall): {najslabsza} — najczęściej mylona z: {mylona}")

# ---------- 5. Krzywa ROC dla wybranej klasy (one-vs-rest) --------------------------
naglowek("4. Krzywa ROC")
if KLASA_ROC not in klasy:
    raise SystemExit(f"KLASA_ROC = '{KLASA_ROC}' nie ma wśród klas: {klasy}")
proba_oof = cross_val_predict(najlepszy, X_train, y_train, groups=grupy_train, cv=cv,
                              method="predict_proba")
kolumna = klasy.index(KLASA_ROC)                                   # kolumna według classes_
y_bin = (y_train == KLASA_ROC).astype(int)
fpr, tpr, _ = roc_curve(y_bin, proba_oof[:, kolumna])
auc = roc_auc_score(y_bin, proba_oof[:, kolumna])
support = int(y_bin.sum())

plt.figure(figsize=(5, 5))
plt.plot(fpr, tpr, label=f"{KLASA_ROC} vs reszta, AUC = {auc:.3f} (n = {support})")
plt.plot([0, 1], [0, 1], "--", label="losowy model")
plt.xlabel("odsetek fałszywych alarmów (FPR)"); plt.ylabel("czułość (TPR)")
plt.title("ROC, OvR, walidacja krzyżowa na treningu"); plt.legend(loc="lower right")
plt.savefig(ML / "roc.png", dpi=150, bbox_inches="tight"); plt.close()
print(f"Klasa dodatnia: {KLASA_ROC} | strategia: OvR | support: {support} | AUC: {auc:.3f}")

# ---------- 6. Zamrożenie modelu ----------------------------------------------------
naglowek("5. Zamrożenie modelu")
joblib.dump(najlepszy, ML / "model.joblib")
(ML / "model_info.json").write_text(json.dumps(
    {"parametry": {k: (None if v is None else int(v)) for k, v in szukaj.best_params_.items()},
     "klasy": klasy, "metryka_wyboru": "f1_macro", "cv_f1_macro": round(szukaj.best_score_, 3),
     "liczba_foldow": n_foldow, "cechy": CECHY},
    ensure_ascii=False, indent=1), encoding="utf-8")
print("Zapisano ml/model.joblib i ml/model_info.json. Od teraz parametry są zamrożone.")

# ---------- 7. Fragment do README ---------------------------------------------------
tabela_cv = wyniki.copy()
tabela_cv["CV (średnia ± odch.)"] = (tabela_cv["mean_test_score"].map("{:.3f}".format) + " ± "
                                     + tabela_cv["std_test_score"].map("{:.3f}".format))
tabela_cv["trening"] = tabela_cv["mean_train_score"].map("{:.3f}".format)
tabela_cv = tabela_cv.drop(columns=["mean_train_score", "mean_test_score", "std_test_score"])
tabela_cv.columns = [c.replace("param_drzewo__", "") for c in tabela_cv.columns]

md = f"""## Z5 — dobór parametrów i ocena na walidacji krzyżowej

Walidacja: `StratifiedGroupKFold`, {n_foldow} foldów, tylko zbiór treningowy ({len(trening)} przypadków). Metryka wyboru: macro-F1.

### Wyniki walidacji krzyżowej
{tabela_md(tabela_cv, False)}

Wybrane ustawienie: `{szukaj.best_params_}`, macro-F1 (CV) = {szukaj.best_score_:.3f}.

![Krzywa głębokości](ml/glebokosc.png)

### Raport klas (predykcje out-of-fold)
```
{raport_txt}
```
macro-F1 = {macro_f1:.3f}, balanced accuracy = {bal_acc:.3f}.

Macierz pomyłek (wiersze: prawda, kolumny: predykcja):

{tabela_md(macierz, True)}

Najsłabsza klasa: **{najslabsza}**, najczęściej mylona z **{mylona}**.

### ROC
Klasa dodatnia: {KLASA_ROC}, strategia OvR, support {support}, zbiór: walidacja krzyżowa na treningu, AUC = {auc:.3f}.

![ROC](ml/roc.png)

### DO UZUPEŁNIENIA (własnymi słowami)
- Dlaczego wybrałem/am to ustawienie (tabela CV, wykres, prostota przy remisie)?
- Co pokazuje wykres głębokości: gdzie niedouczenie, gdzie przeuczenie?
- Dlaczego klasa {najslabsza} wypada najsłabiej i która pomyłka w mojej dziedzinie kosztuje więcej?
"""
(ML / "raport_z5.md").write_text(md, encoding="utf-8")

# ---------- 8. Lista kontrolna Z5 ---------------------------------------------------
naglowek("Lista kontrolna Z5")
for plik in ["strojenie.py", "wyniki_cv.csv", "glebokosc.png", "roc.png", "model.joblib",
             "model_info.json", "raport_z5.md"]:
    print(("  [OK]  " if (ML / plik).exists() else "  [--]  ") + "ml/" + plik)
print("\nTeraz: wklej ml/raport_z5.md do README i uzupełnij sekcję „DO UZUPEŁNIENIA”.")
