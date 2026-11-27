# Weryfikacja — panel zarządzania

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Zadania](tasks.md)

## T003-01 — wejście do panelu i podgląd

27 listopada 2026 r. sprawdzono ACC-003-01 w sześciu próbach w Chrome.
Adres `/` przekierował do `/admin`, gdzie lista pokazała 180 przepisów
z lokalnego katalogu. Wszystkie cztery zakładki obsłużono klawiaturą.
W podglądzie pytanie o lunch zwróciło kartę R069 z ilością w mililitrach.
Sprawdzono pełny widok strony demonstracyjnej i powrót do panelu oraz
okno czatu przy szerokości 390 px. PostgreSQL był używany w trybie
tylko do odczytu, a testy nie wykonały płatnych wywołań modelu.
[Wyniki Chrome](../../dokumentacja%20pracy/T003-01_20261127/browser.json)
· [Panel](../../dokumentacja%20pracy/T003-01_20261127/panel.png)
· [Podgląd czatu](../../dokumentacja%20pracy/T003-01_20261127/podglad.png)
· [Widok mobilny](../../dokumentacja%20pracy/T003-01_20261127/podglad_telefon.png).

Pełna regresja offline przeszła **402/402**. Nowy test obejmuje przekierowanie,
trzy widoki HTML i listę przepisów dostępną do odczytu.
[Log regresji](../../dokumentacja%20pracy/T003-01_20261127/regression.log).

## T003-02 — decyzja o kontrakcie katalogu

Autorka zaakceptowała obie podstawy danych odżywczych, podpowiedzi
konceptów, automatyczne kody SKU oraz przepisy z ilościami w g lub ml.
Potwierdziła kopię stanu przed zapisem, oddzielną publikację oraz osobne
cofanie danych roboczych i publikacji. Przykłady i zasady walidacji
zapisano w [kontrakcie katalogu](catalog-contract.md). Weryfikacja działania
obejmuje późniejsze zadania T003-03–05 oraz T003-07.

## T003-03 — produkty i zapis roboczy

Na odrębnej kopii PostgreSQL `recipes_t003_03_20261127_165926` przygotowano
publikację początkową. Powtórzenie przygotowania zachowało wersję 1.
Chrome wyświetlił listę produktów, podpowiedział sos czosnkowy (`C004`)
i zapisał wartość na 100 ml z przecinkiem dziesiętnym. Formularz mieścił
się przy szerokości 390 px. Niepoprawne pola i nieistniejący koncept
zwróciły `422` bez wpisu produktu i kopii katalogu.

Dwa równoczesne zapisy utworzyły unikalne SKU i kolejne kopie stanu.
Sprawdzono podstawę 100 g, 100 ml z opakowania i 100 ml po przygotowaniu.
Przy wymuszonym błędzie PostgreSQL wycofał produkt razem z kopią sprzed
zapisu. Po trzech udanych zapisach katalog roboczy zawierał 23 produkty,
a aktywna publikacja nadal 20, także po ponownym wczytaniu przez nowy
proces. Porównanie pięciu zapytań na katalogu sprzed przygotowania i na
publikacji dało identyczne wyniki. Siedem historycznych SKU oznaczono jako
wymagające potwierdzenia podstawy. Żadne nie jest wskazywane przez reguły
doboru. Próby wykonano offline.

[Wyniki prób](../../dokumentacja%20pracy/T003-03_20261127/verification.json)
· [Lista produktów](../../dokumentacja%20pracy/T003-03_20261127/produkty.png)
· [Formularz](../../dokumentacja%20pracy/T003-03_20261127/formularz.png).

Pełna regresja na dotychczasowym katalogu tylko do odczytu przeszła
**404/404**. [Log regresji](../../dokumentacja%20pracy/T003-03_20261127/regression.log).

### Edycja produktów

W Chrome na odrębnej kopii `recipes_t003_03_edit_20261127` otwarto
formularz z danymi SKU i zmieniono tylko białko z 2,5 g na 3,7 g.
Kod produktu, inne pola i odpowiedź z aktywnego katalogu pozostały
takie same. W PostgreSQL kopia sprzed edycji zawierała 2,5 g.
Sprawdzono anulowanie formularza, odrzucenie błędnej wartości,
odrzucenie zmiany kolidującej z regułą doboru oraz edycję nazwy
historycznego produktu z nieustaloną podstawą. Przeszło 14 testów HTTP.
[Wyniki prób edycji](../../dokumentacja%20pracy/T003-03-edit_20261127/verification.json)
· [Formularz edycji](../../dokumentacja%20pracy/T003-03-edit_20261127/edycja.png).

Odtworzono też odpowiedź HTTP `404` starszego serwera bez trasy edycji.
Formularz zachował wpisane dane i podpowiedział restart serwera. Powtórny
zapis z tej samej karty powiódł się na odrębnej kopii katalogu.

## T003-04 — przepisy i podgląd

Na kopii PostgreSQL `recipes_t003_04_20261127_182819` sprawdzono kartę
zapisanego przepisu i podgląd formularza przed zapisem. Przepis `R181`
zawierał 120 ml gotowego wywaru, 20 g ketchupu i dwa kroki. Po zapisie
i przeładowaniu panelu jednostki oraz kolejność pozostały zgodne
z formularzem. Podgląd nie utworzył wpisu ani kopii katalogu. Sprawdzono
również formularz przy szerokości 390 px i podpowiedzi w zakładce produktów.

Odrzucono brakujący koncept, ilość równą zero, niewłaściwą postać bulionu
oraz wariant w ml bez możliwej reguły doboru. Dwa równoczesne zapisy
otrzymały różne identyfikatory. Przed każdym poprawnym zapisem utworzono
kopię stanu. Po ponownym uruchomieniu katalog roboczy zawierał nowe przepisy,
a czat nadal korzystał z wersji początkowej. Walidator katalogu roboczego
zgłosił zero błędów. Nie wykonano płatnych wywołań modelu.

[Wyniki prób](../../dokumentacja%20pracy/T003-04_20261127/verification.json)
· [Podgląd przepisu](../../dokumentacja%20pracy/T003-04_20261127/podglad.png).

Pełna regresja offline przeszła **408/408**.
[Log regresji](../../dokumentacja%20pracy/T003-04_20261127/regression.log).

## T003-05 — historia, publikacja i cofanie

Próby wykonano lokalnie w Chrome na kopii PostgreSQL
`recipes_t003_05_20261127_194251`. Zapytanie „Podaj jeden deser do
przygotowania w minutę” zwracało brak wyników w wersji 1, również po
zapisie roboczego przepisu `R181`. Publikacja wersji 3 udostępniła ten
przepis od kolejnego pytania. Widget podał 120 ml gotowego wywaru na
cały przepis oraz 3,6 kcal na porcję dla dwóch porcji i tabeli
6 kcal na 100 ml.

**Cofnij zapis** przywrócił roboczą wartość odżywczą produktu z kopii.
Sprawdzono także usunięcie nowego przepisu przez wybranie starszej kopii
i odzyskanie go z kopii sprzed przywrócenia. Czat nadal odpowiadał
z wersji 3. Próba opublikowania niezgodnej postaci produktu zwróciła
`422`, zachowała liczbę wpisów historii, wersję aktywną i odpowiedź
czatu. **Cofnij publikację** przełączył czat na wersję 1, a przepis
`R181` pozostał w panelu. Restart zachował wersję 1. Ponowna
publikacja i kolejny restart zachowały wersję 9 z tym samym wynikiem
co w wersji 3.

Sprawdzono historię na ekranie o szerokości 390 px, działanie wyboru
wersji i brak dostępnej wcześniejszej publikacji. Test regresji
potwierdził, że pytanie już przetwarzane używa wersji odczytanej przed
wywołaniem modelu. Przeszło **410/410** testów offline. Liczba wywołań
zewnętrznego API wyniosła zero.

[Wyniki prób](../../dokumentacja%20pracy/T003-05_20261127/verification.json)
· [Widok historii](../../dokumentacja%20pracy/T003-05_20261127/historia.png)
· [Log regresji](../../dokumentacja%20pracy/T003-05_20261127/regression.log).

## T003-06 — edytor wyglądu widgetu

Próbę wykonano w Chrome na kopii PostgreSQL
`recipes_t003_06_20261127_203905` przygotowanej ze starszej instalacji.
Zmiana pięciu ustawień od razu zaktualizowała podgląd dymka i okna
czatu. Strona demonstracyjna nadal używała zapisanego motywu.
Sprawdzono automatyczny dobór koloru tekstu na jasnym nagłówku i
ciemnym tle. Zmiana podglądu nie wysłała pytania do czatu.

Formularz oznaczył rozmiar 21 px jako błędny, a API zwróciło `422`.
Poprawny zapis przypisał motyw Winiary i zastosował go na stronie
demonstracyjnej oraz w podglądzie panelu. Motyw utrzymał się po
odświeżeniu strony i po restarcie procesu. Czat w nowym motywie zwrócił
kartę przepisu na pytanie rozpoznawane lokalnie. Porównanie stanu
PostgreSQL potwierdziło, że zapis wyglądu nie utworzył wersji katalogu
ani nie zmienił stanu przepisów i produktów.

Przy szerokości ekranu 320 i 390 px sprawdzono edytor i otwarty czat
z maksymalnym rozmiarem tekstu (20 px) i maksymalną szerokością
ustawioną dla komputera (560 px). **Ustaw domyślne** można było
sprawdzić w podglądzie przed zapisem. Pełna regresja przeszła
**412/412** offline, bez wywołań zewnętrznego API.

[Wyniki prób](../../dokumentacja%20pracy/T003-06_20261127/verification.json)
· [Widok edytora](../../dokumentacja%20pracy/T003-06_20261127/edytor.png)
· [Log regresji](../../dokumentacja%20pracy/T003-06_20261127/regression.log).

### Ponowna weryfikacja po zgłoszeniu z edytora

W Chrome odtworzono zgłoszony efekt, łącząc aktualny panel i starsze
pliki CSS oraz JavaScript okna czatu. Dymek przyjmował nowy kolor, a
nagłówek i tło czatu zachowywały poprzedni styl. Panel, strona demonstracyjna
i ramka czatu używają teraz wersjonowanych adresów. Po przejściu do
poprawionej wersji w tej samej sesji przeglądarki zmieniły się kolory
nagłówka, tła i przycisku wysłania oraz czcionka i rozmiar tekstu.
Po zapisie potwierdzono ten sam motyw w podglądzie panelu i na pełnej
stronie demonstracyjnej, gdzie czat zwrócił kartę przepisu.

[Stan przed poprawką](../../dokumentacja%20pracy/T003-06-cache_20261127/przed.png)
· [Stan po poprawce](../../dokumentacja%20pracy/T003-06-cache_20261127/po.png)
· [Wynik ponownej próby](../../dokumentacja%20pracy/T003-06-cache_20261127/verification.json).

## T003-07 — demonstracja panelu

27 listopada 2026 r. wykonano jedną próbę od panelu do odpowiedzi w
widgetcie. Chrome i lokalny serwer korzystały z odrębnej kopii
PostgreSQL `recipes_t003_07_20261127_210221`. Próba działała offline
z lokalnym rozpoznawaniem pytań. Dane demonstracyjne wprowadzono na kopii.

| Kryterium | Wynik próby |
| --- | --- |
| ACC-003-01 | **Zaliczone.** Adres startowy otworzył panel. Z panelu otwarto podgląd, następnie pełną stronę demonstracyjną. Czat zwrócił rekomendację na pytanie o lunch. |
| ACC-003-02 | **Zaliczone.** Wyszukiwanie „ogorek” i „czosnkowy” znalazło właściwe koncepty. PostgreSQL zapisał dla Winiary odrębne kody `SKU-000001` (100 g) i `SKU-000002` (100 ml). Brak konceptu i podstawy wskazano w formularzu. Edycja białka zachowała kod oraz pozostałe pola. |
| ACC-003-03 | **Zaliczone.** Podgląd i zapis `R181` zachowały kolejność składników (30 ml sosu czosnkowego i 80 g ogórka) oraz dwa kroki przygotowania. Odrzucono nieistniejący koncept i objętość w nieobsługiwanej postaci. Podgląd nie zwiększył liczby wpisów historii. |
| ACC-003-04 | **Zaliczone.** Sprawdzono kopię sprzed zapisu, zmianę odpowiedzi po publikacji, oba rodzaje cofania, odrzucenie błędnej publikacji oraz odtworzenie aktywnej wersji po restarcie. |
| ACC-003-05 | **Zaliczone.** Niezapisany motyw zmieniał dymek i okno w podglądzie. Formularz odrzucił 561 px. Po zapisaniu motyw był widoczny po odświeżeniu strony i po restarcie. Przy ekranie 390 px okno miało ok. 371 px mimo zapisanych 560 px dla komputera. |

Pytanie kontrolne „Podaj jeden lunch do przygotowania w minutę” zwracało
brak wyników w wersji 1, także po zapisie roboczym. Zapis utrwalił stan
sprzed dodania przepisu jako kopię nr 4. Publikacja nr 5 zwróciła kartę
„Ogórek z sosem czosnkowym” z wartością **87,5 kcal na porcję**,
zgodną z przeliczeniem tabel PostgreSQL. Sos wybrano zgodnie z istniejącą
regułą doboru. Dodane SKU nie tworzą automatycznie nowych reguł.

**Cofnij zapis** przywrócił wartość białka w roboczym produkcie.
Próba publikacji receptury ze zmienioną na kopii postacią sosu zwróciła
`422` i pozostawiła aktywną wersję nr 5. **Cofnij publikację** ponownie
udostępnił czatowi wersję nr 1, a `R181` nadal był dostępny w panelu.
Restart potwierdził wersję nr 1, brak wyniku na pytanie kontrolne i
wcześniej zapisany motyw.

[Wyniki według kryteriów](../../dokumentacja%20pracy/T003-07_20261127/verification.json)
· [Karta w czacie](../../dokumentacja%20pracy/T003-07_20261127/rekomendacja.png)
· [Historia katalogu](../../dokumentacja%20pracy/T003-07_20261127/historia.png)
· [Podgląd motywu](../../dokumentacja%20pracy/T003-07_20261127/motyw.png).

## T003-07.1 — edycja i usuwanie

**ACC-003-06 zaliczone.** W Chrome na odrębnej kopii PostgreSQL otwarto
wcześniej zapisany przepis `R069` z listy i zmieniono jego nazwę.
Zachowano identyfikator, kroki i starszą pozycję w ml. Zmiana ilości
tej pozycji wymagała wybrania postaci. Podgląd i błędny zapis nie
utworzyły kopii w historii.

Usunięcie przepisu potwierdzono w przeglądarce. Przed publikacją czat
zwracał go nadal. Po publikacji przepis zniknął z odpowiedzi, a
**Cofnij publikację** ponownie go udostępnił. Przepis przywrócono do
katalogu roboczego przez **Cofnij zapis**. Powtórne żądanie usunięcia
brakującego wpisu zwróciło `404` bez zmiany historii.

Anulowanie usunięcia SKU pozostawiło dane bez zmian. Usunięcie
potwierdzone w przeglądarce skasowało wpis i jego metadane odżywcze.
**Cofnij zapis** przywrócił oba rekordy. Próba usunięcia bulionu
wskazanego przez regułę zakończyła się czytelnym komunikatem `409`.
Historia i odpowiedź czatu zachowały swój stan. Przeszło **415/415**
testów offline.

[Wyniki próby](../../dokumentacja%20pracy/T003-07.1_20261127/verification.json)
· [Lista przepisów](../../dokumentacja%20pracy/T003-07.1_20261127/przepisy.png)
· [Lista produktów](../../dokumentacja%20pracy/T003-07.1_20261127/produkty.png)
· [Log regresji](../../dokumentacja%20pracy/T003-07.1_20261127/regression.log).

## Zmiana strony demonstracyjnej Winiary

Strona ma żółty nagłówek, własne zdjęcie kulinarne i wyszukiwarkę lokalnych
kart inspiracji. Asystenta otwiera dymek w rogu strony. W Chrome sprawdzono
pełną stronę i podgląd w panelu, wyszukiwanie bez polskich znaków,
filtrowanie kategorii, odpowiedź czatu i powrót fokusu do dymka po
zamknięciu klawiszem Escape. Przy szerokościach 320 i 390 px otwarte
okno czatu mieściło się na ekranie. Przeszły wszystkie 22 testy HTTP.

[Widok na komputerze](../../dokumentacja%20pracy/strona-winiary_20261127/desktop.png)
· [Widok mobilny](../../dokumentacja%20pracy/strona-winiary_20261127/telefon.png)
· [Polecenie do ImageGen](../../dokumentacja%20pracy/strona-winiary_20261127/prompt-zdjecia.txt).
