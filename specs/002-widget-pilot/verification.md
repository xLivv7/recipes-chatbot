# Mapa weryfikacji — lokalna demonstracja widgetu

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Zadania](tasks.md)

Stan na 25 listopada 2026 r. W T002-00 GPT-6 Luna nie spełniła ACC-09
i ACC-10 na holdoucie. GPT-6 Sol spełnił ACC-09–ACC-11, a M01–M12
odtworzyły zachowanie T038. Po przełączeniu modelu domyślnego punkt
wejścia `main.py` podał trzy rekomendacje z lokalnego PostgreSQL przy
kontrolowanej odpowiedzi modelu. M01–M12 odtworzyły pomiar Sol.
[Raport Luna](../../docs/reports/t002-00_luna_routing_2026-11-25.md)
· [Raport Sol](../../docs/reports/t002-00_sol_routing_2026-11-25.md).
[Raport etapu 001](../../docs/reports/mvp_acceptance_2026-11-23.md) dokumentuje
punkt odniesienia dla backendu i katalogu.
W T002-02 ustalono [kontrakt HTTP](http-contract.md). T002-03 wdrożyło
endpoint i zweryfikowało jego część serwerową.

## T002-03 — kontrola API

M01–M12 przeszły na Uvicorn z lokalną kopią katalogu PostgreSQL.
M01–M07 zwróciły te same karty i kolejność co pomiar Sol. M08 i M09 zwróciły
odrębne stany HTTP 200, a celowo wywołane błędy M10–M12 dały odpowiednio
503, 502 i 500. Żądanie strumieniowe przekraczające 8192 bajtów dało 413.
Próba CLI wybrała GPT-6 Sol z dotychczasowymi ustawieniami. Kontrola była
offline. [Wynik M01–M12 i CLI](../../dokumentacja%20pracy/T002-03_20261125/http_smoke.json).

Regresja **401/401** obejmuje dziewięć nowych testów endpointu. Sprawdzono
limity wejścia, rozróżnianie stanów, przejście na 504 i zatrzymanie
spóźnionego wyniku modelu przed wyszukiwaniem, oraz zawartość logów.
[Log regresji](../../dokumentacja%20pracy/T002-03_20261125/regression.log).

## T002-04 — kontrola widgetu

Lokalna strona osadza `/widget` w ramce. Próba w Chrome objęła obsługę
samą klawiaturą, widok 390 × 844 z emulacją dotyku, walidację wejścia
i blokadę podwójnego wysłania. Przepis R069 wyświetlił ilości w `g` i `ml`,
przypisane produkty, makro na porcję oraz instrukcję gotowego wywaru.
Sprawdzono komunikaty pustego wyniku, zatrzymania bez wyszukiwania,
błędu dostawcy i nieczytelnej odpowiedzi HTTP. Treść katalogu jest
wyświetlana jako tekst. Kontrola używała lokalnego PostgreSQL i atrapy
OpenAI. [Wyniki Chrome](../../dokumentacja%20pracy/T002-04_20261125/browser.json)
· [Widok komputerowy](../../dokumentacja%20pracy/T002-04_20261125/recommendation.png)
· [Widok mobilny](../../dokumentacja%20pracy/T002-04_20261125/mobile_recommendation.png).

Widget obsłużył HTTP 504 oraz wyświetlił własny komunikat przy braku
odpowiedzi po 19,93 s w kontrolowanej próbie. Po obu sytuacjach można było
ponowić pytanie. Spóźniona odpowiedź nie zmieniła nowego wyniku. Ukrycie
widgetu usunęło ramkę, a główna strona pozostała dostępna. Pełna regresja
przeszła 401/401. [Log regresji](../../dokumentacja%20pracy/T002-04_20261125/regression.log).

## Zmiana wyglądu demonstratora

26 listopada 2026 r. sprawdzono dziewięć prób w Chrome na komputerze
i w emulacji telefonu 390 × 844. Próby objęły otwieranie dymkiem,
zamykanie i powrót fokusu, podpowiedzi, walidację pola, blokadę
podwójnego wysłania oraz ponowienie pytania po błędzie. Kolejne wiadomości
pozostawały w oknie po jego zamknięciu, a każde żądanie zawierało jedno
pytanie. R069 wyświetlił jednostki, produkt Winiary, makro i kroki.
Sprawdzono też brak wyników, brak wyszukiwania i symulowaną awarię modelu.
Komunikat przy braku odpowiedzi pojawił się po 19,95 s. Użyto lokalnego
PostgreSQL tylko do odczytu i atrapy modelu.
[Wyniki Chrome](../../dokumentacja%20pracy/T002-04_20261126/browser.json)
· [Strona](../../dokumentacja%20pracy/T002-04_20261126/strona.png)
· [Otwarty czat](../../dokumentacja%20pracy/T002-04_20261126/czat.png)
· [Rekomendacja na telefonie](../../dokumentacja%20pracy/T002-04_20261126/rekomendacja_telefon.png).

Po zgłoszeniu błędu połączenia sprawdzono oba przykłady zgłoszone przez
autorkę. Na skonfigurowanym lokalnym katalogu obydwa zwracały po dwie
rekomendacje bez wywołania modelu. W Chrome sprawdzono także rozróżnienie
odmowy połączenia od nieczytelnej odpowiedzi HTTP, numer żądania przy
błędzie prezentacji i skuteczne ponowienie po odzyskaniu połączenia.

## Materiał do dalszych testów

[Scenariusze M01–M12](../001-mvp-stabilization/final-evaluation-cases.md)
i dotychczasowe wyniki stanowią punkt odniesienia dla późniejszych prób
całego przepływu w przeglądarce.
