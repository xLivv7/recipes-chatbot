# Plan — pilotaż widgetu na stronie demonstracyjnej

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Zadania](tasks.md)

## Pomiar następcy GPT-4.1

T002-00 poprzedza prace nad widgetem. Powtarzamy część application T037
z `local_first`, V0, tymi samymi etykietami i schematem `get_recommendations`.
Obejmuje 76 przypadków regresji, 40 przypadków z użytego wcześniej holdoutu
v2 i `pilot_10`, każdy w trzech rundach. Zachowane wyniki GPT-4.1 stanowią
porównanie. Wnioski dotyczą badanego zestawu i konfiguracji, w tym
osobno podzbioru pytań, które rzeczywiście trafiają do modelu.

Kandydaci `gpt-6-luna` i `gpt-6-sol` używają `reasoning_effort="none"`
w Chat Completions. Zachowujemy pozostałe ustawienia z T037, w tym limit
384 tokenów i temperaturę 0,1.
Na regresji i holdoucie osobno obowiązują ACC-09–ACC-11 z etapu 001.
`pilot_10` ma przejść 3/3. Po pozytywnym wyniku powtarzamy M01–M12
z rzeczywistym katalogiem i oceną ACC-12 oraz ACC-14. Dopiero wtedy
przełączamy zwykłe uruchomienie i wykonujemy regresję konfiguracji.
[Wyniki GPT-4.1](../../docs/reports/mvp_acceptance_2026-11-23.md)
· [Kryteria etapu 001](../001-mvp-stabilization/acceptance.md)
· [Parametry Luna](https://developers.openai.com/api/docs/models/gpt-6-luna)
· [Parametry Sol](https://developers.openai.com/api/docs/models/gpt-6-sol).

## Podejście

1. **Uzgodnienie pilotażu.** Wybrać sposób udostępnienia własnej strony,
   ustalić termin, pozostałe progi, budżet i dane diagnostyczne. Wskazać
   osobę podejmującą decyzję o dopuszczeniu testerów i wyłączeniu widgetu.
2. **Kontrakt serwerowy.** Zdefiniować wejście z pytaniem, publiczne stany
   odpowiedzi i pola prezentacji. `chat_with_bot` zwraca dziś tekst, więc
   sposób rozpoznania wyniku oprzeć na przebiegu aplikacji, bez analizowania
   gotowego Markdown. Wykorzystać istniejącą walidację, backend i dane
   renderera. Zachować ścieżkę CLI jako punkt odniesienia regresji.
3. **Integracja.** Podłączyć API HTTP do widgetu na stronie testowej.
   Ustawić serwerową konfigurację jednego katalogu, walidację żądań,
   limity czasu, ruchu i kosztu oraz diagnostykę. Dobór frameworka i hosting
   zależą od sposobu osadzenia i środowiska ustalonego w kroku 1.
4. **Sprawdzenie integracji.** Uruchomić próby offline z PostgreSQL oraz
   kontrolowanymi odpowiedziami i awariami modelu. Sprawdzić zachowanie
   przeglądarki, dostępność klawiaturą, poprawność limitów i wyłączenie widgetu.
5. **Próba w środowisku docelowym pilotażu.** Na kontrolowanym ruchu zmierzyć
   przebieg, jakość, czas, awarie i użycie modelu. Zapisać wyniki oraz decyzję
   o dopuszczeniu uzgodnionej grupy testerów wraz z ewentualnymi warunkami.

## Zależności

- [Raport 001](../../docs/reports/mvp_acceptance_2026-11-23.md) identyfikuje
  wersję demonstratora, kopię katalogu i środowisko. Przygotować dostęp
  do kopii przed próbą odtworzenia. Każdą zmianę tych danych udokumentować.
- Bieżący loader ładuje katalog do pamięci, a parametr `brand_name` nie
  izoluje danych. Dla pilotażu to wdrożenie i jego baza mają zawierać wyłącznie
  zatwierdzony katalog jednej marki. [Architektura](../../docs/architecture.md).
- OpenAI zapowiedziało wyłączenie `gpt-4.1` oraz użytej w MVP wersji
  `gpt-4.1-2025-04-14` na 14 stycznia 2027 r. W T002-00 zweryfikowano
  GPT-6 Sol i ustawiono go jako domyślny model dla pilotażu.
  [Harmonogram OpenAI](https://developers.openai.com/api/docs/deprecations)
  · [Raport T002-00](../../docs/reports/t002-00_sol_routing_2026-11-25.md).
