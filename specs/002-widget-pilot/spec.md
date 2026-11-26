# Specyfikacja — lokalna demonstracja widgetu

Wersja 0.5 · 26 listopada 2026 r. · Zakres lokalny uzgodniony w [T002-01](tasks.md).

[Kryteria](acceptance.md) · [Kontrakt HTTP](http-contract.md) · [Plan](plan.md) · [Zadania](tasks.md) · [Weryfikacja](verification.md)

## Cel i zakres

Lokalna demonstracja ma sprawdzić, czy użytkownik może zapytać po polsku
o posiłek i zobaczyć odpowiedź asystenta bez opuszczania strony projektu.
Próba obejmuje jedną stronę uruchamianą na `localhost` i jeden katalog
Winiary, marki demonstracyjnej w pracy. Autorka sprawdza działanie widgetu
na przygotowanych scenariuszach. Weryfikacja używa lokalnego PostgreSQL
i kontrolowanych odpowiedzi modelu.

Punktem odniesienia jest przyjęty demonstrator `fb715e0` z katalogiem
udokumentowanym w [raporcie 001](../../docs/reports/mvp_acceptance_2026-11-23.md).
Konfiguracja odniesienia MVP obejmuje `local_first`, GPT-4.1 i kontrakt V0.
Dla wersji demonstracyjnej wybrano GPT-6 Sol z `reasoning_effort="none"` na podstawie
[T002-00](../../docs/reports/t002-00_sol_routing_2026-11-25.md). Reguły
rekomendacji, dobór SKU, obliczanie makro oraz granice diet i wykluczeń
wynikają ze [specyfikacji 001](../001-mvp-stabilization/spec.md).

Na później odłożono udostępnianie strony, udział testerów i pomiary pod
obciążeniem. Poza zakresem demonstracji są też wdrażanie innych marek,
konta i rozliczenia SaaS, pamięć rozmowy, nowe diety oraz implementacja
[wielu celów żywieniowych T020](../001-mvp-stabilization/nutrition-goals.md).

## Wymagania

| ID | Wymaganie |
| --- | --- |
| WID-01 | Na stronie kulinarnej z oznaczeniem demonstratora pływający dymek otwiera okno czatu. Użytkownik widzi kolejne pytania i odpowiedzi, a pole wiadomości informuje, że każde pytanie jest samodzielne. Czat działa na telefonie i z klawiatury. Puste pytanie nie uruchamia przetwarzania, a widget pokazuje oczekiwanie i blokuje ponowne wysłanie w trakcie żądania. |
| WID-02 | Wynik prezentuje nazwy przepisów, czas, porcje, wartości odżywcze na porcję, składniki z ilościami i jednostkami, kroki oraz przypisane produkty marki, jeśli zostały użyte. Kolejność i dane pochodzą z backendu przyjętego w etapie 001. |
| WID-03 | Widget rozróżnia rekomendacje, brak wyników po wyszukiwaniu, prośbę bez wyszukiwania i awarię. Zachowuje komunikaty o granicach diet i alergii. Po błędzie lub przekroczeniu limitu czasu odblokowuje formularz i pozwala ponowić pytanie ręcznie. |
| WID-04 | Serwer wybiera jedyną markę i katalog z konfiguracji wdrożenia. Przeglądarka przesyła jedno pytanie. Dostęp do PostgreSQL i OpenAI odbywa się na serwerze. Odpowiedź API zawiera dane potrzebne do prezentacji i komunikat po polsku. |
| WID-05 | Serwer sprawdza rozmiar pytania przed interpretacją. Przekroczenie limitu określonego w kontrakcie HTTP daje zrozumiały komunikat. |
| WID-06 | Diagnostyka umożliwia powiązanie żądania ze ścieżką lokalną lub modelową, czasem, wynikiem i wersją katalogu. Logi aplikacji pomijają treść pytań, odpowiedzi i sekrety. |
| WID-07 | Operator może uruchomić i wyłączyć widget na stronie testowej. Potrafi wskazać wersję aplikacji, konfigurację modelu i katalogu oraz wrócić do stanu strony sprzed włączenia widgetu. |
| WID-08 | Przed zakończeniem demonstratora autorka sprawdza przepływ od przeglądarki do odpowiedzi na M01–M12 i próbach obsługi widgetu. Zapisywane są wyniki scenariuszy, wersja kodu i katalogu. |

## Przykłady zachowania

| Co robi użytkownik | Co pokazuje widget |
| --- | --- |
| Pyta o wegańską kolację do 30 minut. | Po sprawdzeniu katalogu pokazuje zgodne przepisy albo komunikat o braku zgodnych pozycji. |
| Prosi o posiłek odpowiedni przy alergii. | Dla prośby rozpoznanej przez reguły etapu 001 pokazuje komunikat o granicy obsługi. Wyszukiwanie przepisu się nie odbywa. |
| Wysyła kolejne pytanie „a teraz bez ryby”. | Widać informację, że każde pytanie jest samodzielne. Serwer otrzymuje tylko tę wypowiedź i stosuje reguły etapu 001. |
| Podczas pytania dostawca modelu jest niedostępny. | Krótki komunikat o problemie i możliwość ponowienia pytania przez użytkownika. |

## Ustalenia przed implementacją

Zakres i sposób lokalnego osadzenia opisuje [plan](plan.md#lokalna-demonstracja-widgetu).
[Kryteria](acceptance.md) określają zachowanie do sprawdzenia w przeglądarce.
Wyniki 001 stanowią punkt odniesienia dla backendu. Szczegóły API określa
[kontrakt HTTP](http-contract.md).
