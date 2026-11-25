# Mapa weryfikacji — pilotaż widgetu

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Zadania](tasks.md)

Stan na 25 listopada 2026 r. W T002-00 GPT-6 Luna nie spełniła ACC-09
i ACC-10 na holdoucie. GPT-6 Sol spełnił ACC-09–ACC-11, a M01–M12
odtworzyły zachowanie T038. Po przełączeniu modelu domyślnego punkt
wejścia `main.py` podał trzy rekomendacje z lokalnego PostgreSQL przy
kontrolowanej odpowiedzi modelu. M01–M12 odtworzyły pomiar Sol.
Próby widgetu pozostają zaplanowane.
[Raport Luna](../../docs/reports/t002-00_luna_routing_2026-11-25.md)
· [Raport Sol](../../docs/reports/t002-00_sol_routing_2026-11-25.md).
[Raport etapu 001](../../docs/reports/mvp_acceptance_2026-11-23.md) dokumentuje
punkt odniesienia dla backendu i katalogu.

| Kryterium | Planowana kontrola | Dowód do zapisania |
| --- | --- | --- |
| ACC-002-01 | Próba przeglądarkowa na komputerze i telefonie, klawiatura, puste i podwójne wysłanie. | Wynik każdego scenariusza i liczba żądań. |
| ACC-002-02 | Porównanie wyników backendu i widgetu na scenariuszach rekomendacji z M01–M12 oraz zatwierdzonych przypadkach prezentacji. | Oczekiwany wynik, pola i kolejność w API oraz wyświetlony rezultat. |
| ACC-002-03 | M08–M12, przypadki alergii i wykluczeń z ACC-11 etapu 001, wymuszony błąd danych i przekroczenie czasu. Sprawdzić komunikaty, liczniki wyszukiwań i powrót formularza do stanu gotowości. | Zapis stanów i liczników dla każdego przypadku. |
| ACC-002-04 | Kontrola kontraktu, przypięcia do jednego katalogu, treści wyświetlanych jako dane i zakresu odpowiedzi dostępnej przeglądarce. | Wyniki testów serwera i przeglądarki. |
| ACC-002-05 | Próby limitów i współbieżności z atrapą modelu, potem kontrolowany pomiar użycia. | Liczniki odrzuceń, wywołań i rezerw oraz zestawienie kosztu referencyjnego. |
| ACC-002-06 | Kontrola logów po próbach syntetycznych i przegląd informacji w widgetcie. | Próbka zanonimizowanych metadanych i zatwierdzona treść informacji. |
| ACC-002-07 | Odtworzenie wersji w środowisku testowym i wyłączenie widgetu. | Identyfikatory wersji i katalogu, instrukcja oraz wynik próby wyłączenia. |
| ACC-002-08 | Pomiar od wysłania do wyświetlenia, osobno dla ścieżki lokalnej i modelowej. | p95, liczebność, awarie, przekroczenia czasu i opis profilu ruchu. |
