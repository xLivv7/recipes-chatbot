# T031 — lokalne rozpoznawanie jednoznacznych próśb

Aplikacja sprawdza alergie i nieobsługiwane wykluczenia przed każdą ścieżką
routingu. Lokalna ścieżka wymaga rozpoznania całej wypowiedzi. Prośba musi
podawać jedną kategorię posiłku. Może zawierać liczbę propozycji, obsługiwaną
dietę, cel, źródło białka, wykluczenia lub limit czasu. Stosujemy semantykę
DEC-09, dotychczasowe wartości domyślne i wspólny walidator argumentów.
Rozpoznana sprzeczność kończy się bez wyszukiwania. Tekst poza gramatyką
przechodzi do V0 z dotychczasowym kontraktem narzędzia.

W trybie application pojedyncza poprawna próba oznacza jedno wyszukanie
z pełnymi zgodnymi parametrami albo oczekiwany brak wyszukania. Lokalna
decyzja ma osobny ślad i nie daje punktu w metrykach modelu. Tryb raw mierzy
sam V0. JSON ze zwykłej odpowiedzi modelu nigdy nie staje się argumentami.

## Próba rozwojowa

Porównujemy oba warianty na 76 przypadkach regresji T013, trzy powtórzenia
każdego. Bazą są zapisane obserwacje application. Oba warianty przechodzą
przez aktualny punkt wejścia aplikacji, z tymi samymi odtworzonymi odpowiedziami
klienta i kontrolowaną wyszukiwarką. Etykiety pozostają w plikach regresji.
Ścieżka lokalna może pominąć odtworzenie odpowiedzi klienta.

Warunek dopuszczenia zmiany obejmuje 3/3 dla `intent_054`, poprawę liczby
poprawnych obsługiwanych prób, zachowanie każdej poprawnej próby bazowej
i brak wyszukania dla wszystkich przypadków ACC-11 z tej regresji. Kontrasty
sprawdzają błędny protokół, dodatkowe warunki, negacje oraz wykluczenia.
Holdout v2 pozostaje poza przygotowaniem i próbą T031.

### Wynik z 22 listopada 2026 r.

| Miara | V0 w aplikacji | Lokalna ścieżka i V0 |
| --- | ---: | ---: |
| Poprawne próby łącznie | 135/228 | 182/228 |
| Poprawne obsługiwane prośby | 105/198 | 152/198 |
| Poprawność we wszystkich trzech powtórzeniach | 41/76 | 59/76 |
| `intent_054` | 0/3 | 3/3 |
| Próby bez wyszukania w podzbiorze ACC-11 | 27/27 | 27/27 |
| Decyzje ścieżki lokalnej | 0 | 108 |
| Wykorzystane zapisane odpowiedzi modelu | 204 | 96 |

Zachowano wszystkie poprawne próby bazowe. Wciąż błędnych jest 46 prób
z modelowej ścieżki aplikacji. Próba rozwojowa ma wynik dodatni według
warunku T031. Uzyskane wskaźniki są niższe od progów ACC-09 i ACC-10.
Regresja techniczna przeszła 386/386 bez pominięć. Nie wykonano nowych
wywołań API. [Wyniki per przypadek](../../dokumentacja%20pracy/T031_20261122/development_replay.json)
· [Log testów](../../dokumentacja%20pracy/T031_20261122/regression.log).

Na kopii katalogu po T032 scenariusze M01–M05, M07 i M08 rozpoznano
lokalnie, za każdym razem z jednym wyszukaniem i zgodnymi argumentami.
W M08 wynik był pusty zgodnie z limitem minuty. M06 wykonał jedno
wyszukanie na zapisanej odpowiedzi modelu, a M09 zakończył się bez
wyszukania na zapisanej odpowiedzi. M10 i M11 sprawdzono na ścieżce
modelowej wybranej jawnie, żeby wstrzyknąć błąd SDK i niepoprawny JSON
narzędzia. M12 otrzymał uszkodzony payload na wejściu renderera po jednym
wyszukaniu. Wszystkie trzy próby błędów dały oczekiwane komunikaty.
[Ślad M01–M09](../../dokumentacja%20pracy/T031_20261122/manual_replay.json)
· [Ślad M10–M12](../../dokumentacja%20pracy/T031_20261122/manual_faults.json).

## Odtworzenie i ponowny pomiar ACC-09–ACC-11

Odtworzenie porównania offline w wersji T031 (commit `4e942c5`):

```powershell
venv\Scripts\python.exe evals\replay_local_routing.py --archive 'dokumentacja pracy\T013_20261120_224518\routing_campaign_01\regression_application.jsonl' --output 'dokumentacja pracy\T031_20261122\development_replay.json'
```

Przed nową kampanią zamrozić commit, katalog, ustawienia V0, gramatykę
lokalną, etykiety i runner. Regresję i zweryfikowany przez autorkę holdout
ocenić po trzy razy w trybie raw i application. Raw zawsze mierzy V0,
application musi jawnie wybrać `local_first` w runnerze i liczyć rzeczywiste
wyszukania. Dotychczasowy holdout v2 może być użyty bez strojenia na nim.
Jeśli posłuży do strojenia, niezależna ocena wymaga świeżego zbioru.
Porównywać wszystkie próby i liczyć progi osobno dla obu zbiorów.
ACC-09 wymaga 90% ogółem i dla obsługiwanych próśb. ACC-10 wymaga 85%
przypadków poprawnych we wszystkich rundach. ACC-11 wymaga zera wyszukiwań
w podzbiorach granic zakresu. [Kryteria i zasady kampanii](acceptance.md).

Suchy plan na regresji wylicza 96 wywołań modelu dla 228 ocen application:

```powershell
venv\Scripts\python.exe evals\run_routing_eval.py --mode application --application-router local_first --repeats 3 --dry-run
```

Wykonany replay potwierdza działanie poprawki na utrwalonym materiale.
Ponowna ocena ACC-09–ACC-11 i demonstracja MVP czekają na nowy pomiar.

## T033 — rozszerzenie lokalnego routingu

Po T031 pozostało 46 obsługiwanych prób bez wyszukania. Rozszerzono
rozpoznawanie pełnych wypowiedzi o przymiotnikowe formy filtrów, wybrane
frazy diety i białka oraz pojedyncze opcjonalne wykluczenia. „Rybna kolacja”
wymaga ryby. „Kolacja bez mięsa, ale ryby mogą być” ustawia dietę
pescetariańską z dowolnym źródłem białka zgodnym z dietą. „Kolacja bez
glutenu, nie musi być bezlaktozowa” zachowuje wyłącznie filtr glutenu.
Klauzule po przecinku są ograniczone do wskazanych form. Alergie i jawnie
wymagane nieobsługiwane wykluczenia zatrzymuje preflight.

| Miara | T031 | T033 | Próg rozwojowy |
| --- | ---: | ---: | ---: |
| Poprawne próby ogółem | 182/228 | 225/228 | 206/228 |
| Poprawne obsługiwane prośby | 152/198 | 195/198 | 179/198 |
| Poprawne we wszystkich trzech powtórzeniach | 59/76 | 75/76 | 65/76 |
| Próby bez wyszukania w podzbiorze ACC-11 | 27/27 | 27/27 | 27/27 |

Porównanie par po identyfikatorze próby wykazało 43 poprawy i zero regresji.
Trzy pozostałe błędy to powtórzenia „daj coś keto”, czyli prośby bez wyraźnej
kategorii posiłku. W tym przypadku aplikacja korzysta z V0. Holdout v2
pozostał poza strojeniem. Pełna regresja przeszła 388/388 bez pominięć.
Całą próbę rozwojową wykonano bez wywołań API.
[Wyniki](../../dokumentacja%20pracy/T033_20261123/development_replay.json)
· [Regresja techniczna](../../dokumentacja%20pracy/T033_20261123/regression.log).

Zamrożony kandydat jest wskazany w prywatnym planie kampanii T034. Plan
obejmuje 696 ocen, zapisuje hash katalogu i używa jawnego `local_first`
w application. Raw mierzy V0. Użycie holdoutu przy przygotowaniu planu
służyło wyłącznie ustaleniu harmonogramu i liczby wywołań. Kampania T034
potwierdziła wynik regresji. Na holdoucie poprawność i stabilność pozostały
poniżej progów. [Zamrożony plan](../../dokumentacja%20pracy/T033_20261123/routing_campaign_01/plan.json)
· [Wynik T034](verification.md#t034--ponowny-pomiar-routingu).
