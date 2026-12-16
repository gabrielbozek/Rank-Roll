# Montaż prostymi cięciami

[Moduł multimediów](../../rankroll/media.py) bierze gotową kolejność z planu.
FFmpeg odczytuje z każdego pliku obraz i dźwięk od tego samego początku.
Gdy dostępny jest tylko dźwięk, generuje jednolite tło. Plik bez audio
wymaga zmiany źródła. Podpisy pochodzą z plików UTF-8 bez interpretacji
znaczników FFmpeg.

Przy 30 klatkach na sekundę zaokrąglamy skumulowane czasy granic,
aby błąd nie narastał po każdym cięciu. Dla miejsc 3, 2, 1 i długości
3000, 4000, 5000 ms granice wypadają po 90, 210 i 360 klatkach.
Dźwięk 48 kHz ma po 48 próbek na milisekundę na kanał. Osobne łączenie
obu ścieżek pozwala zachować dokładność dźwięku niezależnie od zaokrągleń obrazu.
Przed zmianą nazwy ffprobe sprawdza kodeki i czasy obu ścieżek oraz kontenera
z tolerancją 100 ms.

[Próba M1](../../tests/demo.py) wykorzystuje zegar źródła, trzy kolory i tony
330, 440 i 660 Hz. Ten wariant otwiera wszystkie wejścia naraz, więc służy
krótkim listom. Przy 30 fps warto wybrać co najmniej 34 ms. Długie podpisy
mogą wyjść poza kadr. Brak wyrównywania głośności i przejść.
