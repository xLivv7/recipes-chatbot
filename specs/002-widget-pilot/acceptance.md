# Kryteria akceptacji — lokalna demonstracja widgetu

Kryteria dotyczą demonstracji na `localhost` i kopii katalogu Winiary.
Format żądania, pola odpowiedzi i błędy definiuje [kontrakt HTTP](http-contract.md).
Wyniki zapisujemy w [verification.md](verification.md).

| ID | Warunek zaliczenia | Powiązanie |
| --- | --- | --- |
| ACC-002-01 | Na komputerze i telefonie czat jest początkowo schowany. Dymek otwiera okno na tej samej stronie, a wysłane pytania i odpowiedzi pojawiają się w nim jako kolejne wiadomości. Na komputerze cały przepływ da się przejść klawiaturą. Escape zamyka czat i przywraca fokus przyciskowi, który go otworzył. Puste i podwójne wysłanie w trakcie oczekiwania nie generują dodatkowego żądania. | WID-01 |
| ACC-002-02 | Scenariusze rekomendacji pokazują zgodne pozycje w oczekiwanej kolejności, z jednostkami składników, porcjami, makro na porcję i poprawnymi przypisaniami SKU. Ocenę oprzeć na odpowiedzi backendu oraz zapisanych oczekiwaniach scenariusza. Uwzględnić przypadek z SKU i bez SKU. | WID-02, WID-08 |
| ACC-002-03 | Pusty wynik, brak wyszukiwania, niedostępność modelu, niepoprawna odpowiedź modelu, niespójne dane i przekroczenie czasu mają zrozumiałe komunikaty. W wymuszonej próbie przekroczenia czasu komunikat pojawia się do 20 s. Nie pojawiają się częściowe rekomendacje po błędzie ani szczegóły wyjątku. W oznaczonych przypadkach alergii i wykluczeń potwierdzono brak wyszukiwania. | WID-03, WID-08 |
| ACC-002-04 | Serwer używa katalogu Winiary. Dodatkowe pole marki lub katalogu w żądaniu zostaje odrzucone bez uruchamiania interpretacji. W zasobach widgetu i odpowiedziach API brak sekretów, danych połączenia z bazą, promptu systemowego i wewnętrznego śladu wykonania. Treść wyświetla się bez wykonywania kodu z danych wejściowych lub katalogu. | WID-02, WID-04 |
| ACC-002-05 | Pytanie przekraczające limit rozmiaru jest odrzucone przed uruchomieniem interpretacji. Widget wyświetla komunikat i pozwala poprawić pytanie. | WID-05 |
| ACC-002-06 | Dla prób syntetycznych można po identyfikatorze żądania odczytać wynik, czas, ścieżkę oraz powiązać je z wersją katalogu. W logach aplikacji brak kontrolnych treści pytań, odpowiedzi i sekretów. | WID-06 |
| ACC-002-07 | Operator na środowisku testowym odtwarza ustaloną wersję, rozpoznaje wersję katalogu i wykonuje próbę wyłączenia widgetu bez wpływu na resztę strony. | WID-07 |
| ACC-002-08 | Pomiar wydajności odłożony do T002-06. Uzgodnione progi p95 wynoszą 3 s dla ścieżki lokalnej i 15 s dla modelowej. Liczebność próby, profil ruchu i dopuszczalny odsetek awarii wymagają uzgodnienia przed pomiarem. | T002-06 |

## Scenariusze demonstracji

Wykorzystać [M01–M12](../001-mvp-stabilization/final-evaluation-cases.md)
oraz [dodatkowe próby przeglądarkowe](plan.md#lokalna-demonstracja-widgetu).
Zachowanie od wysłania pytania po wyświetlenie odpowiedzi sprawdzamy
na rzeczywistej kopii katalogu, z kontrolowanymi odpowiedziami i awariami
modelu. W raporcie podać wersję kodu, katalogu, modelu i środowiska.
