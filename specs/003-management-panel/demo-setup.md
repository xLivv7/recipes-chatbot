# Uruchomienie demonstratora wielomarkowego

[Specyfikacja panelu](spec.md) · [Kontrakt katalogu](catalog-contract.md)

## Przygotowanie kopii bazy i konta operatora

Potrzebujesz zależności z `requirements.txt` oraz lokalnego `.env` z
`DATABASE_URL` i `OPENAI_API_KEY`. W pgAdmin zrób kopię źródłowej bazy w
formacie **Custom**. Utwórz pustą bazę `recipes_panel_demo` i odtwórz w
niej kopię. W głównym folderze projektu wykonaj w PowerShellu poniższe
polecenia. Adres bazy zostanie ustawiony dla bieżącego terminala.

```powershell
$demoPython = '.\venv\Scripts\python.exe'
$demoDb = 'recipes_panel_demo'
$demoDbUrl = & $demoPython -c "import sys; from dotenv import dotenv_values; from sqlalchemy.engine import make_url; url = make_url(dotenv_values('.env')['DATABASE_URL']); print(url.set(database=sys.argv[1]).render_as_string(hide_password=False))" $demoDb
if ($LASTEXITCODE -ne 0 -or -not $demoDbUrl) { throw 'Sprawdź DATABASE_URL w pliku .env.' }
$env:DATABASE_URL = $demoDbUrl
$env:ADMIN_LOCAL_DEMO = '0'
& $demoPython -c "from core.database import engine; print(engine.connect().exec_driver_sql('SELECT current_database()').scalar_one())"
```

Gdy polecenie wypisze nazwę kopii, przygotuj katalogi marek i tabele kont.
Migracja zachowuje historię i aktywną publikację Winiary oraz dodaje
przykładowy katalog Knorr. Ostatnie polecenie poprosi dwukrotnie o wpisanie
hasła operatora o długości co najmniej 12 znaków.

```powershell
& $demoPython .\migrate_catalog_tenants.py --with-knorr-demo
& $demoPython .\manage_panel_access.py migrate
& $demoPython .\manage_panel_access.py create-operator operator@example.test
```

Na wcześniej przygotowanej bazie uruchom ponownie
`manage_panel_access.py migrate`, aby przygotować tabele aktywacji widgetu
i adresów witryn klientów.
Migracja zachowuje zapisane ustawienia. Nowa marka zaczyna z wyłączonym
widgetem.

## Panel i widgety

W tym samym terminalu uruchom serwer.

```powershell
& $demoPython -m uvicorn widget_api:app --host 127.0.0.1 --port 8000 --no-access-log
```

1. Otwórz [logowanie](http://127.0.0.1:8000/panel-admina) i wejdź jako operator.
   Na ekranie **Marki** możesz otworzyć panel marki, założyć przestrzeń lub
   utworzyć zaproszenie dla pierwszego administratora. Na karcie marki
   rozwiń **Dostęp do widgetu**, zaznacz **Włącz widget** i zapisz.
   Do podglądu na adresie aplikacji wystarczy aktywacja. Aby osadzić
   widget na osobnej stronie testowej, dopisz jej adres wraz z portem,
   np. `http://127.0.0.1:8001`.
2. Skopiuj jednorazowy link i otwórz go w profilu przeglądarki
   przeznaczonym dla administratora marki. Link jest ważny przez 24
   godziny. Po ustawieniu hasła otworzy się panel przypisanej marki.
3. Po zalogowaniu administrator jednej marki przechodzi prosto do jej panelu.
   Jeśli konto ma więcej przypisanych marek, panel pokaże ich listę i opcję
   **Zmień markę**. Aby zalogować się na inne konto w tym samym oknie,
   wybierz **Wyloguj**.
4. W zakładce **Zespół** możesz zapraszać kolejne osoby, anulować
   zaproszenia i odbierać dostęp. W zakładkach **Przepisy** i **Produkty**
   wprowadzasz zmiany w katalogu roboczym. Udostępnisz je czatowi przez
   **Opublikuj katalog** w zakładce **Historia katalogu**. **Cofnij zapis**
   przywraca dane robocze, a **Cofnij publikację** przełącza czat na wcześniejszą
   publikację. Zapis motywu działa osobno i jest widoczny po ponownym otwarciu
   demonstratora. [Kontrakt zapisu i publikacji](catalog-contract.md)
   · [Ustawienia motywu](spec.md#motyw-widgetu-winiary).
5. W zakładce **Witryna klienta** wpisz i zapisz pełny adres strony.
   **Otwórz witrynę** otwiera ją w nowej karcie. Możesz wskazać stronę
   testową lub opublikowaną witrynę marki. Administrator i operator
   korzystają z adresu zapisanego przez administratora marki.

Do jednoczesnej pracy na trzech kontach użyj osobnych profili lub
przeglądarek. Możesz zostawić operatora w zwykłym oknie, zalogować
Winiary w oknie prywatnym i otworzyć Knorr w innej przeglądarce.
Okna prywatne tego samego profilu współdzielą sesję w Chrome i Firefoksie.
[Tryb incognito w Chrome](https://support.google.com/chrome/answer/95464)
· [Tryb prywatny w Firefoksie](https://support.mozilla.org/en-US/kb/private-browsing-use-firefox-without-history).

Na stronie marki kliknij **Otwórz czat**, aby wypróbować widget. Okno
zamkniesz przyciskiem lub klawiszem Escape. Pytania i odpowiedzi są widoczne
do odświeżenia strony. [Demo Winiary](http://127.0.0.1:8000/demo/winiary)
· [Demo Knorr](http://127.0.0.1:8000/demo/knorr).

Odpowiedź endpointu Winiary możesz też sprawdzić w drugim terminalu.

```powershell
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/api/v1/recommendations' `
  -ContentType 'application/json; charset=utf-8' -Body '{"message":"Podaj jeden lunch."}'
```

[Pola i statusy API widgetu](../002-widget-pilot/http-contract.md).

## Osadzenie na osobnej witrynie

Zakładka **Osadzenie widgetu** pokazuje proces instalacji po uruchomieniu
usługi SaaS. **Kopiuj przykład** kopiuje fragment HTML z adresem
`asystent.example` i identyfikatorem bieżącej marki.

Przy wdrożeniu użyj w fragmencie publicznego adresu aplikacji HTTPS.
Wklej go raz przed znacznikiem `</body>` lub w polu na własny kod HTML
w edytorze witryny. Po opublikowaniu sprawdź, czy pojawia się dymek.
Zapis motywu i publikacja katalogu tej samej marki nie wymagają
ponownego wklejenia kodu.

Przykład dla lokalnego serwera aplikacji na porcie 8000.

```html
<script src="http://127.0.0.1:8000/assets/embed.js" data-brand="winiary" defer></script>
```

Dla witryny Knorr użyj `data-brand="knorr"`. Wyświetl lokalną
witrynę przez serwer HTTP, np. `python -m http.server 8001 --bind 127.0.0.1`.
Widget pobiera motyw i rekomendacje z adresu aplikacji we własnej ramce.
Wiadomości między ramką i witryną służą do dopasowania rozmiaru dymka
i okna. Jeśli witryna korzysta z CSP, dodaj adres aplikacji do jej
reguł `script-src` oraz `frame-src`.
[Kontrakt katalogu](catalog-contract.md#katalogi-marek)
· [Standard komunikacji między ramkami](https://html.spec.whatwg.org/multipage/web-messaging.html#crossDocumentMessages).

## Wcześniejszy panel lokalny

Na potrzeby wcześniejszego demonstratora działającego pod `/admin` ustaw
przed startem `ADMIN_LOCAL_DEMO=1` i opcjonalnie `ADMIN_BRAND_SLUG=knorr`.
Na starszej kopii PostgreSQL przygotuj zapis katalogu przez
`prepare_admin_catalog.py`. Aby wrócić do panelu z kontami, ustaw
`ADMIN_LOCAL_DEMO=0` i zrestartuj serwer. Przy hostowaniu panelu stosuj
HTTPS, a nagłówki proxy przyjmuj od zaufanego serwera pośredniczącego.

Zdjęcie główne demonstratora wygenerowano w ImageGen. Zdjęcia kart
inspiracji pochodzą z Pexels.
[Makaron](https://www.pexels.com/photo/close-up-shot-of-penne-pasta-on-a-plate-10489231/)
· [Zupa](https://www.pexels.com/photo/close-up-of-a-bowl-of-a-creamy-tomato-soup-18097893/)
· [Sałatka](https://www.pexels.com/photo/close-up-of-a-bowl-of-salad-1640777/)
· [Placuszki](https://www.pexels.com/photo/pancakes-with-honey-and-berries-4725648/).
