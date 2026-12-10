<img src="babybuddy/static_src/logo/icon.png" height="150" align="left">

# Baby Buddy

[![License](https://img.shields.io/badge/License-BSD%202--Clause-orange.svg)](https://opensource.org/licenses/BSD-2-Clause)
[![Gitter](https://img.shields.io/gitter/room/nwjs/nw.js.svg)](https://gitter.im/babybuddy/Lobby)
[![CI Status](https://github.com/jairomr/babybuddy/actions/workflows/ci.yml/badge.svg)](https://github.com/jairomr/babybuddy/actions/workflows/ci.yml)
[![Open in GitHub Codespaces ready-to-code](https://img.shields.io/badge/Codespace-ready--to--code-blue?logo=github)](https://codespaces.new/jairomr/babybuddy?quickstart=1)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

A buddy for babies! Helps caregivers track sleep, feedings, diaper changes,
tummy time and more to learn about and predict baby's needs without (_as much_)
guess work.

## New web interface

This fork adds a responsive **Nuxt 4, Tailwind CSS and shadcn-vue** interface
on top of Baby Buddy's Django backend. It includes:

- A daily overview with quick actions, child selection and activity charts.
- Daily and weekly timelines, a 24-hour activity clock and time distribution.
- Medication treatments, upcoming doses, administration history and a calendar
  for doses and appointments.
- Timers and reusable countdown presets, such as a burping timer.
- Notes with photos and file attachments: 10 MB per file, 90 MB per upload.
- Tag categories, child profiles, account settings and user administration.
- Light and dark themes, with translated labels and localized dates.

![New web interface: notes and attachments](docs/assets/images/new-interface/web-notes.jpg)

_Example of the actual web components rendered locally with fictional data.
No family records or credentials are included._

Daily care forms open inside the new interface. Reports remain in the classic
interface while their migration is deferred. See the [frontend guide](frontend/README.md)
and [feature specifications](.spec/features/README.md) for scope and validation.

## Android companion app

The new **Flutter Android app** lives in
[jairomr/babybuddy-for-android](https://github.com/jairomr/babybuddy-for-android/tree/main/mobile).
It connects to your Baby Buddy server using its address, username and password,
and requires this fork's `/api/v2/` endpoints.

<p>
  <img src="docs/assets/images/new-interface/android-home.png" width="280" alt="Flutter app example: child selection and quick care timers">
  <img src="docs/assets/images/new-interface/android-medications.png" width="280" alt="Flutter app example: upcoming medication doses and administration actions">
</p>

_Flutter widget previews with fictional demonstration data. These are examples,
not a public demo account. The app normally starts at the server login screen._

The app includes care logging, medication confirmation, timers, reusable
countdowns and a journal with links back to the web platform. See its
[setup and limitations](https://github.com/jairomr/babybuddy-for-android/blob/main/mobile/README.md)
for Android requirements and build instructions. Native background countdown
notifications are not yet available in the documented app version.

## Run your own instance

Container images include the compiled frontend and Django backend:

```text
ghcr.io/jairomr/babybuddy:latest
ghcr.io/jairomr/babybuddy:1.0.7
```

Follow the [container deployment guide](deploy/release/README.md) for persistent
`/config` storage, SQLite or PostgreSQL, HTTPS and upgrades. Use the
[k3s development guide](deploy/k3s/README.md) for the isolated test environment.

## Classic interface and upstream demo

This project builds on [Baby Buddy](https://github.com/babybuddy/babybuddy).
The [upstream demo](https://demo.baby-buddy.net) demonstrates the original
interface; it does **not** demonstrate this fork's new web or Flutter interface.

<details>
<summary>Original Baby Buddy screenshots</summary>

![Classic Baby Buddy desktop view](screenshot.png)
![Classic Baby Buddy mobile views](screenshot_mobile.png)

</details>

## 📘 Documentation

Visit [https://docs.baby-buddy.net](https://docs.baby-buddy.net) for full documentation.

### Additional documentation

- [Project specifications and improvement planning](.spec/README.md)
- [Security](/SECURITY.md)
- [License](/LICENSE) (BSD-2 Clause)

## 🗺️ Languages

Baby Buddy is available in a variety of languages thanks to the efforts of numerous
translators. Language can be set on a per-user basis from the user settings page
(`/user/settings/`). See [Contributing](https://docs.baby-buddy.net/contributing/translation/)
for information about how to create/update translations.

### Available languages

:brazil: Brazilian Portuguese, :es: Catalan, :cn: Chinese (simplified), :hong_kong: Chinese (traditional), :taiwan: Chinese (Taiwan), :croatia: Croatian, :czech_republic: Czech, :denmark: Danish, :netherlands: Dutch, :uk: English (U.K.), :us: English (U.S.) (base), :finland: Finnish, :fr: French, :de: German, :israel: Hebrew, :hungary: Hungarian, :it: Italian, :jp: Japanese, :kr: Korean, :norway: Norwegian Bokmål, :poland: Polish, :portugal: Portuguese, :ru: Russian, :serbia: Serbian, :mexico: :es: Spanish, :sweden: Swedish, :tr: Turkish, :ukraine: Ukrainian

## 🌐 Baby Buddy on the Web

This is a non-exhaustive list of neat projects and blog posts that either extend
or use Baby Buddy in fun ways. If you have a project to share please open a PR
adding it here or reach out via GitHub Issues or Discussions or on Gitter!

### AI

- [Baby Buddy MCP server](https://github.com/babybuddy/babybuddy-mcp) - A [Model Context Protocol](https://modelcontextprotocol.io) server for logging and querying Baby Buddy data with AI assistants. See the [MCP documentation](https://docs.baby-buddy.net/mcp/).

### Smart home

- [Home Assistant Addon](https://github.com/OttPeterR/addon-babybuddy) (host Baby Buddy on Home Assistant)
- [Home Assistant integration](https://github.com/jcgoette/baby_buddy_homeassistant) (monitor and use Baby Buddy from Home Assistant)
- [How to Setup Baby Buddy in Home Assistant](https://smarthomescene.com/guides/how-to-setup-baby-buddy-in-home-assistant/)
- [Baby Buddy and Home Assistant](https://martinnoah.com/babybuddy-and-home-assistant.html)
- [Alexa skill](https://github.com/babybuddy/babybuddy-alexa-skill)

### Hardware

- [Bottle Scale for BabyBuddy and Home Assistant with ESPHome](https://github.com/sfgabe/OITProjects/tree/master/BabyBuddy_ESP_HASS)
- [Quick Entry Keypad (ESP8266)](https://github.com/sfgabe/OITProjects/tree/master/Baby_Buddy_Keypad)
- [Baby Buddy Keypad (ESP32)](https://github.com/jeroenterheerdt/Baby-Buddy-Keypad)
- [BabyScout](https://github.com/MikeSchapp/BabyScout) - Keypad for recording diaper changes, feedings and sleep to BabyBuddy
- [BabyPod](https://www.printables.com/model/872095-babypod-a-remote-control-for-baby-buddy-for-new-pa) - A remote control for Baby Buddy for new parents (sources: [hardware](https://github.com/skjdghsdjgsdj/babypod-hardware), [software](https://github.com/skjdghsdjgsdj/babypod-software/))
- [MatrixPortal BabyBuddy](https://github.com/skjdghsdjgsdj/matrixportal-babybuddy)

### Mobile

- [Baby Buddy Companion for iOS](https://apps.apple.com/app/id6788966667) ([Source](https://github.com/kguy18/babybuddyios/))
- [Baby Buddy for Android](https://play.google.com/store/apps/details?id=eu.pkgsoftware.babybuddywidgets) ([Source](https://github.com/babybuddy/babybuddy-for-android))
- [iOS shortcuts](https://github.com/babybuddy/babybuddy/discussions/300)
- [Convert exported data from "Baby tracker - feeding, sleep and diaper" mobile app to Baby Buddy](https://github.com/babybuddy/babybuddy/discussions/424)

### Videos

- [Baby Buddy: Keep Records of Your Child/Baby's Growth and Activities](https://www.youtube.com/watch?v=sO6rjn2s6-k)

### Other

- [Grafana Dashboard](https://github.com/babybuddy/babybuddy/discussions/607)
- [Sandstorm app](https://github.com/babybuddy/babybuddy-sandstorm)
- Newborn parenting software series (API, buttons, LCD information screen!)
  - [part 1](https://lutzky.net/2021/10/03/software-parenting-1/)
  - [part 2](https://lutzky.net/2021/10/05/software-parenting-2/)
  - [part 3](https://lutzky.net/2021/10/10/software-parenting-3/)
- [Example custom TypeScript frontend](https://github.com/jkjustjoshing/maddie-buddy) (based on [Remix](https://remix.run/))

## 🔐 Reporting Vulnerabilities

See [SECURITY.md](SECURITY.md) for information about where and how to report
potential Baby Buddy vulnerabilities.

## ❤️ Support

### Contribution and sponsorship

Contribute or sponsor Baby Buddy's contributors using any of the following methods:

- [Sponsor @babybuddy on GitHub](https://github.com/sponsors/babybuddy)
- [Sponsor @cdubz on GitHub](https://github.com/sponsors/cdubz)
- [Contribute on Open Collective](https://opencollective.com/babybuddy)

### Tools and infrastructure

The following organizations and services support Baby Buddy contributors in various ways (software licensing, service credits, etc.).

_Some of the links below use referral codes -- all referral proceeds are treated as contributions to the Baby Buddy project._

[![POEditor](https://poeditor.com/public/images/ui/logos/logo_dark.svg)](https://poeditor.com/)

## MCP

See [Connecting an MCP client](docs/mcp.md) for read-only token-authenticated access.
