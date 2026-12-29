# ha-flowers

Dodatek flowers.doner.cloud do Home Assistant (katalog HACS). Repo jest publiczne: bez danych prywatnych i ścieżek serwera.

- Domena `flowers_doner_cloud`, klucze encji, nazwy atrybutów i `uid` pozycji listy (`P<roślina>`, `E<zdarzenie>`) są w cudzych
  automatyzacjach: nie zmieniać. Adres serwera jest tylko w `const.py`.
- Odpowiedź serwera (`/ha/v1`) jest sprawdzana w `api.py`; wiersz bez sensu odrzuca całość, bo pominięta roślina uschnie.
- Klucz tylko w nagłówku, nigdy w adresie, logu ani diagnostyce. Zmiana tego, co wysyłamy = README po obu stronach, opis
  formularza i polityka doner.cloud.
- Automatyzacje `water_reminder.yaml` i `water_reminder_pl.yaml` różnią się tylko tekstami (pilnuje test); numery roślin są w nazwie
  przycisku, więc działa też po restarcie.
- Teksty: `translations/en.json` i `pl.json` razem. Adresów w tłumaczeniach nie wolno (hassfest), służą do tego placeholdery.
- Wersja: `manifest.json` i `const.py`, potem wydanie na GitHubie (sam tag nie wystarczy).
- Testy: `sh tests/run.sh` (najstarszy wspierany i najnowszy Home Assistant); hassfest: `ghcr.io/home-assistant/hassfest`.
