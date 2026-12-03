import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import (
    auc, balanced_accuracy_score, classification_report, confusion_matrix, f1_score, roc_curve,
)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

KATALOG_ML = Path(__file__).parent
SYMB = ["zastosowanie", "mobilnosc", "priorytet"]

podzial = json.loads((KATALOG_ML / "podzial.json").read_text(encoding="utf-8"))
dane = pd.read_csv(KATALOG_ML / "dane.csv").set_index("sample_id")
trening = dane.loc[podzial["train_ids"]]
X_train = trening[SYMB + ["budzet"]]
y_train = trening["konfiguracja"]
grupy_train = X_train.groupby(podzial["group_by"], sort=False).ngroup()

kod = ColumnTransformer(
    [("sym", OneHotEncoder(handle_unknown="ignore"), SYMB)],
    remainder="passthrough",
    verbose_feature_names_out=False,
)
model = Pipeline([
    ("kod", kod),
    ("drzewo", DecisionTreeClassifier(random_state=42)),
])

siatka = {
    "drzewo__max_depth": [2, 3, 4, 5, 6, 8, None],
    "drzewo__min_samples_leaf": [1, 5, 10]}
cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
szukaj = GridSearchCV(model, siatka,
                      scoring="f1_macro", cv=cv,
                      return_train_score=True)
szukaj.fit(X_train, y_train, groups=grupy_train)
print(szukaj.best_params_, szukaj.best_score_)

wyniki_cv = szukaj.cv_results_
wyniki = pd.DataFrame({
    "max_depth": wyniki_cv["param_drzewo__max_depth"],
    "min_samples_leaf": wyniki_cv["param_drzewo__min_samples_leaf"],
    "macro_f1_trening": wyniki_cv["mean_train_score"],
    "macro_f1_cv": wyniki_cv["mean_test_score"],
    "odch_std_cv": wyniki_cv["std_test_score"],
})
wyniki.to_csv(KATALOG_ML / "wyniki_cv.csv", index=False, na_rep="None")

najlepszy_model = szukaj.best_estimator_
predykcje_oof = cross_val_predict(najlepszy_model, X_train, y_train,
                                 groups=grupy_train, cv=cv)
klasy = najlepszy_model.classes_
macro_f1 = f1_score(y_train, predykcje_oof, average="macro")
balanced_accuracy = balanced_accuracy_score(y_train, predykcje_oof)
raport = classification_report(y_train, predykcje_oof, labels=klasy,
                               digits=6, zero_division=0)

with (KATALOG_ML / "raport_oof.txt").open("w", encoding="utf-8") as plik:
    plik.write(f"Macro-F1: {macro_f1:.6f}\n")
    plik.write(f"Balanced accuracy: {balanced_accuracy:.6f}\n\n")
    plik.write(raport)

macierz = confusion_matrix(y_train, predykcje_oof, labels=klasy)
pd.DataFrame(macierz, index=klasy, columns=klasy).to_csv(
    KATALOG_ML / "macierz_pomylek.csv", index_label="prawda / predykcja")

wyniki_glebokosci = wyniki[wyniki["min_samples_leaf"] == 1]
glebokosci = wyniki_glebokosci["max_depth"].fillna("bez limitu").astype(str)

plt.figure()
plt.plot(glebokosci, wyniki_glebokosci["macro_f1_trening"], "o-", label="Trening")
plt.plot(glebokosci, wyniki_glebokosci["macro_f1_cv"], "s-", label="Walidacja (CV)")
plt.xlabel("max_depth (min_samples_leaf = 1)")
plt.ylabel("Macro-F1")
plt.legend()
plt.savefig(KATALOG_ML / "glebokosc.png", dpi=180, bbox_inches="tight")
plt.close()

klasa = "drogi i cichy komputer stacjonarny do gier"
prawdopodobienstwa = cross_val_predict(najlepszy_model, X_train, y_train,
                                      groups=grupy_train, cv=cv,
                                      method="predict_proba")
y_ovr = y_train == klasa
proba_klasy = prawdopodobienstwa[:, list(klasy).index(klasa)]
fpr, tpr, _ = roc_curve(y_ovr, proba_klasy)
auc_roc = auc(fpr, tpr)
support = y_ovr.sum()

plt.figure()
plt.plot(fpr, tpr, label=f"ROC OvR (AUC = {auc_roc:.3f}, support = {support})")
plt.plot([0, 1], [0, 1], "--", label="Losowy model")
plt.title(klasa)
plt.xlabel("Odsetek fałszywych alarmów (FPR)")
plt.ylabel("Czułość (TPR)")
plt.legend(loc="lower right")
plt.savefig(KATALOG_ML / "roc.png", dpi=180, bbox_inches="tight")
plt.close()

joblib.dump(najlepszy_model, KATALOG_ML / "model.joblib")

informacje = {
    "parametry": szukaj.best_params_,
    "metryka_wyboru": szukaj.scoring,
    "wartosc_cv": szukaj.best_score_,
    "klasy": list(klasy),
}
with (KATALOG_ML / "model_info.json").open("w", encoding="utf-8") as plik:
    json.dump(informacje, plik, ensure_ascii=False, indent=2)
