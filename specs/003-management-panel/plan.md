# Plan — panel zarządzania

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Zadania](tasks.md) · [Weryfikacja](verification.md)

1. **Wejście do panelu i podgląd.** Proponowany układ adresów to `/` jako
   wejście do panelu, `/admin` jako jego adres i `/demo/winiary` jako strona
   kulinarna. Własna witryna demonstracyjna korzysta z już działającego
   widoku czatu i [API etapu 002](../002-widget-pilot/http-contract.md).
2. **Zapis katalogu.** Formularze korzystają z tych samych konceptów i reguł
   walidacji co katalog. Marka jest ustalana na serwerze. Przy projektowaniu
   zapisu ustalamy, jak przypisać dane marce i jak poprawny zapis stanie się
   widoczny w działającym czacie. Obecny katalog jest ładowany do pamięci
   przy starcie. [Architektura](../../docs/architecture.md#dane-i-ograniczenia)
3. **Motyw.** Ustalamy wspólne pola konfiguracji i domyślne wartości dla
   dymka oraz ramki czatu. Dopuszczalne ustawienia sprawdza serwer, a podgląd
   pozwala zobaczyć efekt przed zapisem.
4. **Próba lokalna.** Wprowadzamy dane na kopii PostgreSQL i dobieramy
   kontrolowane pytanie, które weryfikuje nowy przepis w czacie.

Wariant z klientami wymaga osobnej decyzji o przejściu do realizacji.
Rozdziela katalogi i motywy na serwerze, następnie dodaje konta, role
i osadzanie widgetu na testowej witrynie drugiej marki.
