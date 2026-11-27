# Plan — panel zarządzania

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Zadania](tasks.md) · [Weryfikacja](verification.md)

1. **Wejście do panelu i podgląd.** Proponowany układ adresów to `/` jako
   wejście do panelu, `/admin` jako jego adres i `/demo/winiary` jako strona
   kulinarna. Własna witryna demonstracyjna korzysta z już działającego
   widoku czatu i [API etapu 002](../002-widget-pilot/http-contract.md).
2. **Zapis katalogu.** Uzupełnić dane o podstawę i postać SKU, udostępnić
   wyszukiwanie konceptów i dodać zapis w katalogu roboczym. Przed pierwszym
   zapisem panelu utrwalić aktywną wersję w PostgreSQL i skierować na nią
   czat. Zapis katalogu roboczego i jego poprzedniego stanu jest jedną transakcją.
3. **Publikacja i historia.** Dodać zmianę aktywnej wersji, historię oraz
   osobne cofanie zapisu i publikacji.
   [Zatwierdzony kontrakt katalogu](catalog-contract.md)
4. **Motyw.** Ustalamy wspólne pola konfiguracji i domyślne wartości dla
   dymka oraz ramki czatu. Dopuszczalne ustawienia sprawdza serwer, a podgląd
   pozwala zobaczyć efekt przed zapisem.
5. **Próba lokalna.** Wprowadzamy dane na kopii PostgreSQL i sprawdzamy
   kontrolowane pytanie przed publikacją, po publikacji oraz po cofnięciu.

Wariant z klientami wymaga osobnej decyzji o przejściu do realizacji.
Rozdziela katalogi i motywy na serwerze, następnie dodaje konta, role
i osadzanie widgetu na testowej witrynie drugiej marki.
