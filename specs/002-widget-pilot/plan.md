# Plan — pilotaż widgetu na stronie klienta

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Zadania](tasks.md)

## Podejście

1. **Uzgodnienie pilotażu.** Ustalić stronę testową, sposób osadzenia,
   progi, budżet i dane diagnostyczne. Wskazać osobę podejmującą decyzję
   o dopuszczeniu testerów i wyłączeniu widgetu.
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
- Osadzenie na stronie klienta wymaga dostępu do strony testowej. Lokalna
  strona testowa może wcześniej potwierdzić integrację widgetu i API.
