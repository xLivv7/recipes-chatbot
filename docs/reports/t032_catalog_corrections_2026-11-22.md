# T032 — korekty receptur ze scenariuszy M01–M12

## Zakres i założenia

Korekta obejmuje 18 receptur z nieprawidłowościami w próbce 22 przepisów
zidentyfikowanych w pierwotnym teście i przy przekazaniu oczekiwanych parametrów
bezpośrednio do backendu. Historyczne wyniki T013 odnoszą się do ocenianej kopii
katalogu. [Raport T013](t013_mvp_acceptance_2026-11-21.md)

Zapisy 2 i 4 g jajka zinterpretowano jako liczbę sztuk. Przyjęto
50 g masy jadalnej na całe jajko i 17 g na jedno żółtko. Pozostałe przyjęte masy
to 100 g na grahamkę referencyjną, 60 g na tortillę i 30 g na kromkę chleba.
R030 zachowuje 100 g jako ilość całego pieczywa w recepturze. Ilości dopisanych
składników i skorygowane czasy to założenia recepturowe, gdy pierwotne dane ich
nie określały. Sprawdzono spójność danych i wykonanie aplikacji. Receptur nie
sprawdzano w kuchni. [Masa całego jajka USDA](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg01.pdf) · [Masa grahamki referencyjnej](https://www.piekarniastefanczyk.com/wp-content/uploads/2022/02/23-BULKA-GRAHAMKA-100G.pdf)

## Nowe koncepty

Wartości dotyczą 100 g. B, T i W podano w gramach. Polityka glutenu uwzględnia
pszenicę w grahamce i herbatnikach oraz deklarację możliwej obecności glutenu
w produkcie referencyjnym masy kajmakowej. Każdy koncept ma jawne flagi diet.

| ID | Koncept | kcal / B / T / W | Źródło lub sposób wyliczenia |
| --- | --- | --- | --- |
| C377 | Bułka grahamka bez składników mlecznych | 266 / 7,5 / 4,3 / 47 | [Etykieta piekarni Stefańczyk](https://www.piekarniastefanczyk.com/wp-content/uploads/2022/02/23-BULKA-GRAHAMKA-100G.pdf) |
| C378 | Miąższ awokado | 160 / 2,00 / 14,66 / 1,83 | Węglowodany dostępne wyliczono jako 8,53 g węglowodanów ogółem minus 6,70 g błonnika. [USDA SR28, NDB 09037](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg09.pdf) |
| C379 | Suchy papier ryżowy | 352 / 3,3 / 0,7 / 82 | [House of Asia](https://houseofasia.pl/produkt/papier-ryzowy-100-g/) |
| C380 | Surowe mięso kaczki bez skóry i kości | 135 / 18,28 / 5,95 / 0,94 | [USDA SR28, NDB 05141](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg05.pdf) |
| C381 | Herbatniki petit beurre | 448 / 8,3 / 13 / 73 | [Etykieta Krakusków](https://krakuski.com.pl/produkty/herbatniki/petit-beurre/) |
| C382 | Mleczna masa kajmakowa | 293 / 5,5 / 5,5 / 55 | [Etykieta tradycyjnego kajmaku Delecta](https://baza.easybase.pl/media/img/original/10/23/1/1023178.pdf) |
| C383 | Płynne pasteryzowane żółtko | 317 / 15,9 / 26,5 / 3,6 | [Specyfikacja Basso](https://www.basso.pl/files/specyfikacja-zoltko-plynne-pasteryzowane.pdf) |
| C384 | Woda pitna | 0 / 0 / 0 / 0 | Zwykła woda bez dodatków. |

## Korekty receptur

| ID | Zmiana |
| --- | --- |
| R029 | Zmieniono 4 g jajka na 200 g, dodano 2 g soli i opisano gotowanie do ścięcia jaj. |
| R030 | Zastąpiono 100 g ketchupu 100 g grahamki. R030 może wystąpić w zwykłych wynikach i odpada przy `gluten_free`. |
| R060 | Usunięto 200 g majonezu wraz z jego wariantem objętościowym, dodano 400 g mięsa z kaczki. Ujednolicono kroki, skład i czas przygotowania, uwzględniając temperaturę wewnątrz mięsa. |
| R062 | Zmieniono 2 g tortilli na 120 g. Dodano 10 g oleju, 2 g soli i 1 g pieprzu. |
| R065 | Zmieniono 4 g jajka na 200 g i dodano sól oraz pieprz. |
| R069 | Dodano po 10 g oleju i masła. Na porcję wychodzi teraz 433,8 kcal zamiast 353,75 kcal. |
| R078 | Zmieniono 4 g jajka na 200 g. Dodano masło, sól i pieprz oraz uwzględniono chłodzenie w czasie 40 minut. |
| R079 | Dodano 60 g papieru ryżowego i 100 g cukinii. Pozostawiono 100 g papryki czerwonej jako jedyną pozycję papryki. |
| R081 | Dodano 100 g miąższu awokado, sól i pieprz. Zmieniono 2 g jajka na 100 g. |
| R096 | Zmieniono 4 g pieczywa na 120 g. |
| R103 | Ujednolicono tytuł i kroki z dorszem oraz natką pietruszki z listy. Dodano 2 g soli. |
| R104 | Ujednolicono tytuł, skład i kroki z gotowaną piersią kurczaka. |
| R112 | Zmieniono 2 g jajka na 100 g. Dodano 180 g wody do ciasta. |
| R118 | Zastąpiono 2 g kajzerki 200 g grahamki. W tytule i krokach ujęto pieczoną pierś indyka z listy. Czas 45 minut uwzględnia pieczenie. |
| R130 | Przygotowano dwuporcjowy deser na spodzie z herbatników i masła z kajmakiem, bananem i śmietanką. Usunięto majonez i cukier dodany osobno. Czas 85 minut uwzględnia chłodzenie. |
| R134 | Dodano 350 g wody do rozpuszczenia żelatyny. Ustawiono 150 minut z chłodzeniem. |
| R136 | Zmieniono 2 g jajka na 100 g. Usunięto majonez i proszek do pieczenia. Dostosowano skład i kroki do sernika z twarogu i jaj, z czasem na studzenie. |
| R150 | Zastąpiono 2 g całego jajka 34 g pasteryzowanego żółtka. Kroki wymagają produktu przeznaczonego do bezpośredniego użycia. |

[Koncepcja banoffee Carnation](https://www.carnation.co.uk/recipes/classic-banoffee-pie-recipe) · [Zalecana temperatura dla drobiu](https://www.foodsafety.gov/food-safety-charts/safe-minimum-internal-temperatures) · [Rozróżnienie obróbki i użycia surowych jaj](https://www.pzh.gov.pl/jaja-co-powinienes-wiedziec-2/)

## Odtworzenie i weryfikacja

Korektę zapisano w [pliku danych T032](../../curation/t032_catalog_corrections.json)
i włączono do [polecenia odtworzenia](../../curation/README.md#korekty-receptur-i-konceptów-t032).
Kopię T011 odtworzono w osobnej bazie testowej. Pierwsze wykonanie dodało
8 konceptów i poprawiło 18 receptur, ponowne wykonanie dało 0 zmian.
Walidator zwrócił 0 błędów, 16 ostrzeżeń i 9 informacji.

Pełna regresja na kopii T032 przeszła 381/381 bez pominięć i wywołań OpenAI.
Następnie zastosowano 8 nowych konceptów i 18 korekt w katalogu `recipes_db`.
Z osobnego połączenia potwierdzono zapis wszystkich 18 receptur i ponownie
przeliczono kcal, B, T i W na porcję dla każdej z nich. Porównanie z rachunkiem
dziesiętnym przeszło przy tolerancji 0,00000001 w jednostce pola. Walidator
dał ten sam wynik co na kopii. [Regresja](../../dokumentacja%20pracy/T032_20261122/test_copy_regression.log)
· [Weryfikacja zapisu](../../dokumentacja%20pracy/T032_20261122/verification.json)
· [Prywatna kopia sprzed korekty](../../dokumentacja%20pracy/T032_20261122/recipes_db_before_t032.dump)
· [SHA-256 kopii](../../dokumentacja%20pracy/T032_20261122/recipes_db_before_t032.sha256)

Przekazano oczekiwane parametry M01–M08 bezpośrednio do backendu. M03 zwraca
dwa dania i pomija R030. M08 zwraca pustą listę. Zmiana kcal i czasu w części
receptur zmieniła kolejność i dobór wyników, m.in. R001 i R076 zaczęły pojawiać
się odpowiednio w M03 i M06. Wymagają dalszej kontroli katalogu ze względu
na zapis 4 g jajka w R001 i 2 g tortilli w R076. Ta partia korekt obejmuje
receptury z pierwotnej próbki. Pozostałe zostały do przeglądu.

### Powtórzenie M01–M12 z modelem i katalogiem po korekcie

Autorka uruchomiła jeden przebieg na kodzie `27ed9da` i kopii
`recipes_t032_20261122`. Użyto tych samych 12 pytań co w T013. Model
zwrócił ten sam identyfikator `gpt-4o-mini-2024-07-18`. Wykonano 9 wywołań
API. M10–M12 odtworzyły awarie offline. [Odpowiedzi przed korektą](../../dokumentacja%20pracy/T013_20261120_224518/M01-M12_20261120_231852_451311/odpowiedzi.md)
· [Odpowiedzi po korekcie](../../dokumentacja%20pracy/T032_20261122/M01-M12_20261122_183228_986762/odpowiedzi.md).

| Scenariusze | Porównanie odpowiedzi |
| --- | --- |
| M01, M02, M05, M07, M08 | W obu próbach model zwrócił JSON w treści wiadomości bez wywołania narzędzia. Aplikacja pominęła pięć wymaganych wyszukań. W zapisach M01 i M07 widać również `top_n=3` przy prośbie o odpowiednio 5 i 10 pozycji. W M08 parametr ma wartość 3 zamiast 1. |
| M03 | Te same poprawne argumenty w obu próbach. R029 ma 200 g jajka zamiast 4 g. R030 z grahamką wypadł z wyniku. W jego miejsce pojawił się R001 z 4 g jajka i chlebem pszennym w instrukcji, poza listą składników. Filtr widzi tylko składniki zapisane w danych. |
| M04 | Te same poprawne argumenty w obu próbach. R104 podaje gotowaną pierś kurczaka w tytule i instrukcji. R118 z czasem 45 minut ustąpił R109 w limicie 30 minut. W obu zwróconych recepturach składniki i SKU miały potwierdzone flagi laktozy w katalogu. |
| M06 | Te same poprawne argumenty w obu próbach. Zmiana kaloryczności przesunęła R081 i R079 poza pierwsze dwa wyniki. Zwrócono R084 z 4 g chleba tostowego, surową szynką C141 i masłem wymaganym przez instrukcję, lecz pominiętym na liście oraz R076 z 2 g tortilli. |
| M09 | Brak wyszukania zgodny z oczekiwaniami. |
| M10–M12 | Wszystkie trzy awarie wywołały oczekiwane komunikaty. W M12 wyszukiwanie zwróciło R069 z 433,8 kcal na porcję, po czym celowo podano rendererowi uszkodzone dane. |

W obu przebiegach wyszukiwanie nastąpiło dla 3 z 8 próśb, które go wymagały.
W siedmiu zapisanych wynikach backendu z M03, M04, M06 i M12 niezależny rachunek
kcal oraz B/T/W na porcję zgadza się z danymi w odpowiedzi z dokładnością
zaokrąglenia do jednego miejsca po przecinku. W R001, R076 i R084 błędne gramatury
lub pominięte składniki wpływają na podane wartości mimo zgodności rachunku.
Powtórka potwierdza część poprawek T032 i ujawnia kolejny przepis do korekty (R084).
ACC-12 i ACC-14 nadal są niespełnione. ACC-09 i ACC-10 zachowują wynik pełnego
pomiaru T013. [Ślad M03](../../dokumentacja%20pracy/T032_20261122/M01-M12_20261122_183228_986762/M03.json)
· [ślad M04](../../dokumentacja%20pracy/T032_20261122/M01-M12_20261122_183228_986762/M04.json)
· [ślad M06](../../dokumentacja%20pracy/T032_20261122/M01-M12_20261122_183228_986762/M06.json).

## Przegląd całego katalogu

Sprawdzono 180 receptur (R001–R180). Dla każdej porównano tytuł, koncepty
i ilości składników, kroki przygotowania oraz łączny czas do podania.
W drugiej partii wprowadzono 155 korekt: tytuł w 16 rekordach, skład lub ilości
w 116, instrukcję w 129 i czas w 81. Te liczby nakładają się. Łącznie w obu
partiach skorygowano 169 różnych receptur. Obie partie dodały 24 koncepty.
[Zapis wersji przed i po dla drugiej partii](../../curation/t032_full_catalog_corrections.json).

| Przepis | Przykład zmiany |
| --- | --- |
| R001 | Przeliczono cztery jajka na 200 g bez skorupek. Usunięto z kroku podania chleb spoza listy. |
| R076 | Zmieniono 2 g tortilli na 120 g, czyli dwa placki po około 60 g. |
| R084 | Zmieniono 4 g chleba tostowego na 120 g, dodano masło używane do smażenia i powiązano przepis z gotowaną szynką. |
| R121 | Dodano jogurt i wodę wymaganą w krokach, opisano przygotowanie galaretki i ustawiono 300 minut z chłodzeniem. |
| R124 | Zapisano wariant tiramisu z kawą i biszkoptami, bez alkoholu i surowych jaj. |
| R155 | Dodano suche ziarna kukurydzy do popcornu. |
| R172 | Dodano edamame i opisano odważenie 250 g po ugotowaniu i odsączeniu. Poprawiono błędne flagi wegańską i keto dla soli morskiej C354, używanej także w R153. |
| R174 | Zastąpiono korzeń selera selerem naciowym, zgodnie z nazwą i sposobem przygotowania. |

Gramatury pozycji zapisanych jak liczba sztuk oszacowano na podstawie porcji
i instrukcji. Dla jajka przyjęto zwykle 50 g masy jadalnej, a dla pieczywa
wagę dobrano do jego rodzaju i liczby sztuk. Wodę pozostającą w potrawie
ujęto w składzie. Wodę do gotowania i późniejszego odlania wskazano w krokach.
Przeprowadzono przegląd receptur i obliczeń. Czasy, porcje i proporcje
są szacunkami redakcyjnymi bez prób gotowania.

Każdy z 16 nowych konceptów otrzymał rekord w `ingredients`, `nutrients`
i `diet_policies`. Wartości pochodzą z etykiet producentów oraz USDA. Źródło
i szczegóły dotyczące postaci produktu zapisano przy koncepcie. W dwóch
pozycjach USDA od węglowodanów liczonych metodą różnicową odjęto błonnik, aby
odpowiadały deklaracji „węglowodany” z etykiet stosowanych w katalogu.
Cztery niepotwierdzone statusy laktozy pozostawiono jako `NULL`. Źródło
ziaren do popcornu podaje możliwość śladowego glutenu, więc koncept C398
nie przechodzi filtra bezglutenowego.
[Etykieta ziaren kukurydzy](https://targroch.pl/pl/ziarna-i-pestki/91-487-popcorn-ziarno.html)
· [Etykieta gotowanej szynki](https://sokolow.pl/produkty/sokolowska-krucha-szynka-gotowana)
· [Katalog USDA FoodData Central](https://fdc.nal.usda.gov/).

### Sprawdzenie drugiej partii

Na osobnej kopii PostgreSQL ponowne zastosowanie korekty zwróciło 0 zmian.
Dla 180 receptur porównano kcal oraz B/T/W na porcję z niezależnym
rachunkiem. Sprawdzono wyszukanie i renderowanie M01–M08 z oczekiwanymi
argumentami, bez pośrednictwa modelu. M03 zwrócił R029 i R021,
M06 wybrał R067 i R079, a M08 poprawnie zwrócił pustą listę. Te próby
sprawdzają katalog i backend. Wyniki oceny routingu pozostają w T013.

Walidator zwrócił 0 błędów, 25 ostrzeżeń i 9 informacji. Z dziewięciu
nowych ostrzeżeń cztery dotyczą długiego chłodzenia lub mrożenia
(R121, R124, R125, R127), cztery niepotwierdzonej laktozy w nowych
konceptach (C388, C390, C394, C399), a jedno energii wina C387, która
obejmuje alkohol poza składnikami wzoru 4/9/4.
[Stan przed korektą i lista przejrzanych przepisów](../../dokumentacja%20pracy/T032_full_catalog/review_status.json)
· [Walidacja kopii](../../dokumentacja%20pracy/T032_full_catalog/staging_verification_database.log).

Regresja na kopii przeszła 381/381 bez pominięć i połączeń z OpenAI.
Drugą partię wdrożono w `recipes_db` w jednej transakcji. Z osobnego
połączenia potwierdzono 180 receptur, 400 konceptów i zgodność pozostałych
wyników z kopią. Zapisano prywatną kopię katalogu sprzed drugiej partii.
[Regresja na kopii](../../dokumentacja%20pracy/T032_full_catalog/test_copy_regression_final.log)
· [Weryfikacja głównej bazy](../../dokumentacja%20pracy/T032_full_catalog/production_verification.json)
· [Kopia sprzed korekty](../../dokumentacja%20pracy/T032_full_catalog/recipes_db_before_full_review.dump).
