/** Tests for the Internet-bandwidth cards using synthetic entity states. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

function makePanel() {
    const storage = new Map();
    let Panel;
    const context = {
        HTMLElement: class {
            attachShadow() { this.shadowRoot = {}; }
        },
        customElements: {
            get() { return undefined; },
            define(_name, constructor) { Panel = constructor; },
        },
        console,
        localStorage: {
            getItem(key) { return storage.get(key) ?? null; },
            setItem(key, value) { storage.set(key, value); },
        },
    };
    vm.runInNewContext(
        fs.readFileSync(path.join(__dirname, "../custom_components/fritzbox_gpon/frontend/panel.js"), "utf8"),
        context,
    );
    const panel = new Panel();
    panel._panel = { config: { entities: {
        internet_bandwidth_download: "sensor.renamed_download",
        internet_bandwidth_upload: "sensor.renamed_upload",
        connection_rate_down: "sensor.renamed_gpon_down",
        connection_rate_up: "sensor.renamed_gpon_up",
        rx_power: "sensor.renamed_rx",
        tx_power: "sensor.renamed_tx",
    } } };
    const state = (value, unit) => ({state: String(value), attributes: {unit_of_measurement: unit}});
    panel._hass = {states: {
        "sensor.renamed_download": state(1120, "Mbit/s"),
        "sensor.renamed_upload": state(566.3, "Mbit/s"),
        "sensor.renamed_gpon_down": state(2.5, "Gbit/s"),
        "sensor.renamed_gpon_up": state(1.25, "Gbit/s"),
        "sensor.renamed_rx": state(-11, "dBm"),
        "sensor.renamed_tx": state(2.5, "dBm"),
    }};
    return {panel, storage};
}

test("overview displays the Internet bandwidth above the separate GPON rates", () => {
    const {panel} = makePanel();
    const html = panel.overview();
    assert.match(html, /Internet-Bandbreite \(max\.\)/);
    assert.match(html, /data-metric="internet_bandwidth_download"/);
    assert.match(html, /data-metric="internet_bandwidth_upload"/);
    assert.match(html, /1,12 Gbit\/s/);
    assert.match(html, /566,3 Mbit\/s/);
    assert.match(html, /GPON Download/);
    assert.match(html, /GPON Upload/);
    assert.ok(html.indexOf("internet_bandwidth_download") < html.indexOf("connection_rate_down"));
    assert.match(html, /data-metric="rx_power"/);
    assert.match(html, /data-metric="tx_power"/);
});

test("Glasfaser view displays both bandwidth cards and separate optical rates", () => {
    const {panel} = makePanel();
    const html = panel.fiberOverview();
    assert.match(html, /data-metric="internet_bandwidth_download"/);
    assert.match(html, /data-metric="internet_bandwidth_upload"/);
    assert.match(html, /GPON-Empfangsrate/);
    assert.match(html, /GPON-Senderate/);
    assert.match(html, /Optische Empfangsleistung/);
});

test("missing and unavailable sensors display a dash rather than a guessed rate", () => {
    const {panel, storage} = makePanel();
    panel._hass.states["sensor.renamed_download"].state = "unavailable";
    delete panel._hass.states["sensor.renamed_upload"];
    const html = panel.internetBandwidthPanel();
    assert.equal((html.match(/<strong>—<\/strong>/g) || []).length, 2);
    panel.recordMetricHistory();
    assert.equal(storage.has("fritzbox-gpon-cockpit-history:sensor.renamed_download"), false);
    assert.equal(storage.has("fritzbox-gpon-cockpit-history:sensor.renamed_upload"), false);
});

test("history records both actual registered entities and renders their history charts", () => {
    const {panel, storage} = makePanel();
    panel.recordMetricHistory();
    assert.equal(JSON.parse(storage.get("fritzbox-gpon-cockpit-history:sensor.renamed_download"))[0][1], 1120);
    assert.equal(JSON.parse(storage.get("fritzbox-gpon-cockpit-history:sensor.renamed_upload"))[0][1], 566.3);
    for (const key of ["internet_bandwidth_download", "internet_bandwidth_upload"]) {
        panel.activeMetric = key;
        assert.match(panel.metricModal(), /<polyline/);
    }
    assert.match(panel.metricStatistics(), /Internet-Bandbreite Download \(max\.\)/);
    assert.match(panel.metricStatistics(), /Internet-Bandbreite Upload \(max\.\)/);
});

test("WAN protocol and DNS details are visible without using real device addresses", () => {
    const {panel} = makePanel();
    const values = {
        internet_provider: ["Example ISP", ""],
        ipv4_connection_status: ["Connected", ""],
        ipv4_connected_since: ["2026-01-01T11:00:00+00:00", ""],
        ipv4_address: ["192.0.2.10", ""],
        ipv6_connection_status: ["Connected", ""],
        ipv6_address: ["2001:db8:1::1", ""],
        ipv6_prefix: ["2001:db8:abcd:ed00::/56", ""],
        ipv6_address_valid_lifetime: ["800", "s"],
        dns_ipv6_server_1: ["2001:db8::53", ""],
    };
    for (const [key, [state, unit]] of Object.entries(values)) {
        const id = "sensor.test_" + key;
        panel._panel.config.entities[key] = id;
        panel._hass.states[id] = {state, attributes: {unit_of_measurement: unit}};
    }
    for (const html of [panel.overview(), panel.fiberOverview()]) {
        assert.match(html, /Internet-Verbindungsdetails/);
        assert.match(html, /Example ISP/);
        assert.match(html, /192\.0\.2\.10/);
        assert.match(html, /2001:db8:1::1/);
        assert.match(html, /2001:db8:abcd:ed00::\/56/);
        assert.match(html, /800 s/);
        assert.match(html, /2001:db8::53/);
        assert.doesNotMatch(html, /2026-01-01T11:00:00\+00:00/);
    }
});
