"""Sound and chevron entities (Stargate P4Z; sound only on the P4X)."""

from copy import deepcopy

from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.viperdynamics.const import DOMAIN

from .conftest import INFO, STATE

SOUND_CAPS = ["sound", "volume", "wormhole_hum"]
CHEVRON_CAPS = ["gate_interval", "dial", "chevrons", "chevron_mode", "chevron_auto", "chevron_day",
                "chevron_night", "chevron_dial", "chevron_photo"]

P4Z_INFO = {
    **INFO,
    "model": "stargate_p4z",
    "model_name": "Stargate P4Z",
    "name": "P4Z-1A2",
    "capabilities": INFO["capabilities"] + SOUND_CAPS + CHEVRON_CAPS,
    "chevron_modes": ["Off", "Follow the gate", "Always on"],
    "chevron_dials": ["Normal", "Rotary"],
    "chevron_photo_effects": ["Same as the gate", "Fairy lights", "Color chase", "Dim red glow",
                              "Rainbow wheel", "Breathing (chevron color)", "Candlelight", "Off"],
}

P4Z_STATE = {
    **STATE,
    "sound": True,
    "volume": 70,
    "wormhole_hum": True,
    "chevron_mode": 2,
    "chevron_brightness": 100,
    "chevron_color": [255, 90, 0],
    "chevron_auto": True,
    "chevron_day": 80,
    "chevron_night": 20,
    "chevron_dial": 1,
    "chevron_photo": 1,
    "gate_interval": 38,
}


async def _setup(hass: HomeAssistant, client, info, state) -> MockConfigEntry:
    client.get_info.return_value = deepcopy(info)
    client.get_state.return_value = deepcopy(state)
    current = deepcopy(state)

    async def control(**values):
        current.update(values)
        return deepcopy(current)

    client.control.side_effect = control
    entry = MockConfigEntry(domain=DOMAIN, unique_id=info["id"], data={CONF_HOST: "192.168.1.50"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_p4z_entities(hass: HomeAssistant, mock_client) -> None:
    await _setup(hass, mock_client, P4Z_INFO, P4Z_STATE)

    light = hass.states.get("light.p4z_1a2_chevrons")
    assert light.state == "on"
    assert light.attributes["rgb_color"] == (255, 90, 0)
    assert light.attributes["brightness"] == 255
    assert hass.states.get("select.p4z_1a2_chevron_mode").state == "Always on"
    assert hass.states.get("select.p4z_1a2_dialing_method").state == "Rotary"
    assert hass.states.get("select.p4z_1a2_photo_frame_and_clock_chevron_effect").state == "Fairy lights"
    assert hass.states.get("switch.p4z_1a2_automatic_chevron_brightness").state == "on"
    assert hass.states.get("number.p4z_1a2_chevron_day_brightness").state == "80"
    assert hass.states.get("number.p4z_1a2_chevron_night_brightness").state == "20"
    assert hass.states.get("switch.p4z_1a2_sound").state == "on"
    assert hass.states.get("number.p4z_1a2_volume").state == "70"
    assert hass.states.get("switch.p4z_1a2_wormhole_hum").state == "on"
    assert hass.states.get("button.p4z_1a2_dial_new_address") is not None


async def test_p4z_controls(hass: HomeAssistant, mock_client) -> None:
    await _setup(hass, mock_client, P4Z_INFO, P4Z_STATE)
    ctl = mock_client.control

    async def call(domain, service, data):
        await hass.services.async_call(domain, service, data, blocking=True)

    await call("light", "turn_off", {"entity_id": "light.p4z_1a2_chevrons"})
    ctl.assert_awaited_with(chevron_mode=0)
    assert hass.states.get("light.p4z_1a2_chevrons").state == "off"

    # Turning back on restores the mode that was in use (always on), with the new color.
    await call("light", "turn_on", {"entity_id": "light.p4z_1a2_chevrons", "rgb_color": [0, 120, 255]})
    ctl.assert_awaited_with(chevron_mode=2, chevron_color=[0, 120, 255])

    await call("light", "turn_on", {"entity_id": "light.p4z_1a2_chevrons", "brightness": 128})
    ctl.assert_awaited_with(chevron_brightness=50)

    await call("select", "select_option",
               {"entity_id": "select.p4z_1a2_chevron_mode", "option": "Follow the gate"})
    ctl.assert_awaited_with(chevron_mode=1)

    await call("select", "select_option",
               {"entity_id": "select.p4z_1a2_dialing_method", "option": "Normal"})
    ctl.assert_awaited_with(chevron_dial=0)

    await call("select", "select_option",
               {"entity_id": "select.p4z_1a2_photo_frame_and_clock_chevron_effect", "option": "Candlelight"})
    ctl.assert_awaited_with(chevron_photo=6)

    await call("switch", "turn_off", {"entity_id": "switch.p4z_1a2_automatic_chevron_brightness"})
    ctl.assert_awaited_with(chevron_auto=False)

    await call("number", "set_value", {"entity_id": "number.p4z_1a2_chevron_night_brightness", "value": 5})
    ctl.assert_awaited_with(chevron_night=5)

    await call("switch", "turn_off", {"entity_id": "switch.p4z_1a2_wormhole_hum"})
    ctl.assert_awaited_with(wormhole_hum=False)

    assert hass.states.get("number.p4z_1a2_gate_re_establish_interval").state == "38"
    await call("number", "set_value", {"entity_id": "number.p4z_1a2_gate_re_establish_interval", "value": 15})
    ctl.assert_awaited_with(gate_interval=15)

    await call("number", "set_value", {"entity_id": "number.p4z_1a2_volume", "value": 40})
    ctl.assert_awaited_with(volume=40)

    await call("switch", "turn_off", {"entity_id": "switch.p4z_1a2_sound"})
    ctl.assert_awaited_with(sound=False)

    await call("button", "press", {"entity_id": "button.p4z_1a2_dial_new_address"})
    ctl.assert_awaited_with(action="dial")


async def test_p4x_sound_without_chevrons(hass: HomeAssistant, mock_client) -> None:
    info = {**INFO, "capabilities": INFO["capabilities"] + SOUND_CAPS}
    state = {**STATE, "sound": False, "volume": 100, "wormhole_hum": False}
    await _setup(hass, mock_client, info, state)

    assert hass.states.get("switch.p4x_1a2_sound").state == "off"
    assert hass.states.get("number.p4x_1a2_volume").state == "100"
    assert hass.states.get("switch.p4x_1a2_wormhole_hum").state == "off"
    assert hass.states.get("light.p4x_1a2_chevrons") is None
    assert hass.states.get("select.p4x_1a2_chevron_mode") is None
    assert hass.states.get("button.p4x_1a2_dial_new_address") is None
