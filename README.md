# Home Assistant integration for NAD amplifiers, tuners, and receivers over serial (RS-232) or Ethernet (telnet)

![Python][python-shield]
[![GitHub Release][releases-shield]][releases]
[![License][license-shield]][license]
[![Maintainer][maintainer-shield]][maintainer]
[![Home Assistant][homeassistant-shield]][homeassistant]
[![Marketplace][marketplace-shield]][marketplace]  
[![GitHub Sponsors][github-shield]][github]
[![BuyMeCoffee][buymecoffee-shield]][buymecoffee]

## Introduction

Control your **[NAD](https://nadelectronics.com/)** amplifiers, tuners, and receivers from Home Assistant over serial (RS-232) or Ethernet (telnet).

> [!IMPORTANT]
> This custom integration replaces the NAD integration that comes with Home Assistant Core.
> If your NAD device doesn't use the v2.x NAD protocol, this integration doesn't work.

## Features

- Set up and configured from the UI.
- Discovers devices on the network through DHCP and Zeroconf (experimental).
- Imports YAML configuration as used by Home Assistant Core.
- Asynchronous, built on [serialx](https://github.com/puddly/serialx).
- Connects over serial (RS-232) or Ethernet (telnet).
- Supports serial to Ethernet or Wi-Fi bridges and [ESPHome Serial Proxy](https://esphome.io/components/serial_proxy/).
- Detects the device model and build and loads the matching configuration.
- Detects the device type (amplifier, tuner, or receiver) for models without configuration.
- Reads, sets, increments, and decrements any supported setting.
- Reads the source names on supported devices.
- Supports zones on multi-zone amplifiers and receivers.
  Each zone is a separate device with its own media player, disabled by default.
- Media player with a volume slider that follows the volume limits of the device, in steps of the device, like 0.5 dB.
  Volume control is disabled while a zone is set to a fixed volume.
- Shows what is playing: the title, artist, and album, and for the tuner the channel and title, like the FM <abbr title="Radio Data System">RDS</abbr> name and text.
- Entities for the settings the device model supports, like speaker levels, tone controls, the listening mode, and the tuner.
  Most are disabled by default.
- Entities that are no longer provided, for example after an update of the integration, are removed.
- Devices that report changes on their own are updated immediately.
  Other devices are polled for what is relevant at the moment.
- Reconfigure the serial port or URL without removing the device.
- Send any command to the device with the **Send command** action.
- Send <abbr title="infrared">IR</abbr> codes to the device with the **Send IR code** action.

## Use cases

- Control your NAD amplifier or receiver from your Home Assistant dashboards and with voice assistants: power, volume, mute, source, and listening mode.
- Turn on the amplifier and select the right source when your TV, streamer, or turntable starts playing, and turn it off again when you leave the house or go to bed.
- See what is playing on your dashboards, like the FM RDS text or the title on the iPod.
- Control each zone of a multi-zone receiver separately, like music in the kitchen while watching TV in the living room.
- Change settings that are otherwise hidden in the setup menu, like speaker levels, tone controls, triggers, and the display brightness.

## Supported devices

### Supported protocol

If your device uses the second generation NAD protocol (v2.x), this integration supports it.
This protocol is used by NAD amplifiers, tuners, and receivers with a serial (RS-232) or Ethernet port.

> [!WARNING]
> The binary protocol that some NAD devices, like the D-series, use on TCP port 50001 is not supported.

A command of the second generation NAD protocol consists of a setting, an operator, and a value, like `Main.Volume=-30`.

[Read more about the supported protocol.](https://github.com/rrooggiieerr/nad_serial.py#supported-protocol)

### Tested devices

The following devices are known to work:

- Amplifiers: C356BEE, C399
- Receivers: T748, T755, and T757

### Untested devices

The integration also includes untested configuration files for the following devices:

- Amplifiers: C328, C338, C356, C368, C375BEE, C388, and C390DD
- Receivers: C725BEE, T747, T758, T765, T775, T777, T778, T785, and T787
- Surround preamplifiers: M15HD, M17, M51, T175, and T187
- Tuners: C427

### Other devices

Other NAD devices that use the [supported protocol](https://github.com/rrooggiieerr/nad_serial.py#supported-protocol) should work too, with a basic set of settings: power, model, version, volume, mute, and source.

## Prerequisites

### USB to serial adapter

If your device has a serial port, use a USB to serial adapter to connect it.
See the documentation of your device for the location of the serial port and how to wire it.

### Ethernet

If your device has an Ethernet port, use a network cable to connect your device to a router.

If the device is not discovered automatically, use `socket://IP_ADDRESS:23` as the URL.

### Serial to Ethernet or Wi-Fi bridge

A serial to Ethernet or Wi-Fi bridge is useful when the device is not close to your Home Assistant server.
Configure the bridge for 115200 baud, 8N1.

Use `socket://IP_ADDRESS:PORT` or `rfc2217://IP_ADDRESS:PORT` as the URL, depending on which protocol the bridge supports.

### ESPHome Serial Proxy

Build your own ESPHome Serial Proxy using an ESP32 and a serial to <abbr title="transistor-transistor logic">TTL</abbr> converter.
Install [ESPHome Serial Proxy](https://esphome.io/components/serial_proxy/) and select the Serial Proxy in the configuration flow.

Connect the device to a hardware <abbr title="universal asynchronous receiver-transmitter">UART</abbr> of the ESP32 and configure it for 115200 baud, 8N1.
Avoid an ESP8266: it has no spare hardware UART, and a software UART at 115200 baud garbles responses, which makes the device appear unavailable at times.
If you have to use an ESP8266, use its hardware UART and disable logging over serial with `baud_rate: 0` in the `logger` configuration.

Example Serial Proxy using a Wemos C3 Mini:

<img src="https://raw.githubusercontent.com/rrooggiieerr/homeassistant-nad/main/serial_proxy.png" alt="ESPHome Serial Proxy built with a Wemos C3 Mini" style="width: 25%;"/>

> [!WARNING]
> Unlike in this image, you need a male connector on the serial to TTL converter.

<!-- ha-marketplace:exclude-start -->
## Installation

This integration requires Home Assistant 2026.12 or later.

### Marketplace

The recommended way to install this Home Assistant integration is by using [Marketplace][marketplace].
Select the following button to open the integration directly on the Marketplace page.

[![Install NAD from Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=rrooggiieerr&repository=homeassistant-nad&category=integration)

Or follow these steps:

1. In Home Assistant, go to **Settings** > **Marketplace**.
2. In the upper-right corner, select **Add from link**.
3. Under **GitHub link**, enter the URL of this repository and select **Add**.
4. Open the **NAD** repository page and select **Install**.
5. Confirm the installation.
6. Restart Home Assistant.

Home Assistant Core also has a NAD integration that uses the same `nad` domain.
That's why this integration can't be found by searching in Marketplace.
When you install it, Marketplace warns that it replaces the built-in NAD integration and asks for an extra confirmation.
After the restart this integration is used instead of the built-in one.

### Manual installation

1. Copy the `custom_components/nad` directory of this repository into the `config/custom_components/` directory of your Home Assistant installation.
2. Restart Home Assistant.

<!-- ha-marketplace:exclude-end -->

## Configuration

### YAML import

Existing YAML configurations as used by the Home Assistant Core NAD integration are imported automatically.

`min_volume`, `max_volume`, `volume_step` and `sources` are no longer used; the integration takes them from the device or device configuration.
TCP type YAML configurations are not supported; uninstall this custom integration and keep using the Home Assistant Core NAD integration for these devices.

After a successful import you can remove the YAML configuration.

### Discovery

NAD devices with an Ethernet port are discovered automatically on your network through DHCP and Zeroconf.
Discovery is experimental, so if your device is not discovered, add it manually.
Go to [**Settings** > **Devices & services**](https://my.home-assistant.io/redirect/integrations) and select **Add** on the discovered NAD device.

### Add manually

1. Browse to your Home Assistant instance.
2. Go to [**Settings** > **Devices & services**](https://my.home-assistant.io/redirect/integrations).
3. In the lower-right corner, select [**Add integration**](https://my.home-assistant.io/redirect/config_flow_start?domain=nad).
4. From the list, select **NAD**.
5. Select the serial port or enter the URL.

> [!TIP]
> To connect to the Ethernet (telnet) interface of your device, use `socket://IP_ADDRESS:23`.

If your device doesn't report its model, you're asked to enter it, for example T755.
The integration uses it to find out which settings your device supports.

If the connection works, the NAD device is added to **Devices & services**.
If it doesn't, you get a "Failed to connect" error.

## Supported functionality

The integration creates entities for the settings the device model supports.
Most of them are disabled by default.
Enable the ones you need on the device page.

### Media player

A media player for the main zone and one for each zone of a multi-zone device.
It supports power, volume, mute, source, and, for the main zone, the listening mode as sound mode.
It shows what is playing: the title, artist, and album, and for the tuner the channel and title.
Each zone is a separate device, disabled by default.

### Switches

Settings that are on or off, like speaker A and B, tone defeat, bass EQ, Audyssey Dynamic EQ, Dolby Center Spread, automatic Dolby dynamic range control, auto standby, the
<abbr title="Consumer Electronics Control">HDMI CEC</abbr> settings, enhanced stereo, and, per
source, whether the source is enabled.

### Numbers

Settings with a value, like the speaker levels and distances, bass and treble, DTS Dialog Control, the balance from left (negative) to right (positive), lip sync delay, sleep timer, trigger delays, the tuner frequency and preset, and, per source, the analog gain and fixed volume.

### Selects

Settings with a choice, like the listening mode per type of input, the Audyssey curve and Dynamic Volume, the speaker configuration and impedance compensation, the subwoofer crossover frequency, the sample rate of the analog inputs, the main output filter, the subwoofer output, the phono cartridge type, the polarity, the trigger outputs, the display, the video settings, the tuner band, the Bluetooth mode, the IR learning device, and, per source, the volume control.

### Text

The source names and the Bluetooth name.

### Sensors

The format of the audio and video, like the codec, channels, sample rate, and resolution, the firmware versions, the Bluetooth status, the amplifier temperature, the name and state of the Dirac filters, and, per source, the input and slot.
A tuner without an amplifier has sensors for the FM RDS name and text, and the
<abbr title="Digital Audio Broadcasting">DAB</abbr> and XM channel and title. On a receiver, the
media player shows these.

### Binary sensors

Status like the audio and video lock, <abbr title="high dynamic range">HDR</abbr>, an overheated amplifier, amplifier errors, headphones connected, and whether a firmware upgrade is available.

## Actions

### Send command

The `nad.send_command` action sends any command to the device and returns the response.
Use it for settings that have no entity.

- **Device**: The NAD device to send the command to.
- **Setting**: The setting, like `Main.Volume`.
- **Operator**: `?` to query, `=` to set, `+` to increment, or `-` to decrement.
- **Value**: The value, only used with the `=` operator.

```yaml
action: nad.send_command
data:
  config_entry_id: YOUR_CONFIG_ENTRY_ID
  setting: Main.Volume
  operator: "?"
response_variable: result
# result.response is -30
```

For settings in the device configuration, the response is converted.
For example, a boolean setting returns `true` or `false` instead of `On` or `Off`.

### Send IR code

The `nad.send_ir` action sends an IR code to the device or one of its zones through the serial or network connection, as if it came from a remote control.
It is only available on devices that support sending IR codes.
The device doesn't respond to IR codes, so the action doesn't confirm that the code was handled.

- **Device**: The NAD device or zone to send the IR code to.
- **Code**: The IR code to send, in decimal (0-255).
- **Channel** (optional): Channel 0 uses customer code 0x877C.
  Channel 1 uses customer code 0x860F.

```yaml
action: nad.send_ir
data:
  device_id: YOUR_DEVICE_ID
  code: 148
  channel: 0
```

## Examples

### Turn on the receiver when the TV turns on

```yaml
automation:
  - alias: Turn on the receiver with the TV
    triggers:
      - trigger: state
        entity_id: media_player.tv
        to: "on"
    actions:
      - action: media_player.turn_on
        target:
          entity_id: media_player.nad_t757
      - action: media_player.select_source
        target:
          entity_id: media_player.nad_t757
        data:
          source: TV
```

### Set the volume of a zone

```yaml
action: media_player.volume_set
target:
  entity_id: media_player.nad_t757_zone_2
data:
  volume_level: 0.4
```

### Read a setting that has no entity

```yaml
action: nad.send_command
data:
  config_entry_id: YOUR_CONFIG_ENTRY_ID
  setting: Main.Version
  operator: "?"
response_variable: result
```

## Data updates

Devices that report changes on their own are updated immediately.
Other devices are polled every 5 seconds, only for what is relevant at that moment.
For example, the RDS text is only polled when the tuner is selected.

## Known limitations

- Only devices that use the second generation NAD protocol (v2.x) are supported.
  The binary protocol that some NAD devices, like the D-series, use on TCP port 50001 is not supported.
- Many of the device configurations are untested.
  See [Supported devices](#supported-devices).
- On devices that don't report changes on their own, a change made on the device itself or with the remote control shows up within 5 seconds.
- Only one connection to the device is possible at a time, both over a serial port and over Ethernet (telnet).
  Close other programs that connect to the device, like a telnet session.
- When a zone has a fixed volume, its volume can't be changed in Home Assistant.
- The tuner sensors are only created for a tuner without amplifier.
  On a receiver, the media player shows what the tuner plays.
- Some devices don't respond while they start up or shut down.
  Their entities are unavailable during that time.
- The T748 doesn't show what the iPod plays.

## Troubleshooting

### Failed to connect

- For a serial connection, check that you selected the right serial port, and check the cable and connectors as described in the documentation of your device.
  A serial to Ethernet or Wi-Fi bridge must be configured for 115200 baud, 8N1.
  An [ESPHome Serial Proxy](#esphome-serial-proxy) must use a hardware UART.
- For an Ethernet connection, check that the device is connected to your network and use `socket://IP_ADDRESS:23` as the URL.
  The device allows only one telnet connection.
  Close any other program or telnet session that is connected to it.
- Check that the device is connected to the mains.
  The device can be in standby.

### Unknown model

Your device responds, but doesn't report its model.
Go to [**Settings** > **System** > **Repairs**](https://my.home-assistant.io/redirect/repairs), select the issue of your device, and enter its model, for example T755.

### The device is not discovered

Discovery is experimental and only works for devices with an Ethernet port.
Add the device manually as described in [Configuration](#configuration).

### An entity is missing

Most entities are disabled by default.
Enable them on the device page.
Entities are only created for settings the device model supports.

### The entities are unavailable

The device can't be reached, for example because it's disconnected from the mains or the network.
Some devices also don't respond for a short time while they start up or shut down, for example after you turn them on or off.
The entities are available again as soon as the device can be reached.

### Reporting an issue

Enable debug logging on the NAD integration page, reproduce the issue, and disable debug logging again to download the log.
Also download the diagnostics from the integration page.
These contain the settings of your device.
Attach both to your [issue](https://github.com/rrooggiieerr/homeassistant-nad/issues).

## Removing the integration

This integration follows standard integration removal.
No extra steps are required.

1. Go to [**Settings** > **Devices & services**](https://my.home-assistant.io/redirect/integrations) and select **NAD**.
2. Next to the entry of the NAD device you want to remove, select the three dots (⋮) menu and select **Delete**.

If your NAD device is still configured in YAML, remove it from your YAML configuration first.
Otherwise, it's imported again when Home Assistant restarts.

If you no longer need the custom integration, also remove its files after you've deleted all NAD devices:

- If you installed it through the Marketplace, go to **Settings** > **Marketplace**.
  Next to **NAD**, select the three dots (⋮) menu and select **Uninstall**.
  Then restart Home Assistant.
- If you installed it manually, delete the `custom_components/nad` directory and restart Home Assistant.

After the restart, Home Assistant uses its built-in NAD integration again.

## Contributing and supporting this project

Are you enjoying this Home Assistant integration?
There are several ways you can contribute to the project, help other users, or support my work.

### Contribute your NAD model

Is your NAD device supported by this Home Assistant integration but not yet listed under [Supported devices](#supported-devices)?
[Report your supported device](https://github.com/rrooggiieerr/homeassistant-nad/issues/new?template=supported_device.yml) so I can improve the overview of supported devices.

Is your NAD model not fully supported yet?
You can help by creating a [configuration file](https://github.com/rrooggiieerr/nad_serial.py/blob/main/nad_serial/configs/README.md) for your device and submitting it in a pull request.

### Contribute a translation

Would you like to use this integration in your own language?
You can help by adding a translation file to the `custom_components/nad/translations` directory and submitting it in a pull request.

For more information, see [translating Home Assistant integrations](https://contributors.home-assistant.io/core/integrations/translations/).

### Star this integration

Help other Home Assistant and NAD users discover this integration by starring the GitHub repository.
Select **Star** in the upper-right corner of the [GitHub repository page](https://github.com/rrooggiieerr/homeassistant-nad).

### Support my work

I’ve put a lot of time and effort into developing and maintaining this integration.
If you find it useful, please consider supporting its continued development by [sponsoring me on GitHub][github] or [buying me a coffee ☕️][buymecoffee].

Your support is greatly appreciated and helps keep me motivated to continue developing and maintaining this integration!

[![GitHub Sponsors][github-shield]][github]
[![BuyMeCoffee][buymecoffee-shield]][buymecoffee]

### Home Assistant support

Need some hands-on help with Home Assistant?
[Book a one-hour Q&A session](https://buymeacoffee.com/rrooggiieerr/e/447353) and I'll help you solve your Home Assistant-related questions.

Examples of what we can cover in one hour:

- A walkthrough of where to find things in the Home Assistant UI
- Installing and configuring a Home Assistant integration
- Explaining and creating scenes
- Explaining and creating a simple automation
- Installing a <abbr title="Zigbee Home Automation">ZHA</abbr> quirk to make an unsupported Zigbee device work with Home Assistant

For more complex issues, like recovering a crashed Home Assistant installation or providing support for Home Assistant integration developers, I may be able to help as well.
These requests can require more than one hour and may need to be arranged separately.

### Hire me

Would you like a Home Assistant integration developed for your product, or do you need an experienced Python developer for your project?

I'm available for freelance development work.
You can find my contact details on [my GitHub profile](https://github.com/rrooggiieerr).

[python-shield]: https://img.shields.io/badge/python-3670A0?style=for-the-badge&logo=python&logoColor=ffdd54
[releases]: https://github.com/rrooggiieerr/homeassistant-nad/releases
[releases-shield]: https://img.shields.io/github/v/release/rrooggiieerr/homeassistant-nad?style=for-the-badge
[license]: ./LICENSE.md
[license-shield]: https://img.shields.io/github/license/rrooggiieerr/homeassistant-nad?style=for-the-badge
[maintainer]: https://github.com/rrooggiieerr
[maintainer-shield]: https://img.shields.io/badge/MAINTAINER-%40rrooggiieerr-41BDF5?style=for-the-badge
[homeassistant]: https://www.home-assistant.io/
[homeassistant-shield]: https://img.shields.io/badge/home%20assistant-%2341BDF5.svg?style=for-the-badge&logo=home-assistant&logoColor=white
[marketplace]: https://www.home-assistant.io/integrations/marketplace/
[marketplace-shield]: https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg?style=for-the-badge
[buymecoffee]: https://www.buymeacoffee.com/rrooggiieerr
[buymecoffee-shield]: https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black
[github]: https://github.com/sponsors/rrooggiieerr
[github-shield]: https://img.shields.io/badge/sponsor-30363D?style=for-the-badge&logo=GitHub-Sponsors&logoColor=%23EA4AAA
