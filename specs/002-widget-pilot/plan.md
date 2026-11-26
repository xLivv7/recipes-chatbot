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

Przed prezentacją przejść M01–M12 w przeglądarce na tej kopii katalogu,
z kontrolowanymi odpowiedziami lub awariami modelu. W próbach mierzonych
dla timeoutu liczyć czas od wysłania pytania do wyświetlenia komunikatu.
Zachować wersje kodu i katalogu, wyniki scenariuszy i techniczne metadane.
W logach aplikacji przechowywać identyfikator żądania, ścieżkę, czas
i kod wyniku. Treść pytań i odpowiedzi oraz sekrety są poza zakresem logów.

| Próba w przeglądarce | Oczekiwany wynik |
| --- | --- |
| Widok mobilny i użycie klawiatury | Dymek otwiera czat, wiadomość i przepis da się odczytać w panelu. Escape zamyka panel i przywraca fokus. |
| Wybór inspiracji lub przykładowego pytania | Widget wstawia treść do pola wiadomości. Żądanie zaczyna się po wysłaniu. |
| Puste pytanie lub kolejne kliknięcie podczas oczekiwania | Puste pole nie wysyła żądania. Kolejne kliknięcie w trakcie przetwarzania nie uruchamia następnego żądania. |
| Rekomendacje z M01–M07 | Nazwy, kolejność, ilości, jednostki, wartości odżywcze, kroki i produkty odpowiadają danym katalogu. |
| Brak wyników, brak wyszukiwania i awarie z M08–M12 | Widget pokazuje odrębne komunikaty i przywraca formularz do gotowości. |
| Przekroczenie czasu | Wymuszone oczekiwanie kończy się komunikatem do 20 s i możliwością ponowienia. |
| Zbyt długie pytanie lub dodatkowe pole marki | Serwer odrzuca żądanie przed interpretacją. |
| Kontrola logów i wyłączenie widgetu | Log zawiera metadane próby. Po wyłączeniu widgetu reszta strony działa. |

## Odłożone na później

Próbę z zaproszonymi testerami można zaplanować po przygotowaniu lokalnego
demonstratora. Wtedy ustalimy sposób zdalnego dostępu, harmonogram, grupę,
informację dla uczestników, okres przechowywania diagnostyki oraz limity
ruchu i kosztu. Poprzednie terminy i liczebności były propozycją do tej
próby.

Osobny pomiar czasu odpowiedzi i awaryjności wróci w T002-06. Zachowujemy
uzgodnione progi p95. Potrzebę testu obciążeniowego ocenimy, gdy poznamy
oczekiwany ruch i współbieżność w docelowym środowisku.

## Podejście

1. **Zakres demonstratora.** Ustalenia T002-01 zapisano powyżej.
2. **Kontrakt serwerowy.** T002-02 określa żądanie, pola odpowiedzi i sposób
   mapowania gałęzi na HTTP. [Kontrakt HTTP](http-contract.md).
3. **Integracja.** Podłączyć API HTTP do widgetu na lokalnej stronie.
   Ustawić serwerową konfigurację katalogu, walidację wejścia, obsługę
   timeoutu i diagnostykę.
4. **Sprawdzenie integracji.** Uruchomić próby offline z PostgreSQL oraz
   kontrolowanymi odpowiedziami i awariami modelu. Sprawdzić zachowanie
   przeglądarki, dostępność klawiaturą, limit wejścia i wyłączenie widgetu.
   Zapisać wyniki demonstracji.

## Zależności

- [Raport 001](../../docs/reports/mvp_acceptance_2026-11-23.md) identyfikuje
  wersję demonstratora, kopię katalogu i środowisko. Przygotować dostęp
  do kopii przed próbą odtworzenia. Każdą zmianę tych danych udokumentować.
- Bieżący loader ładuje katalog do pamięci, a parametr `brand_name` nie
  izoluje danych. Lokalna kopia bazy zawiera zatwierdzony katalog jednej
  marki. [Architektura](../../docs/architecture.md).
- OpenAI zapowiedziało wyłączenie `gpt-4.1` oraz użytej w MVP wersji
  `gpt-4.1-2025-04-14` na 14 stycznia 2027 r. W T002-00 zweryfikowano
  GPT-6 Sol i ustawiono go jako domyślny model demonstratora.
  [Harmonogram OpenAI](https://developers.openai.com/api/docs/deprecations)
  · [Raport T002-00](../../docs/reports/t002-00_sol_routing_2026-11-25.md).
