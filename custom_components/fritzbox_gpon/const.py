DOMAIN = "fritzbox_gpon"
CONF_HOST = "host"
CONF_PORT = "port"
CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_SCAN_INTERVAL = "scan_interval"
DEFAULT_PORT = 49000
DEFAULT_SCAN_INTERVAL = 60
PLATFORMS = ["sensor", "binary_sensor"]

CONF_QUALITY_ENABLED = "internet_quality_enabled"
CONF_QUALITY_TARGET = "internet_quality_target"
DEFAULT_QUALITY_TARGET = "1.1.1.1"

CONF_FAULT_AUTO = "fault_report_auto"
CONF_FAULT_SCRIPT = "fault_report_script"
CONF_FAULT_DELAY = "fault_report_delay_minutes"
CONF_FAULT_WARNINGS = "fault_report_include_warnings"
DEFAULT_FAULT_DELAY = 5

CONF_SPEEDTEST_AUTO = "speedtest_auto"
CONF_SPEEDTEST_INTERVAL = "speedtest_interval_hours"
CONF_SPEEDTEST_SERVER = "speedtest_server_mode"
CONF_SPEEDTEST_PROFILE = "speedtest_profile"

CONF_HEALTH_WARNING = "health_warning_threshold"
CONF_HEALTH_CRITICAL = "health_critical_threshold"
