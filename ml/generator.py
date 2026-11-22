import csv
import json
import random
import sys
from itertools import product
from pathlib import Path

KATALOG_ML = Path(__file__).resolve().parent
PROJEKT = KATALOG_ML.parent

sys.path.insert(0, str(PROJEKT / "se"))
from silnik import wczytaj_baze, wnioskuj_w_przod

baza = wczytaj_baze(PROJEKT / "wiedza" / "konfigurator_komputera.json")
atrybuty = baza["atrybuty"]
cel = baza["cel"]
rng = random.Random(42)

wiersze = []
luki = []
sample_id = 0

kombinacje = product(
    atrybuty["zastosowanie"]["wartosci"],
    atrybuty["mobilnosc"]["wartosci"],
    atrybuty["priorytet"]["wartosci"],
)
przedzialy = [(0, 3500), (3501, 6500), (6501, 30000)]

for zastosowanie, mobilnosc, priorytet in kombinacje:
    for minimum, maksimum in przedzialy:
        for budzet in rng.sample(range(minimum, maksimum + 1), 30):
            sample_id += 1
            x = {
                "zastosowanie": zastosowanie,
                "mobilnosc": mobilnosc,
                "priorytet": priorytet,
                "budzet": budzet,
            }

            fakty, _ = wnioskuj_w_przod(baza, x)
            konfiguracja = fakty.get(cel)

            if konfiguracja is None:
                luki.append({"sample_id": sample_id, **x})
            else:
                wiersze.append({
                    "sample_id": sample_id,
                    **x,
                    "konfiguracja": konfiguracja,
                    "label_source": "rule_engine",
                })

kolumny = [
    "sample_id", "zastosowanie", "mobilnosc", "priorytet",
    "budzet", "konfiguracja", "label_source",
]

with (KATALOG_ML / "dane.csv").open("w", encoding="utf-8", newline="") as plik:
    zapis = csv.DictWriter(plik, fieldnames=kolumny)
    zapis.writeheader()
    zapis.writerows(wiersze)

with (KATALOG_ML / "luki.json").open("w", encoding="utf-8") as plik:
    json.dump(luki, plik, ensure_ascii=False, indent=2)

print(f"Zapisano {len(wiersze)} przykładów i {len(luki)} luk.")