# Zadania — panel zarządzania

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Plan](plan.md) · [Weryfikacja](verification.md)

## Wersja lokalna

- [x] **T003-01 — uruchomić panel i podłączyć podgląd widgetu.** Panel
  otwiera listę przepisów, ma cztery zakładki i udostępnia stronę kulinarną
  w podglądzie oraz pełnym widoku. Przejście do działającego czatu i powrót
  do zarządzania sprawdzono w Chrome.
  [Weryfikacja ACC-003-01](verification.md#t003-01--wejście-do-panelu-i-podgląd).

- [x] **T003-02 — ustalić kontrakt zapisu i publikacji katalogu.**
  Autorka zaakceptowała pola i walidację produktów i przepisów, kopię
  sprzed zapisu, oddzielną publikację i oba sposoby cofania zmian.
  [Kontrakt katalogu](catalog-contract.md). ACC-003-02–04.

- [x] **T003-03 — dodać listę i formularz produktów.** Panel wyszukuje
  koncepty, nadaje kody SKU i zapisuje dane na 100 g oraz na 100 ml.
  Edycja pozwala poprawić pojedyncze pole z zachowaniem kodu SKU.
  Przed pierwszym zapisem utrwalono aktywną wersję czatu w PostgreSQL.
  Na kopii bazy sprawdzono transakcję z kopią stanu roboczego, walidację
  obu podstaw i widoczność roboczych SKU wyłącznie w panelu.
  [Weryfikacja T003-03](verification.md#t003-03--produkty-i-zapis-roboczy).
  [Weryfikacja edycji](verification.md#edycja-produktów).
  ACC-003-02 i zapis roboczy z ACC-003-04.

- [x] **T003-04 — dodać listę, formularz i podgląd przepisów.** Panel
  wyświetla robocze przepisy i pozwala dodać recepturę z ilościami w g lub ml.
  Na kopii PostgreSQL sprawdzono podgląd, zapis, kopię stanu i odrzucenie
  przepisu bez zgodnego wariantu odżywczego.
  [Weryfikacja T003-04](verification.md#t003-04--przepisy-i-podgląd).
  ACC-003-03 i zapis roboczy z ACC-003-04.

- [x] **T003-05 — dodać publikację, historię i cofanie zmian.** Silnik
  liczy wartości według jednostki i postaci zapisanej przy SKU. Panel
  publikuje katalog po walidacji i pozwala osobno cofnąć zapis lub
  publikację. Na kopii PostgreSQL sprawdzono kolejne odpowiedzi czatu,
  odrzucenie błędnej publikacji i zachowanie wersji po restarcie.
  [Weryfikacja T003-05](verification.md#t003-05--historia-publikacja-i-cofanie).
  ACC-003-04.

- [x] **T003-06 — dodać edytor wyglądu widgetu.** Panel pokazuje na żywo
  zmiany koloru głównego, tła, czcionki, rozmiaru tekstu i szerokości okna.
  Motyw Winiary zapisuje się w PostgreSQL. W Chrome sprawdzono
  przeładowanie strony, błędne dane i widok na telefonie.
  [Weryfikacja T003-06](verification.md#t003-06--edytor-wyglądu-widgetu).
  ACC-003-05.

- [x] **T003-07 — przejść demonstrację panelu i zapisać wyniki.** W jednej
  próbie Chrome i PostgreSQL sprawdzono zapis SKU i przepisu, publikację,
  odpowiedź widgetu, oba rodzaje cofania, zapis motywu i odrzucenie
  błędnych danych. Zaliczone ACC-003-01–05.
  [Wyniki demonstracji](verification.md#t003-07--demonstracja-panelu).

- [x] **T003-07.1 — dodać edycję przepisów i usuwanie wpisów.** Listy
  przepisów i produktów mają akcje **Edytuj** oraz **Usuń**. Sprawdzono
  zachowanie identyfikatora, cofanie i ochronę produktu używanego przez
  regułę doboru. [Weryfikacja ACC-003-06](verification.md#t003-071--edycja-i-usuwanie).

## SaaS z wieloma markami

- [x] **T003-08 — zaprojektować i wdrożyć rozdzielenie danych marek.**
  Migracja przypisuje istniejące przepisy do Winiary. Winiary i Knorr mają
  własne katalogi, motywy i publikacje. Serwer ustala markę widgetu
  z adresu, a lokalnego panelu z konfiguracji. Zweryfikowano izolację
  odczytu, zapisu, publikacji i cofania.
  [Weryfikacja ACC-003-07](verification.md#t003-08--rozdzielenie-katalogów-marek).

- [x] **T003-09 — dodać konta i widoki dla dwóch ról.** Administrator marki
  zarządza własnym katalogiem, motywem i członkami zespołu. Operator SaaS
  zakłada przestrzeń, zaprasza pierwszego administratora i ma dostęp do
  podglądu marki. Ukończone po sprawdzeniu uprawnień po stronie serwera
  na odczycie i zapisie. Zależy od T003-08.
  [Weryfikacja ACC-003-08](verification.md#t003-09--konta-i-uprawnienia).

- [x] **T003-10 — sprawdzić osadzanie i izolację na dwóch witrynach.**
  Przypisać każdej witrynie jej konfigurację i opublikowany katalog.
  Ukończone, gdy oba widgety pokazują właściwy wygląd i wyniki, a konto
  jednej marki nie może odczytać ani zmienić danych panelu drugiej.
  Zależy od T003-08 i T003-09.
  [Weryfikacja ACC-003-09](verification.md#t003-10--osadzenie-widgetu-na-dwóch-witrynach).

- [x] **T003-11 — dodać instrukcję osadzenia widgetu w panelu marki.**
  Zaprojektować zakładkę z gotowym kodem HTML dla bieżącej marki,
  kopiowaniem i krótką instrukcją instalacji. Wyjaśnić ograniczenie
  adresu lokalnego. Sprawdzić kod z paneli Winiary i Knorr na osobno
  uruchomionej witrynie. Zależy od T003-09 i T003-10.
  [Weryfikacja ACC-003-10](verification.md#t003-11--kod-osadzenia-w-panelu).

## Przygotowanie osadzania do modelu SaaS

- [x] **T003-12 — dodać aktywację widgetu i kontrolę dozwolonych witryn.**
  Operator zapisuje dla każdej marki status dostępu i zatwierdzone
  adresy witryn produkcyjnych i testowych. Serwer sprawdza aktywację,
  w tym ewentualny termin ważności, przy otwieraniu widgetu i przed
  obsłużeniem rekomendacji. Polityka CSP `frame-ancestors` obejmuje
  obie ramki widgetu oraz ich istniejące skróty. Sprawdzić aktywne
  osadzenie na zatwierdzonej witrynie, blokadę obcej witryny i utratę
  dostępu po wyłączeniu lub wygaśnięciu aktywacji. Zależy od T003-10
  i T003-11. [Weryfikacja ACC-003-11](verification.md#t003-12--aktywacja-i-dozwolone-witryny).

- [x] **T003-13 — zastąpić podgląd odnośnikiem do witryny klienta.**
  Usunąć ramkę demonstratora z zakładki **Podgląd widgetu**. Dodać pole
  **Adres witryny klienta** zapisywane dla bieżącej marki i przycisk
  **Otwórz witrynę** w nowej karcie. Administrator marki edytuje adres,
  a operator i uprawniony administrator mogą otworzyć zapisany adres.
  Pole akceptuje bezwzględny adres HTTP(S). Gdy adresu brakuje, widok
  wskazuje, jak go ustawić. Zapis adresu podglądu jest niezależny od
  zatwierdzania witryn do osadzania. Zależy od T003-09.
  [Weryfikacja ACC-003-12](verification.md#t003-13--witryna-klienta).

- [x] **T003-14 — pokazać w zakładce osadzania przykład integracji SaaS.**
  Przerobić zakładkę **Osadzenie widgetu** na krótką instrukcję dla
  klienta. Pokazać przykładowy fragment z publicznym adresem HTTPS
  usługi i identyfikatorem bieżącej marki. Wyjaśnić, gdzie wkleić
  fragment we własnym CMS-ie lub szablonie i jak sprawdzić dymek po
  publikacji. Użyć przykładowego adresu usługi do demonstracji i usunąć
  komunikat o próbach lokalnych. Zależy od T003-11.
  [Weryfikacja ACC-003-13](verification.md#t003-14--przykład-instalacji-saas).
