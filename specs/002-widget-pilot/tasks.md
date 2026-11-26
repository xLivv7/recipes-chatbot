# Zadania — lokalna demonstracja widgetu

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Plan](plan.md) · [Weryfikacja](verification.md)

## Ukończone

- [x] **T002-00 — zweryfikować następcę GPT-4.1.** Ukończono 25 listopada
  2026 r. GPT-6 Luna nie spełniła ACC-09 i ACC-10 na holdoucie. GPT-6 Sol
  zaliczył ACC-09–ACC-11 i 12/12 scenariuszy. Ustawiono Sol jako domyślny
  model, sprawdzono punkt wejścia `main.py` i zaliczono 392/392 testy.
  [Raport Luna](../../docs/reports/t002-00_luna_routing_2026-11-25.md)
  · [Raport Sol](../../docs/reports/t002-00_sol_routing_2026-11-25.md).

- [x] **T002-01 — uzgodnić zakres demonstracji widgetu.** Własna strona
  na `localhost`, katalog Winiary oraz M01–M12 z dodatkowymi próbami
  przeglądarkowymi. Zdalne udostępnienie i sesje z testerami odłożono.
  [Zakres prób i oczekiwane wyniki](plan.md#lokalna-demonstracja-widgetu).

- [x] **T002-02 — zaprojektować kontrakt HTTP.** Ustalono wejście, stany,
  pola odpowiedzi, statusy HTTP i timeout. Powiązano je z gałęziami
  aplikacji i M01–M12. [Kontrakt HTTP i przykłady](http-contract.md).
  ACC-002-02–06.

- [x] **T002-03 — podłączyć backend do API.** Wdrożono kontrakt HTTP,
  walidację wejścia, limit 18 s i logowanie metadanych katalogu Winiary.
  M01–M12 przeszły przez lokalne API z atrapą dostawcy. Pełna regresja
  401/401 i kontrola punktu wejścia CLI zaliczone.
  [Weryfikacja T002-03](verification.md#t002-03--kontrola-api). ACC-002-02–06.

- [x] **T002-04 — zintegrować widget.** Osadzono formularz i karty
  przepisów na lokalnej stronie. W Chrome sprawdzono obsługę klawiaturą,
  widok mobilny, stany API i ponowienie po błędzie lub timeoutcie.
  [Weryfikacja T002-04](verification.md#t002-04--kontrola-widgetu). Dnia
  26 listopada strona otrzymała układ kulinarny i pływający czat.
  [Próba po zmianie wyglądu](verification.md#zmiana-wyglądu-demonstratora).
  ACC-002-01–04, ACC-002-06.

## Najbliższe zadanie

- [ ] **T002-05 — odtworzyć środowisko i przejść próby offline.** Utrwalić
  wersje kodu i katalogu. Przejść scenariusze przeglądarka–API–PostgreSQL
  z kontrolowanymi odpowiedziami modelu. Sprawdzić wyłączenie widgetu.
  Ukończone po zapisaniu dowodów i rozliczeniu odchyleń. Zależy od T002-04.
  ACC-002-01–07.

## Odłożone

- [ ] **T002-06 — zaplanować dalszy pilotaż i ocenę wydajności.** Wrócić do
  udostępniania strony, testerów, limitów ruchu i kosztu oraz pomiaru p95,
  gdy pojawi się potrzeba zewnętrznej próby. Zakres ewentualnych testów
  obciążeniowych dobrać do przewidywanego ruchu. ACC-002-08.
