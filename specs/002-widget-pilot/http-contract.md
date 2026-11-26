# Kontrakt HTTP lokalnego widgetu

Wersja 1 · T002-02 · 25 listopada 2026 r.

[Specyfikacja](spec.md) · [Kryteria akceptacji](acceptance.md) · [Zadania](tasks.md)

## Żądanie

Widget wysyła `POST /api/v1/recommendations` na ten sam origin, z którego
został załadowany. Serwer demonstracyjny nasłuchuje lokalnie. Treść to JSON
w UTF-8 z nagłówkiem `Content-Type: application/json`. Odpowiedź na `POST`
jest JSON-em w UTF-8 i ma nagłówek `Cache-Control: no-store`.

```json
{
  "message": "Zaproponuj jeden lunch."
}
```

- Obiekt zawiera dokładnie jedno pole `message`, typu string. Serwer odrzuca
  brak pola, `null`, inny typ, dodatkowe i powtórzone klucze, błędny JSON
  oraz tekst z niepoprawną sekwencją Unicode.
- Serwer usuwa znaki z właściwością Unicode `White_Space` na obu końcach.
  Pozostały tekst musi mieć od 1 do **500 punktów kodowych Unicode**.
  Treść HTTP jest ograniczona do **8192 bajtów** przed dekodowaniem JSON.
  Serwer sprawdza rzeczywisty rozmiar przy odczycie, również bez `Content-Length`.
- Weryfikacja wejścia odbywa się przed interpretacją i wyszukaniem przepisu.
  Katalog Winiary, prompt i model wybiera serwer. Każda wiadomość jest
  samodzielna. Parametry wyszukania wyznacza aplikacja zgodnie z kontraktem V0.

## Odpowiedź

Każda odpowiedź JSON tego endpointu ma `status` i `request_id`. Serwer
tworzy `request_id` jako ciąg UUID dla każdego obsłużonego żądania, w tym
odrzuconego na walidacji. Widget rozpoznaje stan po `status`, a w razie
błędu może użyć `code`. `message` jest tekstem po polsku do wyświetlenia.

| HTTP | `status` | Pozostałe pola |
| --- | --- | --- |
| `200` | `recommendations` | `recommendations` z co najmniej jedną kartą przepisu. |
| `200` | `no_results` | `message` z informacją o braku wyników po wyszukaniu. |
| `200` | `no_search` | `message` wybrany przez aplikację na podstawie znanej gałęzi zatrzymania. |
| `4xx` lub `5xx` | `error` | `code` ze stałym identyfikatorem i `message` z komunikatem. |

Przy błędzie, braku wyszukiwania i pustym wyniku odpowiedź zawiera sam
komunikat wraz z polami stanu. Pola właściwe dla innych stanów są pomijane.
Wyszukiwanie zwracające mniej wyników niż zamówiono nadal daje `recommendations`,
jeśli lista zawiera co najmniej jedną pozycję.

### Karta przepisu

Kolejność kart, składników i kroków odpowiada wynikowi backendu.
Wszystkie pola karty w poniższej tabeli są wymagane.

| Pole | Typ i znaczenie |
| --- | --- |
| `recipe_id` | Niepusty tekst z identyfikatorem przepisu, unikalnym w obrębie odpowiedzi. |
| `title_pl` | Niepusta nazwa przepisu. |
| `time_min` | Skończona liczba co najmniej 0, czas w minutach. |
| `servings` | Skończona liczba większa od 0, liczba porcji przepisu. |
| `nutrition_per_serving` | Obiekt z polami `kcal`, `protein`, `fat`, `carbs`. Każde jest skończoną liczbą co najmniej 0. Energia w kcal, białko, tłuszcz i węglowodany w gramach. Dane z backendu po zaokrągleniu do jednego miejsca. |
| `ingredients` | Lista składników. Każdy ma `name_pl` oraz dokładnie jedno pole `grams_total` lub `ml_total`, ze skończoną liczbą większą od 0. Jeśli dobrano produkt marki, składnik ma także `client_sku_id`. Ilości dotyczą całego przepisu. |
| `steps_pl` | Lista tekstów kroków w kolejności przygotowania. Zawiera dodatkowy krok przygotowania wywaru, gdy backend go dodał. |
| `used_skus` | Lista produktów marki z polami `client_sku_id` i `name_pl`. Każdy identyfikator występuje na liście raz i ma przypisany co najmniej jeden składnik. Lista jest pusta dla przepisu generycznego. |

Każde `client_sku_id` składnika wskazuje pozycję w `used_skus`. Widget
łączy po tych identyfikatorach, pokazuje jednostkę `g` lub `ml` i wyświetla
teksty jako zwykły tekst. Serwer wysyła wyłącznie pola tego kontraktu.
`query`, parametry routingu, treść odpowiedzi modelu, prompt i ślad wykonania
pozostają po stronie serwera. Pola tekstowe karty zachowują walidację
dotychczasowego renderera. Formatowanie Markdown stosuje wyłącznie CLI.

## Stany aplikacji i kody HTTP

Komunikaty MSG-01–08 pochodzą z [kontraktu MVP](../001-mvp-stabilization/spec.md#komunikaty-aplikacji).
Poniższe mapowanie opiera się na rozgałęzieniach [`chat_with_bot`](../../main.py).
Identyfikatory w nawiasach kodowych w ostatniej kolumnie odpowiadają polu
`code` dla stanu `error`.

| Rozgałęzienie | HTTP i `status` | Komunikat lub `code` |
| --- | --- | --- |
| `mentions_unsupported_allergy` zatrzymuje pytanie przed modelem i wyszukiwaniem. | `200 no_search` | MSG-02. |
| `mentions_unsupported_exclusion` zatrzymuje pytanie przy braku wcześniejscej blokady alergii. | `200 no_search` | MSG-03. |
| `route_local_request` zwraca `no_search` lub poprawna odpowiedź modelu nie zawiera `tool_calls`. | `200 no_search` | MSG-01. Przy braku narzędzia powód biznesowy pozostaje nieznany. |
| Poprawne argumenty z routera lokalnego lub modelu prowadzą do jednokrotnego `run_recommendation_tool`. Wynik po walidacji ma co najmniej jeden przepis. | `200 recommendations` | Karty przepisów. |
| To samo poprawne wyszukanie zwraca pustą listę. | `200 no_results` | MSG-04. |
| Wywołanie modelu zgłasza `APIError` i mieści się w limicie czasu żądania. | `503 error` | `model_unavailable`, MSG-05. |
| `response_failure_reason` wykrywa brak odpowiedzi, ucięcie, filtrowanie lub odmowę dostawcy. Tę samą gałąź mają wielokrotne wywołanie, nieznane narzędzie i `ToolArgumentsError`. | `502 error` | `invalid_model_response`, MSG-06. |
| Przygotowanie wyniku zgłasza `RecommendationDataError`. | `500 error` | `catalog_error`, MSG-07. |
| Brak prawidłowej listy lub nieprawidłowe dane karty wykryte przez walidację odpowiedzi, w tym `ResponsePayloadError`. | `500 error` | `invalid_recommendation_payload`, MSG-08. |
| Wyjątek aplikacji poza rozpoznanymi przypadkami. | `500 error` | `internal_error`, „Nie udało się obsłużyć pytania. Spróbuj ponownie później.” |
| Upłynął termin żądania HTTP lub klient modelu zgłosił `APITimeoutError`. | `504 error` | `request_timeout`, „Upłynął czas oczekiwania. Spróbuj ponownie.” |
| Ścieżkę wywołano inną metodą niż `POST`. | `405 error` | `method_not_allowed`, „Wyślij pytanie metodą POST.” |
| Brak właściwego typu treści. | `415 error` | `unsupported_media_type`, „Wyślij pytanie w formacie JSON.” |
| Treść HTTP przekracza 8192 bajtów. | `413 error` | `body_too_large`, „Treść żądania jest za duża.” |
| JSON jest błędny lub wejście ma złą strukturę, typ albo pusty tekst po usunięciu skrajnych odstępów. | `400 error` | `invalid_request`, „Wpisz pytanie i wyślij je ponownie.” |
| Tekst przekracza 500 punktów kodowych po usunięciu skrajnych odstępów. | `422 error` | `message_too_long`, „Skróć pytanie do 500 znaków.” |

Odpowiedź `405` zawiera `Allow: POST`. Na `HEAD` serwer wysyła sam status
i nagłówki. Przy ocenie `POST` kolejność weryfikacji to typ treści, rozmiar treści, poprawność
struktury, a potem długość tekstu. `APITimeoutError` jest rozpoznawany przed
ogólnym `APIError`. Komunikat błędu pochodzi z aplikacji, bez szczegółów wyjątku.

## Czas i zachowanie widgetu

Serwer ma **18 s** od wejścia do obsługi `POST`. Wywołanie modelu korzysta
z pozostałego czasu i ma zero automatycznych ponowień. Po przekroczeniu
terminu API zwraca `504`, gdy połączenie jest jeszcze otwarte. Jeżeli
interpretacja skończyła się po terminie, jej wynik nie rozpoczyna
wyszukiwania. Po wygaśnięciu żądania API pomija spóźnione rekomendacje.

Widget czeka najwyżej **20 s** od wysłania pytania. W trakcie czekania
zablokowane jest ponowne wysłanie. Przy braku odpowiedzi timer po 19,9 s
przerywa oczekiwanie, zostawiając margines na wyświetlenie komunikatu
i odblokowanie formularza. Ponowienie jest ręczne. Odpowiedzi ze starego
żądania nie zmieniają widoku. Widget rozróżnia brak połączenia z serwerem
od odpowiedzi, której nie można odczytać lub wyświetlić. W pierwszej
sytuacji podpowiada sprawdzenie, czy działa serwer demonstratora. W obu
sytuacjach odblokowuje formularz.

Czat przechowuje widoczne wiadomości tylko w bieżącej stronie, także po
zamknięciu i ponownym otwarciu okna. Każde żądanie zawiera wyłącznie treść
nowo wysłanego pytania.

## Przykłady odpowiedzi

`200 recommendations`, karta R069 z przykładowej odpowiedzi na żądanie.

```json
{
  "status": "recommendations",
  "request_id": "d03ca1f9-4703-401f-93a4-6dde213b00a1",
  "recommendations": [
    {
      "recipe_id": "R069",
      "title_pl": "Zupa krem z pomidorów z grzankami",
      "time_min": 30,
      "servings": 2,
      "nutrition_per_serving": {"kcal": 433.8, "protein": 9.9, "fat": 21.1, "carbs": 52.4},
      "ingredients": [
        {"name_pl": "pomidor", "grams_total": 400},
        {"name_pl": "gotowy wywar po przygotowaniu", "ml_total": 500, "client_sku_id": "WINIARY_BULION_DROBIOWY_160G"},
        {"name_pl": "cebula", "grams_total": 100},
        {"name_pl": "sos czosnkowy", "ml_total": 30, "client_sku_id": "WINIARY_SOS_CZOSNKOWY_BUTELKA_300ML"},
        {"name_pl": "sól", "grams_total": 5},
        {"name_pl": "pieprz", "grams_total": 2},
        {"name_pl": "chleb pszenny", "grams_total": 150},
        {"name_pl": "olej roślinny", "grams_total": 10},
        {"name_pl": "masło", "grams_total": 10}
      ],
      "steps_pl": [
        "Przygotuj bulion według instrukcji na opakowaniu i odmierz 500 ml gotowego wywaru.",
        "Pokrój cebulę w drobną kostkę i zeszklij na patelni z odrobiną oleju.",
        "Dodaj pokrojone pomidory oraz bulion do cebuli i gotuj na średnim ogniu przez około 20 minut.",
        "Zblenduj całość na gładki krem, dodaj sos czosnkowy, sól i pieprz do smaku.",
        "Na patelni przygotuj grzanki, podsmażając pokrojony chleb na maśle do złotego koloru.",
        "Podawaj zupę gorącą, z grzankami na wierzchu."
      ],
      "used_skus": [
        {"client_sku_id": "WINIARY_BULION_DROBIOWY_160G", "name_pl": "Bulion drobiowy (pasta)"},
        {"client_sku_id": "WINIARY_SOS_CZOSNKOWY_BUTELKA_300ML", "name_pl": "Sos czosnkowy (butelka)"}
      ]
    }
  ]
}
```

`200 no_results`, M08.

```json
{
  "status": "no_results",
  "request_id": "d03ca1f9-4703-401f-93a4-6dde213b00a2",
  "message": "Nie znaleziono przepisów spełniających podane kryteria."
}
```

`200 no_search`, M09.

```json
{
  "status": "no_search",
  "request_id": "d03ca1f9-4703-401f-93a4-6dde213b00a3",
  "message": "Nie wyszukano przepisów. Możesz ponownie opisać posiłek i swoje wymagania. Obsługiwane są dostępne diety oraz ograniczenia bez glutenu i bez laktozy. Bez laktozy nie oznacza bez mleka ani bez nabiału. Chatbot nie obsługuje doboru przepisów dla alergii."
}
```

`502 error`, M11.

```json
{
  "status": "error",
  "request_id": "d03ca1f9-4703-401f-93a4-6dde213b00a4",
  "code": "invalid_model_response",
  "message": "Nie udało się odczytać parametrów zapytania. Doprecyzuj wymagania i spróbuj ponownie."
}
```

## Implementacja i kontrola

[`widget_api.py`](../../widget_api.py) mapuje wspólny wynik aplikacji na HTTP.
`chat_with_bot` zachowuje sygnaturę, wybór modelu i formatowanie CLI. API
współdzieli walidację kart z rendererem. Typ i obecność listy sprawdzane są
przed normalizacją. Każdy błąd unieważnia całą odpowiedź. Zwykły punkt wejścia
CLI zachowuje domyślne ustawienia klienta modelu.

Log aplikacji zawiera `request_id`, ścieżkę `guard`, `local` lub `model`
(albo brak ścieżki przy odrzuceniu wejścia), czas obsługi, stan, kod błędu
jeśli wystąpił, oraz wersję katalogu. Log pomija treść pytania, odpowiedzi
i sekrety. Wersję katalogu identyfikuje SHA-256 katalogu załadowanego do
pamięci przez serwer.

W [M01–M12](../001-mvp-stabilization/final-evaluation-cases.md) sprawdzamy
`200 recommendations` dla M01–M07, `200 no_results` dla M08,
`200 no_search` dla M09, `503 error` dla M10, `502 error` dla M11 i
`500 invalid_recommendation_payload` dla M12. W osobnych próbach sprawdzić
obie blokady przed interpretacją, 500 i 501 znaków, odrzucenie pola marki
lub katalogu, timeout i brak treści technicznych w odpowiedzi błędu.
