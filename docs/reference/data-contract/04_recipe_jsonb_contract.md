# Kontrakt JSONB przepisow

[Powrot do indeksu](README.md)

## `recipes.ingredients_data`

Minimalny poprawny ksztalt:

```json
[
  {
    "concept_id": "C001",
    "grams": 80
  }
]
```

Reguly:

- lista nie moze byc pusta,
- kazdy element musi byc obiektem,
- `concept_id` musi byc tekstem i wskazywac istniejacy koncept,
- pozycja ma dodatnią ilość w `grams`, `sku_ml` albo w obu polach jako warianty,
- ilości dotyczą całego przepisu,
- nowy wariant w ml ma `sku_form` (`as_sold` lub `prepared`) i zgodny produkt
  na 100 ml wskazany przez regułę doboru.

Starsze pozycje z ilością w obu jednostkach mogą mieć samo `sku_ml` jako
oznaczenie wariantu objętościowego. Zapis nowych przepisów i ich publikację
opisuje [kontrakt panelu](../../../specs/003-management-panel/catalog-contract.md#przepisy).

## `recipes.steps_pl`

Minimalny poprawny ksztalt:

```json
[
  "Pokroj warzywa.",
  "Wymieszaj skladniki.",
  "Podawaj od razu."
]
```

Reguly:

- lista nie moze byc pusta,
- kazdy krok musi byc niepustym tekstem,
- kroki nie powinny odnosic sie do skladnikow, ktorych nie ma w `ingredients_data`,
- kroki nie powinny zawierac nazw SKU, jezeli brandyfikacja ma byc dynamiczna.

## Kryteria blokujace dla walidatora

Walidator powinien zwracac `ERROR`, gdy:

- `ingredients_data` nie jest lista,
- `ingredients_data` jest pusta,
- element listy nie jest obiektem,
- brakuje `concept_id`,
- brakuje obu pól ilości,
- podana ilość w g lub ml jest nieliczbowa lub niedodatnia,
- pozycja wyłącznie w ml nie ma poprawnego `sku_form`,
- `concept_id` nie istnieje w `ingredients`,
- `steps_pl` nie jest lista,
- `steps_pl` jest pusta,
- krok przepisu jest pusty albo nie jest tekstem.
