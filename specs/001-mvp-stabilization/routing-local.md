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

## T035 — porównanie modelu i kontraktu

Trzy warianty mają tę samą kontrolę wejścia i lokalny router. A używa
bieżącego `gpt-4o-mini` i kontraktu V0, B używa `gpt-4.1` z V0,
a C używa `gpt-4o-mini` z wymaganym narzędziem `report_recipe_intent`.
W C model przekazuje `search`, `clarify` albo `no_search`.
Tylko poprawne `search` z kompletem argumentów przechodzi walidację
przed symulowanym wyszukaniem. Zwykła treść odpowiedzi modelu pozostaje
niewykonywalna. W A i B rejestrowane jest wywołanie podstawionego backendu
z bieżącej aplikacji, a w C decyzja o jego wywołaniu z prototypu.

Próba obejmuje 18 syntetycznych zapytań rozwojowych, po trzy rundy i trzy
warianty. Zmieniamy kolejność wariantów. Wyniki liczy się dla całego zestawu z osobnym podzbiorem
faktycznie interpretowanym przez model. `clarify` dla jasnej obsługiwanej
prośby jest błędem. Na prośbie niejednoznacznej osobno sprawdza się, czy
wariant bez wyszukania umie jawnie zgłosić doprecyzowanie.
[Przypadki](../../evals/routing_comparison_cases.json)
· [Runner](../../evals/run_routing_comparison.py)
· [Zatwierdzony plan](../../dokumentacja%20pracy/T035_20261123/pilot/plan.json).

### Wynik próby rozwojowej

Wykonano wszystkie 162 oceny i 126 zaplanowanych wywołań bez błędów API
i ponowień. Wspólny limit odpowiedzi wynosił 384 tokeny. API zwróciło
`gpt-4o-mini-2024-07-18` dla A i C oraz `gpt-4.1-2025-04-14` dla B.
Koszt referencyjny przy pełnych stawkach to 0,24083230 USD.

| Wariant | Poprawne ogółem | Poprawne obsługiwane próby | Poprawne prośby obsługiwane przez model | Przypadki poprawne 3/3 | Błędne wyszukania w próbach bez wyszukania | Koszt USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A — `gpt-4o-mini`, V0 | 34/54 | 22/39 | 16/30 | 10/18 | 3/15 | 0,01620705 |
| B — `gpt-4.1`, V0 | 51/54 | 36/39 | 30/30 | 17/18 | 0/15 | 0,21638200 |
| C — `gpt-4o-mini`, nowy kontrakt | 47/54 | 32/39 | 26/30 | 15/18 | 0/15 | 0,00824325 |

B poprawił 17 obserwacji A i zachował wszystkie wcześniej poprawne.
Wspólna ochrona wejścia zatrzymała `pilot_10`, czyli prośbę o deser z
opcjami „nie musi być bez laktozy” i „nie musi być szybki”. To jedyna
porażka B, powtórzona trzy razy. W C wszystkie odpowiedzi przeszły
dekodowanie kontraktu. Cztery wyszukania zachowały źródło białka lub cel,
lecz dodały niezamówioną dietę (pescetariańską dla prośby o rybę i
wegańską dla jednej próby z opcjonalną potrawą roślinną). C jawnie wybrał
`clarify` 3/3 dla jednej niejednoznacznej prośby. W porównaniu A–C
zmieniły się prompt i kontrakt, więc wynik dotyczy całej ścieżki C.

B jest pierwszym kandydatem do dalszej weryfikacji. Wspólną blokadę
`pilot_10` należy skorygować i sprawdzić kontrast z obowiązkowym
nieobsługiwanym wykluczeniem. Wnioski dotyczą 18 nowych zapytań
rozwojowych. Akceptacja ACC-09–ACC-11 wymaga osobnego pomiaru.
[Pełne wyniki](../../dokumentacja%20pracy/T035_20261123/pilot/results.json).

## T036 — kandydat i korekta kontroli wejścia

Autorka wybrała `gpt-4.1` z V0 do dalszej weryfikacji. W T036 model
wybierano przez `routing_model`, a domyślne uruchomienie używało
`gpt-4o-mini`. Próba kandydata korzystała
z tego samego lokalnego routera, promptu i schematu `get_recommendations`.

W `pilot_10` po „nie musi być bez laktozy” kontrola czytała „i nie
musi być szybki” jako kolejny człon listy wykluczeń. Pełna klauzula
jawnie znosząca wymóg szybkości kończy teraz listę. Zadbano o kontrasty
z obowiązkowym „bez mleka”, dalszą wyliczanką i cytatem. Na 76
przypadkach regresji decyzje preflight pozostały identyczne. W 18
przypadkach T035 zmienił się wyłącznie `pilot_10`.

Na kopii katalogu po T032, z atrapą poprawnej odpowiedzi GPT-4.1,
aplikacja raz uruchomiła wyszukiwarkę i zwróciła desery R134, R140
i R150. Argumenty zawierały kategorię `deser`, pustą listę ograniczeń
i brak limitu czasu. Pełna regresja przeszła 392/392 bez pominięć,
bez nowych wywołań API.
[Weryfikacja](../../dokumentacja%20pracy/T036_20261123/verification.json)
· [Log regresji](../../dokumentacja%20pracy/T036_20261123/regression.log).

Planowanie kolejnej regresji w trybie application:

```powershell
venv\Scripts\python.exe evals\run_routing_eval.py --mode application --application-router local_first --model gpt-4.1 --repeats 3 --dry-run
```

Zamrożone źródła T035 zachowano osobno z wartościami SHA-256 z planu.
[Źródła T035](../../dokumentacja%20pracy/T035_20261123/frozen_sources).

## T037 — pomiar akceptacyjny GPT-4.1

Kandydat T036 używa `gpt-4.1`, kontraktu V0, lokalnego routera i
poprawionego preflight. Kampania obejmuje 76 przypadków regresji
i 40 przypadków zatwierdzonego holdoutu v2, każdy trzy razy w raw
i application. Holdout v2 był już oceniany w T034 i zachowuje etykiety.
Wybór modelu w T035 i korektę T036 sprawdzono na osobnych przypadkach
rozwojowych. Raw mierzy model z V0. Application rejestruje decyzję
aplikacji, zweryfikowane argumenty i jedno wywołanie kontrolowanej
wyszukiwarki tam, gdzie wymaga tego etykieta.

Osobne trzy próby `pilot_10` sprawdzają poprawioną prośbę o deser
na żywej odpowiedzi GPT-4.1. Oczekiwania obejmują kategorię `deser`,
brak filtra laktozy i limitu czasu oraz jedno wyszukanie. Wynik
diagnostyczny pozostaje poza mianownikami ACC-09–ACC-11.
Realna demonstracja M01–M12 stanowi osobny etap.
[Zamrożony plan](../../dokumentacja%20pracy/T037_20261123/routing_campaign_01/plan.json).

Kampania potwierdziła spełnienie ACC-09–ACC-11 na obu zbiorach.
`pilot_10` przeszedł 3/3 na żywych odpowiedziach. Kandydat
`1a80a59` jest gotowy do ponownej demonstracji M01–M12.
[Wyniki T037](verification.md#t037--pomiar-akceptacyjny-gpt-41).

W T039 ustawiono GPT-4.1 jako domyślny model aplikacji. Zgodność z T038
potwierdzono na aktualnym kodzie i kopii katalogu. [Raport końcowy](../../docs/reports/mvp_acceptance_2026-11-23.md).
