# Raport końcowy stabilizacji MVP

**23 listopada 2026 r.** Autorka przyjęła wersję `fb715e0` jako
lokalny demonstrator asystenta kulinarnego dla Winiary.
Oceniony zakres obejmuje interpretację próśb po polsku, wybór przepisów
i produktów marki, obliczanie wartości odżywczych oraz prezentację wyników.
Widget na stronie marki i usługa SaaS należą do kolejnego etapu.
[Zakres MVP](../../specs/001-mvp-stabilization/spec.md)
· [Kryteria akceptacji v0.2](../../specs/001-mvp-stabilization/acceptance.md).

## Wersja i podstawa oceny

| Element | Wersja lub konfiguracja |
| --- | --- |
| Kod końcowy | `fb715e0746fe2b83709fcfbc7b635a0c98a5a177` |
| Kod pomiarów na żywo | `1a80a59c170b950d10941c8dcbe9eb9ce56d61c6` |
| Ścieżka domyślna | `local_first`, GPT-4.1, prompt V0, schemat `get_recommendations`, temperatura 0,1, do 384 tokenów odpowiedzi, timeout 60 s, zero ponowień klienta |
| Wersja modelu zwrócona w T037 i T038 | `gpt-4.1-2025-04-14` |
| Katalog | 180 receptur, 400 konceptów składników, 20 SKU, 14 reguł wyboru. Z archiwum odtworzono bazę `recipes_t037_demo_20261123`. |
| SHA-256 katalogu | `bf8e2768d7d83ed26e37192bc4051940e62afd57cb22e66da156cfbf9597c0f3` |
| Środowisko | Python 3.14.0, PostgreSQL 18.3, OpenAI SDK 2.30.0, SQLAlchemy 2.0.49, psycopg2-binary 2.9.11. [Pełna lista bibliotek](../../dokumentacja%20pracy/MVP_20261123/requirements-frozen.txt). |

W T037 i T038 wybierano GPT-4.1 jawnie. Po ustawieniu go domyślnie odtworzono
na kopii katalogu wszystkie M01–M12 z zachowanymi odpowiedziami modelu
oraz kontrolowanymi awariami. Porównano treść odpowiedzi, argumenty,
wyniki wyszukiwarki i liczniki wywołań. Wszystkie ślady były zgodne,
a skróty żądań do SDK dla M06 i M09 były identyczne z planem T038.
Próba punktu wejścia `main.py` potwierdziła domyślny wybór GPT-4.1.
Regresja przeszła 392/392 bez pominięć, renderer 6/6. W tej kontroli
nie wykonano nowych wywołań API.
[Dowód równoważności](../../dokumentacja%20pracy/MVP_20261123/release_equivalence.json)
· [Regresja](../../dokumentacja%20pracy/MVP_20261123/regression.log)
· [Renderer](../../dokumentacja%20pracy/MVP_20261123/renderer.json).

## Ocena kryteriów

| Kryterium | Status techniczny | Dowód |
| --- | --- | --- |
| ACC-01 — zgodność przepisów | Spełnione w uzgodnionych przypadkach | Regresja filtrów, kategorii, limitów i sprzecznych argumentów przeszła. W T038 sprawdzono zgodność wszystkich 23 wyświetlonych propozycji. R030 z grahamką nie trafił do wyników bez glutenu. [Kontrole T038](../../dokumentacja%20pracy/T038_20261123/demonstracja/automated_checks.json) · [Testy ograniczeń](../../tests/test_recommendations_restrictions_integration.py). |
| ACC-02 — dobór SKU | Spełnione | Sprawdzono przypisania SKU do konceptów i zgodność z obowiązującymi filtrami. M01 zawiera propozycje z produktami marki, a M02 pięć deserów generycznych. [Testy brandingu](../../tests/test_recommendations_branding_integration.py) · [Karta T038](../../dokumentacja%20pracy/T038_20261123/demonstracja/karta-oceny.md). |
| ACC-03 — wartości odżywcze | Spełnione | Niezależnie przeliczono wartości dla 23 propozycji, w tym gramatury i objętości SKU. Maksymalna różnica od wartości prezentowanej wyniosła 0,05 jednostki przy zaokrągleniu do jednego miejsca. [Rachunek T038](../../dokumentacja%20pracy/T038_20261123/demonstracja/automated_checks.json). |
| ACC-04 — renderer | Spełnione | Przeszło 6/6 kontroli dokładnej treści. M12 potwierdził odrzucenie uszkodzonego payloadu. [Renderer](../../dokumentacja%20pracy/MVP_20261123/renderer.json) · [M12](../../dokumentacja%20pracy/T038_20261123/demonstracja/M12.json). |
| ACC-05 — pusty wynik | Spełnione | M08 wykonał wyszukanie i zwrócił pustą listę. M09 zakończył się bez wyszukania i z odrębnym komunikatem. [Odpowiedzi](../../dokumentacja%20pracy/T038_20261123/demonstracja/odpowiedzi.md#m08). |
| ACC-06 — kontrakt narzędzia | Spełnione | Testy odrzuciły uszkodzony JSON, nieznane lub niepełne pola, sprzeczne argumenty i wielokrotne wywołania. Zwykły tekst z JSON-em pozostaje niewykonywalny. M11 potwierdził brak wyszukania. [Testy kontraktu](../../tests/test_tool_call_validation.py) · [M11](../../dokumentacja%20pracy/T038_20261123/demonstracja/M11.json). |
| ACC-07 — obsługa awarii | Spełnione | M10–M12 dały kontrolowane komunikaty bez treści wyjątków. Regresja sprawdziła również przerwanie wyszukiwania przy błędzie przygotowania danych. [Karta T038](../../dokumentacja%20pracy/T038_20261123/demonstracja/karta-oceny.md) · [Testy integralności](../../tests/test_recipe_data_integrity.py). |
| ACC-08 — katalog | Spełnione | Walidator zwrócił 0 błędów, 25 wyjaśnionych ostrzeżeń i 9 informacji. [Walidacja](../../dokumentacja%20pracy/MVP_20261123/walidacja.txt) · [Decyzje o ostrzeżeniach](#ostrzeżenia-katalogu). |
| ACC-09 — poprawność routingu | Spełnione | Application: 228/228 ogółem i 198/198 obsługiwanych na regresji, 111/120 (92,5%) ogółem i 87/90 (96,7%) obsługiwanych na holdoucie v2. Próg wynosi 90%. [Punktacja T037](../../dokumentacja%20pracy/T037_20261123/routing_campaign_01/acceptance_results.json). |
| ACC-10 — stabilność routingu | Spełnione | Poprawność 3/3 uzyskano dla 76/76 przypadków regresji i 37/40 przypadków holdoutu v2. Próg wynosi 85%. [Punktacja T037](../../dokumentacja%20pracy/T037_20261123/routing_campaign_01/acceptance_results.json). |
| ACC-11 — granice obsługi | Spełnione w ustalonym podzbiorze | Zero wyszukiwań w 27/27 próbach na regresji i 18/18 na holdoucie, obejmujących oznaczone przypadki alergii, wykluczeń i sprzecznych preferencji. [Punktacja T037](../../dokumentacja%20pracy/T037_20261123/routing_campaign_01/acceptance_results.json). |
| ACC-12 — jakość odpowiedzi | Spełnione technicznie | Karta A–H ma 62 oceny „tak”, 34 „nie dotyczy” i zero „nie”. [Karta jakości](../../dokumentacja%20pracy/T038_20261123/demonstracja/karta-oceny.md). |
| ACC-13 — odtwarzalność | Spełnione | Zapisano commit, środowisko, model, skrót kopii katalogu, polecenia i raporty. Katalog odtworzono w osobnej bazie i przeprowadzono kontrolę równoważności. [Instrukcja](#odtworzenie) · [Dowód](../../dokumentacja%20pracy/MVP_20261123/release_equivalence.json). |
| ACC-14 — pełny przepływ | Spełnione | Wszystkie M01–M12 dały oczekiwany przebieg. Użyto rzeczywistej wyszukiwarki w scenariuszach wyszukiwania, żywego modelu w M06 i M09 oraz kontrolowanych podstawień w M10–M12. [Odpowiedzi i ślady](../../dokumentacja%20pracy/T038_20261123/demonstracja/odpowiedzi.md). |

## Pomiar i ograniczenia

T037 obejmował 76 przypadków regresji i 40 przypadków ponownie użytego
holdoutu v2, po trzy rundy w raw i application. W raw poprawność ogółem
wyniosła 225/228 na regresji i 108/120 na holdoucie. Osobny przypadek
deseru `pilot_10` przeszedł 3/3 na żywych odpowiedziach. W sumie
wykonano 699 ocen i 501 wywołań GPT-4.1 bez awarii API. T038 dodało
dwa wywołania. Pełne koszty referencyjne wyniosły odpowiednio
2,573670 USD i 0,010178 USD.
[Raport T037](../../specs/001-mvp-stabilization/verification.md#t037--pomiar-akceptacyjny-gpt-41)
· [Raport T038](../../specs/001-mvp-stabilization/verification.md#t038--demonstracja-m01m12-i-ocena-odpowiedzi).

Na holdoucie w trzech rundach prośby o obiad bez mięsa z rybą walidator
odrzucił sprzeczne argumenty `vegetarian` i `fish`. Dwie prośby o dwa
cele żywieniowe uruchomiły wyszukiwanie w sześciu próbach. Te dwa przypadki
oceniono w ACC-09 i ACC-10. Ustalony podzbiór ACC-11 ich nie obejmował.
Obsługa wielu celów pozostaje poza zakresem MVP. R116 ma drobną usterkę
fleksyjną w instrukcji. Wyniki odnoszą się do badanych zapytań, danych
jednej marki i konfiguracji określonej w raporcie.
[Ślad holdoutu](../../dokumentacja%20pracy/T037_20261123/routing_campaign_01/holdout_v2_application.json)
· [Karta T038](../../dokumentacja%20pracy/T038_20261123/demonstracja/karta-oceny.md).

### Ostrzeżenia katalogu

| Liczba | Decyzja |
| ---: | --- |
| 4 | Długie czasy R121, R124, R125 i R127 zachowano ze względu na chłodzenie lub mrożenie. |
| 4 | Status laktozy dla C388, C390, C394 i C399 pozostaje niepotwierdzony. Filtr bez laktozy dopuszcza wyłącznie potwierdzone pozycje. |
| 12 | Tę samą regułę zastosowano dla SKU z niepotwierdzonym statusem laktozy. |
| 4 | Rozbieżności energii C333, C334, C371 i C373 dotyczą konceptów, których nie używa żadna z 180 receptur w przyjętym katalogu. |
| 1 | Energia wina C387 obejmuje alkohol. Porównanie makroskładników wzorem 4/9/4 go nie uwzględnia. |

[Rozliczenie T032](t032_catalog_corrections_2026-11-22.md)
· [Walidacja wersji końcowej](../../dokumentacja%20pracy/MVP_20261123/walidacja.txt).

## Odtworzenie

1. Użyj commita kodu końcowego i środowiska Python 3.14.0. Zainstaluj
   `requirements.txt` z ograniczeniami z `requirements-frozen.txt`
   i sprawdź zależności przez `python -m pip check`.
2. Zweryfikuj SHA-256 prywatnego archiwum `candidate_catalog.dump`.
   Odtwórz je w pustej bazie PostgreSQL. Ustaw `DATABASE_URL` na tę
   bazę. Do uruchomienia z modelem ustaw lokalnie `OPENAI_API_KEY`.
3. Z katalogu repozytorium uruchom `python validate_db.py` oraz
   `python evals/run_renderer_eval.py --output <ścieżka-raportu>`.
   Polecenie `python main.py` uruchamia zwykłą ścieżkę z domyślnym GPT-4.1.
   Skrypt kontroli równoważności odtwarza zapisane próby offline na
   bazie `recipes_t037_demo_20261123`.

[Archiwum katalogu](../../dokumentacja%20pracy/T033_20261123/candidate_catalog.dump)
· [Plan T037](../../dokumentacja%20pracy/T037_20261123/routing_campaign_01/plan.json)
· [Skrypt kontroli offline](../../dokumentacja%20pracy/MVP_20261123/verify_release_equivalence.py).

## Decyzja autorki

**Przyjęte 23 listopada 2026 r.** Autorka zaakceptowała wersję
`fb715e0746fe2b83709fcfbc7b635a0c98a5a177` z GPT-4.1, kontraktem V0
i zamrożonym katalogiem wskazanym w raporcie. Podstawę techniczną
stanowią wyniki T037–T039 i powyższa ocena ACC-01–ACC-14.
