# Specyfikacja — pilotaż widgetu na stronie demonstracyjnej

Wersja 0.3 · 25 listopada 2026 r. · Część ustaleń w [T002-01](tasks.md) pozostaje otwarta.

[Kryteria](acceptance.md) · [Plan](plan.md) · [Zadania](tasks.md) · [Weryfikacja](verification.md)

## Cel i zakres

Pilotaż ma sprawdzić, czy osoba odwiedzająca własną stronę demonstracyjną
projektu może samodzielnie zapytać po polsku o posiłek i skorzystać
z odpowiedzi asystenta bez opuszczania strony. Próba obejmuje jedną stronę,
jeden katalog Winiary i uzgodnioną grupę testerów. Winiary występuje w pracy
jako marka demonstracyjna. Integracja ze stroną klienta wymagałaby osobnego
uzgodnienia i dostępu do jego środowiska.

Punktem odniesienia jest przyjęty demonstrator `fb715e0` z katalogiem
udokumentowanym w [raporcie 001](../../docs/reports/mvp_acceptance_2026-11-23.md).
Konfiguracja odniesienia MVP obejmuje `local_first`, GPT-4.1 i kontrakt V0.
Dla pilotażu wybrano GPT-6 Sol z `reasoning_effort="none"` na podstawie
[T002-00](../../docs/reports/t002-00_sol_routing_2026-11-25.md). Reguły
rekomendacji, dobór SKU, obliczanie makro oraz granice diet i wykluczeń
wynikają ze [specyfikacji 001](../001-mvp-stabilization/spec.md).

Poza etapem 002 pozostają publiczna premiera, samoobsługowe wdrażanie innych
marek, konta i rozliczenia SaaS, pamięć rozmowy, nowe diety oraz implementacja
[wielu celów żywieniowych T020](../001-mvp-stabilization/nutrition-goals.md).

## Wymagania

| ID | Wymaganie |
| --- | --- |
| WID-01 | Użytkownik otwiera widget na stronie testowej, wpisuje samodzielne pytanie po polsku i widzi odpowiedź na tej samej stronie. Formularz działa na telefonie i z klawiatury oraz informuje, że każde pytanie jest samodzielne. Puste pytanie nie uruchamia przetwarzania, a widget pokazuje oczekiwanie i blokuje ponowne wysłanie w trakcie żądania. |
| WID-02 | Wynik prezentuje nazwy przepisów, czas, porcje, wartości odżywcze na porcję, składniki z ilościami i jednostkami, kroki oraz przypisane produkty marki, jeśli zostały użyte. Kolejność i dane pochodzą z backendu przyjętego w etapie 001. |
| WID-03 | Widget rozróżnia rekomendacje, brak wyników po wyszukiwaniu, prośbę bez wyszukiwania i awarię. Zachowuje komunikaty o granicach diet i alergii. Po błędzie lub przekroczeniu limitu czasu odblokowuje formularz i pozwala ponowić pytanie ręcznie. |
| WID-04 | Serwer wybiera jedyną markę i katalog z konfiguracji wdrożenia. Przeglądarka przesyła jedno pytanie. Dostęp do PostgreSQL i OpenAI odbywa się na serwerze. Publiczna odpowiedź zawiera dane potrzebne do prezentacji i komunikat po polsku. |
| WID-05 | Serwer ogranicza rozmiar wejścia, tempo i liczbę równoległych żądań oraz wymusza uzgodniony budżet użycia modelu. Blokada limitu działa przed płatnym wywołaniem, także przy równoległych żądaniach. Widget wyświetla komunikat o czasowej niedostępności po wyczerpaniu limitu. |
| WID-06 | Diagnostyka umożliwia powiązanie wyniku z czasem żądania, ścieżką lokalną lub modelową, liczbą wywołań modelu, zużyciem i wersją katalogu. Domyślnie logi aplikacji nie utrwalają treści pytań i odpowiedzi ani sekretów. Przed próbą tester otrzymuje uzgodnioną informację o przetwarzaniu pytań kierowanych do modelu. |
| WID-07 | Operator może uruchomić i wyłączyć widget na stronie testowej. Potrafi wskazać wersję aplikacji, konfigurację modelu i katalogu oraz wrócić do stanu strony sprzed włączenia widgetu. |
| WID-08 | Przed decyzją o dalszym wdrożeniu zespół sprawdza przepływ od przeglądarki do odpowiedzi, jakość prezentacji, czasy po obu ścieżkach i użycie modelu. Kryteria i scenariusze uzgadnia przed pomiarem. |

## Przykłady zachowania

| Co robi użytkownik | Co pokazuje widget |
| --- | --- |
| Pyta o wegańską kolację do 30 minut. | Po sprawdzeniu katalogu pokazuje zgodne przepisy albo komunikat o braku zgodnych pozycji. |
| Prosi o posiłek odpowiedni przy alergii. | Dla prośby rozpoznanej przez reguły etapu 001 pokazuje komunikat o granicy obsługi. Wyszukiwanie przepisu się nie odbywa. |
| Wysyła kolejne pytanie „a teraz bez ryby”. | Widać informację, że każde pytanie jest samodzielne. Serwer otrzymuje tylko tę wypowiedź i stosuje reguły etapu 001. |
| Podczas pytania dostawca modelu jest niedostępny. | Krótki komunikat o problemie i możliwość ponowienia pytania przez użytkownika. |

## Ustalenia przed implementacją

W [T002-01](tasks.md) wybrać środowisko i sposób udostępnienia własnej strony,
grupę testerów oraz osoby odpowiedzialne za dane i wyłączenie pilotażu. Zapisać
informację dla testerów, zakres i okres przechowywania diagnostyki, limity
ruchu i budżet. Uzgodnić pozostałe parametry i oczekiwane wyniki scenariuszy
z [acceptance.md](acceptance.md).
Wyniki 001 stanowią punkt odniesienia dla zachowania backendu. Wyniki widgetu
powstaną w próbach etapu 002.
