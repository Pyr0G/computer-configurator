# Szablon Z6 — jak użyć (5 minut)

Plik `ocena_szablon.py` robi całe Z6: końcową ocenę drzewa i modelu bazowego na teście, przedziały ufności (bootstrap), sparowane porównanie, test McNemara i zapis `results.json`. Ty uzupełniasz kilka linii i piszesz interpretację w README.

**Uwaga: ten skrypt otwiera zbiór testowy.** Test oceniasz raz. Po zobaczeniu wyniku nie zmieniasz już parametrów modelu ani danych — wynik opisujesz, nie poprawiasz.

## Kroki

1. **Skopiuj** do swojego repozytorium:
   - `ocena_szablon.py` jako `ml/ocena.py`,
   - `sprawdz_results.py` jako `ml/sprawdz_results.py`.

   W `ml/` muszą już być `dane.csv` i `podzial.json` (Z4) oraz `model.joblib` i `model_info.json` (Z5).
2. **Uzupełnij** blok `UZUPEŁNIJ` na górze pliku:
   - `NAZWA_PROJEKTU` — nazwa Twojej dziedziny,
   - `CECHY` — te same kolumny wejściowe co w Z4 i Z5,
   - `KOLUMNA_DECYZJI`, `KOLUMNA_ID` — zwykle `decyzja` i `sample_id`,
   - `KOLUMNA_CZYSTA` — kolumna z czystą etykietą, jeśli dodawałeś/aś szum (gdy jej nie ma, skrypt ją pominie),
   - `OGRANICZENIA` — dopisz ograniczenia swojej oceny (np. mały support wybranej klasy).
3. **Uruchom** z katalogu głównego repozytorium:
   ```
   python ml/ocena.py
   ```
4. **Sprawdź listę kontrolną** na końcu wydruku — wszystkie pozycje powinny mieć `[OK]`.
5. **Wklej** `ml/raport_z6.md` do README i **uzupełnij własnymi słowami** sekcję „DO UZUPEŁNIENIA” (co znaczy przedział, co mówi porównanie, ograniczenia). Za interpretację są punkty — sam wydruk ich nie daje.
6. **Commit** przed spotkaniem 7. Na spotkaniu 7 czat czyta wyłącznie `ml/results.json`.

## Co powstaje w `ml/`

| Plik | Po co |
| --- | --- |
| `results.json` | wszystkie wyniki w formacie standardu kursu (metryki 0–1, przedziały, porównanie) |
| `raport_z6.md` | gotowe tabele do README |

## Co liczy skrypt

| Krok | Co | Na co zwrócić uwagę |
| --- | --- | --- |
| 1 | wczytanie testu i zamrożonego modelu | model bazowy (`DummyClassifier`) uczony na treningu, oceniany na tym samym teście |
| 2 | accuracy, balanced accuracy, macro-F1, raport klas, macierz pomyłek | wiersze macierzy: prawda, kolumny: predykcja; kolejność klas z `model_info.json` |
| 3 | bootstrap percentylowy, przedział 95% macro-F1 i różnicy | te same wylosowane indeksy dla obu modeli (porównanie w parach) |
| 4 | dokładny test McNemara | b = tylko drzewo dobrze, c = tylko model bazowy dobrze; przy b + c = 0 p = 1 |
| 5 | `results.json` i sprawdzenie struktury | `null` tylko z powodem w `missing_reasons` |

## Gdy coś nie działa

| Komunikat | Co zrobić |
| --- | --- |
| `Brak pliku ml/…` | dokończ Z4 (dane, podział) lub Z5 (model) |
| `Brak kolumn w dane.csv` | popraw nazwy w `CECHY` / `KOLUMNA_…` (skrypt wypisze dostępne kolumny) |
| `CECHY różnią się od zapisanych w model_info.json` | wpisz dokładnie te same cechy i w tej samej kolejności co w Z5 |
| `Żaden wiersz dane.csv nie pasuje do test_ids` | w `podzial.json` muszą być wartości z kolumny `sample_id`, nie numery wierszy |
| `UWAGA: test_ids ma … a w dane.csv znaleziono …` | `dane.csv` wygenerowano ponownie po podziale — wróć do wersji z Z4 |
| `W teście są klasy, których model nie zna` | model z Z5 uczono na innych danych; uruchom ponownie Z5 na obecnym `dane.csv` (przed otwarciem testu) |
| `UWAGA: klasy z supportem < 5` | to informacja: napisz w README, że metryki tych klas są bardzo niepewne |
| `UWAGA: drzewo ma na teście 1,0` | dane bez szumu — opisz to w ograniczeniach |
| `UWAGA: w podzial.json brak pola …` | dopisz `seed`, `test_size`, `grouped` w `podzial.json` |
| `ModuleNotFoundError` | `pip install -r requirements.txt` (potrzebne: pandas, scikit-learn, scipy, joblib) |

**Pamiętaj:** etykiety pochodzą z Twojego silnika reguł, więc wynik mierzy, jak dobrze drzewo odtwarza reguły, a nie czy reguły są trafne.
