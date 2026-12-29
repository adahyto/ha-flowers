# Flowers: rośliny do podlania

[In English](README.md)

**Które rośliny trzeba dziś podlać?** Ten dodatek przenosi listę z [flowers.doner.cloud](https://flowers.doner.cloud/) do
Home Assistant. Odhaczasz roślinę na pulpicie, a podlanie zapisuje się we flowers; cofasz odhaczenie i zapis znika. Gdy
nic nie czeka, dom milczy.

![Pulpit z roślinami do podlania, jedna jest odhaczona](images/dashboard-pl.png)

*Na obrazku są przykładowe dane.*

flowers to darmowa aplikacja w przeglądarce: mapa mieszkania w pixel arcie z Twoimi roślinami, a przy każdej termin
podlania i ilość wody. Bez reklam i bez adresu e-mail: dom to nazwa i hasło.
[Zobacz przykładowe mieszkanie](https://flowers.doner.cloud/demo).

## Co dostajesz

| Encja | Co mówi |
|---|---|
| **Do podlania** (lista zadań) | Rośliny, które dziś czekają, najpierw zaległe, z pokojem i ilością wody; także kwiaty w wazonie i sadzonki w słoiku, którym trzeba wymienić wodę. To, co tu odhaczysz, zostaje na liście przez dobę, więc możesz to cofnąć |
| **Czekające rośliny** | Ile czeka; w atrybutach: które i ile jest zaległych |
| **Następne podlewanie** | Kiedy przyjdzie kolej na następną roślinę |

## Instalacja

Potrzebny jest Home Assistant 2026.3 albo nowszy i dom we [flowers](https://flowers.doner.cloud/).

1. W Marketplace (HACS) otwórz menu ⋮ → **Niestandardowe repozytoria**, wklej `https://github.com/adahyto/ha-flowers`
   i wybierz typ **Integracja**.
2. Znajdź **Flowers: plants to water**, pobierz i uruchom Home Assistant ponownie.
3. We flowers otwórz **Dom → Home Assistant**, włącz dostęp i skopiuj klucz.
4. **Ustawienia → Urządzenia i usługi → Dodaj integrację → Flowers: rośliny do podlania** i wklej klucz. Dla drugiego domu
   dodaj integrację jeszcze raz.

Ręcznie: skopiuj `custom_components/flowers_doner_cloud` do katalogu `custom_components` w swojej konfiguracji i uruchom
ponownie.

## Lista na pulpicie

Dodaj kartę **Lista zadań** i wybierz **Do podlania**:

```yaml
type: todo-list
entity: todo.zielony_parapet_do_podlania
hide_create: true
```

## Wiadomość, gdy pora podlać

[Zaimportuj gotową automatyzację](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fadahyto%2Fha-flowers%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fflowers_doner_cloud%2Fwater_reminder_pl.yaml),
wybierz godzinę i telefon z aplikacją Home Assistant. Wiadomość wymienia rośliny, a przycisk **Podlane** odhacza je wszystkie.
Gdy nic nie czeka, wiadomości nie ma.

## Co jest wysyłane

Co 15 minut Home Assistant pyta flowers.doner.cloud o listę. Wysyła klucz domu, język (polski albo angielski) i wersję
dodatku, a gdy odhaczysz roślinę, także to, którą. Serwer widzi też Twój adres IP, jak każda strona; adres i klucz służą
mu tylko do limitu zapytań ([polityka prywatności](https://doner.cloud/prywatnosc/)).

Klucz otwiera tylko tę listę: nazwę domu, rośliny, pokoje, ilości i terminy. Pozwala zapisać podlanie i przez dobę cofnąć
to, co zapisał Home Assistant. Nie otwiera zdjęć, notatek, historii ani ustawień. W każdej chwili wyłączysz go albo
wymienisz we flowers; Home Assistant poprosi wtedy o nowy.

Samo sprawdzanie listy nie liczy się jak wizyta w domu we flowers, odhaczenie rośliny tak. To ważne, bo dom z roślinami
znika 12 miesięcy po ostatniej wizycie.

Gdy serwis nie odpowiada, ostatnia lista zostaje najwyżej trzy godziny, potem encje są niedostępne. Jeśli odhaczenia nie
udało się zapisać, zobaczysz błąd, a roślina zostanie na liście.

## Problemy i pomysły

[Zgłoś je na GitHubie](https://github.com/adahyto/ha-flowers/issues), po polsku albo angielsku. Diagnostyka do pobrania ze
strony integracji nie zawiera klucza ani nazw roślin i pokoi.

Kod jest na [licencji MIT](LICENSE). To darmowy projekt [doner.cloud](https://doner.cloud), niezwiązany z Open Home
Foundation.
