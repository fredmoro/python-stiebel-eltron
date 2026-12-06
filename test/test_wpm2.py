"""WPM-2 mappings captured from a WPL 18 cool / ISG 12.2.3 installation."""

import pytest
from modbus_connection.mock import MockModbusConnection

from pystiebeleltron import ControllerModel, get_controller_model
from pystiebeleltron.wpm import WpmStiebelEltronAPI
from pystiebeleltron.wpm2 import Wpm2StiebelEltronAPI


@pytest.mark.asyncio
async def test_wpm2_factory_map_and_other_models_are_isolated():
    connection = MockModbusConnection()
    unit = connection.for_unit(1)
    unit.input.update({address: 0x8000 for address in range(10000)})
    unit.holding.update({address: 0x8000 for address in range(5000)})
    unit.input.update(
        {
            5001: 165,
            515: 231,
            541: 235,
            543: 573,
            544: 362,
            546: 1452,
            2502: 65,
            2504: 0xFFFF,
            3522: 82,
            3523: 216,
            3524: 4,
            3525: 12,
            3526: 968,
            3527: 85,
            3539: 9149,
            3542: 6293,
            3545: 15,
            3546: 10,
            3547: 84,
            5002: 1,
            5003: 0,
        }
    )
    assert await get_controller_model(unit) is ControllerModel.WPM_2
    api = Wpm2StiebelEltronAPI(unit)
    await api.async_update()
    assert api.system_values.actual_temperature_hk_1 == 23.1
    assert api.system_values.actual_return_temperature == 23.5
    assert api.system_values.high_pressure == 14.52
    assert api.system_state.bus_status == -1
    assert api.system_state.operating_status_wpm_3 == 65
    assert api.energy_data.vd_heating_day == 82
    assert api.energy_data.vd_heating_total == 4216
    assert api.energy_data.vd_dhw_total == 85968
    assert api.energy_data.vd_heating == 9149
    assert api.energy_data.vd_dhw == 6293
    assert api.energy_data.vd_cooling is None
    assert api.energy_data.nhz_1 == 15
    assert api.wpm2_inputs.sg_input_1 == 1
    assert all(event.address < 9000 for event in unit.read_events)
    unit.input[515] = 0x8000
    await api.async_update()
    assert api.system_values.actual_temperature_hk_1 is None
    generic = WpmStiebelEltronAPI(unit)
    await generic.async_update()
    assert generic.energy_data.vd_heating_day is None
    await connection.close()


@pytest.mark.asyncio
async def test_custom_map_is_opt_in_and_clock_writes_are_bounded():
    connection = MockModbusConnection()
    unit = connection.for_unit(1)
    unit.input.update({9000: 456, 9001: 65516, 9006: 40000, 9021: 165})
    unit.holding.update({9000: 6, 9001: 12, 9002: 26, 9003: 11, 9004: 30, 9005: 165})
    api = Wpm2StiebelEltronAPI(unit)
    await api.async_update()
    assert api.wpm2_local.profile_signature is None
    assert all(event.address < 9000 for event in unit.read_events)
    api = Wpm2StiebelEltronAPI(unit, local_registers=True)
    await api.async_update()
    assert api.wpm2_local.fek_humidity == 45.6
    assert api.wpm2_local.frost_temperature == -2
    assert api.wpm2_local.defrost_runtime == 40000
    assert api.wpm2_clock_control.profile_signature == 165
    await api.wpm2_clock_control.write("minute", 42)
    assert unit.holding[9004] == 42
    with pytest.raises(ValueError):
        await api.wpm2_clock_control.write("month", 13)
    with pytest.raises(AttributeError):
        await api.wpm2_clock_control.write("profile_signature", 390)
    await connection.close()


def test_clock_calendar_validation_and_month_transition():
    from datetime import datetime

    from pystiebeleltron.wpm2_clock import clock_datetime, clock_write_plan

    assert clock_datetime([26, 12, 6, 11, 30]) == datetime(2026, 12, 6, 11, 30)
    for fields in ([26, 2, 30, 11, 30], [26, None, 6, 11, 30], [26, 12, 6, 24, 0], [26, 12, 6, float("nan"), 0], [26, 12]):
        assert clock_datetime(fields) is None
    assert clock_write_plan(datetime(2026, 1, 31), datetime(2026, 2, 1, 12, 5)) == [
        ("day", 1),
        ("year", 26),
        ("month", 2),
        ("day", 1),
        ("hour", 12),
        ("minute", 5),
    ]
