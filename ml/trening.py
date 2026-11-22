import json
from pathlib import Path
from textwrap import fill

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree

KATALOG_ML = Path(__file__).parent
SYMB = ["zastosowanie", "mobilnosc", "priorytet"]

podzial = json.loads((KATALOG_ML / "podzial.json").read_text(encoding="utf-8"))
dane = pd.read_csv(KATALOG_ML / "dane.csv").set_index("sample_id")
trening = dane.loc[podzial["train_ids"]]
X_train = trening[SYMB + ["budzet"]]
y_train = trening["konfiguracja"]

kod = ColumnTransformer(
    [("sym", OneHotEncoder(handle_unknown="ignore"), SYMB)],
    remainder="passthrough",
    verbose_feature_names_out=False,
)
model = Pipeline([
    ("kod", kod),
    ("drzewo", DecisionTreeClassifier(max_depth=6, random_state=42)),
])
model.fit(X_train, y_train)

drzewo = model.named_steps["drzewo"]
nazwy_cech = kod.get_feature_names_out().tolist()
reguly = export_text(drzewo, feature_names=nazwy_cech)
(KATALOG_ML / "drzewo.txt").write_text(reguly, encoding="utf-8")

plt.figure(figsize=(32, 12))
wezly = plot_tree(drzewo, feature_names=nazwy_cech,
                  class_names=drzewo.classes_.tolist(), filled=True, fontsize=7)

for wezel in wezly:
    linie = wezel.get_text().splitlines()
    if " <= " in linie[0]:
        wezel.set_text(linie[0].replace(" <= ", "\n<= "))
    elif linie[-1].startswith("class = "):
        wezel.set_text(fill(linie[-1].removeprefix("class = "), width=20))
plt.savefig(KATALOG_ML / "drzewo.png", dpi=180, bbox_inches="tight")
plt.close()
