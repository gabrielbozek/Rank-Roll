# Plan krótkiego rankingu

[build_timeline](../../rankroll/timeline.py) sortuje jawne miejsca malejąco
i porównuje je z ciągiem od N do 1. Nie naprawia luk ani duplikatów.
Dla każdego ujęcia sprawdza 0 ≤ początek, długość > 0 oraz koniec ≤ czas źródła.
Zakres [2000, 5000) ms daje 3000 ms. Przy prostych cięciach suma długości
to czas filmu. Pierwsze otwarcie demo przypisuje miejscom 3, 2, 1 odpowiednio
3, 4, 5 s. Zwykły import proponuje pierwsze 3 s lub całe krótsze źródło.

Klucz projektu to SHA-256 z surowego CSV i odcisków plików w kolejności filmu.
Powtórzenie importu przywraca wcześniejszą listę. Nawet zmiana końców linii
tworzy nowy projekt. To ograniczenie M1 chroni zapisane czasy przed przeniesieniem
na inną wersję nagrania. [Testy](../../tests/test_project.py) sprawdzają granice,
zmianę pliku i ponowny import. Zobacz też [montaż](render.md).
