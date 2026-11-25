# Zadania — pilotaż widgetu

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Plan](plan.md) · [Weryfikacja](verification.md)

## Najbliższe zadanie

- [ ] **T002-01 — uzgodnić zakres i warunki pilotażu.** Wskazać stronę,
  sposób osadzenia, środowisko, liczbę testerów i okres próby. Uzgodnić progi
  czasu, ruch, budżet, informację dla testerów oraz zakres i okres
  przechowywania diagnostyki. Zadanie jest ukończone, gdy decyzje są wpisane
  do specyfikacji i kryteriów, a do scenariuszy przypisano oczekiwane wyniki.
  Dotyczy ACC-002-01–08.

## Po T002-01

- [ ] **T002-02 — zaprojektować kontrakt HTTP.** Zapisać wejście, stany,
  pola wyjściowe, błędy, kody HTTP oraz przykładowe żądanie i odpowiedzi.
  Powiązać stany z rzeczywistymi rozgałęzieniami backendu. Ukończone, gdy
  widget i serwer mogą zostać zaimplementowane na jednej specyfikacji.
  ACC-002-02–06.
- [ ] **T002-03 — podłączyć backend do API.** Zaimplementować kontrakt,
  konfigurację katalogu, kontrolę ruchu i budżetu oraz logowanie metadanych.
  Ukończone po testach kontraktu, błędów i limitów z atrapą dostawcy oraz
  regresji dotychczasowego punktu wejścia. Zależy od T002-02. ACC-002-02–06.
- [ ] **T002-04 — zintegrować widget.** Zaimplementować formularz, obsłużyć
  stany odpowiedzi i osadzić widget testowo. Ukończone po przejściu ścieżek
  na telefonie i klawiaturą oraz sprawdzeniu prezentacji i ponowienia po
  błędzie. Zależy od T002-02 i T002-03. ACC-002-01–04, ACC-002-06.
- [ ] **T002-05 — odtworzyć środowisko i przejść próby offline.** Utrwalić
  wersje kodu i katalogu. Przejść scenariusze przeglądarka–API–PostgreSQL
  z kontrolowanymi odpowiedziami modelu. Sprawdzić wyłączenie widgetu.
  Ukończone po zapisaniu dowodów i rozliczeniu odchyleń. Zależy od T002-04.
  ACC-002-01–07.
- [ ] **T002-06 — wykonać pomiar pilotażowy i zapisać decyzję.** Uruchomić
  uzgodniony zestaw na stronie testowej przy przyjętych limitach. Zapisać
  wyniki, czasy, awarie, użycie i koszt. Ukończone, gdy każde kryterium ma
  dowód lub opisaną lukę, a decyzja o dopuszczeniu testerów jest zapisana.
  Zależy od T002-05. ACC-002-01–08.
