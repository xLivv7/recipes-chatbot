# Specyfikacja — panel zarządzania

Wersja 0.2 · kontrakt katalogu zatwierdzony w T003-02

[Kryteria](acceptance.md) · [Plan](plan.md) · [Zadania](tasks.md) · [Weryfikacja](verification.md) · [Kontrakt katalogu](catalog-contract.md)

## Cel

Autorka może zarządzać katalogiem i wyglądem widgetu z jednego panelu. Panel
jest stroną startową lokalnego demonstratora. Przykładowe strony
kulinarne działają pod `/demo/winiary` i `/demo/knorr`. Zakładka
**Witryna klienta** otwiera adres zapisany w panelu marki.

## Zakres lokalny

| ID | Wymaganie | Przykład |
| --- | --- | --- |
| ADM-01 | Panel działa na `localhost` dla demonstracyjnego Winiary. Udostępnia zakładki **Przepisy**, **Produkty** i **Wygląd widgetu**. Przykładowa witryna kulinarna jest dostępna pod `/demo/winiary`. | Po wejściu widać listę przepisów i przycisk **Dodaj przepis**. |
| ADM-02 | Autorka dodaje i edytuje produkty marki z wartościami na 100 g lub 100 ml. Panel podpowiada koncept na podstawie nazwy. Serwer nadaje kod przy dodaniu i zachowuje go przy edycji. | Po wpisaniu „czosnkowy” panel podpowiada sos czosnkowy. W zapisanym produkcie można poprawić jedną wartość bez zmiany pozostałych pól. |
| ADM-03 | Autorka może dodać i podejrzeć przepis z kategorią, czasem, porcjami, składnikami w g lub ml i kolejnymi krokami. Backend weryfikuje, czy istnieje zgodny wariant odżywczy dla podanej ilości. | Pozycję z 15 ml sosu można zapisać, gdy właściwy produkt ma dane na 100 ml. |
| ADM-04 | Zapis zachowuje stan sprzed zmiany i aktualizuje katalog roboczy. Czat korzysta z opublikowanej wersji. Zakładka **Historia katalogu** pokazuje aktywną wersję oraz pozwala publikować i osobno cofnąć zapis i publikację. | Nowy przepis widać od razu w panelu, a czat uwzględnia go po publikacji. |
| ADM-05 | Autorka ustawia kolor główny i tło, czcionkę z listy, rozmiar tekstu i szerokość okna na komputerze. Podgląd pokazuje dymek i okno czatu, a po zapisie widget używa tych ustawień. | Zmiana koloru jest widoczna w podglądzie przed zapisem i po ponownym otwarciu strony po zapisie. |
| ADM-06 | Listy przepisów i produktów udostępniają edycję i usuwanie. Edycja zachowuje kod wpisu. Serwer blokuje usunięcie SKU wskazanego przez regułę doboru. Edycję i usunięcie danych roboczych można cofnąć w historii. | Zmianę nazwy przepisu widać w czacie po publikacji. Usunięty roboczy produkt można odzyskać z kopii sprzed zapisu. |
| ADM-07 | Winiary i Knorr mają odrębne przepisy, produkty, reguły doboru, motywy, historię i publikacje. Koncepty i ich bazowe dane są współdzielone. Serwer uzyskuje kontekst panelu z uprawnień do marki, a kontekst widgetu z jego publicznego adresu. Demonstrator lokalny może wybrać markę z konfiguracji. | To samo pytanie zwraca właściwy przepis, produkt i wygląd dla każdej z marek. |
| ADM-08 | Panel logowania jest wspólny. Administrator marki zarządza katalogiem, motywem i członkami zespołu przypisanych marek. Operator SaaS tworzy przestrzenie, zaprasza pierwszego administratora i może otworzyć zapisaną witrynę marki. Obie role mają dostęp do historii wybranej marki zgodnie ze swoimi uprawnieniami. Serwer sprawdza sesję i uprawnienia przed każdym odczytem i zapisem panelu. | Administrator Winiary dostaje odmowę przy próbie odczytu lub zapisu zmian w katalogu Knorr. |
| ADM-09 | Witryna może osadzić dymek i okno czatu z osobnego adresu aplikacji. Skrypt osadzania wskazuje markę, której motyw i opublikowany katalog są używane. Uprawnienia panelu nadal wynikają z członkostwa. | Dwie osobno serwowane witryny wysyłają to samo pytanie do swoich widgetów i otrzymują odpowiedzi ze swoich katalogów. |
| ADM-10 | W zakładce **Osadzenie widgetu** administrator marki widzi gotowy kod HTML dla bieżącej marki, może go skopiować i otrzymuje instrukcję wklejenia na stronie. Panel informuje, kiedy kod korzysta z adresu do prób lokalnych. | Administrator Knorr kopiuje skrypt z `data-brand="knorr"` i wkleja go w edytorze swojej witryny. |

Zarządzanie konceptami składników i rozbudowana edycja reguł SKU mogą być
przedmiotem osobnego rozszerzenia. Reguły zapisu i publikacji uzupełniają
[dotychczasowy kontrakt danych](../../docs/reference/data-contract/README.md).
[Zatwierdzony kontrakt katalogu](catalog-contract.md)

### Motyw widgetu Winiary

| Ustawienie | Dopuszczalne wartości | Domyślna wartość |
| --- | --- | --- |
| Kolor główny dymka, nagłówka i przycisku wysłania | Kolor w formacie `#RRGGBB` | `#992833` |
| Tło czatu | Kolor w formacie `#RRGGBB` | `#FFFEFA` |
| Czcionka | Systemowa, Arial, Georgia | Systemowa |
| Bazowy rozmiar tekstu | Pełne piksele od 14 do 20 | 16 px |
| Szerokość okna na komputerze | Pełne piksele od 320 do 560 | 432 px |

Podgląd używa tego samego okna czatu i wyglądu dymka co strona
demonstracyjna. Dobiera jasny lub ciemny tekst do wybranych kolorów.
Na telefonie okno dopasowuje się do szerokości ekranu. **Ustaw domyślne**
zmienia wartości w edytorze. **Zapisz motyw** utrwala je dla Winiary
w PostgreSQL i udostępnia stronie demonstracyjnej. Motyw ma własny
zapis, niezależny od publikacji produktów i przepisów.

`GET /api/widget/theme` zwraca wyłącznie motyw. Panel korzysta
z `GET /api/admin/widget-theme` oraz zapisuje komplet ustawień przez
`PUT /api/admin/widget-theme`. Serwer przypisuje markę, sprawdza wszystkie
pola i zwraca `422` z komunikatami przy błędnych wartościach.

## Docelowy SaaS

Jedna hostowana aplikacja udostępnia wspólny panel. Administrator marki
zarządza katalogiem, motywem i dostępem swojego zespołu. Operator SaaS
zakłada przestrzenie marek, zaprasza pierwszych administratorów i otwiera
zapisaną witrynę wybranej marki. Obie role mogą zarządzać historią katalogu
w granicach dostępu do danej marki. Serwer sprawdza członkostwo
i uprawnienia przy każdym odczycie i zapisie. Publiczny widget korzysta z opublikowanego katalogu
i motywu przypisanej marki. Drugą marką demonstracyjną jest Knorr.
Jej katalog zawiera przykładowe dane do weryfikacji izolacji.
Zakres wdrożenia produkcyjnego i jego termin pozostają do ustalenia.

Logowanie działa pod `/panel-admina`, a przestrzeń marki pod
`/panel-admina/{slug}`. Zaproszenia są jednorazowe i ważne przez 24
godziny. Osoba zapraszająca przekazuje link samodzielnie. Istniejące
konto może uzyskać dostęp do kilku marek po potwierdzeniu hasła przy
przyjmowaniu kolejnego zaproszenia. Role operatora i administratora
korzystają z osobnych kont.

### Planowane rozszerzenia osadzania

| ID | Wymaganie |
| --- | --- |
| ADM-11 | Operator aktywuje widget danej marki i zatwierdza witryny, które mogą go osadzić. Serwer egzekwuje aktywację i ewentualny termin ważności także w API rekomendacji. Przeglądarka ogranicza osadzenie ramek do zatwierdzonych adresów przez CSP. |
| ADM-12 | Administrator marki zapisuje adres własnej witryny do podglądu. Panel otwiera zapisany adres w nowej karcie. Administrator i operator mogą otworzyć witrynę w granicach swoich uprawnień. |
| ADM-13 | Zakładka **Osadzenie widgetu** pokazuje przykład instalacji po udostępnieniu SaaS. Instrukcja prowadzi od skopiowania przykładowego kodu z adresem HTTPS usługi do wklejenia go na stronie klienta i opublikowania zmiany. |
