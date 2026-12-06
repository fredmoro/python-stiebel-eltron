"""WPM-2 / model 165 map, verified on WPL 18 cool with IWS-2-EEV.

Only manufacturer-mapped registers are read by this profile.
"""

from modbus_connection import ModbusUnit
from modbus_connection.model import Component, gauge, integer

from . import UNAVAILABLE, in_range, scaled_sum
from ._components import ControllerComponents
from .wpm import WpmEnergyData, WpmStiebelEltronAPI, WpmSystemState, WpmSystemValues


class Wpm2SystemValues(WpmSystemValues):
    actual_temperature_hk_1 = gauge(515, 0.1, nan=UNAVAILABLE, unit="°C")
    # 515 is heating-circuit temperature, not the HP return on this controller.
    actual_return_temperature = gauge(541, 0.1, nan=UNAVAILABLE, unit="°C")
    hot_gas_temperature = gauge(543, 0.1, nan=UNAVAILABLE, unit="°C")
    high_pressure = gauge(546, 0.01, nan=UNAVAILABLE, unit="bar")
    low_pressure = gauge(544, 0.01, nan=UNAVAILABLE, unit="bar")


class Wpm2SystemState(WpmSystemState):
    bus_status = integer(2504, signed=True, nan=UNAVAILABLE)


class Wpm2EnergyData(WpmEnergyData):
    vd_heating_day = integer(3522, signed=False, nan=UNAVAILABLE, unit="kWh")
    vd_heating_total = scaled_sum(3523, (1, 1000), unit="kWh")
    vd_dhw_day = integer(3525, signed=False, nan=UNAVAILABLE, unit="kWh")
    vd_dhw_total = scaled_sum(3526, (1, 1000), unit="kWh")
    nhz_heating_total = scaled_sum(3528, (1, 1000), unit="kWh")
    nhz_dhw_total = scaled_sum(3530, (1, 1000), unit="kWh")
    vd_heating_day_consumed = integer(3532, signed=False, nan=UNAVAILABLE, unit="kWh")
    vd_heating_total_consumed = scaled_sum(3533, (1, 1000), unit="kWh")
    vd_dhw_day_consumed = integer(3535, signed=False, nan=UNAVAILABLE, unit="kWh")
    vd_dhw_total_consumed = scaled_sum(3536, (1, 1000), unit="kWh")
    vd_heating = integer(3539, signed=False, nan=UNAVAILABLE, unit="h")
    vd_dhw = integer(3542, signed=False, nan=UNAVAILABLE, unit="h")
    vd_cooling = integer(3544, signed=False, nan=UNAVAILABLE, unit="h")
    nhz_1 = integer(3545, signed=False, nan=UNAVAILABLE, unit="h")
    nhz_2 = integer(3546, signed=False, nan=UNAVAILABLE, unit="h")
    nhz_1_2 = integer(3547, signed=False, nan=UNAVAILABLE, unit="h")


class Wpm2PhysicalInputs(Component):
    register_space = "input"
    register_ranges = ((5002, 5003),)
    sg_input_1 = integer(5002, signed=False, nan=UNAVAILABLE)
    sg_input_2 = integer(5003, signed=False, nan=UNAVAILABLE)


class Wpm2LocalValues(Component):
    register_space = "input"
    register_ranges = ((9000, 9021),)
    fek_humidity = gauge(9000, 0.1, nan=UNAVAILABLE, unit="%")
    frost_temperature = gauge(9001, 0.1, nan=UNAVAILABLE, unit="°C")
    hp_outdoor_temperature = gauge(9002, 0.1, nan=UNAVAILABLE, unit="°C")
    evaporator_temperature = gauge(9003, 0.1, nan=UNAVAILABLE, unit="°C")
    recuperator_temperature = gauge(9004, 0.1, nan=UNAVAILABLE, unit="°C")
    injection_temperature = gauge(9005, 0.1, nan=UNAVAILABLE, unit="°C")
    defrost_runtime = integer(9006, signed=False, nan=UNAVAILABLE, unit="h")
    heating_wh = integer(9007, signed=False, nan=UNAVAILABLE, unit="Wh")
    dhw_wh = integer(9008, signed=False, nan=UNAVAILABLE, unit="Wh")
    heating_consumed_wh = integer(9009, signed=False, nan=UNAVAILABLE, unit="Wh")
    dhw_consumed_wh = integer(9010, signed=False, nan=UNAVAILABLE, unit="Wh")
    evu_raw = integer(9011, signed=False, nan=UNAVAILABLE, unit=None)
    pumps_raw = integer(9012, signed=False, nan=UNAVAILABLE, unit=None)
    hp_switch_raw = integer(9013, signed=False, nan=UNAVAILABLE, unit=None)
    wpm_version = integer(9014, signed=False, nan=UNAVAILABLE, unit=None)
    iws_version = integer(9015, signed=False, nan=UNAVAILABLE, unit=None)
    clock_day = integer(9016, signed=False, nan=UNAVAILABLE, unit=None)
    clock_month = integer(9017, signed=False, nan=UNAVAILABLE, unit=None)
    clock_year = integer(9018, signed=False, nan=UNAVAILABLE, unit=None)
    clock_hour = integer(9019, signed=False, nan=UNAVAILABLE, unit=None)
    clock_minute = integer(9020, signed=False, nan=UNAVAILABLE, unit=None)
    profile_signature = integer(9021, signed=False, nan=UNAVAILABLE, unit=None)


class Wpm2ClockControl(Component):
    """Local HOLDING registers: require a separately detected model signature."""

    register_space = "holding"
    register_ranges = ((9000, 9005),)
    day = integer(9000, signed=False, nan=UNAVAILABLE, writable=in_range(1, 31))
    month = integer(9001, signed=False, nan=UNAVAILABLE, writable=in_range(1, 12))
    year = integer(9002, signed=False, nan=UNAVAILABLE, writable=in_range(0, 99))
    hour = integer(9003, signed=False, nan=UNAVAILABLE, writable=in_range(0, 23))
    minute = integer(9004, signed=False, nan=UNAVAILABLE, writable=in_range(0, 59))
    profile_signature = integer(9005, signed=False, nan=UNAVAILABLE)


class Wpm2StiebelEltronAPI(WpmStiebelEltronAPI):
    def __init__(self, unit: ModbusUnit, *, local_registers: bool = False) -> None:
        super().__init__(unit)
        self.system_values = Wpm2SystemValues(unit)
        self.system_state = Wpm2SystemState(unit)
        self.energy_data = Wpm2EnergyData(unit)
        self.wpm2_inputs = Wpm2PhysicalInputs(unit)
        self.wpm2_local = Wpm2LocalValues(unit)
        self.wpm2_clock_control = Wpm2ClockControl(unit)
        self._group = ControllerComponents(
            unit,
            retry_register_start=True,
            required=[self.system_values, self.system_parameters, self.system_state, self.energy_data, self.energy_management_settings, self.energy_system_information],
            optional=[self.wpm2_inputs] + ([self.wpm2_local, self.wpm2_clock_control] if local_registers else []),
        )
