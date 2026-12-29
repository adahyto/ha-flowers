# Flowers: plants to water

[Po polsku](README.pl.md)

**Which plants need water today?** This integration brings the list from [flowers.doner.cloud](https://flowers.doner.cloud/)
to Home Assistant. Tick a plant on your dashboard and the watering is written down in flowers; untick it and it is taken
back. On a day when nothing waits, your home stays quiet.

![A dashboard with the plants to water, one of them ticked](images/dashboard-en.png)

*The picture shows sample data.*

flowers is a free web app: a pixel-art map of your flat with your plants on it, and for each one when to water it and how
much. No ads and no e-mail address: a home is a name and a password. [See a sample flat](https://flowers.doner.cloud/demo).

## What you get

| Entity | What it says |
|---|---|
| **To water** (to-do list) | Plants that wait today, the late ones first, with the room and the amount of water; also flowers in vases and cuttings in jars that need fresh water. What you ticked here stays for a day, so you can take it back |
| **Plants waiting** | How many wait; in the attributes: which ones and how many are late |
| **Next watering** | When the next plant after these is due |

## Installation

You need Home Assistant 2026.3 or newer and a home in [flowers](https://flowers.doner.cloud/).

1. In the Marketplace (HACS) open the menu ⋮ → **Custom repositories**, paste
   `https://github.com/adahyto/ha-flowers` and choose the type **Integration**.
2. Find **Flowers: plants to water**, download it and restart Home Assistant.
3. In flowers open **Home → Home Assistant**, turn the access on and copy the key.
4. **Settings → Devices & services → Add integration → Flowers: plants to water**, and paste the key. For another home
   add the integration once more.

To install by hand, copy `custom_components/flowers_doner_cloud` to the `custom_components` folder of your configuration
and restart.

## The list on a dashboard

Add a **To-do list** card and choose **To water**:

```yaml
type: todo-list
entity: todo.green_sill_to_water
hide_create: true
```

## A message when it is time to water

[Import the ready automation](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fadahyto%2Fha-flowers%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fflowers_doner_cloud%2Fwater_reminder.yaml),
choose the hour and your phone with the Home Assistant app. The message lists the plants, and its button **Watered** ticks
all of them. When nothing waits, there is no message.

## What is sent

Every 15 minutes Home Assistant asks flowers.doner.cloud for the list. It sends the key of your home, the language (Polish
or English) and the version of this integration, and when you tick a plant, which one. The server also sees your IP
address, as with any website; it uses the address and the key only to limit the number of requests
([privacy policy](https://doner.cloud/en/privacy/)).

The key opens only this list: the name of the home, the plants, rooms, amounts and dates. It can write a watering down and
take back, for a day, what Home Assistant wrote. It does not open photos, notes, history or settings. You can turn it off
or change it in flowers at any time; Home Assistant then asks for the new one.

Checking the list does not count as a visit to your home in flowers, ticking a plant does. This matters because homes with
plants are deleted 12 months after the last visit.

When the service does not answer, the last list stays for at most three hours; then the entities become unavailable. A
tick that could not be written down shows an error, and the plant stays on the list.

## Problems and ideas

[Open an issue](https://github.com/adahyto/ha-flowers/issues), in English or Polish. The diagnostics you can download from
the integration's page contain neither the key nor the names of your plants and rooms.

The code is under the [MIT license](LICENSE). It is a free project by [doner.cloud](https://doner.cloud), not connected
with the Open Home Foundation.
