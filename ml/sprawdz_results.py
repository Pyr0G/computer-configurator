import json
from pathlib import Path

r = json.loads((Path(__file__).parent / "results.json").read_text(encoding="utf-8"))
for klucz in ("schema_version", "project", "label_source", "limitations", "split", "classes", "models", "comparisons"):
    assert klucz in r, f"brak pola {klucz}"
nazwy = {m["name"] for m in r["models"]}
for m in r["models"]:
    for k, v in m["metrics"].items():
        assert v is None or 0 <= v <= 1, f"{m['name']}.{k} poza zakresem 0–1"
        if v is None:
            assert f"metrics.{k}" in m.get("missing_reasons", {}), f"brak powodu dla {m['name']}.{k}"
    assert len(m["confusion_matrix"]) == len(r["classes"]), "macierz nie pasuje do listy klas"
for c in r["comparisons"]:
    assert c["model_a"] in nazwy and c["model_b"] in nazwy, "porównanie odwołuje się do nieistniejącego modelu"
    assert 0 <= c["test"]["p_value"] <= 1
print("results.json: struktura poprawna")
