"""Resolve the cockpit's device from Home Assistant's device registry."""


def select_panel_device_id(devices, domain, entry_id):
    """Match the identifier shared by all GPON sensors and binary sensors.

    Do not guess from the config entry ID, device name, or an unrelated device.
    """
    matches = {
        device.id
        for device in devices
        if (domain, entry_id) in device.identifiers and device.id
    }
    return next(iter(matches)) if len(matches) == 1 else None
