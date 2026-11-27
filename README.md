# Branded Recipe Chatbot

Prototyp asystenta kulinarnego dla marki spożywczej, rozwijany w ramach pracy
inżynierskiej. Projekt ma lokalny widget z katalogiem Winiary. Kolejny
etap obejmuje panel do zarządzania katalogiem i wyglądem widgetu.

## Od czego zacząć

| Potrzeba | Dokument |
| --- | --- |
| Co obejmuje panel zarządzania i od czego zaczynamy? | [Specyfikacja panelu](specs/003-management-panel/spec.md) · [Zadania etapu 003](specs/003-management-panel/tasks.md) |
| Jak działa lokalny widget? | [Specyfikacja demonstracji widgetu](specs/002-widget-pilot/spec.md) |
| Co budujemy i jakie decyzje obowiązują? | [Specyfikacja MVP](specs/001-mvp-stabilization/spec.md) |
| Po czym poznamy gotowość MVP? | [Kryteria akceptacji](specs/001-mvp-stabilization/acceptance.md) |
| W jakiej kolejności pracujemy? | [Plan](specs/001-mvp-stabilization/plan.md) |
| Co zrobiono, co dalej, co wstrzymano? | [Zadania](specs/001-mvp-stabilization/tasks.md) |
| Jakie są testy i luki? | [Mapa weryfikacji](specs/001-mvp-stabilization/verification.md) |
| Jak działa kod i gdzie są materiały techniczne? | [Dokumentacja](docs/README.md) |

## Obecna architektura

Zapytanie po polsku → lokalna kontrola zakresu → lokalna interpretacja
jednoznacznych próśb lub GPT-6 Sol z kontraktem V0 → walidacja →
deterministyczne rekomendacje i SKU → obliczenie makro → lokalny renderer.

Backend korzysta z Python, SQLAlchemy i PostgreSQL. Zapytania poza lokalną
gramatyką interpretuje model. Końcowe przepisy formatuje renderer z danych
katalogu. [Architektura](docs/architecture.md).

## Uruchomienie lokalne

Potrzebne są środowisko Python, istniejąca baza PostgreSQL i konfiguracja
`DATABASE_URL` oraz `OPENAI_API_KEY` w lokalnym `.env`. Nie zapisuj sekretów
w repozytorium. Dane są poza Git; sam klon nie odtworzy katalogu.

```powershell
venv\Scripts\python.exe main.py
```

Domyślnie aplikacja używa GPT-6 Sol z `reasoning_effort="none"` i limitem
odpowiedzi 384 tokenów dla zapytań przekazanych do API. Przykładowe zapytanie
może naliczyć koszt. [Weryfikacja](docs/reports/t002-00_sol_routing_2026-11-25.md).
Przykład jest zapisany w `main.py`; nie jest to interaktywna konsola.
Stan bazowy opisuje [raport](docs/reports/baseline_2026-10-22.md).

### Lokalny panel i API widgetu

Po zainstalowaniu zależności z `requirements.txt` uruchom serwer w katalogu
projektu.

```powershell
venv\Scripts\python.exe -m uvicorn widget_api:app --host 127.0.0.1 --port 8000 --no-access-log
```

Otwórz [panel zarządzania](http://127.0.0.1:8000/) i wybierz zakładkę
**Podgląd widgetu**. Możesz też wejść na
[stronę demonstracyjną](http://127.0.0.1:8000/demo/winiary) w pełnym widoku.
Dymek **Otwórz czat** otwiera widget. Okno można zwinąć przyciskiem
zamknięcia lub klawiszem Escape. Kolejne pytania i odpowiedzi są widoczne
do odświeżenia strony. Odpowiedź samego endpointu można sprawdzić
w drugim terminalu.

```powershell
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/api/v1/recommendations' `
  -ContentType 'application/json; charset=utf-8' -Body '{"message":"Podaj jeden lunch."}'
```

[Pola i statusy odpowiedzi](specs/002-widget-pilot/http-contract.md).

Aby włączyć zapis produktów i przepisów, przygotuj katalog w bazie wskazanej
przez `DATABASE_URL`. W katalogu projektu uruchom poniższą komendę, a następnie
uruchom ponownie Uvicorn.

```powershell
.\venv\Scripts\python.exe .\prepare_admin_catalog.py
```

Komenda tworzy początkową publikację dla czatu i przygotowuje historię
zapisów. Ponowne uruchomienie komendy zachowuje aktywną wersję. W zakładce
**Produkty** oraz **Przepisy** wybierz **Edytuj** lub **Usuń** przy
wybranym wpisie. Usunięcie wymaga potwierdzenia. Przed zapisaniem
przepisu możesz sprawdzić składniki i kroki w podglądzie formularza.
Zmiany trafiają do katalogu roboczego.

W zakładce **Historia katalogu** wybierz **Opublikuj katalog**, aby
czat korzystał z zapisanych zmian od kolejnego pytania. **Cofnij zapis**
przywraca wersję roboczą sprzed ostatniego zapisu. **Cofnij publikację**
przełącza czat na poprzednią publikację. W historii możesz też wskazać
konkretną kopię roboczą lub wcześniejszą publikację.
[Kontrakt i zakres publikacji](specs/003-management-panel/catalog-contract.md).

Zakładka **Wygląd widgetu** pozwala zmienić kolor główny, tło czatu,
czcionkę, rozmiar tekstu i szerokość okna. Podgląd pokazuje wpisane
wartości od razu. **Zapisz motyw** udostępnia go stronie demonstracyjnej.
[Dopuszczalne ustawienia](specs/003-management-panel/spec.md#motyw-widgetu-winiary).

Zdjęcie główne demonstratora wygenerowano w ImageGen. Zdjęcia kart
inspiracji pochodzą z Pexels.
[Makaron](https://www.pexels.com/photo/close-up-shot-of-penne-pasta-on-a-plate-10489231/)
· [Zupa](https://www.pexels.com/photo/close-up-of-a-bowl-of-a-creamy-tomato-soup-18097893/)
· [Sałatka](https://www.pexels.com/photo/1640777/)
· [Placuszki](https://www.pexels.com/photo/pancakes-with-honey-and-berries-4725648/).

### Odtworzenie backendu z kopii katalogu (T011)

1. Przygotuj Git, Python 3.14.0, PostgreSQL 18.3 i prywatne pliki z próby
   T011. Ścieżkę do archiwum i jego SHA-256 podaje [mapa weryfikacji](specs/001-mvp-stabilization/verification.md#t011--odtworzenie-backendu).
   W PowerShellu ustaw `$raport` na pełną ścieżkę folderu z archiwum.
   Sprawdź `Get-FileHash "$raport\catalog.dump" -Algorithm SHA256`.
2. W pgAdminie utwórz nową, pustą bazę na koncie używanym przez aplikację.
   Kliknij tę bazę i wybierz **Restore…**, format **Custom or tar** i plik
   `catalog.dump`. Poczekaj na potwierdzenie powodzenia.
3. Z katalogu głównego repozytorium wykonaj w PowerShellu poniższe polecenia
   z nową nazwą katalogu docelowego.

   ```powershell
   git clone --no-checkout . ..\Recipes_Chatbot_T011
   Set-Location ..\Recipes_Chatbot_T011
   git checkout --detach 27ed9dac9572a6552e3e25ff5ed0a06390a10580
   py -3.14 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt -c "$raport\requirements-frozen.txt"
   .\.venv\Scripts\python.exe -m pip check
   ```

4. W kopii kodu utwórz lokalny plik `.env` z `DATABASE_URL` wskazującym
   na nową bazę. Jeśli terminal ma już ustawioną zmienną `DATABASE_URL`,
   ma ona pierwszeństwo przed plikiem. Sprawdź faktyczną nazwę bazy,
   następnie uruchom walidator i porównaj pięć lunchów z zapisanym wynikiem.
   Ta próba korzysta wyłącznie z backendu i PostgreSQL.

   ```powershell
   $python = '.\.venv\Scripts\python.exe'
   & $python -c "from core.database import engine; from sqlalchemy import text; c=engine.connect(); print(c.scalar(text('SELECT current_database()'))); c.close()"
   & $python validate_db.py
   & $python -c "import json, sys; from pathlib import Path; from core.recommendations import get_recommendations; expected=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')); actual=get_recommendations(category='lunch', top_n=5); sys.exit(0 if len(actual['recommendations']) == 5 and actual == expected else 1)" "$raport\M01_przed.json"
   $LASTEXITCODE
   ```

   Walidator i porównanie powinny zakończyć się kodem `0`.

## Sposób pracy

Wymagania → plan → zadania → implementacja → weryfikacja.
Aktywne ustalenia są w `specs/`, opis techniczny i dowody w `docs/`.
[Zasady SDD](specs/README.md) określają role plików.
Decyzje dla pięciu SKU i sposób obliczania makro opisuje [raport T012/T030](docs/reports/t012_sku_nutrition_basis.md).
