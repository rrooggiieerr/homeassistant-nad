# AI Agent Instructions

This repository contains the NAD custom integration for Home Assistant. It
controls NAD amplifiers, tuners, and receivers that use the v2.x NAD protocol,
over serial (RS-232) or Ethernet (telnet). The integration replaces the NAD
integration of Home Assistant Core and uses the same `nad` domain.

The communication with the device is done by the
[`nad_serial`](https://github.com/rrooggiieerr/nad_serial.py) library. The
device configurations (supported settings, their types, operators, ranges, and
values) live in that library, not in this repository.

## Repository layout

- `custom_components/nad/`: the integration.
  - `coordinator.py`: connects to the device, reconnects, and polls the device
    state.
  - `entity.py`: the base entity, with the error handling decorators for
    actions and updates.
  - One module per platform: `media_player.py`, `binary_sensor.py`,
    `number.py`, `select.py`, `sensor.py`, `switch.py`, and `text.py`.
  - `services.py`: the `nad.send_command` and `nad.send_ir` actions.
  - `translations/`: `en.json` holds the English strings, the other files the
    translations. There is no `strings.json`, edit `en.json` directly.
  - `quality_scale.yaml`: the status of each quality scale rule.
- `tests/`: the tests, run with `pytest-homeassistant`.
- `README.md`: the user documentation, also shown on the Marketplace page.

## Git commit guidelines

- Commit messages have a short summary line in the imperative mood, followed by
  a blank line and a description of what changed and why.
- Do not amend, squash, or rebase commits that have already been pushed.

## Development commands

- Run `script/setup` to create the virtual environment in `.venv` and install
  the development dependencies and pre-commit hooks.
- Run `pytest tests --cov` to run the tests with coverage. The coverage must be
  at least 95%, the GitHub workflow fails below that.
- Run `pre-commit run --all-files` to check linting, formatting, and typing:
  ruff, codespell, yamllint, prettier, mypy (strict), and pylint.
- Home Assistant warnings that the integration can't fix are filtered in
  `pyproject.toml`, copied from Home Assistant Core where possible.

## Conventions

- Follow the conventions of Home Assistant Core, and the
  [developer documentation](https://developers.home-assistant.io/). The Home
  Assistant Core checkout this integration is developed against is a good
  reference.
- Follow the latest Home Assistant APIs. The minimum Home Assistant version is
  set in `hacs.json`. Check the
  [developer blog](https://developers.home-assistant.io/blog/) for API changes.
- Keep `quality_scale.yaml` up to date when a change affects a rule.
- Entities are created only for the settings the device configuration
  supports, based on the setting type and operators. Use
  `async_add_nad_entities`, so entities that are no longer created are removed.
- Unique ids are `{serial number}-{setting key in lowercase}`. Zones are
  separate child devices.
- Catch `nad_serial` errors with the `handle_nad_action_errors` and
  `handle_nad_update_errors` decorators, and raise translated exceptions.
- Keep the `nad_serial` requirement the same in `manifest.json`,
  `requirements.txt`, and `pyproject.toml`.

## Python syntax notes

- The integration requires Python 3.14. Do not suggest workarounds for older
  Python versions.
- Python 3.14 allows `except TypeA, TypeB:` without parentheses.
- Python 3.14 evaluates annotations lazily (PEP 649). Forward references in
  annotations don't need quotes.

## Testing

- Mock the device with the `mock_nad_device` and `mock_connect` fixtures in
  `tests/conftest.py`. Use `configure_device` and `push_update` in
  `tests/__init__.py` to set the setting configurations and values, and to
  simulate changes reported by the device.
- Patch `custom_components.nad.PLATFORMS` to set up only the platform under
  test.
- Use the `entity_registry_enabled_by_default` fixture for entities that are
  disabled by default.
- Give all test function parameters type annotations, and prefer concrete
  types over `Any`.
- Prefer `@pytest.mark.usefixtures` over arguments that aren't used.
- Avoid conditions in tests. Split tests or use `pytest.mark.parametrize`
  instead.

## Documentation

- Follow the Home Assistant
  [documentation style guide](https://contributors.home-assistant.io/writing/reference/style/)
  in `README.md`: sentence-case headings, bold only for UI elements and the
  brand, lists instead of tables, numbered lists for steps, CAPS placeholders,
  and the Oxford comma.
- Keep the installation instructions within the
  `<!-- ha-marketplace:exclude-start -->` and
  `<!-- ha-marketplace:exclude-end -->` markers, they're not shown on the
  Marketplace page.
- Update the README when a change affects what users see: features, entities,
  actions, known limitations, or troubleshooting.

## Translations

- `en.json` is the source. When you add, change, or remove a string in it, do the
  same in every other translation file, so the keys stay the same in all of them.
- There is a translation file for every language Home Assistant supports, see
  `homeassistant/generated/languages.py`.
- Keep translations that other people contributed. Check the git history of a
  file before replacing a string.
- Where Home Assistant already translates the same English text, use its
  translation, from the translation files of the Home Assistant components.
  Machine translate only what's left.
- Keep placeholders like `{name}`, Markdown links, and code in backticks
  unchanged.
- Keep in English what the NAD device shows in English, like the listening
  modes, and names and formats like Dolby, DTS, HDMI CEC, and 1080p.
- Translations of select options are keyed by the slugified device value. When
  a device configuration in `nad_serial` adds an enum value, add its option to
  every translation file.

## Good practices

- Keep comments concise. Explain why, not what.
- Keep try-clauses as small as possible.
- Avoid passing the stringified original exception as a translation
  placeholder, unless no more specific error is available.
- When validation guarantees a dict key exists, use `data["key"]` instead of
  `.get("key")`.

## AI policy

This project follows the
[Open Home Foundation AI Policy](https://github.com/home-assistant/core/blob/dev/AI_POLICY.md)
of Home Assistant.
Autonomous contributions are not accepted: a human must review, understand,
and be able to explain every change before it is submitted. Do not open issues
or pull requests autonomously, and do not post comments on behalf of a user
without their review.
