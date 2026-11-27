# Kryteria akceptacji — panel zarządzania

[Specyfikacja](spec.md) · [Plan](plan.md) · [Zadania](tasks.md) · [Weryfikacja](verification.md)

| ID | Warunek zaliczenia | Wymaganie |
| --- | --- | --- |
| ACC-003-01 | Lokalna strona startowa otwiera panel. Z zakładki podglądu można przejść do przykładowej witryny marki i wysłać pytanie w działającym czacie. | ADM-01 |
| ACC-003-02 | Wyszukiwanie podpowiada koncept po nazwie. Poprawne SKU na 100 g i 100 ml zapisują się pod właściwą marką z automatycznymi unikalnymi kodami. Brak wymaganego konceptu lub podstawy blokuje zapis i wskazuje pole do poprawy. Edycja pojedynczego pola zachowuje kod SKU i pozostałe dane. | ADM-02 |
| ACC-003-03 | Podgląd i zapis zachowują kolejność składników, jednostki i kroki. Można zapisać pozycję wyłącznie w ml z odpowiednią podstawą na 100 ml. Dla niezgodnej jednostki lub brakującego konceptu cała receptura zostaje odrzucona. | ADM-03 |
| ACC-003-04 | Zapis tworzy kopię stanu roboczego i nie zmienia odpowiedzi czatu. Po publikacji dobrane wcześniej pytanie zwraca kartę nowego przepisu z zapisanymi danymi. Cofnięcie zapisu przywraca dane robocze, a cofnięcie publikacji przywraca odpowiedzi z wcześniejszego katalogu. Restart zachowuje aktywną wersję, a błąd publikacji pozostawia dotychczasową aktywną wersję. | ADM-04 |
| ACC-003-05 | Niezapisany motyw działa w podglądzie. Zapisany motyw jest widoczny na stronie demonstracyjnej po jej ponownym otwarciu. Niedozwolona wartość wywołuje komunikat, a szerokość okna pozostaje dostosowana do telefonu. | ADM-05 |
| ACC-003-06 | Z listy można edytować przepis oraz usunąć przepis lub produkt po potwierdzeniu. Sama edycja zachowuje identyfikator i pozostałe dane. Usunięcie można cofnąć, a czat widzi edycję lub usunięcie po publikacji. Próba usunięcia produktu używanego przez regułę kończy się komunikatem bez zmiany katalogu i historii. | ADM-06 |

Próby zapisu wykonujemy na kopii katalogu. Wyniki etapu utrwalamy po
przejściu ścieżki panel–PostgreSQL–widget.
