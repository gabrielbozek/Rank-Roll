# Rank-Roll

**Rank & Roll** montuje krótki ranking z plików lokalnych. Serwer i FFmpeg działają
w Ubuntu pod WSL 2. W Windows otwórz [localhost:8765](http://localhost:8765).

## Instalacja i start

Sprawdzone na Ubuntu 26.04 LTS x86-64, Pythonie 3.14.4, FastAPI 0.168.1,
Uvicornie 0.58.0 i linuksowych FFmpeg oraz ffprobe n8.0.1-48-g0592be14ff-20260116.
Instalacja wymaga sieci. Jeśli brakuje Pythona, venv lub fontów DejaVu, uruchom
`sudo apt update && sudo apt install python3 python3-venv fonts-dejavu-core`.

```bash
cd ~/projects/Rank-Roll
bash install.sh
bash run.sh
```

Skrypt instalacyjny pobiera narzędzia przez static-ffmpeg 3.0 do .venv.
Kolejne uruchomienia wymagają tylko `bash run.sh`. Demo działa bez internetu,
kluczy, Node.js i GPU. Zatrzymasz serwer przez Ctrl+C w terminalu, który go uruchomił.

## Pierwszy film

1. Kliknij **Wczytaj demo**. Przy pierwszym starcie powstają trzy 15-sekundowe
   źródła z zegarem, różnymi kolorami i tonami. Możesz też wybrać **Importuj CSV**
   i wskazać [demo.csv](rankroll/demo.csv) przez Eksplorator Windows.
2. Wybierz miejsce 3, ustaw początek na 2 s i długość na 3 s. Kliknij
   **Odtwórz fragment**, potem **Zapisz fragment**. Zapis dotyczy jednej pozycji.
   Dla miejsc 2 i 1 zostaw 4 i 5 s. Odśwież stronę, aby sprawdzić zapis.
3. Kliknij **Generuj MP4**. Po zakończeniu obejrzyj film poniżej przycisku lub użyj
   **Pobierz MP4**. Wersjonowane pliki zostają w katalogu eksportów również po restarcie.
   Kolejność to 3 → 2 → 1, czas 12 s. Nowy eksport zachowuje poprzednie wersje.

## Własne pliki

Domyślnie baza trafia do `.local/rankroll.sqlite3`, materiały do `.local/media`,
a wyniki do `.local/eksporty`. Wszystkie te pliki są poza kontrolą wersji.
Możesz wskazać osobne bezwzględne ścieżki WSL. Przykład dla istniejącego folderu
`C:\Muzyka\Rankingi` i osobnej bazy

```bash
RR_WORK="$HOME/.local/share/rank-and-roll" \
RR_MEDIA="/mnt/c/Muzyka/Rankingi" \
RR_EXPORTS="/mnt/c/Muzyka/Moje filmy" bash run.sh
```

Przy ustawionym RR_MEDIA generator demo jest wyłączony. Wybierz własny CSV UTF-8
z dokładnie takim nagłówkiem i miejscami od 1 bez luk. Podaj pliki względem RR_MEDIA.
Przykład zakłada dwa pliki w folderze źródeł.

```csv
rank,artist,title,version,source
1,Zespół Łódź,Świt,studio,Świt 1.mp4
2,Ćmy,"Ty, ja i noc",live,Noc 2.mp4
```

Import przełącza aktywny projekt. Aby wrócić do ustawień, wczytaj identyczny CSV
z identycznymi źródłami. Najpewniejszy podgląd daje MP4 H.264/AAC.
Audio bez obrazu otrzymuje tło przy eksporcie. Brak audio zatrzymuje import.
Używaj zaufanych materiałów. Aplikacja jest lokalna, bez kont i trybu bez spoilerów.

## Testy i problemy

```bash
source .venv/bin/activate
command -v ffmpeg ffprobe
python -m unittest discover -s tests -v
python tests/demo.py
```

Próba integracyjna startuje na wolnym porcie, restartuje proces, sprawdza dwa filmy
i wypisuje ścieżki. Zostawia dane w nowym katalogu w .local lub w katalogu tymczasowym.
Nie używa aktywnej bazy. Przy braku odpowiedzi w Windows sprawdź w Ubuntu
`curl http://localhost:8765/api/state`. Jeśli port jest zajęty, wybierz np.
`RR_PORT=8768 bash run.sh` i zmień adres w przeglądarce. Nie wystawiaj serwera do LAN.
Przy błędach odczytu sprawdź wielkość liter i folder mediów na dole ekranu.
Przy błędzie eksportu sprawdź zapis w RR_EXPORTS oraz `df -h . /mnt/c`.
Wolnego miejsca na tych woluminach nie należy sumować.

[Stan i ograniczenia](POSTEP.md) · [Architektura](docs/architecture/m1.md) ·
[Plan](docs/algorithms/plan.md) · [Montaż](docs/algorithms/render.md) · [Zmiany](CHANGELOG.md)
