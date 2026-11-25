# Kryteria akceptacji — pilotaż widgetu

Progi czasu i podejście do scenariuszy zaakceptowano 25 listopada 2026 r.
Pozostałe parametry wymagają uzgodnienia w [T002-01](tasks.md). Wszystkie
kryteria dotyczą jednego środowiska. Wyniki zapisujemy w [verification.md](verification.md).

| ID | Warunek zaliczenia | Wymagania |
| --- | --- | --- |
| ACC-002-01 | Na komputerze i telefonie tester otwiera widget, wysyła pytanie i widzi odpowiedź bez opuszczania strony. Na komputerze cały przepływ da się przejść klawiaturą. Puste i podwójne wysłanie w trakcie oczekiwania nie generują dodatkowego żądania. | WID-01 |
| ACC-002-02 | Wszystkie scenariusze rekomendacji w zestawie pilotażowym pokazują zgodne pozycje w oczekiwanej kolejności, z jednostkami składników, porcjami, makro na porcję i poprawnymi przypisaniami SKU. Ocenę oprzeć na odpowiedzi backendu oraz zapisanych oczekiwaniach dla scenariusza. Uwzględnić przypadek z SKU i bez SKU. | WID-02 |
| ACC-002-03 | Pusty wynik, brak wyszukiwania, niedostępność modelu, niepoprawna odpowiedź modelu, niespójne dane i przekroczenie czasu mają zrozumiałe komunikaty. Nie pojawiają się częściowe rekomendacje po błędzie ani szczegóły wyjątku. W oznaczonych przypadkach alergii i wykluczeń potwierdzono brak wyszukiwania. | WID-03 |
| ACC-002-04 | Serwer używa katalogu Winiary. Dodatkowe pole marki lub katalogu w żądaniu zostaje odrzucone bez uruchamiania interpretacji. W zasobach widgetu i odpowiedziach API brak sekretów, danych połączenia z bazą, promptu systemowego i wewnętrznego śladu wykonania. Treść wyświetla się bez wykonywania kodu z danych wejściowych lub katalogu. | WID-02, WID-04 |
| ACC-002-05 | Próby przekroczenia uzgodnionych limitów wejścia, ruchu, współbieżności i budżetu potwierdzają odmowę przed wywołaniem modelu. Przy współbieżnych żądaniach suma użycia i rezerw mieści się w limicie próby. Raport podaje liczbę wywołań i koszt referencyjny w oknie pomiaru. | WID-05, WID-08 |
| ACC-002-06 | Dla prób syntetycznych można po identyfikatorze żądania odczytać wynik, czas, ścieżkę, użycie modelu i katalog. W logach aplikacji brak kontrolnych treści pytań, odpowiedzi i sekretów. Tester widzi uzgodnioną informację przed wysłaniem pytania. | WID-06 |
| ACC-002-07 | Operator na środowisku testowym odtwarza ustaloną wersję, rozpoznaje wersję katalogu i wykonuje próbę wyłączenia widgetu bez wpływu na resztę strony. | WID-07 |
| ACC-002-08 | p95 czasu od wysłania pytania po wyświetlenie wyniku mieści się w uzgodnionym progu dla każdej ścieżki. Zmierzono ścieżkę lokalną i modelową osobno. Odsetek nieplanowanych awarii i przekroczeń czasu mieści się w ustalonym limicie. Przekroczenie czasu kończy się komunikatem w uzgodnionym czasie. | WID-03, WID-08 |

## Parametry pomiaru do uzgodnienia

- Zaakceptowane progi to p95 do **3 s** dla ścieżki lokalnej i do **15 s**
  dla modelowej oraz komunikat do **20 s** przy przekroczeniu czasu.
  p95 liczyć osobno dla zakończonych odpowiedzi każdej ścieżki. Liczbę awarii
  i przekroczeń czasu raportować obok p95, wraz z liczebnością i profilem ruchu.
  Zatrzymanie oczekiwania w widgetcie musi być zgodne z limitami serwera
  i wykonania żądania do dostawcy.
- W T002-01 określić czas próby, liczbę testerów, minimalną liczbę pomiarów
  dla obu ścieżek, dopuszczalny odsetek awarii i przekroczeń czasu,
  maksymalny rozmiar pytania, tempo, współbieżność oraz limit liczby
  wywołań i kwotę budżetu. Koszt
  referencyjny porównać z danymi dostawcy, jeśli są dostępne dla tej próby.
- Zaakceptowane podejście do scenariuszy. Wykorzystać
  [M01–M12](../001-mvp-stabilization/final-evaluation-cases.md) do kontroli
  zgodności zachowania i dodać przypadki przeglądarkowe dla widgetu. Zamrozić
  konkretne przypadki i oczekiwane wyniki przed pomiarem. W raporcie podać
  wersję kodu, katalogu, modelu i środowiska.
