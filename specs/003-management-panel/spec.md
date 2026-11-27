# Specyfikacja — panel zarządzania

Wersja 0.1 · 27 listopada 2026 r.

[Kryteria](acceptance.md) · [Plan](plan.md) · [Zadania](tasks.md) · [Weryfikacja](verification.md)

## Cel

Autorka może zarządzać katalogiem i wyglądem widgetu z jednego panelu. Panel
jest stroną startową lokalnego demonstratora. Obecna strona kulinarna
pełni rolę przykładowej witryny marki i jest dostępna z zakładki
**Podgląd widgetu**, także w pełnym widoku.

## Zakres lokalny

| ID | Wymaganie | Przykład |
| --- | --- | --- |
| ADM-01 | Panel działa na `localhost` dla demonstracyjnego Winiary. Udostępnia zakładki **Przepisy**, **Produkty**, **Wygląd widgetu** i **Podgląd widgetu**. | Po wejściu widać listę przepisów i przycisk **Dodaj przepis**. |
| ADM-02 | Autorka może przeglądać produkty marki i dodawać SKU powiązane z istniejącym konceptem. Formularz weryfikuje powiązanie, dane odżywcze i podstawę ilościową według kontraktu danych. | Panel przyjmuje poprawny produkt, a przy braku podstawy dla wartości odżywczych wskazuje błąd. |
| ADM-03 | Autorka może dodać i podejrzeć przepis z kategorią, czasem, porcjami, składnikami z ilościami i jednostkami oraz kolejnymi krokami. Backend sprawdza zgodność danych przed zapisem. | Formularz wskazuje brakujący koncept i pozwala poprawić recepturę. |
| ADM-04 | Zapisane dane można udostępnić działającemu widgetowi przez jawne odświeżenie katalogu opisane w panelu. | Dodany przepis można znaleźć za pomocą pytania testowego po odświeżeniu katalogu. |
| ADM-05 | Autorka ustawia kolor główny i tło, czcionkę z listy, rozmiar tekstu i szerokość okna na komputerze. Podgląd pokazuje dymek i okno czatu, a po zapisie widget używa tych ustawień. | Zmiana koloru jest widoczna w podglądzie przed zapisem i po ponownym otwarciu strony po zapisie. |

Koncepty składników, rozbudowana edycja reguł SKU i usuwanie wpisów mogą być
przedmiotem osobnego rozszerzenia. Zapis w panelu i odświeżenie katalogu
podlegają [dotychczasowemu kontraktowi danych](../../docs/reference/data-contract/README.md).

## Docelowy SaaS

Jedna hostowana aplikacja udostępnia wspólny panel. Administrator marki
zarządza katalogiem, motywem i dostępem swojego zespołu. Operator SaaS
zakłada przestrzenie marek, zaprasza pierwszych administratorów i otwiera
podgląd wybranej marki. Serwer sprawdza członkostwo i uprawnienia przy każdym
odczycie i zapisie. Publiczny widget korzysta z opublikowanego katalogu
i motywu przypisanej marki. Drugi katalog testowy może należeć do fikcyjnej
marki. Zakres wdrożenia produkcyjnego i jego termin pozostają do ustalenia.
