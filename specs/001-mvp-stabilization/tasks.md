# Zadania — stabilizacja MVP

Aktualizujemy ten plik, zamiast dopisywać kolejne dokumenty „następne kroki”.
Zakres: [spec.md](spec.md). Kolejność: [plan.md](plan.md).
Dowody i luki: [verification.md](verification.md).

`[x]` oznacza wykonane zadanie, nie automatyczne zaliczenie kryterium ACC.
Pozostałe stany: **gotowe do rozpoczęcia**, **w toku**, **oczekuje na zależność**,
**wstrzymane przez autorkę**.

## Teraz — poprawki po ocenie MVP

Wersja `fb715e0` uruchamia domyślnie GPT-4.1 z V0. Dowody routingu
i demonstracji zebrano w raporcie końcowym. Pozostaje zapis decyzji
autorki o przyjęciu MVP.
[Raport końcowy](../../docs/reports/mvp_acceptance_2026-11-23.md).

## Wykonane

- [x] **T039 — konfiguracja końcowa i raport MVP.** Domyślna ścieżka
  używa GPT-4.1 z parametrami T037 i T038. Na rzeczywistej kopii katalogu
  porównano wszystkie 12 odpowiedzi z demonstracją, a skróty żądań
  M06 i M09 są identyczne z planem T038. Regresja 392/392, renderer 6/6.
  [Raport ACC-01–ACC-14](../../docs/reports/mvp_acceptance_2026-11-23.md).

- [x] **T038 — demonstracja M01–M12 i ocena jakości odpowiedzi.**
  Wszystkie 12 scenariuszy zrealizowało oczekiwany przebieg na tym samym
  kodzie, modelu i katalogu co T037. Karta A–H ma 62 pozytywne oceny,
  34 pozycje nieadekwatne i zero ocen negatywnych. Potwierdzono zgodność
  rekomendacji z ograniczeniami i makro na porcję. Ocenę jakości
  przeprowadzono dla ACC-12, a pełny przebieg dla ACC-14.
  [Wyniki demonstracji](verification.md#t038--demonstracja-m01m12-i-ocena-odpowiedzi).

- [x] **T037 — pomiar akceptacyjny GPT-4.1 z V0.** Regresja application
  228/228, holdout v2 application 111/120 oraz 87/90 wśród obsługiwanych
  próśb. Stabilność holdoutu 37/40. Brak wyszukania w 45/45 próbach
  objętych ACC-11. `pilot_10` przeszedł 3/3 na żywych odpowiedziach.
  [Raport i pozostałe błędy](verification.md#t037--pomiar-akceptacyjny-gpt-41).

- [x] **T036 — wybór kandydata i korekta preflight.** Do dalszej
  weryfikacji autorka wybrała `gpt-4.1` z V0. `pilot_10` przechodzi
  preflight. Z atrapą odpowiedzi modelu wykonuje jedno wyszukanie
  trzech deserów bez dodatkowego filtra laktozy i limitu czasu.
  Regresja 392/392. [Kontrakt i dowód](routing-local.md#t036--kandydat-i-korekta-kontroli-wejścia).

- [x] **T035 — porównanie modelu i kontraktu decyzji.** Ukończono
  162 oceny przy 126 wywołaniach. A uzyskał 34/54, B z `gpt-4.1`
  uzyskał 51/54, a C z prostszym kontraktem 47/54. B osiągnął 30/30
  obsługiwanych prób na ścieżce modelowej. Jeden przypadek zatrzymał
  wspólny preflight we wszystkich wariantach. B jest kandydatem do
  kolejnej weryfikacji, wynik ma charakter rozwojowy.
  [Metoda i wyniki](routing-local.md#t035--porównanie-modelu-i-kontraktu).

- [x] **T034 — ponowne sprawdzenie ACC-09–ACC-11.** Kampania kandydata
  `527b1f9` ukończona. Uzyskano 696 ocen przy 498 wywołaniach API.
  ACC-09 i ACC-10 spełniono na regresji, a holdout v2 pozostał poniżej
  obu progów. W podzbiorach ACC-11 nie wykonano żadnego wyszukania.
  [Wyniki i diagnoza](verification.md#t034--ponowny-pomiar-routingu).

- [x] **T033 — rozszerzenie lokalnego routingu.** Objęto całe jednoznaczne
  prośby z przymiotnikowymi filtrami, doprecyzowaniem diety i białka
  oraz pojedynczym opcjonalnym wykluczeniem. Odtworzenie 228 prób
  poprawiło wynik T031 z 182/228 do 225/228. Dla obsługiwanych próśb
  uzyskano 195/198, dla stabilności 75/76. Zachowano każdą poprawną
  próbę T031 i brak wyszukania w 27 próbach ACC-11. Holdout v2
  pozostaje poza strojeniem. [Zakres, progi i dowody](routing-local.md#t033--rozszerzenie-lokalnego-routingu).

- [x] **T031 — poprawa kierowania zapytań do wyszukiwarki.** Wdrożono lokalne
  rozpoznawanie próśb objętych w całości gramatyką. Replay T013 poprawił wynik
  z 135/228 do 182/228, a `intent_054` z 0/3 do 3/3, bez pogorszenia
  poprawnych prób bazowych. Dla 27 prób ACC-11 zachowano brak wyszukania.
  Regresja techniczna 386/386. Wykonano powtórkę M01–M12 offline na kopii
  katalogu po T032. Wynik rozwojowy nie rozstrzyga ponownej akceptacji MVP.
  [Kontrakt, wyniki i plan ponownego pomiaru](routing-local.md).

- [x] **T032 — korekta danych receptur.** Przejrzano 180 receptur i wdrożono
  obie partie w `recipes_db`. Łącznie skorygowano 169 różnych receptur
  i dodano 24 koncepty. Druga partia obejmuje 155 receptur, 16 nowych
  konceptów i korektę flag soli morskiej. Po wdrożeniu potwierdzono 0 błędów
  walidatora i zgodność makro na porcję dla wszystkich 180 dań.
  Regresja na kopii przeszła 381/381. Sprawdzono backend i renderer
  w M01–M08 z oczekiwanymi argumentami. Pominięte wyszukania z pomiaru
  z modelem pozostają zakresem T031.
  [Zakres, założenia i weryfikacja](../../docs/reports/t032_catalog_corrections_2026-11-22.md).

- [x] **T013 — finalna ocena ACC-01–14.** Zakończono 21 listopada 2026 r.
  Autorka odrzuciła wersję `27ed9da` jako gotowe MVP.
  [Raport z decyzją i oceną wszystkich kryteriów](../../docs/reports/t013_mvp_acceptance_2026-11-21.md).
  Oceniany katalog pochodzi z próby T011. Obowiązują [kryteria akceptacji](acceptance.md)
  i [zestaw scenariuszy zatwierdzony w T010](final-evaluation-cases.md).
  - [x] **Kontrole offline.** Pełna regresja 380/380 bez pominięć, renderer 6/6,
    walidator katalogu 0 błędów, 16 ostrzeżeń i 9 informacji. [Dowody T013](verification.md#t013--wynik-pomiaru-routingu).
  - [x] **Ocena routingu ACC-09–11.** Zakończono wszystkie 696 ocen w obu trybach
    na regresji i holdoucie v2, przy 660 wywołaniach API. ACC-09 (poprawność)
    i ACC-10 (stabilność) są niespełnione. ACC-11 (granice obsługi) jest spełnione
    dla ustalonej próbki. [Wyniki i progi](verification.md#t013--wynik-pomiaru-routingu).
  - [x] **Wykonać końcową demonstrację M01–M12.** Zapisano 12 odpowiedzi i śladów.
    W M01–M09 wykonano 9 wywołań modelu. W M01, M02, M05, M07 i M08 zabrakło
    wymaganego wyszukania, więc demonstracja nie spełnia ACC-14. W M03, M04 i M06
    backend zwrócił przepisy. M09 zakończył się oczekiwanym brakiem wyszukania.
    W M10–M12 aplikacja obsłużyła trzy kontrolowane awarie offline.
    [Odpowiedzi z demonstracji](../../dokumentacja%20pracy/T013_20261120_224518/M01-M12_20261120_231852_451311/odpowiedzi.md).
  - [x] **Ocena odpowiedzi (ACC-12).** Autorka oceniła M01–M12 i zatwierdziła korekty.
    ACC-12 niespełnione: w M03, M04 i M06 listy składników są niekompletne i sprzeczne z instrukcjami.
    W R030 autorka potwierdziła w bazie błędne przypisanie 100 g konceptu C002 (ketchup).
    [Karta A–H z uzasadnieniami i śladami](../../dokumentacja%20pracy/T013_20261120_224518/M01-M12_20261120_231852_451311/karta-oceny.md).
  - [x] **Raport T013.** Zapisano dowody i status dla każdego kryterium, ograniczenia pomiaru
    i decyzję autorki. Przegląd R030 wykazał dodatkowo niespełnienie ACC-01.

- [x] **T001 — zakres i decyzje.** Ustalono brak nowych funkcji, jedną markę,
  samodzielne zapytania oraz DEC-01–03. Szczegóły wymagają rozwinięcia przed kodowaniem.
- [x] **T002 — kryteria i progi.** Zapisano ACC-01–14, zaakceptowane progi
  90%/85% i pełne przejście uzgodnionych testów. Zestawy do końcowej oceny zamrożono później w T010.
- [x] **T003 — punkt odniesienia.** Zapisano środowisko, kopię danych i
  [raport bazowy](../../docs/reports/baseline_2026-10-22.md): 216 testów,
  brak pominięć, renderer 6/6, walidator 0 ERROR / 20 WARNING / 9 INFO.
- [x] **T004 — organizacja SDD.** Rozdzielono aktywne specyfikacje, materiały
  techniczne, raporty i archiwum; dodano indeksy i poprawiono referencje.
- [x] **T005 — wymagania integralności i błędów.** Wykonano 2026-11-03.
  W `spec.md` zapisano INT-01–INT-04, ERR-01–ERR-05 i SC-01–SC-12,
  powiązania ACC oraz granice zmian w `plan.md`. Mapa weryfikacji rozdziela
  istniejące dowody i planowane scenariusze. Bez zmian kodu i danych.
- [x] **T006 — testy i poprawki DEC-02/03.** Wykonano 2026-11-03.
  Wdrożono INT/ERR, dodano scenariusze SC. Końcowa regresja: 230 testów,
  0 błędów i pominięć; renderer 6/6, walidator 0 ERROR / 20 WARNING / 9 INFO.
  [Raport i dowody](../../docs/reports/t006_2026-11-03.md). Dane i pięć SKU bez zmian.
- [x] **T008 — specyfikacja eksperymentu routingu.** Wykonano 2026-11-03.
  ROU-01–ROU-06, RSC-01–RSC-08, warianty V0/V1/V2 i protokół wyboru
  opisano w `spec.md` i `plan.md`. Offline sprawdzono 76 przypadków
  i planowane liczebności. Prompt, kod i zbiory bez zmian; 0 wywołań API.
- [x] **T009P — mały pilotaż V0/V2.** Wykonano 2026-11-03 po jednoznacznej zgodzie.
  120 wywołań raw, 0 błędów API i ucięć, jedna wersja modelu. Raport i decyzja
  zapisane; V2 nie przeszedł granic no_tool, aktywny prompt bez zmiany.
  Obliczenie kosztu z usage bez cache: 0,0452325 USD, rezerwa 0,2255679 USD.
  Nie zalicza końcowej akceptacji ani pełnej kampanii T009.

- [x] **T014 — poprawa routingu bez utraty granic obsługi.** Zakończono 2026-11-03.
  Zakres: ROU-07–ROU-10; zależność: zakończony T009P.
  Raport porównania, przegląd regresji i decyzja DEC-07 zapisane.
  V3 jest kandydatem, aktywny V0 pozostaje; zakończenie iteracji nie zalicza ACC.
  - [x] **T014.1 — specyfikacja i plan.** Zapisano wymagania, zależności,
    regułę oceny i granice zmian. Bez kodu, danych i wywołań API.
  - [x] **T014.2 — V3 i przygotowanie offline.** Wykonano 2026-11-03.
    Jeden akapit różnicy V2/V3, izolowana instrumentacja raw/application,
    10 nowych testów; pełna regresja 254/254 bez pominięć. Manifest i kosztorys
    według sekcji 7 planu; 0 rzeczywistych wywołań, aktywny V0 bez zmian.
    Dowody w sekcji T014.2 `verification.md`.
  - [x] **T014.3 — małe porównanie raw/application.** Wykonano 2026-11-03
    po poleceniu autorki. Zamrożone dane i reguła, 240 ocen / 216 wywołań,
    osobne wyniki i audyt; 0 błędów API/ucięć, bez holdoutu i ponawiania porażek.
    Kandydat V3; aktywny V0 bez zmian. Koszt z usage bez cache: 0,0845499 USD.
    [Raport](../../docs/reports/t014_3_routing_2026-11-03.md).
  - [x] **T014.4 — przegląd i decyzja o wdrożeniu.** Wykonano 2026-11-03.
    Potwierdzono kwalifikację V3 i integralność 26 plików dowodowych;
    przejrzano dispatch błędnej diety, odmowy i niestabilną regresję.
    DEC-07: pozostawić V0; potrzebna kolejna hipoteza. Kod bez zmian,
    0 nowych wywołań API; bez akceptacji MVP. Dowody w `verification.md`.

- [x] **T015 — kolejna iteracja routingu: specyfikacja i przygotowanie offline.**
  Wykonano 2026-11-03. Zapisano H-T015, RSC-09–RSC-12 i regułę T015-v1,
  następnie przygotowano V4 (jeden akapit ponad V3), profil porównania i testy.
  11 nowych testów, pełna regresja 265/265 bez błędów i pominięć;
  historyczny agregat T014 identyczny. Manifest 240 ocen / 216 wywołań,
  rezerwa 0,4310442 USD; 0 rzeczywistych wywołań. Aktywny V0 bez zmian.
  [Dowody](verification.md#t015--przygotowanie-v4-offline-zakończone).

- [x] **T016 — pomiar V0/V4 i przegląd kandydata.** Wykonano 2026-11-03
  po poleceniu autorki. 240 ocen / 216 wywołań, 0 błędów API i ucięć;
  kompletne wyniki, audyt i przegląd T015-v1. V4 raw 58/60, application 57/60,
  no_tool 18/18 w obu trybach, lecz regresja `intent_032` i trzy wywołania
  backendu z błędnym fish. DEC-08: V4 nie kwalifikuje się, pozostaje V0.
  Koszt z usage bez cache: 0,0888609 USD; ACC bez zmian.
  [Raport](../../docs/reports/t016_routing_2026-11-03.md).

- [x] **T017 — diagnoza relacji diet/protein i specyfikacja poprawki.**
  Zakończono 2026-11-16 offline. Zapisano diagnozę intent_032 bez
  przypisywania przyczynowości, ROU-12–17, macierz 12 kombinacji,
  28 scenariuszy DP, mapę istniejących kontrastów, H-T017 i T017-v1.
  Rozróżniono dopuszczenie od żądania, negacje i sprzeczności. Plan T021
  doprecyzowano o minimalną korektę INS-02 i wprowadzenia do przykładów.
  Kontrola parsera i niezmienności źródeł nie jest pomiarem modelu.
  Kod, prompty, dane i expected bez zmian; 0 wywołań API.
  [Kontrakt](spec.md#t017--kontrakt-interpretacji-diety-i-źródła-białka),
  [dowody i ograniczenia](verification.md#t017--diagnoza-i-kontrakt-zakończone).

- [x] **T018 — usunięcie konfliktu INS-01 w opisie narzędzia.** Wykonano
  2026-11-16 na polecenie autorki. ROU-11: wywołanie tylko dla obsługiwanej
  prośby, jawne wyjątki no_tool i pierwszeństwo nieobsługiwanego wymagania.
  Zmieniono wyłącznie opis funkcji; pola i struktura schematu identyczne.
  Pełna regresja 265/265 bez błędów i pominięć, API zablokowane.
  [Dowody](verification.md#t018--usunięcie-ins-01-zakończone).

- [x] **T019 — kontrakt odpowiedzi no_tool.** Zakończono 2026-11-17
  jako projekt: NTO-01–08, tabela decyzja → wykonanie → komunikat,
  MSG-01–08, 18 scenariuszy NTC i plan kontroli ACC-05/06/07/09/11.
  Wybrano brak nowego pola powodu: treść modelu jest ignorowana,
  a aplikacja zna tylko lokalny etap wykonania. Zachowano domyślne
  argumenty i rozróżnienie błędnej odmowy, blokady, awarii oraz pustego wyniku.
  W 12 kontrolach obecnej funkcji z atrapami potwierdzono również luki
  obsługi metadanych odpowiedzi; wdrożenie kontraktu otrzymało T022.
  Bez zmian kodu/promptów/expected i bez rzeczywistego API lub bazy.
  [Kontrakt](spec.md#t019--kontrakt-odpowiedzi-no_tool),
  [dowody i ograniczenia](verification.md#t019--kontrakt-no_tool-zakończony).

- [x] **T021 — przygotowanie V5: format V4 i kontrastowe przykłady.**
  Wykonano 2026-11-17 offline: V5 z 18 demonstracjami (14 tool, 4 no_tool),
  mapa D5-01–18, 12 odrębnych nowych przypadków i 20 zachowanych z pilota.
  Kontrola diffu, argumentów, kontrastów i rozdzielenia zapytań; 9 testów
  przygotowania. Osobny audyt zachowuje pięć fałszywych blokad z expected=tool.
  Manifest przewiduje 384 oceny / 354 wywołania, ale ma wykonanie wyłączone;
  rzeczywiste API=0, baza=0. Stan aplikacji T022 i ograniczenia są jawne.
  Kod aplikacji, schemat, V0–V4 i stare expected pozostały bez zmian.
  [Plik V5](../../evals/routing_prompts/V5.txt),
  [plan i mapa](plan.md#13-t021--przygotowanie-v5-dla-punktów-4-i-5-audytu),
  [dowody](verification.md#t021--przygotowanie-v5-offline-zakończone).

- [x] **T022 — wdrożenie kontraktu no_tool w aplikacji i diagnostyce.**
  Wykonano 2026-11-17: MSG-01, wspólny MSG-06 dla nieznanej funkcji,
  kontrola length/content_filter/refusal przed parserem i lookup oraz
  zgodna klasyfikacja raw/application w wersji T022-v1.
  Pełna regresja 283/283, bez pominięć; rzeczywiste żądania OpenAI i zapisy
  do katalogu zablokowane. Kontrole korzystały z odczytów PostgreSQL
  oraz izolowanej SQLite w pamięci. Pięć fałszywych blokad nadal jest błędami.
  V0–V5, schemat, parser preferencji, dane i expected bez zmian.
  Nowe manifesty zawierają hash walidacji; przygotowania T021 nie nadpisano.
  [Dowody i pokrycie NTC](verification.md#t022--wdrożenie-no_tool-zakończone).

- [x] **T023 — przygotowanie wykonania i porównanie V4/V5.**
  Zakończono 2026-11-17: instrumentacja, kompletny pomiar 02, audyt i DEC-13.
  V5 nie kwalifikuje się; aktywny V0 pozostaje, bez zaliczenia ACC.
  [Raport](../../docs/reports/t023_routing_2026-11-17.md),
  [dowody](verification.md#t023--porównanie-v4v5-zakończone).
  - [x] **T023.1 — instrumentacja, kontrole i plan.** 19 nowych testów,
    pełna regresja 302/302 bez pominięć, zamrożone źródła po T022,
    dokładne payloady, rezerwy i obsługa chwilowej blokady zapisu Windows.
    Generacje testowe na atrapach; brak zapisów do katalogu.
  - [x] **T023.2 — płatny pomiar po osobnej zgodzie.** Przerwany 01:
    262 oceny / 242 odpowiedzi API, zachowany bez wznowienia. Po poprawce
    i nowej zgodzie pełny 02: 384 oceny / 354 wywołania, 0 błędów technicznych,
    jeden resolved model. Koszt referencyjny obu prób bez cache 0,32163075 USD;
    wyniki jakości wyłącznie z 02, bez łączenia obserwacji.
  - [x] **T023.3 — raport i decyzja.** T017-v1 przeliczona niezależnie;
    V5 application 78/96 wobec V4 86/96, sześć regresji per-case i 13
    błędnych dispatch. Niezamówione fish 4 → 0 w obu trybach, ale intent_004
    i diag_004 nadal 0/3. DEC-13: pozostawić V0. Pięć fałszywych blokad
    pozostaje błędami osobnego audytu. W chwili zakończenia T023 zadania T009 i T012 były wstrzymane.

- [x] **T024 — poprawa fałszywych blokad preflight.** Zakończono 2026-11-17.
  PFL-01–07 i DEC-14: pięć znanych przypadków przechodzi preflight,
  zachowano dodatnie nieobsługiwane wykluczenia i pierwszeństwo alergii.
  12 nowych testów; pełna regresja 314/314 bez pominięć, SDK generacji
  i zapisy katalogu zablokowane. Przy poprawnej odpowiedzi podstawionej
  jeden dispatch; błędne no_tool nadal jest błędem decyzji. Audyt bez
  LLM nie zalicza modelu. Dawne etykiety i wyniki T021/T023 zachowano.
  [Dowody](verification.md#t024--poprawa-preflight-zakończona).

- [x] **T025 — projekt kontraktu interpretacji i podziału odpowiedzialności.**
  Zakończono 2026-11-18 jako projekt IR-1 (DEC-15). Wybrano wymuszone
  narzędzie przekazujące fakty bez katalogu, lokalną walidację i kompilator
  reguł. Opisano migrację legacy NTO, 20 scenariuszy IRC, schemat,
  fixture'y i ograniczenia kompletności rozpoznania. H-IR1 i IR1-D1
  oceniają całą warstwę względem świeżego V4, z semantyką jako priorytetem.
  Bez implementacji, promptu V6, zmiany modelu, SDK i bazy.
  [Projekt](interpretation-contract.md),
  [dowody](verification.md#t025--projekt-ir-1-zakończony).

- [x] **T026 — implementacja IR-1 offline.** Zakończono 2026-11-18.
  Walidator korzysta ze schematu T025; czysty kompilator przenosi reguły
  i defaulty do aplikacji, a adapter wymaga jednego calla interpretacyjnego.
  Wewnętrzny facts_v1 zachowuje preflight, parser, backend i renderer.
  33 nowe metody testowe, IRC-01–20, pełna regresja 347/347 bez pominięć;
  0 rzeczywistych żądań modelu, brak zapisów do katalogu. Zamrożono prompt,
  konfigurację i źródła kandydata. Domyślny legacy/V0 pozostaje; jakość
  rozpoznania przez model jest niezmierzona. [Dowody](verification.md#t026--implementacja-ir-1-offline-zakończona).

- [x] **T027 — mała diagnostyka warstwy IR-1.** Zakończono 2026-11-18.
  - [x] **T027.1 — przygotowanie.** 19 nowych metod, pełna regresja 366/366,
    przegląd adnotacji, payloady, runtime i kosztorys.
  - [x] **T027.2 — pomiar po osobnej zgodzie.** 72/72 SDK, 0 błędów
    API/metadanych, jeden resolved model, bez retry/resume.
  - [x] **T027.3 — raport i decyzja.** IR-1 raw 22/36 wobec V4 26/36,
    fakty 19/36, pięć regresji i 11 błędnych symulowanych dispatch w replay.
    DEC-16: brak kwalifikacji IR1-D1, pozostawić legacy/V0. Koszt
    referencyjny bez cache 0,026496 USD. [Raport](../../docs/reports/t027_interpretation_2026-11-18.md),
    [dowody](verification.md#t027--diagnostyka-zakończona).

- [x] **T028 — projekt kompletności ekstrakcji.** Zakończono 2026-11-18.
  DEC-17 wybiera CMP-1: ograniczoną kontrolę sygnałów przed dispatch,
  bez dopisywania faktów i zmiany wire IR-1. Porównano listę faktów,
  jawne grupy pól oraz reguły domenowe. Określono stany, lokalne operatory,
  defaulty, MSG-06 i diagnostykę coverage. 35 kontrastów z trzema znanymi
  ograniczeniami, CMP-01–12 i plan T029. Bez runtime, promptu, SDK i bazy.
  [Projekt](interpretation-completeness.md),
  [dowody](verification.md#t028--projekt-cmp-1-zakończony).

- [x] **T029 — implementacja CMP-1 i replay offline.**
  Tryb wewnętrzny `facts_checked_v1` zatrzymał 14 błędnych propozycji wyszukania,
  w tym 11 przechodzących przez preflight. Zero nowych blokad poprawnych
  wyników na 36 zapisanych odpowiedziach. Pełna regresja 372/372.
  [Raport T029](../../docs/reports/t029_completeness_2026-11-18.md).

- [x] **T020 — projekt obsługi wielu celów żywieniowych.** Ustalono
  kwalifikację według wszystkich wymagań, ranking jednej lub dwóch
  preferencji, kontrakt v2 i zgodność pojedynczych celów. G01–G13 określają
  oczekiwane wyniki. Implementację zaplanowano po MVP.
  [Projekt i scenariusze](nutrition-goals.md).

- [x] **T007 — przegląd używanych konceptów z ostrzeżeniami kcal.**
  Potwierdzono cztery korekty w PostgreSQL i ich odtworzenie. Kolumna
  węglowodanów dla tych rekordów odpowiada pozycji „Węglowodany” z Fitatu.
  [Raport T007](../../docs/reports/t007_nutrition_2026-11-18.md).

- [x] **T010 — końcowe zestawy oceny.** Autorka 2026-11-18 zatwierdziła
  40 przypadków holdoutu v2 i 12 scenariuszy ręcznych. Zweryfikowano skróty
  i zamrożono oba zestawy do T013. [Zapis decyzji](verification.md#t010--przygotowanie-zestawów).

- [x] **T011 — odtworzenie i instrukcja.** Odtworzono backend i katalog
  w osobnym środowisku i bazie. Walidacja przeszła, wyniki M01 są identyczne.
  [Dowody T011](verification.md#t011--odtworzenie-backendu).

- [x] **T012 — podstawa makro pięciu SKU, DEC-04.** Autorka zdecydowała o czasowym
  pominięciu pięciu produktów. Sprawdzono zgodność zamienników generycznych,
  makro oraz wpływ na demonstrację. 19 listopada przywrócono Majonez Dekoracyjny
  400 ml po przyjęciu tabeli producenta na 100 g. Obsługę czterech wariantów
  na 100 ml wdrożono w T030. [Raport T012](../../docs/reports/t012_sku_nutrition_basis.md).

- [x] **T030 — ilości w ml dla wybranych wariantów receptur.** Wdrożono
  objętość dla Majonezu Wegańskiego, Sosu Czosnkowego 300 ml i dwóch gotowych
  wywarów. Sprawdzono rachunek na porcję, zachowanie przy braku objętości,
  ograniczenia dietetyczne i tekst odpowiedzi. [Wyniki i zakres pomiaru](../../docs/reports/t012_sku_nutrition_basis.md).

## Wstrzymane

- [ ] **T009 — eksperyment routingu.** Stan: **offline gotowe; płatny etap wstrzymany przez autorkę**.
  Instrumentacja w `a1f7583`; 240 testów bez błędów i pominięć. Manifest
  kampanii `_01` przygotowany, 0 faktycznych wywołań API. Uruchomienie
  odrzucone przez automatyczną kontrolę; następnie autorka wybrała wyłącznie
  przygotowanie offline. Nie uruchamiać kampanii. Dopiero po jawnym wznowieniu,
  ponownej walidacji lub zamrożeniu aktualnych wejść:
  3 rundy raw/application na regresji,
  odrębne raporty i wybór według ustalonej reguły. Nie używać holdoutu
  ani nie wykonywać tekstowego JSON-a jako fallbacku. Gotowe po raporcie
  porównania i decyzji. [Przygotowanie T009](../../docs/reports/t009_preparation_2026-11-03.md)
  · [raport ukończonego pilotażu T009P](../../docs/reports/routing_pilot_2026-11-03.md).

## Aktualizacja

### Ustalenia audytu dotyczące przykładów

- **Punkt 4 / INS-04:** dla nowego kandydata zachować format V4.
- **Punkt 5 / INS-05:** wymienić zestaw na przykłady kontrastowe w V5.

T021 wykonało przygotowanie po T017/T019: demonstracje są oddzielone od
diagnostyki, a znane fałszywe blokady mają osobny audyt. T023 zakończyło
pomiar i przegląd: DEC-13 odrzuca V5 według T017-v1, pozostawiając V0.
Wynik nie zamyka problemów routingu; kolejna iteracja wymaga osobnego zadania.

Nowa istotna czynność otrzymuje ID i warunek ukończenia. Wykonane zadanie
wskazuje dowód. Autorka wznowiła T012 18 listopada 2026 r.
