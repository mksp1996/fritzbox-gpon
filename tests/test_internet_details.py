"""Regression tests for sanitized and independent WAN/IGD readings."""
from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

path = Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon/internet_details.py"
spec = importlib.util.spec_from_file_location("internet_details", path)
details = importlib.util.module_from_spec(spec)
spec.loader.exec_module(details)


class TestInternetDetails(unittest.TestCase):
    def test_discover_igd_common_and_ip_services_independently(self):
        base = "http://router:49000/"
        ip = '<service><serviceType>urn:schemas-upnp-org:service:WANIPConnection:2</serviceType><controlURL>/igdupnp/ip</controlURL></service>'
        common = '<service><serviceType>urn:schemas-upnp-org:service:WANCommonInterfaceConfig:1</serviceType><controlURL>/igdupnp/common</controlURL></service>'
        def root(*services):
            return ET.fromstring('<root xmlns="urn:schemas-upnp-org:device-1-0"><serviceList>' + "".join(services) + '</serviceList></root>')
        ip_service, common_service = details.discover_igd_services(root(ip, common), base)
        self.assertEqual(ip_service["url"], base + "igdupnp/ip")
        self.assertEqual(common_service, {"serviceType": "urn:schemas-upnp-org:service:WANCommonInterfaceConfig:1", "url": base + "igdupnp/common"})
        self.assertEqual(details.discover_igd_services(root(common), base), (None, common_service))
        self.assertEqual(details.discover_igd_services(root(ip, common, common), base), (ip_service, None))
        self.assertEqual(details.discover_igd_services(root(ip, common.replace("/igdupnp/common", "https://example.test/common")), base), (ip_service, None))

    def test_select_active_wan_service_only(self):
        ip = {"serviceType": "urn:dslforum-org:service:WANIPConnection:1",
              "serviceId": "urn:WANIPConnection-com:serviceId:WANIPConnection1", "url": "http://router/upnp/ip"}
        ppp = {"serviceType": "urn:dslforum-org:service:WANPPPConnection:1",
               "serviceId": "urn:WANPPPConnection-com:serviceId:WANPPPConnection1", "url": "http://router/upnp/ppp"}
        self.assertIs(details.select_wan_service("1.WANPPPConnection.1", [ip, ppp]), ppp)
        self.assertIs(details.select_wan_service("1.WANIPConnection.1", [ip, ppp]), ip)
        for default in ["1.WANPPPConnection.2", "", None, {}, "garbage"]:
            self.assertIsNone(details.select_wan_service(default, [ip, ppp]))
        self.assertIsNone(details.select_wan_service("1.WANIPConnection.1", [ip, ip]))

    def test_local_control_urls_only(self):
        self.assertEqual(details.local_control_url("http://router:49000/", "/igdupnp/control/WANIPConn1"),
                         "http://router:49000/igdupnp/control/WANIPConn1")
        for control in ["https://example.test/other", "//example.test/path", None, ""]:
            self.assertIsNone(details.local_control_url("http://router:49000/", control))

    def test_distinct_protocol_uptimes_and_private_fields_not_retained(self):
        now = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
        data = details.parse_wan_info({
            "NewConnectionStatus": "Connected", "NewUptime": "3600", "NewExternalIPAddress": "192.0.2.10",
            "NewX_AVM-DE_IPv6ConnectionStatus": "Connected", "NewX_AVM-DE_IPv6Uptime": "60",
            "NewUserName": "TEST_ACCOUNT", "NewMACAddress": "TEST_MAC",
        }, "WANPPPConnection", now=now)
        self.assertEqual(data["ipv4_connected_since"]["value"], "2026-01-01T11:00:00+00:00")
        self.assertEqual(data["ipv6_connected_since"]["value"], "2026-01-01T11:59:00+00:00")
        self.assertEqual(data["ipv4_connection_uptime"]["value"], 3600)
        self.assertEqual(data["ipv6_connection_uptime"]["value"], 60)
        self.assertEqual(data["ipv4_address"]["value"], "192.0.2.10")
        self.assertNotIn("TEST_ACCOUNT", str(data))
        self.assertNotIn("TEST_MAC", str(data))

    def test_missing_ipv6_status_does_not_inherit_v4(self):
        data = details.parse_wan_info({"NewConnectionStatus": "Connected", "NewUptime": "0",
                                       "NewExternalIPAddress": "0.0.0.0", "NewX_AVM-DE_IPv6Uptime": "3"},
                                      "WANIPConnection")
        self.assertEqual(data["ipv4_connection_uptime"]["value"], 0)
        self.assertNotIn("ipv4_address", data)
        self.assertNotIn("ipv6_connection_uptime", data)
        self.assertNotIn("ipv6_connection_status", data)
        data = details.parse_wan_info({"NewConnectionStatus": "Disconnected", "NewUptime": "123",
                                       "NewExternalIPAddress": "192.0.2.1"}, "WANIPConnection")
        self.assertEqual(data["ipv4_connection_status"]["value"], "Disconnected")
        self.assertNotIn("ipv4_connected_since", data)
        self.assertNotIn("ipv4_address", data)

    def test_provider_not_an_olt_or_sfp_value(self):
        self.assertEqual(details.parse_provider({"NewX_AVM-DE_Provider": "Example ISP"})["internet_provider"]["value"],
                         "Example ISP")
        self.assertEqual(details.parse_provider({"olt_manufacturer": "Example OLT"}), {})

    def test_netmoni_known_shapes_dns_no_active_server_guess(self):
        row = {"ipv4": {"ip": "192.0.2.10", "dns": [{"ip": "192.0.2.53"}]},
               "ipv6": {"ip": "2001:db8:1::1", "dns": [
                   {"ip": "2001:db8:2::53"}, {"ip": "2001:db8:3::53"}, {"ip": "192.0.2.2"}]}}
        for response in [{"data": {"connections": [row]}}, {"data": {"internet": {"connections": [row]}}}]:
            data = details.parse_netmoni(response)
            self.assertEqual(data["ipv6_address"]["value"], "2001:db8:1::1")
            self.assertEqual(data["dns_ipv4_server_1"]["value"], "192.0.2.53")
            self.assertEqual(data["dns_ipv6_server_2"]["value"], "2001:db8:3::53")
            self.assertNotIn("dns_active_server", data)
        self.assertEqual(details.parse_netmoni({"data": {"connections": [row, row]}}), {})
        self.assertEqual(details.parse_netmoni({"data": {"connections": "invalid"}}), {})

    def test_igd_prefix_and_lifetimes(self):
        a = {"NewExternalIPv6Address": "2001:db8:1::1", "NewValidLifetime": "800", "NewPreferedLifetime": "100"}
        p = {"NewIPv6Prefix": "2001:db8:abcd:ed00::", "NewPrefixLength": "56",
             "NewValidLifetime": "700", "NewPreferedLifetime": "0"}
        data = details.parse_igd_ipv6(a, p, observed_address="2001:db8:1::1")
        self.assertEqual(data["ipv6_prefix"]["value"], "2001:db8:abcd:ed00::/56")
        self.assertEqual(data["ipv6_address_valid_lifetime"]["value"], 800)
        self.assertEqual(data["ipv6_address_preferred_lifetime"]["value"], 100)
        self.assertEqual(data["ipv6_prefix_valid_lifetime"]["value"], 700)
        self.assertEqual(data["ipv6_prefix_preferred_lifetime"]["value"], 0)
        self.assertEqual(details.parse_igd_ipv6(a, p, observed_address="2001:db8:2::1"), {})

    def test_invalid_or_infinite_lifetimes_not_assumed(self):
        data = details.parse_igd_ipv6({"NewExternalIPv6Address": "2001:db8::1",
                                      "NewValidLifetime": "4294967295", "NewPreferedLifetime": "invalid"},
                                     {"NewIPv6Prefix": "2001:db8::123", "NewPrefixLength": "56"})
        self.assertEqual(set(data), {"ipv6_address"})
        self.assertEqual(details.parse_igd_ipv6({}, {}), {})

    def test_dns_igd_fallback(self):
        self.assertEqual(details.parse_igd_dns({"NewIPv6DNSServer1": "2001:db8::53",
                                                "NewIPv6DNSServer2": "::"}, 6)["dns_ipv6_server_1"]["value"],
                         "2001:db8::53")
        self.assertEqual(details.parse_igd_dns({"NewIPv4DNSServer1": "2001:db8::53"}, 4), {})


if __name__ == "__main__":
    unittest.main()
