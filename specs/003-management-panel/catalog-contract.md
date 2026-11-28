# Kontrakt zapisu i publikacji katalogu

Zatwierdzony w T003-02. Dotyczy lokalnego panelu Winiary i katalogu
używanego przez czat. [Specyfikacja](spec.md) · [Kryteria](acceptance.md)

## Produkty

| Pole w panelu | Zasada zapisu |
| --- | --- |
| Nazwa produktu | Wymagany niepusty tekst. |
| Koncept składnika | Wyszukiwanie po nazwie, także bez polskich znaków, zwraca propozycje z istniejącego słownika. Pracownik potwierdza wybór. Panel może pokazać kod obok nazwy. Serwer sprawdza istnienie wybranego konceptu. |
| Podstawa i postać | Wartości dotyczą **100 g** albo **100 ml**. Zapisujemy też, czy dotyczą produktu z opakowania, czy produktu po przygotowaniu. |
| Wartości odżywcze | Kcal, białko, tłuszcz i węglowodany to cztery wymagane, skończone liczby nieujemne przepisane z etykiety. Wszystkie dotyczą tej samej podstawy i postaci. |
| Gluten i laktoza | Zachowujemy obecne zasady filtrów. Gluten wymaga decyzji o dopuszczeniu. Status laktozy może być nieznany. Wymóg bez laktozy spełnia tylko potwierdzony produkt. |
| Identyfikator i marka | Serwer przydziela unikalny kod z rosnącej sekwencji PostgreSQL i przypisuje markę z konfiguracji. Dotychczasowe kody zachowują znaczenie. Raz nadanych kodów nie używamy ponownie. |

Wpisanie „czosnkowy” podpowiada koncept „sos czosnkowy” (`C004`).
Można dodać SKU z kompletną tabelą na 100 ml i wybraną postacią. Brak
konceptu, podstawy lub wartości odżywczej blokuje zapis; formularz
wskazuje pole wymagające poprawy. Dodanie SKU samo w sobie nie tworzy reguły
doboru. Produkt może być widoczny w katalogu przed przypisaniem go do reguły.

**Edytuj** otwiera formularz z zapisanymi danymi produktu. Panel wysyła
tylko zmienione pola, a serwer zachowuje kod SKU, markę i pozostałe dane.
Zmiana konceptu lub statusu jest odrzucana, jeżeli narusza istniejącą
regułę doboru. W starszym SKU z nieustaloną podstawą można zmienić
np. nazwę. Przy pierwszym uzupełnieniu wartości dotyczących jednostki
i postaci należy podać obie. Przed edycją zapisujemy kopię stanu roboczego
tak samo jak przy dodaniu produktu.

**Usuń** prosi o potwierdzenie i usuwa SKU z katalogu roboczego.
Jeśli SKU jest wskazany przez regułę doboru, najpierw trzeba zmienić
przypisanie w regule. W razie konfliktu serwer pozostawia katalog
i historię bez zmian.

## Przepisy

Formularz przyjmuje nazwę, kategorię posiłku z istniejącego słownika, typ
dania, czas w pełnych minutach, liczbę porcji, listę składników i kroki.
Serwer nadaje identyfikator zgodny z dotychczasowym formatem `R…`.
Składniki wybiera się przez tę samą wyszukiwarkę konceptów co w produktach.
Podgląd pokazuje kartę, a zapis zachowuje kolejność składników i kroków.
Czas, porcje oraz podane ilości muszą być dodatnie. Składniki i kroki są
wymagane. Serwer sprawdza koncept, jego politykę dietetyczną i dane odżywcze
potrzebne do dopuszczonych wariantów.

**Edytuj** otwiera formularz z zapisanymi danymi i zachowuje identyfikator
przepisu. Podgląd jest dostępny w formularzu. Starszy wariant w ml bez
zapisanej postaci można zachować. Przy zmianie tej pozycji z ilością
w ml należy wybrać postać. **Usuń** prosi o potwierdzenie i usuwa przepis
z katalogu roboczego.

Ilości dotyczą **całego przepisu**. Dla pozycji można zapisać gramy,
mililitry albo obie ilości jako alternatywne warianty. Ilość w ml jest
dopuszczalna, jeśli istnieje zgodny wariant produktu na 100 ml, który może
być wybrany według reguł. Ilość i tabela odżywcza dotyczą tej samej postaci,
np. przygotowanego wywaru. Wersja z samymi gramami zachowuje dotychczasowy
sposób działania. Przykładowo 15 ml sosu z tabelą na 100 ml wnosi 15%
wartości z tabeli. Jeżeli filtr diety wykluczy dostępny wariant objętościowy,
silnik może użyć zgodnego wariantu w gramach, jeśli został podany. Gdy
żaden wariant nie spełnia warunków, przepis jest niedostępny dla tego
zapytania. Ten przypadek jest zwykłym wynikiem filtrowania. Niespójne dane,
np. brak tabeli odżywczej dla wybranego wariantu, podlegają obecnej obsłudze
błędu katalogu.

Przykład odrzuconego zapisu to 15 ml składnika z samą tabelą na 100 g,
bez wariantu umożliwiającego rozliczenie w ml. Gramy i mililitry nigdy
nie są przeliczane na podstawie samej liczby ani rozmiaru opakowania.

## Zapis, publikacja i historia

Panel i czat korzystają z tej samej bazy PostgreSQL. Panel pokazuje bieżące
dane robocze, a czat korzysta z aktywnej, opublikowanej wersji katalogu.
Po zapisie autorka może odczytać dane robocze i historię w pgAdminie po
połączeniu z tą samą bazą. Pracownik zarządza nimi z poziomu panelu.

| Operacja | Rezultat |
| --- | --- |
| **Zapisz** | Serwer waliduje zmianę, zapisuje kopię katalogu roboczego sprzed zmiany i utrwala zmianę w jednej transakcji. Przy błędzie obie operacje są wycofywane. Wpis widać w panelu po zapisaniu. |
| **Usuń** | Serwer utrwala kopię stanu sprzed usunięcia i usuwa wpis z katalogu roboczego w jednej transakcji. Czat uwzględnia usunięcie po publikacji. |
| **Opublikuj katalog** | Serwer waliduje kompletny katalog roboczy i zapisuje go jako nową opublikowaną wersję. Przełączenie następuje dopiero po udanym przygotowaniu wersji. Każde rozpoczęte pytanie kończy się na wersji, z którą wystartowało. |
| **Cofnij zapis** | Przywraca robocze przepisy, produkty i reguły z katalogu sprzed ostatniego lub wskazanego zapisu. Bieżący stan roboczy trafia do historii przed przywróceniem. Aktywna publikacja pozostaje dostępna dla czatu. |
| **Cofnij publikację** | Czat wraca do wskazanej wcześniejszej opublikowanej wersji. Panel zachowuje bieżące dane robocze. |

Historia pokazuje rozpoznawalny identyfikator, datę, rodzaj operacji
i wersję aktywną. W SaaS pokazuje również wykonawcę i podlega uprawnieniom
dla wybranej marki. Opublikowana wersja obejmuje dane potrzebne do tych
samych rekomendacji po ponownym uruchomieniu, w tym wartości odżywcze,
polityki, SKU, przepisy i reguły. Restart wczytuje aktywną wersję ze
stanu zapisanego w PostgreSQL. Przy błędzie publikowania lub cofania
dotychczasowa aktywna wersja pozostaje dostępna.

Przykład. Aktywny przepis zawiera 400 g pomidorów. Po publikacji poprawki
zawiera 450 g. Późniejszy zapis błędnych 4500 g jest widoczny tylko w panelu.
Cofnięcie zapisu przywraca w panelu 450 g, a cofnięcie publikacji z tej samej
sytuacji przywraca w czacie 400 g. Historia dotyczy danych katalogu;
odtworzenie całej bazy po awarii korzysta z osobnego backupu PostgreSQL.

## Interfejs panelu

Przykładowe dane fikcyjnego produktu dla `POST /api/admin/products`.
Serwer ustala `client_id` i identyfikator SKU.

```json
{
  "name_pl": "Sos czosnkowy — przykład",
  "concept_id": "C004",
  "nutrition_basis": "per_100_ml",
  "nutrition_form": "as_sold",
  "nutrition_per_100": {"kcal": 250, "protein": 2, "fat": 22, "carbs": 11},
  "is_gluten_free": 1,
  "is_lactose_free": null
}
```

Dopuszczalne podstawy to `per_100_g` i `per_100_ml`, a postacie
to `as_sold` i `prepared`. `POST /api/admin/recipes` przyjmuje
`title_pl`, `category`, `dish_type`, `time_min`, `servings`,
`ingredients_data` i `steps_pl`. Przykładowa pozycja z samą objętością
ma postać `{"concept_id": "C004", "sku_ml": 15, "sku_form": "as_sold"}`.
Wariant masowy podaje się w `grams`.
Pole `grams` pozwala użyć wartości konceptu lub tabeli SKU na 100 g
produktu z opakowania. Postać po przygotowaniu wybiera się dla wariantu
w ml przy użyciu `sku_form`.

| Operacja HTTP | Wynik |
| --- | --- |
| `GET /api/admin/concepts?q=…` | Sugestie nazw i identyfikatorów konceptów. |
| `GET /api/admin/products`, `GET /api/admin/recipes` | Listy z bieżącego katalogu roboczego. |
| `GET /api/admin/recipes/{recipe_id}` | `200` z danymi zapisanego przepisu do edycji lub `404`, jeśli brakuje przepisu. |
| `POST /api/admin/recipes/preview`, `POST /api/admin/recipes/{recipe_id}/preview` | Walidują dane nowego lub edytowanego przepisu i zwracają `200` z kartą roboczą. Podgląd nie zapisuje danych. |
| `POST /api/admin/products`, `POST /api/admin/recipes` | `201` z identyfikatorem zapisanego wpisu. |
| `PATCH /api/admin/products/{sku_id}` | `200` z dotychczasowym identyfikatorem. Żądanie zawiera zmienione pola lub pojedyncze wartości w `nutrition_per_100`, np. `{"nutrition_per_100": {"protein": 2.5}}`. Brak produktu w katalogu zwraca `404`. |
| `PATCH /api/admin/recipes/{recipe_id}` | Przyjmuje zmienione pola i zwraca `200` z dotychczasowym identyfikatorem przepisu. |
| `DELETE /api/admin/products/{sku_id}`, `DELETE /api/admin/recipes/{recipe_id}` | `200` z identyfikatorem usuniętego wpisu lub `404`, jeśli go brakuje. SKU powiązane z regułą zwraca `409`. |
| `GET /api/admin/catalog/history` | Zapisane wersje i identyfikator aktywnej publikacji. |
| `POST /api/admin/catalog/publish`, `POST /api/admin/catalog/undo-save`, `POST /api/admin/catalog/rollback-publication` | `200` z identyfikatorem wersji, której dotyczy operacja. Cofanie może przyjąć `version_id` wcześniejszego zapisu lub publikacji odpowiedniego rodzaju. Domyślnie używa poprzedniego zapisu albo poprzedniej publikacji. |

Walidacja zwraca `422` z polami i komunikatami po polsku. Konflikt
bieżącej wersji lub brak wersji, do której można wrócić, zwraca czytelny
komunikat `409`. Nieudana operacja pozostawia dotychczasowe dane i
aktywną publikację spójne.

## Zgodność z obecnym katalogiem

Przed pierwszą publikacją ustalamy podstawę i postać istniejących SKU na
podstawie potwierdzonych danych. Szczególną uwagę zachowują produkty, dla
których dotąd jednostkę rozpoznawano po identyfikatorze SKU. Wartość
nieustalona wymaga przeglądu przed dopuszczeniem produktu do obliczeń.
Potwierdzone reguły diet, przygotowany wywar i dotychczasowe receptury
w gramach zachowują znaczenie. Starszym pozycjom objętościowym przypisujemy
postać zgodną z dotychczasowym sposobem użycia.
[Obecny kontrakt jednostek](../../docs/reference/data-contract/06_nutrition_contract.md#warianty-receptur-w-gramach-i-mililitrach)

## Katalogi marek

Winiary i Knorr mają własne przepisy, SKU, reguły doboru, motywy
i wersje katalogu. `client_id` jest wymagany w przepisach, SKU i regułach.
Istniejące kody zachowują znaczenie, a nowe identyfikatory przepisów
nadaje wspólna sekwencja PostgreSQL powyżej ID zapisanych również w historii.
Dwie marki mogą zapisać tę samą treść jako dwa niezależne przepisy.
Złożony klucz obcy reguły wskazuje parę `(client_id, id)` w tabeli SKU.

Koncepty i ich bazowe wartości odżywcze oraz polityki dietetyczne
pozostają wspólne. Wersja każdego katalogu utrwala stan tych danych
używany przy rekomendacjach. **Cofnij zapis** przywraca przepisy,
produkty i reguły wybranej marki. Wspólny słownik i zapisany motyw
mają własny cykl zapisu. **Cofnij publikację** zmienia tylko aktywną
wersję tej marki.

Serwer rozpoznaje publiczną markę po slugu w adresie demonstratora
i widgetu. Żądanie korzysta z jednej opublikowanej wersji tej marki.
Adresy `/widget`, `/api/widget/theme` i `/api/v1/recommendations`
pozostają skrótami dla Winiary. Panel z kontami pod
`/panel-admina/{slug}` sprawdza sesję, rolę i dostęp do marki przed
odczytem lub zapisem. Panel `/admin` i jego API biorą markę z konfiguracji
`ADMIN_BRAND_SLUG` w trybie lokalnym `ADMIN_LOCAL_DEMO=1`.

## Dostęp do panelu

| Operacja | Administrator marki | Operator SaaS |
| --- | --- | --- |
| Wyświetlenie podglądu i obsługa historii katalogu | Przypisane marki | Wybrana marka |
| Odczyt i edycja katalogu roboczego oraz motywu | Przypisane marki | — |
| Zarządzanie zespołem | Przypisane marki | — |
| Tworzenie przestrzeni i zapraszanie jej pierwszego administratora | — | Wybrana marka |

Uprawnienie administratora wynika z członkostwa zapisanego w PostgreSQL.
Odebranie członkostwa blokuje następne żądania do tej marki. Administrator
może zapraszać kolejne osoby, anulować oczekujące zaproszenia i odbierać
dostęp innym członkom. Obecny administrator nie może odebrać go sobie.

Sesja ma stały limit 8 godzin. PostgreSQL przechowuje skróty tokenów sesji
i zaproszeń. Hasła mają indywidualną sól i skrót scrypt. Żądania zmiany
stanu wymagają zgodnego nagłówka `Origin`, a sesja pod HTTPS korzysta
z ciasteczka `Secure`, `HttpOnly` i `SameSite=Strict`. Logowanie i
przyjmowanie zaproszeń mają lokalny limit prób na adres IP.
[Hasła](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
· [Sesje](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).

## Dostęp do widgetu

Operator zapisuje dla marki aktywację, opcjonalny termin ważności i
zatwierdzone adresy witryn. Zatwierdza origin, czyli schemat, host i port.
Domyślnie widget jest wyłączony. Panel przyjmuje adresy HTTPS, a z
lokalnego panelu można dodać testowy adres HTTP dla `localhost` lub
`127.0.0.1`. Po aktywacji podgląd na adresie aplikacji działa jako
`'self'` w CSP. Reguła ramek obejmuje osadzenie, wewnętrzne okno czatu
oraz skróty adresów. Przeglądarka sprawdza całą hierarchię ramek.
[Standard CSP](https://www.w3.org/TR/CSP3/#directive-frame-ancestors)

Serwer sprawdza aktywność marki przy otwarciu widgetu i przy każdym
żądaniu rekomendacji. Wyłączenie lub upływ terminu daje kod `403` i
`widget_inactive` na obu adresach API, również w już otwartej sesji czatu.
Polityka CSP kontroluje osadzanie w przeglądarce. API sprawdza aktywację
marki niezależnie od tej polityki.

## Adres witryny klienta

`GET /api/panel-admina/{slug}/website` zwraca opcjonalny adres dla
uprawnionego administratora i operatora. Administrator marki zapisuje
bezwzględny adres HTTP(S) metodą `PUT` z polem `url`. Puste pole w panelu
usuwa adres. Panel otwiera go bezpośrednio w nowej karcie. Dopuszczenie
witryny do osadzania widgetu operator zapisuje w osobnej konfiguracji.
