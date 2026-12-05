# FRITZ!Box GPON

Home Assistant integration for reading GPON information from a FRITZ!Box device.

## Installation

Copy the `custom_components/fritzbox_gpon` directory into your Home Assistant configuration's `custom_components` directory and restart Home Assistant.

## Configuration

Add the **FRITZ!Box GPON** integration through **Settings → Devices & services → Add integration**. Enter the FRITZ!Box host, port, username, and password.

## Notes

The integration polls the configured device periodically and exposes the received values as sensor entities.
