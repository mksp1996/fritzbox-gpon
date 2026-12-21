/** Tests for the Internet-bandwidth cards using synthetic entity states. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

function makePanel(shadowRoot = {}) {
    const storage = new Map();
    let Panel;
    const context = {
        HTMLElement: class {
            attachShadow() { this.shadowRoot = shadowRoot; }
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

/** Minimal DOM fixture: replacing shadow markup destroys the nav and its scroll position,
 * just as in the mobile browser. Partial content replacements leave it mounted. */
class ElementFixture {
    constructor(dataset = {}) {
        this.dataset = dataset;
        this.textContent = "";
        this.scrollLeft = 0;
        this.listeners = {};
        this.attributes = {};
        const classes = new Set();
        this.classList = {
            toggle: (name, enabled) => enabled ? classes.add(name) : classes.delete(name),
            contains: name => classes.has(name),
        };
    }
    addEventListener(type, cb) { (this.listeners[type] ??= []).push(cb); }
    setAttribute(name, value) { this.attributes[name] = value; }
    emit(type, target = this) {
        for (const cb of this.listeners[type] || []) cb({target});
    }
}
class ShadowFixture {
    constructor() { this.mounts = 0; this.elements = {}; this.tabs = []; }
    set innerHTML(markup) {
        this.mounts++;
        this.elements = {};
        for (const selector of [".shell", "nav", ".model", ".status", ".count", ".refresh", ".menu-toggle", "main.detail", ".metric-modal-slot"]) {
            const exists = selector.startsWith(".") || selector.includes(".")
                ? markup.includes('class="' + selector.split(".").pop() + '"')
                : markup.includes("<" + selector);
            if (exists) this.elements[selector] = new ElementFixture();
        }
        this.tabs = [...markup.matchAll(/data-tab="([^"]+)"/g)].map(m => new ElementFixture({tab: m[1]}));
    }
    querySelector(selector) { return this.elements[selector] ?? null; }
    querySelectorAll(selector) { return selector === "[data-tab]" ? this.tabs : []; }
}

test("live sensor updates keep the same navigation and horizontal scroll position", () => {
    const shadow = new ShadowFixture();
    const {panel} = makePanel(shadow);
    panel.render();
    const nav = shadow.querySelector("nav");
    nav.scrollLeft = 160;
    const originalTabs = shadow.tabs;
    const originalBody = shadow.querySelector("main.detail").innerHTML;
    panel.hass = {states: {
        ...panel._hass.states,
        "sensor.renamed_download": {state: "1200", attributes: {unit_of_measurement: "Mbit/s"}},
    }};
    assert.equal(shadow.mounts, 1);
    assert.equal(shadow.querySelector("nav"), nav);
    assert.equal(nav.scrollLeft, 160);
    assert.equal(shadow.tabs, originalTabs);
    assert.notEqual(shadow.querySelector("main.detail").innerHTML, originalBody);
    assert.match(shadow.querySelector("main.detail").innerHTML, /1,2 Gbit\/s/);
});

test("repeated updates and tab switches preserve the navigation without duplicate listeners", () => {
    const shadow = new ShadowFixture();
    const {panel} = makePanel(shadow);
    panel.render();
    const nav = shadow.querySelector("nav");
    nav.scrollLeft = 220;
    const statistics = shadow.tabs.find(b => b.dataset.tab === "stats");
    for (let i = 0; i < 10; i++) panel.hass = {...panel._hass};
    panel.narrow = true;
    statistics.emit("click");
    assert.equal(shadow.mounts, 1);
    assert.equal(statistics.listeners.click.length, 1);
    assert.equal(panel.tab, "stats");
    assert.equal(statistics.classList.contains("active"), true);
    assert.equal(statistics.attributes["aria-pressed"], "true");
    assert.equal(shadow.tabs[0].classList.contains("active"), false);
    assert.equal(shadow.querySelector("nav"), nav);
    assert.equal(nav.scrollLeft, 220);
    assert.match(shadow.querySelector("main.detail").innerHTML, /Erweiterte Statistiken/);
});

test("persistent header uses latest entity configuration and connection status", () => {
    const shadow = new ShadowFixture();
    const {panel} = makePanel(shadow);
    panel.render();
    let serviceCall;
    panel.panel = {config: {device_name: "Test Fiber", entities: {rx_power: "sensor.new_rx"}}};
    panel.hass = {states: {}, callService(...args) { serviceCall = args; }};
    assert.equal(shadow.querySelector(".model").textContent, "Test Fiber");
    assert.equal(shadow.querySelector(".status").textContent, "Warte auf Sensoren");
    assert.equal(shadow.querySelector(".status").classList.contains("waiting"), true);
    assert.equal(shadow.querySelector(".count").textContent, "0 / 1 Sensoren verfügbar");
    const refresh = shadow.querySelector(".refresh");
    assert.equal(refresh.listeners.click.length, 1);
    refresh.emit("click");
    assert.equal(serviceCall[0], "homeassistant");
    assert.equal(serviceCall[1], "update_entity");
    assert.equal(serviceCall[2].entity_id.join(","), "sensor.new_rx");
    assert.equal(shadow.mounts, 1);
});
