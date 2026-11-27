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
