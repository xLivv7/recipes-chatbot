# Kryteria akceptacji — lokalna demonstracja widgetu

Kryteria dotyczą demonstracji na `localhost` i kopii katalogu Winiary.
Format żądania, pola odpowiedzi i błędy definiuje [kontrakt HTTP](http-contract.md).
Wyniki zapisujemy w [verification.md](verification.md).

| ID | Warunek zaliczenia | Powiązanie |
| --- | --- | --- |
| ACC-002-01 | Na komputerze i telefonie czat jest początkowo schowany. Dymek otwiera okno na tej samej stronie, a wysłane pytania i odpowiedzi pojawiają się w nim jako kolejne wiadomości. Na komputerze cały przepływ da się przejść klawiaturą. Escape zamyka czat i przywraca fokus przyciskowi, który go otworzył. Puste i podwójne wysłanie w trakcie oczekiwania nie generują dodatkowego żądania. | WID-01 |
| ACC-002-02 | Widget pokazuje pozycje w kolejności zwróconej przez API, z jednostkami składników, porcjami, makro na porcję i przypisaniami SKU, gdy występują. | WID-02 |
| ACC-002-03 | Widget wyświetla odrębne komunikaty dla pustego wyniku, braku wyszukiwania i błędów. Przy przekroczeniu czasu wyświetla komunikat do 20 s. Błędy nie ujawniają szczegółów wyjątku ani częściowych rekomendacji. | WID-03 |
| ACC-002-04 | Serwer używa katalogu Winiary. Dodatkowe pole marki lub katalogu w żądaniu zostaje odrzucone bez uruchamiania interpretacji. W zasobach widgetu i odpowiedziach API brak sekretów, danych połączenia z bazą, promptu systemowego i wewnętrznego śladu wykonania. Treść wyświetla się bez wykonywania kodu z danych wejściowych lub katalogu. | WID-02, WID-04 |
| ACC-002-05 | Pytanie przekraczające limit rozmiaru jest odrzucone przed uruchomieniem interpretacji. Widget wyświetla komunikat i pozwala poprawić pytanie. | WID-05 |
| ACC-002-06 | Dla prób syntetycznych można po identyfikatorze żądania odczytać wynik, czas, ścieżkę oraz powiązać je z wersją katalogu. W logach aplikacji brak kontrolnych treści pytań, odpowiedzi i sekretów. | WID-06 |
| ACC-002-07 | Operator identyfikuje wersję uruchomionej aplikacji, modelu i katalogu oraz sprawdza, czy reszta strony działa po wyłączeniu widgetu. | WID-07 |
