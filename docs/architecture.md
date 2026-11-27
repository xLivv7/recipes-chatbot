# Aktualna architektura prototypu

To opis istniejącego kodu. Oczekiwane zachowanie i zatwierdzone zmiany
opisuje [specyfikacja](../specs/001-mvp-stabilization/spec.md), a stan
implementacji [zadania](../specs/001-mvp-stabilization/tasks.md).

## Przepływ

Domyślny tryb `local_first` działa po T031:

1. `main.chat_with_bot` sprawdza lokalne reguły alergii i wykluczeń.
2. Dla prośby w całości rozpoznanej lokalnie aplikacja przygotowuje argumenty
   lub wykrywa sprzeczność i kończy bez wyszukania.
3. Dla pozostałych próśb GPT-6 Sol otrzymuje zapytanie, prompt V0 i schemat
   `get_recommendations` z `reasoning_effort="none"`. Aplikacja wymaga
   pojedynczego znanego wywołania. Limit odpowiedzi modelu wynosi 384 tokeny.
   Obie ścieżki stosują ten sam walidator argumentów.
   [Weryfikacja T002-00](reports/t002-00_sol_routing_2026-11-25.md).
4. Backend filtruje przepisy, wybiera SKU, liczy makro i porządkuje wyniki.
5. Normalizacja przygotowuje payload, a lokalny renderer tworzy odpowiedź.

Brak wywołania w ścieżce modelowej daje stały komunikat. Tekst modelu
pozostaje niewykonywalny. Tryb `legacy` służy do odtwarzania wcześniejszych
pomiarów ścieżki V0. [Kontrakt T031](../specs/001-mvp-stabilization/routing-local.md).

Lokalne API w `widget_api.py` korzysta z tego samego rozstrzygnięcia co CLI.
Zwraca dane kart po wspólnej walidacji payloadu. Starlette obsługuje żądania
HTTP, a Uvicorn uruchamia serwer na adresie lokalnym. Limit 18 s obejmuje
całe żądanie API. Punkt wejścia CLI nadal używa własnego timeoutu modelu.
[Kontrakt HTTP](../specs/002-widget-pilot/http-contract.md).

Adres `/` przekierowuje do lokalnego panelu pod `/admin`. Listy produktów
i przepisów czytają dane robocze z PostgreSQL. Podgląd nowego przepisu
waliduje dane i pokazuje składniki oraz kroki. Zapis produktu lub przepisu
tworzy kopię katalogu w `catalog_versions` w tej samej transakcji. Zapis SKU
utrwala też podstawę i postać w `sku_nutrition`.
Zakładka podglądu osadza stronę `/demo/winiary`.
Pływający dymek otwiera okno z widokiem `/widget` w `iframe`. Wewnątrz okna można
przewijać wiadomości i karty przepisów, a pole wiadomości jest stale
dostępne. Widget wyświetla dane jako tekst i wysyła do API pojedyncze
pytania. [Panel](../web/admin.html) · [Strona demonstracyjna](../web/index.html)
· [Widok widgetu](../web/widget.html).

Po T026 istnieje wewnętrzny kandydat `facts_v1`, wybierany jawnie przez
argument `interpretation_mode` funkcji `chat_with_bot`. Nie jest domyślnym
trybem interfejsu. Zachowuje ten sam preflight i końcowy przepływ backendu:

1. Model otrzymuje instrukcje IR1 i ścisły schemat faktów, z wymuszonym
   pojedynczym `submit_recipe_interpretation`. Narzędzie nie ma katalogu.
2. Adapter sprawdza metadane odpowiedzi i call, a walidator cały pakiet
   faktów, typy i dosłowne źródła w bieżącym zapytaniu.
3. Czysty kompilator stosuje lokalne reguły, konflikty i defaulty.
   Wynik to `search` z dotychczasowymi argumentami lub `no_search`.
4. Tylko `search` przechodzi przez istniejący parser do backendu i renderera.
   `no_search` daje MSG-01. Błędna interpretacja daje MSG-06, błąd API MSG-05.

W IR brak calla jest błędem protokołu. Biznesowy brak wyszukiwania może
wystąpić po poprawnym callu interpretacyjnym. Liczniki SDK, interpretacji
i backendu są osobne; tekst modelu nie zastępuje żadnego etapu. Klient IR
ma jawny endpoint OpenAI, retry=0, timeout=30 s i limit 1024 tokenów.
W T026 sprawdzono przepływ wyłącznie na atrapach. Jakość rozpoznawania
faktów przez rzeczywisty model pozostaje do pomiaru w T027.

## Moduły

| Miejsce | Rola |
| --- | --- |
| [main.py](../main.py) | Orkiestracja zapytania, prompt i komunikaty. |
| [database.py](../core/database.py) | SQLAlchemy i połączenie PostgreSQL. |
| [recommendation_catalog.py](../core/recommendation_catalog.py) | Katalog w pamięci ładowany przy imporcie. |
| [recommendations.py](../core/recommendations.py) | Filtry, SKU, obliczenia i ranking. |
| [recommendation_preferences.py](../core/recommendation_preferences.py) | Słowniki i sprzeczności preferencji. |
| [llm_tools.py](../core/llm_tools.py) i [tool_call_validation.py](../core/tool_call_validation.py) | Schemat i lokalna walidacja narzędzia. |
| [request_safety.py](../core/request_safety.py) | Ograniczone reguły tekstowe przed modelem. |
| [local_routing.py](../core/local_routing.py) | Rozpoznanie całej prośby i przygotowanie faktów do wspólnego kompilatora. |
| [interpretation_contract.py](../core/interpretation_contract.py) | Wczytanie schematu IR-1, walidacja i budowanie żądania; bez SDK i bazy. |
| [interpretation_compiler.py](../core/interpretation_compiler.py) | Czysta kompilacja zwalidowanych faktów do istniejących argumentów. |
| [interpretation_adapter.py](../core/interpretation_adapter.py) | Granica SDK, metadane, protokół i diagnostyka; bez katalogu. |
| [IR1.txt](../core/prompts/IR1.txt) i [schemat IR-1](../specs/001-mvp-stabilization/contracts/interpretation-v1.schema.json) | Instrukcje kandydata oraz normatywny format faktów. |
| [recommendation_normalization.py](../core/recommendation_normalization.py) i [response_renderer.py](../core/response_renderer.py) | Normalizacja i kontrolowana prezentacja. |
| [validation](../core/validation) | Walidatory katalogu. |

## Dane i ograniczenia

PostgreSQL przechowuje składniki, makro, polityki, klientów, SKU, reguły
i przepisy JSONB. Pliki źródłowe i baza są poza Git; curation jest wersjonowane.
W bazie przygotowanej dla panelu czat ładuje przy starcie publikację
wskazaną w `catalog_publications`. W starszej bazie ładuje dotychczasowy
katalog demonstracyjny. [Kontrakt zapisu i publikacji](../specs/003-management-panel/catalog-contract.md).

Przykład dotyczy Winiary. `brand_name` nie izoluje katalogów klientów.
Lokalny widget należy do etapu 002. Publiczne API i pamięć rozmowy są poza
zakresem demonstracji.
Reguły tekstowe nie rozpoznają wszystkich parafraz, renderer nie potwierdza
prawdziwości danych. Ograniczenia katalogowe nie są gwarancją alergologiczną.

Walidator IR nie wykrywa każdego pominiętego wymagania ani błędnej etykiety
z poprawnie zacytowanym źródłem. Testy kompilatora potwierdzają reguły dla
dostarczonych faktów, nie jakość interpretacji modelu. Stan i dowody:
[T026](../specs/001-mvp-stabilization/verification.md#t026--implementacja-ir-1-offline-zakończona).

DEC-02/03 wdrożono w T006: brak polityki kandydata zgłasza błąd danych,
a błąd przygotowania nie jest pomijany. `RecommendationDataError` kończy
zapytanie stałym komunikatem i diagnostyką; nieoczekiwane wyjątki propagują.
Dowody: [raport T006](reports/t006_2026-11-03.md).
T030 zastąpiło czasowe pominięcie SKU obsługą objętości dla dwóch bulionów,
sosu czosnkowego i Majonezu Wegańskiego. `SKU_EXCLUDED_DIETS` określa
niezgodności produktu z konkretną dietą. [Decyzje i kontrola T030](reports/t012_sku_nutrition_basis.md).

Dowody rozdzielają [mapa](../specs/001-mvp-stabilization/verification.md)
i [raporty](reports/baseline_2026-10-22.md).
