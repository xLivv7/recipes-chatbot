# Plan — lokalna demonstracja widgetu

[Specyfikacja](spec.md) · [Kryteria](acceptance.md) · [Zadania](tasks.md)

## Pomiar następcy GPT-4.1

T002-00 poprzedza prace nad widgetem. Powtarzamy część application T037
z `local_first`, V0, tymi samymi etykietami i schematem `get_recommendations`.
Obejmuje 76 przypadków regresji, 40 przypadków z użytego wcześniej holdoutu
v2 i `pilot_10`, każdy w trzech rundach. Zachowane wyniki GPT-4.1 stanowią
porównanie. Wnioski dotyczą badanego zestawu i konfiguracji, w tym
osobno podzbioru pytań, które rzeczywiście trafiają do modelu.

Kandydaci `gpt-6-luna` i `gpt-6-sol` używają `reasoning_effort="none"`
w Chat Completions. Zachowujemy pozostałe ustawienia z T037, w tym limit
384 tokenów i temperaturę 0,1.
Na regresji i holdoucie osobno obowiązują ACC-09–ACC-11 z etapu 001.
`pilot_10` ma przejść 3/3. Po pozytywnym wyniku powtarzamy M01–M12
z rzeczywistym katalogiem i oceną ACC-12 oraz ACC-14. Dopiero wtedy
przełączamy zwykłe uruchomienie i wykonujemy regresję konfiguracji.
[Wyniki GPT-4.1](../../docs/reports/mvp_acceptance_2026-11-23.md)
· [Kryteria etapu 001](../001-mvp-stabilization/acceptance.md)
· [Parametry Luna](https://developers.openai.com/api/docs/models/gpt-6-luna)
· [Parametry Sol](https://developers.openai.com/api/docs/models/gpt-6-sol).

## Lokalna demonstracja widgetu

Własna strona kulinarna ma oznaczenie „Demonstrator pracy inżynierskiej”.
Pływający dymek otwiera schowane okno czatu z osadzonym `iframe`.
Karty inspiracji uzupełniają pole wiadomości przykładowym pytaniem.
Strona, widget i API działają pod jednym adresem na `localhost`. Backend
korzysta z lokalnej kopii PostgreSQL z katalogiem Winiary.

## Podejście

1. **Zakres demonstratora.** Ustalenia T002-01 zapisano powyżej.
2. **Kontrakt serwerowy.** T002-02 określa żądanie, pola odpowiedzi i sposób
   mapowania gałęzi na HTTP. [Kontrakt HTTP](http-contract.md).
3. **Integracja.** Podłączyć API HTTP do widgetu na lokalnej stronie.
   Ustawić serwerową konfigurację katalogu, walidację wejścia, obsługę
   timeoutu i diagnostykę.

Wyniki prób wykonanych przy implementacji zapisano w
[mapie weryfikacji](verification.md). Szersze testy funkcjonalne, wydajność
i pilotaż z testerami otrzymają osobny plan na późniejszym etapie.

## Zależności

- [Raport 001](../../docs/reports/mvp_acceptance_2026-11-23.md) identyfikuje
  wersję demonstratora, kopię katalogu i środowisko. Korzystamy z kopii
  katalogu w próbach lokalnych i dokumentujemy zmiany danych.
- Bieżący loader ładuje katalog do pamięci, a parametr `brand_name` nie
  izoluje danych. Lokalna kopia bazy zawiera zatwierdzony katalog jednej
  marki. [Architektura](../../docs/architecture.md).
- OpenAI zapowiedziało wyłączenie `gpt-4.1` oraz użytej w MVP wersji
  `gpt-4.1-2025-04-14` na 14 stycznia 2027 r. W T002-00 zweryfikowano
  GPT-6 Sol i ustawiono go jako domyślny model demonstratora.
  [Harmonogram OpenAI](https://developers.openai.com/api/docs/deprecations)
  · [Raport T002-00](../../docs/reports/t002-00_sol_routing_2026-11-25.md).
