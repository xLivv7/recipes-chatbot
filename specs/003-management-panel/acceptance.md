# Kryteria akceptacji — panel zarządzania

[Specyfikacja](spec.md) · [Plan](plan.md) · [Zadania](tasks.md) · [Weryfikacja](verification.md)

| ID | Warunek zaliczenia | Wymaganie |
| --- | --- | --- |
| ACC-003-01 | Lokalna strona startowa otwiera panel. Pod `/demo/winiary` można otworzyć przykładową witrynę marki i wysłać pytanie w działającym czacie. | ADM-01 |
| ACC-003-02 | Wyszukiwanie podpowiada koncept po nazwie. Poprawne SKU na 100 g i 100 ml zapisują się pod właściwą marką z automatycznymi unikalnymi kodami. Brak wymaganego konceptu lub podstawy blokuje zapis i wskazuje pole do poprawy. Edycja pojedynczego pola zachowuje kod SKU i pozostałe dane. | ADM-02 |
| ACC-003-03 | Podgląd i zapis zachowują kolejność składników, jednostki i kroki. Można zapisać pozycję wyłącznie w ml z odpowiednią podstawą na 100 ml. Dla niezgodnej jednostki lub brakującego konceptu cała receptura zostaje odrzucona. | ADM-03 |
| ACC-003-04 | Zapis tworzy kopię stanu roboczego i nie zmienia odpowiedzi czatu. Po publikacji dobrane wcześniej pytanie zwraca kartę nowego przepisu z zapisanymi danymi. Cofnięcie zapisu przywraca dane robocze, a cofnięcie publikacji przywraca odpowiedzi z wcześniejszego katalogu. Restart zachowuje aktywną wersję, a błąd publikacji pozostawia dotychczasową aktywną wersję. | ADM-04 |
| ACC-003-05 | Niezapisany motyw działa w podglądzie. Zapisany motyw jest widoczny na stronie demonstracyjnej po jej ponownym otwarciu. Niedozwolona wartość wywołuje komunikat, a szerokość okna pozostaje dostosowana do telefonu. | ADM-05 |
| ACC-003-06 | Z listy można edytować przepis oraz usunąć przepis lub produkt po potwierdzeniu. Sama edycja zachowuje identyfikator i pozostałe dane. Usunięcie można cofnąć, a czat widzi edycję lub usunięcie po publikacji. Próba usunięcia produktu używanego przez regułę kończy się komunikatem bez zmiany katalogu i historii. | ADM-06 |
| ACC-003-07 | Winiary zachowuje wcześniejsze odpowiedzi i historię po migracji. Dwa widgety pokazują różne publikacje, produkty i motywy. Panel odrzuca odczyt, edycję, usunięcie oraz podgląd przepisu innej marki po identyfikatorze. Publikacja i oba rodzaje cofania dotyczą tylko wybranej marki, a kopiowanie robocze nie nadpisuje wspólnego słownika. PostgreSQL blokuje regułę wskazującą SKU innej marki. | ADM-07 |
| ACC-003-08 | Operator po zalogowaniu tworzy przestrzeń, zaprasza pierwszego administratora, otwiera zapisaną witrynę i historię wskazanej marki. Administrator widzi tylko przypisane marki i zarządza dostępem zespołu. Próby odczytu i zapisu bez sesji lub w obcej marce są odrzucane, również przy ręcznej zmianie adresu. Cofnięcie członkostwa blokuje kolejne żądania w istniejącej sesji. Zaproszenie działa jednokrotnie, a wylogowanie unieważnia sesję. Publiczne strony i aktywne widgety są dostępne bez konta. | ADM-08 |
| ACC-003-09 | Dwie witryny pod odrębnymi adresami osadzają dymek z trzeciego adresu. Każdy widget pokazuje zapisany motyw swojej marki i oddaje odpowiedź z jej opublikowanego katalogu. W obu kierunkach konto administratora jednej marki otrzymuje odmowę odczytu i zapisu danych panelu drugiej marki. | ADM-09 |
| ACC-003-10 | Administrator widzi zakładkę osadzenia i kod z adresem aplikacji oraz slugiem bieżącej marki. Przycisk kopiuje kod, a gdy schowek jest niedostępny, zaznacza kod do ręcznego skopiowania. Operator ma dostęp do podglądu, a zakładkę osadzenia udostępnia się administratorowi marki. Panel z adresem lokalnym pokazuje informację o wymogu publicznego adresu HTTPS. Kod skopiowany z paneli obu marek uruchamia właściwe widgety na osobno serwowanej witrynie. | ADM-10 |

Próby zapisu wykonujemy na kopii katalogu. Wyniki etapu utrwalamy po
przejściu ścieżki panel–PostgreSQL–widget.

## Planowane rozszerzenia osadzania

| ID | Warunek zaliczenia | Wymaganie |
| --- | --- | --- |
| ACC-003-11 | Aktywny widget działa na zatwierdzonej witrynie. Przeglądarka blokuje osadzenie na obcej witrynie także przy użyciu bezpośredniego adresu wewnętrznej ramki i skrótów widgetu. Gdy operator wyłączy dostęp lub upłynie termin ważności, kolejne zapytanie kończy się przed wywołaniem modelu, także z już otwartej ramki. Konfiguracja jednej marki jest odrębna od ustawień drugiej. | ADM-11 |
| ACC-003-12 | Administrator bez ustawionego adresu widzi pole i instrukcję zapisu. Po zapisie poprawnego adresu przycisk otwiera go w nowej karcie, a panel marki wyświetla zakładkę bez ramki demonstratora. Panel odrzuca błędny adres z zachowaniem poprzedniej wartości i blokuje edycję adresu obcej marki. Zatwierdzanie witryn do osadzania wymaga osobnej operacji operatora. | ADM-12 |
| ACC-003-13 | Zakładka pokazuje kroki instalacji w CMS-ie lub szablonie strony i oznaczony przykład kodu dla bieżącej marki. Adres skryptu jest przykładowym publicznym adresem HTTPS. W kodzie nie pojawia się `localhost` ani `127.0.0.1`. Widok jest pozbawiony komunikatu o próbach lokalnych. | ADM-13 |
