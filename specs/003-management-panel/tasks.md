# Zadania — panel zarządzania

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Plan](plan.md) · [Weryfikacja](verification.md)

## Wersja lokalna

- [x] **T003-01 — uruchomić panel i podłączyć podgląd widgetu.** Panel
  otwiera listę przepisów, ma cztery zakładki i udostępnia stronę kulinarną
  w podglądzie oraz pełnym widoku. Przejście do działającego czatu i powrót
  do zarządzania sprawdzono w Chrome.
  [Weryfikacja ACC-003-01](verification.md#t003-01--wejście-do-panelu-i-podgląd).

- [ ] **T003-02 — ustalić kontrakt zapisu i odświeżania katalogu.** Opisać
  pola, walidację, przypisanie do marki oraz moment udostępnienia nowego
  produktu lub przepisu w działającym katalogu. Ukończone, gdy przykłady
  zapisu poprawnego i odrzuconego oraz procedura odświeżania są gotowe
  do implementacji. ACC-003-02–04.

- [ ] **T003-03 — dodać listę i formularz produktów.** Podłączyć zapis SKU
  do istniejących konceptów, z walidacją danych odżywczych i podstawy
  ilościowej. Ukończone po próbie poprawnego zapisu i odrzucenia błędnych
  danych na kopii bazy. Zależy od T003-01 i T003-02. ACC-003-02.

- [ ] **T003-04 — dodać listę, formularz i podgląd przepisów.** Zapisać
  metadane, składniki i kroki w formacie zgodnym z backendem.
  Ukończone, gdy poprawny przepis jest widoczny na liście po zapisie
  i przechodzi walidację, a błędny nie trafia do bazy.
  Zależy od T003-01 i T003-02. ACC-003-03.

- [ ] **T003-05 — udostępnić zapisane zmiany w czacie.** Wdrożyć uzgodnione
  odświeżanie katalogu po zapisie. Ukończone, gdy karta nowego przepisu
  pojawia się dla kontrolowanego pytania i zachowuje zapisane dane.
  Zależy od T003-02–04. ACC-003-04.

- [ ] **T003-06 — dodać edytor wyglądu widgetu.** Ustalić dopuszczalne
  ustawienia, pokazać podgląd dymka i czatu oraz zapisać motyw dla Winiary.
  Ukończone, gdy zmiany można obejrzeć przed zapisem, a zapisany motyw
  pozostaje widoczny po przeładowaniu strony. Zależy od T003-01. ACC-003-05.

- [ ] **T003-07 — przejść demonstrację panelu i zapisać wyniki.** Sprawdzić
  dodanie SKU, zapis i wyświetlenie nowego przepisu w czacie, zmianę motywu
  oraz przypadki odrzucenia błędnych danych. Ukończone po zapisaniu
  rezultatów względem ACC-003-01–05. Zależy od T003-03–06.

## SaaS z wieloma markami

- [ ] **T003-08 — zaprojektować i wdrożyć rozdzielenie danych marek.**
  Ustalić właściciela przepisów, produktów, reguł doboru i motywu oraz
  zakres wspólnych konceptów. Ukończone, gdy dwa katalogi testowe mają
  odrębną konfigurację i zapytanie daje wyniki z katalogu wskazanego przez
  serwer. Wrócić po decyzji o rozszerzeniu demonstratora.

- [ ] **T003-09 — dodać konta i widoki dla dwóch ról.** Administrator marki
  zarządza własnym katalogiem, motywem i członkami zespołu. Operator SaaS
  zakłada przestrzeń, zaprasza pierwszego administratora i ma dostęp do
  podglądu marki. Ukończone po sprawdzeniu uprawnień po stronie serwera
  na odczycie i zapisie. Zależy od T003-08.

- [ ] **T003-10 — sprawdzić osadzanie i izolację na dwóch witrynach.**
  Przypisać każdej witrynie jej konfigurację i opublikowany katalog.
  Ukończone, gdy oba widgety pokazują właściwy wygląd i wyniki, a konto
  jednej marki nie może odczytać ani zmienić danych panelu drugiej.
  Zależy od T003-08 i T003-09.
