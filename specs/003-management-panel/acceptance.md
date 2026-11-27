# Kryteria akceptacji — panel zarządzania

[Specyfikacja](spec.md) · [Plan](plan.md) · [Zadania](tasks.md) · [Weryfikacja](verification.md)

| ID | Warunek zaliczenia | Wymaganie |
| --- | --- | --- |
| ACC-003-01 | Lokalna strona startowa otwiera panel. Z zakładki podglądu można przejść do przykładowej witryny marki i wysłać pytanie w działającym czacie. | ADM-01 |
| ACC-003-02 | Poprawny SKU zapisuje się pod właściwą marką i jest widoczny na liście po ponownym wejściu. Nieistniejący koncept i niepoprawna podstawa danych odżywczych blokują zapis z komunikatem przy polu. | ADM-02 |
| ACC-003-03 | Panel pokazuje podgląd poprawnego przepisu, a zapis zachowuje kolejność składników, jednostki i kroki. Brakujący koncept i niepoprawna ilość blokują zapis całej receptury. | ADM-03 |
| ACC-003-04 | Po zapisaniu testowego przepisu i odświeżeniu katalogu dobrane z góry pytanie zwraca jego kartę. Nazwa, porcje, jednostki i kroki odpowiadają temu, co zapisano w panelu. | ADM-04 |
| ACC-003-05 | Niezapisany motyw działa w podglądzie. Zapisany motyw jest widoczny na stronie demonstracyjnej po jej ponownym otwarciu. Niedozwolona wartość wywołuje komunikat, a szerokość okna pozostaje dostosowana do telefonu. | ADM-05 |

Próby zapisu wykonujemy na kopii katalogu. Wyniki etapu utrwalamy po
przejściu ścieżki panel–PostgreSQL–widget.
