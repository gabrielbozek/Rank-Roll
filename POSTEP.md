# Postęp — 2026-12-16

## M1 · działające demo

Stan początkowy to czysty main na 4dab59b z README i .gitignore.
Przeczytano AGENTS.md sejfu oraz komplet notatek 00–04 z dołączonego folderu.
Brief pozostał bez zmian. Codex CLI 0.169.0-alpha.11.1 rozpoznaje klucz limitu,
a lokalne sprawdzenie promptu wykazało role projektu. Limit to dwóch subagentów.
Po niezależnym przeglądzie dodano ochronę podglądu przed nieaktualną wersją
i ukrywanie starego wyniku po zmianie projektu.

### Ubuntu w WSL 2

- Instalacja w .venv, start przez `bash run.sh`, import CSV przez API,
  zapis trzech fragmentów i odtworzenie całego stanu po restarcie procesu.
- 7 testów jednostkowych zaliczonych. Próba `python tests/demo.py` zaliczona.
  Dwa różne wyniki w folderze „Filmy Łódź”, pobranie identyczne bajtowo.
- ffprobe potwierdził dla obu filmów 12,000 s, H.264 1280×720 yuv420p,
  30 kl./s, 360 klatek, AAC stereo 48 kHz. Rozmiary 390 539 i 390 793 B.
- W sekundach 1, 4, 8 kolory odpowiadały miejscom 3, 2, 1. Odczyty audio
  330, 439, 660 Hz przy oczekiwanych 330, 440, 660 Hz. Porównanie zegarów ze
  źródłami dało średni błąd poniżej 1 poziomu szarości. Po przesunięciu
  miejsca 3 z 1 na 3 s zegar w pierwszej próbce zmienił się z 2 na 4 s.
  Obejrzano trzy klatki z podpisami „Źródło”, „Żółć”, „Ćmy”, „Zespół Łódź” i „Świt”.
- Sprawdzono odczyt /mnt/c/Windows/Media/Alarm01.wav (5572 ms) i montaż
  audio z generowanym tłem. Testy zapisu prowadzono na linuksowym systemie plików.

### Windows

PowerShell otrzymał HTTP 200 z localhost:8765/api/state. Microsoft Edge 159
w trybie bez okna na osobnym porcie localhost uruchomił stronę z automatyzacją
testową, wczytał demo, zapisał trzy zakresy, odtworzył podgląd i zlecił eksport.
Pobrano odpowiedź z linku pobierania do pamięci przeglądarki (390 520 B).
Edge odtworzył pobrany MP4 do końca, zgłosił 12 s i 360 klatek.
Odtwarzacz był wyciszony. Nie sprawdzono odsłuchu na głośnikach, okna wyboru CSV
ani ręcznego zapisu przez menedżer pobierania Windows.

## Ograniczenia i następne zadanie

M1 obsługuje krótkie listy i jeden aktywny projekt. Długie podpisy mogą wyjść
poza kadr. Brak normalizacji głośności, ochrony przed spoilerami i kolejki.
Podgląd zależy od kodeków przeglądarki. Używaj fragmentów od 34 ms.
Kontrola wolnego miejsca w katalogu eksportu jest szacunkowa.
Testy uruchamiano lokalnie, bez odłączania całego Windows od internetu.

Następny krok M2 to oddzielenie nagrań od list i migracja zapisanych wyborów.
Najpierw sprawdzić dwa rankingi z tym samym źródłem, warianty 5 i 10 s
i wyjątek w jednej pozycji bez zmiany drugiego rankingu.
