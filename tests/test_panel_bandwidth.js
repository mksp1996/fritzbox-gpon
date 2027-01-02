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

test("Internet tab displays both provided bandwidth cards and no physical GPON rates", () => {
    const {panel} = makePanel();
    const html = panel.internetOverview();
    assert.match(html, /Internet-Bandbreite \(max\.\)/);
    assert.match(html, /data-metric="internet_bandwidth_download"/);
    assert.match(html, /data-metric="internet_bandwidth_upload"/);
    assert.match(html, /1,12 Gbit\/s/);
    assert.match(html, /566,3 Mbit\/s/);
    assert.doesNotMatch(html, /GPON Download|GPON Upload|data-metric="(?:connection_rate_down|connection_rate_up|rx_power|tx_power)"/);
});

test("overview and Glasfaser retain GPON and optical rates without tariff information", () => {
    const {panel} = makePanel();
    const overview = panel.overview();
    assert.match(overview, /GPON Download/);
    assert.match(overview, /GPON Upload/);
    assert.match(overview, /data-metric="rx_power"/);
    assert.match(overview, /data-metric="tx_power"/);
    const fiber = panel.fiberOverview();
    assert.match(fiber, /GPON-Empfangsrate/);
    assert.match(fiber, /GPON-Senderate/);
    assert.match(fiber, /Optische Empfangsleistung/);
    for (const html of [overview, fiber, panel.detail("optics"), panel.detail("gpon"), panel.detail("stats")]) {
        assert.doesNotMatch(html, /Internet-Bandbreite|data-metric="internet_bandwidth_(?:download|upload)"|1,12 Gbit\/s|566,3 Mbit\/s/);
    }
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
    const internet = panel.internetOverview();
    assert.match(internet, /Internet-Bandbreite · letzte 24 Stunden/);
    assert.match(internet, /Internet-Bandbreite Download \(max\.\)/);
    assert.match(internet, /Internet-Bandbreite Upload \(max\.\)/);
    assert.match(internet, /1120 Mbit\/s|1[.]120 Mbit\/s/);
    assert.doesNotMatch(panel.metricStatistics(), /Internet-Bandbreite/);
    assert.match(panel.metricStatistics(), /GPON Download/);
});

test("WAN protocol and DNS details are exclusive to the Internet tab", () => {
    const {panel} = makePanel();
    const values = {
        internet_provider: ["Example ISP", ""],
        ipv4_connection_status: ["Connected", ""],
        ipv4_connected_since: ["2026-01-01T11:00:00+00:00", ""],
        ipv4_connection_uptime: ["1234", "s"],
        ipv4_address: ["192.0.2.10", ""],
        ipv6_connection_status: ["Connected", ""],
        ipv6_connected_since: ["2026-01-02T11:00:00+00:00", ""],
        ipv6_connection_uptime: ["5678", "s"],
        ipv6_address: ["2001:db8:1::1", ""],
        ipv6_prefix: ["2001:db8:abcd:ed00::/56", ""],
        ipv6_address_valid_lifetime: ["800", "s"],
        ipv6_address_preferred_lifetime: ["700", "s"],
        ipv6_prefix_valid_lifetime: ["600", "s"],
        ipv6_prefix_preferred_lifetime: ["500", "s"],
        dns_ipv4_server_1: ["192.0.2.53", ""],
        dns_ipv4_server_2: ["198.51.100.53", ""],
        dns_ipv6_server_1: ["2001:db8::53", ""],
        dns_ipv6_server_2: ["2001:db8:2::53", ""],
        olt_manufacturer: ["Example OLT", ""],
    };
    for (const [key, [state, unit]] of Object.entries(values)) {
        const id = "sensor.test_" + key;
        panel._panel.config.entities[key] = id;
        panel._hass.states[id] = {state, attributes: {unit_of_measurement: unit}};
    }
    const internet = panel.internetOverview();
    for (const label of ["Internet-Verbindungsdetails", "Internetanbieter", "IPv4-Status", "IPv4 verbunden seit", "IPv4-Verbindungsdauer", "IPv4-Adresse", "IPv6-Status", "IPv6 verbunden seit", "IPv6-Verbindungsdauer", "IPv6-Adresse", "IPv6-Präfix", "IPv6-Adresse gültig für", "IPv6-Adresse bevorzugt für", "IPv6-Präfix gültig für", "IPv6-Präfix bevorzugt für", "DNS IPv4 Server 1", "DNS IPv4 Server 2", "DNS IPv6 Server 1", "DNS IPv6 Server 2"]) {
        assert.ok(internet.includes(label), label);
    }
    for (const value of ["Example ISP", "192.0.2.10", "2001:db8:1::1", "2001:db8:abcd:ed00::/56", "800 s", "700 s", "600 s", "500 s", "192.0.2.53", "198.51.100.53", "2001:db8::53", "2001:db8:2::53"]) {
        assert.ok(internet.includes(value), value);
        for (const html of [panel.overview(), panel.fiberOverview(), panel.detail("optics"), panel.detail("gpon"), panel.detail("stats")]) {
            assert.ok(!html.includes(value), value);
            assert.doesNotMatch(html, /Internet-Verbindungsdetails|IPv[46]-Adresse|DNS IPv[46] Server/);
        }
    }
    assert.doesNotMatch(internet, /2026-01-01T11:00:00\+00:00|Example OLT/);
    assert.match(panel.fiberOverview(), /Example OLT/);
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
    getAttribute(name) { return this.attributes[name] ?? null; }
    removeAttribute(name) { delete this.attributes[name]; }
    emit(type, target = this) {
        for (const cb of this.listeners[type] || []) cb({target});
    }
}
class ShadowFixture {
    constructor() { this.mounts = 0; this.elements = {}; this.tabs = []; }
    set innerHTML(markup) {
        this.mounts++;
        this.elements = {};
        for (const selector of [".shell", "nav", ".model", ".status", ".count", ".refresh", ".entities-link", ".menu-toggle", "#dashboard-theme", "main.detail", ".metric-modal-slot"]) {
            const exists = selector.startsWith("#") ? markup.includes('id="' + selector.slice(1) + '"') : selector.startsWith(".") || selector.includes(".")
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
    const internetTab = shadow.tabs.find(b => b.dataset.tab === "internet");
    assert.equal(shadow.tabs[1], internetTab);
    internetTab.emit("click");
    assert.equal(panel.tab, "internet");
    assert.equal(internetTab.attributes["aria-pressed"], "true");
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

test("switching away from Internet removes bandwidth and IP details, including open history", () => {
    const shadow = new ShadowFixture();
    const {panel} = makePanel(shadow);
    panel._panel.config.entities.ipv4_address = "sensor.test_ip";
    panel._hass.states["sensor.test_ip"] = {state: "192.0.2.11", attributes: {}};
    panel.render();
    const overview = shadow.tabs.find(b => b.dataset.tab === "overview");
    const internet = shadow.tabs.find(b => b.dataset.tab === "internet");
    assert.doesNotMatch(shadow.querySelector("main.detail").innerHTML, /192\.0\.2\.11|Internet-Bandbreite/);
    internet.emit("click");
    assert.match(shadow.querySelector("main.detail").innerHTML, /192\.0\.2\.11/);
    assert.match(shadow.querySelector("main.detail").innerHTML, /Internet-Bandbreite/);
    panel.activeMetric = "internet_bandwidth_download";
    panel.render();
    assert.match(shadow.querySelector(".metric-modal-slot").innerHTML, /Internet-Bandbreite/);
    overview.emit("click");
    assert.equal(panel.activeMetric, null);
    assert.equal(shadow.querySelector(".metric-modal-slot").innerHTML, "");
    assert.doesNotMatch(shadow.querySelector("main.detail").innerHTML, /192\.0\.2\.11|Internet-Bandbreite/);
    assert.equal(shadow.mounts, 1);
});

test("data usage is rendered only on the Internet tab, in scaled units with coverage notes", () => {
    const {panel} = makePanel();
    for (const [period, multiplier] of [["day", 1], ["week", 10], ["month", 100], ["year", 1000]]) {
        for (const [direction, number] of [["download", 48600000000], ["upload", 12300000000], ["total", 60900000000]]) {
            const key = "data_usage_" + period + "_" + direction;
            const id = "sensor.test_" + key;
            panel._panel.config.entities[key] = id;
            panel._hass.states[id] = {state: String(number * multiplier), attributes: {
                unit_of_measurement: "B", partial: period === "day", estimated: period === "week",
            }};
        }
    }
    const html = panel.internetOverview();
    for (const label of ["Datenverbrauch", "Heute", "Diese Woche", "Diesen Monat", "Dieses Jahr",
        "48,6 GB", "12,3 GB", "60,9 GB", "4,86 TB", "Teilzeitraum / Zählerlücke", "Zeitanteilig geschätzt"]) {
        assert.ok(html.includes(label), label);
    }
    for (const other of [panel.overview(), panel.fiberOverview(), panel.detail("optics"), panel.detail("gpon"), panel.detail("stats")]) {
        assert.doesNotMatch(other, /Datenverbrauch|48,6 GB|4,86 TB/);
    }
});

test("data usage respects Home Assistant's converted units and unavailable entities", () => {
    const {panel} = makePanel();
    panel._panel.config.entities.data_usage_day_download = "sensor.usage";
    panel._hass.states["sensor.usage"] = {state: "1.5", attributes: {unit_of_measurement: "TB"}};
    assert.equal(panel.usageValue("data_usage_day_download"), "1,5 TB");
    panel._hass.states["sensor.usage"] = {state: "1", attributes: {unit_of_measurement: "GiB"}};
    assert.equal(panel.usageValue("data_usage_day_download"), "1,07 GB");
    panel._hass.states["sensor.usage"].state = "0";
    assert.equal(panel.usageValue("data_usage_day_download"), "0 B");
    panel._hass.states["sensor.usage"].state = "unavailable";
    assert.equal(panel.usageValue("data_usage_day_download"), "—");
    assert.equal(panel.usageValue("data_usage_day_upload"), "—");
    assert.doesNotMatch(panel.dataUsagePanel(), /NaN|undefined|Teilzeitraum \/ Zählerlücke<\/small>/);
});

test("optical diagnostics show backend margin, measured source values and problem severity", () => {
    const {panel} = makePanel();
    const readings = {
        rx_signal_margin: {state: "0.5", attributes: {
            unit_of_measurement: "dB", measured_power_dbm: -27.5,
            lower_threshold_dbm: -28, upper_threshold_dbm: -8, warning_margin_db: 1,
        }},
        tx_signal_margin: {state: "-0.2", attributes: {
            unit_of_measurement: "dB", measured_power_dbm: 5.2,
            lower_threshold_dbm: 0, upper_threshold_dbm: 5, warning_margin_db: 1,
        }},
        rx_signal_status: {state: "Warnung", attributes: {}},
        tx_signal_status: {state: "Kritisch", attributes: {}},
        optical_signal_status: {state: "Kritisch", attributes: {}},
    };
    for (const [key, state] of Object.entries(readings)) {
        const id = "sensor.test_" + key;
        panel._panel.config.entities[key] = id;
        panel._hass.states[id] = state;
    }
    for (const html of [panel.detail("optics"), panel.overview(), panel.detail("stats")]) {
        assert.match(html, /Optischer Qualitätsstatus/);
        assert.match(html, /monitor-warn">Warnung/);
        assert.match(html, /monitor-bad">Kritisch/);
        assert.match(html, /0,5 dB/);
        assert.match(html, /-0,2 dB/);
        assert.match(html, /-27,5 dBm/);
        assert.match(html, /0 dBm/);
        assert.match(html, /Vorwarnung bei höchstens 1 dB/);
        assert.doesNotMatch(html, /Im Grenzbereich|NaN|undefined/);
    }
    assert.doesNotMatch(panel.internetOverview(), /Optischer Qualitätsstatus|Signalreserve/);
});

test("missing and partially available optical diagnoses never look normal or show a fake zero", () => {
    const {panel} = makePanel();
    const html = panel.opticalDiagnosticsPanel();
    assert.match(html, /Nicht verfügbar/);
    assert.doesNotMatch(html, /monitor-good|NaN|undefined|>0 dB</);
    panel._panel.config.entities.rx_signal_status = "sensor.partial_rx";
    panel._hass.states["sensor.partial_rx"] = {state: "Warnung", attributes: {}};
    const partial = panel.opticalDiagnosticsPanel();
    assert.match(partial, /Teilweise verfügbar/);
    assert.match(partial, /monitor-warn">Warnung/);
    assert.doesNotMatch(partial, /monitor-good/);
});

test("ICMP quality is confined to the Internet tab and uses measured target", () => {
    const {panel, storage} = makePanel();
    for (const [key, state, unit] of [
        ["internet_ping", "11", "ms"], ["internet_jitter", "2", "ms"],
        ["internet_packet_loss", "0", "%"], ["internet_quality_status", "Gut", ""],
        ["internet_reachable", "on", ""], ["internet_ping_avg", "12", "ms"],
    ]) {
        const id = "sensor.test_" + key;
        panel._panel.config.entities[key] = id;
        panel._hass.states[id] = {state, attributes: {unit_of_measurement:unit, target:"1.1.1.1", measured_at:new Date().toISOString()}};
    }
    const html = panel.internetOverview();
    assert.match(html, /Internetqualität · ICMP/);
    assert.match(html, /1\.1\.1\.1/);
    assert.match(html, /monitor-good">Gut/);
    assert.match(html, /Prüfziel erreichbar.*monitor-good">Ja/);
    for (const key of ["internet_ping", "internet_jitter", "internet_packet_loss"]) {
        assert.match(html, new RegExp('data-metric="'+key+'"'));
    }
    assert.doesNotMatch(panel.overview(), /Internetqualität · ICMP/);
    panel.recordMetricHistory();
    panel._lastMetricSample = 0;
    panel.recordMetricHistory();
    const key = "fritzbox-gpon-cockpit-history:sensor.test_internet_ping:1.1.1.1";
    assert.equal(JSON.parse(storage.get(key)).length, 1);
    panel.activeMetric = "internet_ping";
    assert.match(panel.metricModal(), /<polyline/);
});

test("ICMP missing states are not an all-clear", () => {
    const {panel} = makePanel();
    const html = panel.internetQualityPanel();
    assert.match(html, /Nicht verfügbar/);
    assert.doesNotMatch(html, /monitor-good">Gut|monitor-good">Ja/);
});

test("header opens native HA device details for the registered GPON device", () => {
    const shadow = new ShadowFixture();
    const {panel} = makePanel(shadow);
    panel._hass.user = {is_admin: true};
    panel.render();
    const link = shadow.querySelector(".entities-link");
    assert.equal(link.hidden, true);
    assert.equal(link.getAttribute("href"), null);
    panel.panel = {config: {...panel._panel.config, device_id: "device-123"}};
    assert.equal(link.hidden, false);
    assert.equal(link.getAttribute("href"), "/config/devices/device/device-123");
    const nav = shadow.querySelector("nav");
    nav.scrollLeft = 100;
    panel.hass = {...panel._hass};
    assert.equal(shadow.querySelector(".entities-link"), link);
    assert.equal(nav.scrollLeft, 100);
    panel.panel = {config: {...panel._panel.config, device_id: "other/device"}};
    assert.equal(link.getAttribute("href"), "/config/devices/device/other%2Fdevice");
    panel.panel = {config: {...panel._panel.config, device_id: null}};
    assert.equal(link.hidden, true);
    assert.equal(link.getAttribute("href"), null);
    panel.panel = {config: {...panel._panel.config, device_id: "device-123"}};
    panel.hass = {...panel._hass, user:{is_admin: false}};
    assert.equal(link.hidden, true);
    assert.equal(link.getAttribute("href"), null);
    assert.equal(shadow.mounts, 1);
});

test("diagnosis is reachable in its own tab and export allowlists data", () => {
    const shadow = new ShadowFixture();
    const {panel} = makePanel(shadow);
    const add=(key,state,attributes={})=>{
        const id="sensor.test_"+key;
        panel._panel.config.entities[key]=id;
        panel._hass.states[id]={state,attributes};
    };
    add("diagnosis_status","Prüfziel ohne Antwort",{
        code:"target_down_fiber_active",fiber:"aktiv",optical:"Normal",icmp:"Keine Antwort",
        target:"192.0.2.12",password:"secret",events:[
          {time:Date.now()/1000,kind:"icmp",before:"Gut",after:"Keine Antwort",raw:"secret"},
          {time:Date.now()/1000,kind:"icmp",before:"Gut",after:"192.0.2.12"}
        ]
    });
    add("diagnosis_24h_ping_avg","0.015",{unit_of_measurement:"s",rounds:2});
    add("diagnosis_24h_packet_loss","20",{unit_of_measurement:"%",rounds:2});
    add("diagnosis_high_ping","on");
    panel.render();
    const tab=shadow.tabs.find(b=>b.dataset.tab==="diagnosis");
    assert.ok(tab);
    tab.emit("click");
    const html=shadow.querySelector("main.detail").innerHTML;
    assert.match(html,/Prüfziel ohne Antwort \(Glasfaser aktiv\)/);
    assert.match(html,/15 ms/);
    assert.match(html,/Bereinigte Diagnose herunterladen/);
    assert.doesNotMatch(html,/192\.0\.2\.12|secret/);
    const report=panel.diagnosisReport();
    assert.equal(report.statistics["24h"].ping_avg,15);
    assert.equal(report.events.length,1);
    assert.doesNotMatch(JSON.stringify(report),/192\.0\.2\.12|secret|sensor\.test_/);
    assert.doesNotMatch(panel.overview(),/Diagnose-Export/);
});

test("diagnosis missing input never shows good or fabricated statistics", () => {
    const {panel}=makePanel();
    assert.equal(panel.diagnosisReport().diagnosis,"unknown");
    assert.equal(Object.keys(panel.diagnosisReport().statistics["24h"]).length,0);
    assert.match(panel.diagnosisOverview(),/Unvollständige Messdaten/);
});

test("incident reporting is admin-only and never implies provider delivery", async () => {
    const {panel} = makePanel();
    panel._panel.config.entities.diagnosis_status = "sensor.diagnosis_status";
    panel._panel.config.entry_id = "entry-123";
    panel._hass.states["sensor.diagnosis_status"] = {state:"Kritisch", attributes:{
        fault_report:{auto:false,configured:false,delay_minutes:5,pending:0,status:"local"}
    }};
    panel._hass.user = {is_admin:false};
    assert.doesNotMatch(panel.faultReportPanel(), /class="diagnosis-download fault-report"/);
    panel._hass.user.is_admin = true;
    assert.match(panel.faultReportPanel(), /Störungsbericht lokal erstellen/);
    const calls = [];
    panel._hass.callService = async (...args) => calls.push(args);
    panel.render = () => {};
    await panel.reportFault();
    assert.equal(calls.length, 1);
    assert.equal(calls[0][0], "fritzbox_gpon");
    assert.equal(calls[0][1], "report_fault");
    assert.equal(calls[0][2].entry_id, "entry-123");
    assert.match(panel.faultReportPanel(), /keine Zustellung beim Netzbetreiber/);
});

test("speedtest tab handles empty, measured and running states; only admins can start", async () => {
    const {panel} = makePanel();
    panel._panel.config.entry_id = "entry-1";
    panel._panel.config.entities.speedtest_status = "sensor.test_status";
    panel._panel.config.entities.speedtest_download = "sensor.test_down";
    panel._panel.config.entities.speedtest_upload = "sensor.test_up";
    panel._hass.states["sensor.test_status"] = {state:"idle",attributes:{auto:false,history:[]}};
    panel._hass.user = {is_admin:false};
    assert.match(panel.speedtestOverview(), /Noch keine erfolgreiche Messung/);
    assert.doesNotMatch(panel.speedtestOverview(), /class="speedtest-start"/);
    panel._hass.user.is_admin = true;
    assert.match(panel.speedtestOverview(), /Speedtest starten/);
    panel._hass.states["sensor.test_down"] = {state:"1000",attributes:{unit_of_measurement:"Mbit/s"}};
    panel._hass.states["sensor.test_up"] = {state:"500",attributes:{unit_of_measurement:"Mbit/s"}};
    panel._hass.states["sensor.test_status"] = {state:"success",attributes:{history:[{download:1000,upload:500,latency:10,jitter:2,measured_at:"2026-12-25T10:00:00Z"}]}};
    assert.match(panel.speedtestOverview(), /500 Mbit\/s/);
    assert.match(panel.speedtestOverview(), /Jitter 2 ms/);
    let calls=0;
    panel.render=()=>{};
    panel._hass.callService=async (domain, service, data)=>{
        assert.equal(domain,"fritzbox_gpon");
        assert.equal(service,"run_speedtest");
        assert.equal(data.entry_id,"entry-1");
        calls++;
    };
    await panel.runSpeedtest();
    assert.equal(calls,1);
    panel._hass.states["sensor.test_status"].state="running";
    assert.match(panel.speedtestOverview(), /class="speedtest-start" disabled/);
    await panel.runSpeedtest();
    assert.equal(calls,1);
    panel._hass.states["sensor.test_status"].state="idle";
    panel._hass.user.is_admin=false;
    await panel.runSpeedtest();
    assert.equal(calls,1);
});

test("speedtest server choices show configured options and manual override is sent", async () => {
    const {panel} = makePanel();
    panel._panel.config.entry_id="entry-1";
    panel._panel.config.entities.speedtest_status="sensor.status";
    panel._panel.config.entities.speedtest_server="sensor.server";
    panel._hass.user={is_admin:true};
    panel._hass.states["sensor.status"]={state:"success",attributes:{server_mode:"auto",server_choices:{cloudflare:"Cloudflare",custom1:"my.example"},history:[{server:"my.example",download:500}]}};
    panel._hass.states["sensor.server"]={state:"my.example",attributes:{}};
    assert.match(panel.speedtestOverview(), /Automatisch \(niedrigste HTTP-Latenz\)/);
    assert.match(panel.speedtestOverview(), /value="custom1"/);
    assert.match(panel.speedtestOverview(), /my\.example/);
    assert.doesNotMatch(panel.speedtestOverview(), /value="custom2"/);
    panel._speedtestSelection="custom1";
    assert.match(panel.speedtestOverview(), /value="custom1" selected/);
    panel.render=()=>{};
    panel._hass.callService=async(_domain,_service,data)=>assert.equal(data.server_mode,"custom1");
    await panel.runSpeedtest();
});

test("health index renders partial coverage, missing values and reasons without fake numbers", () => {
    const {panel}=makePanel();
    panel._panel.config.entities.health_index="sensor.health_index";
    panel._panel.config.entities.health_status="sensor.health_status";
    assert.match(panel.healthPanel(), /Nicht verfügbar/);
    assert.doesNotMatch(panel.healthPanel(), /100 \/ 100/);
    panel._hass.states["sensor.health_index"]={state:"89",attributes:{coverage:55,category:"Gut",components:{optical:{score:100,weight:30,reason:"Pegel gültig"},stability:{score:75,weight:25,reason:"<Test>"}}}};
    panel._hass.states["sensor.health_status"]={state:"Unvollständig",attributes:{}};
    const html=panel.healthPanel();
    assert.match(html,/Teilbewertung: Gut/);
    assert.match(html,/Datenabdeckung: 55 %/);
    assert.match(html,/&lt;Test&gt;/);
    assert.doesNotMatch(html,/<Test>/);
    assert.match(panel.overview(), /Glasfaser-Gesundheit/);
    assert.match(panel.diagnosisOverview(), /Glasfaser-Gesundheit/);
    panel._hass.states["sensor.health_index"].state="unknown";
    assert.doesNotMatch(panel.healthPanel(), /89<small>/);
});

test("health history uses a responsive full-width plot independent of the icon SVG dimensions", () => {
    const {panel}=makePanel();
    panel._panel.config.entities.health_index="sensor.health_index";
    const now=Math.floor(Date.now()/1000);
    panel._hass.states["sensor.health_index"]={state:"97",attributes:{coverage:100,category:"Sehr gut",history:[[now-600,96,55],[now,97,100],[now-100,null,0]]}};
    const html=panel.healthPanel();
    assert.match(html,/class="health-chart-grid"/);
    assert.match(html,/<svg class="health-chart" role="img"/);
    assert.match(html,/class="health-y-axis"/);
    assert.match(html,/class="health-x-axis"/);
    assert.equal((html.match(/<circle /g)||[]).length,2);
    assert.match(html,/cx="[\d.]+%" cy="[\d.]+%" r="3.5"/);
    assert.match(html,/97 Punkte/);
    const source=fs.readFileSync(path.join(__dirname,"../custom_components/fritzbox_gpon/frontend/panel.js"),"utf8");
    assert.match(source,/\.health-chart\{width:100%;height:clamp\(220px,27vw,320px\);/);
    assert.match(source,/\.health-chart\{height:220px\}/);
});

test("appearance switches in place and preserves navigation, metric history and selected tab", () => {
    const shadow=new ShadowFixture();
    const {panel,storage}=makePanel(shadow);
    panel._hass.user={id:"user1"};
    panel._panel.config.entry_id="entry1";
    panel.render();
    const shell=shadow.querySelector(".shell"),nav=shadow.querySelector("nav"),select=shadow.querySelector("#dashboard-theme");
    assert.equal(shell.getAttribute("data-theme"),"modern");
    assert.equal(select.value,"modern");
    shadow.tabs.find(t=>t.dataset.tab==="internet").emit("click");
    const html=shadow.querySelector("main.detail").innerHTML;
    select.value="classic";
    select.emit("change");
    assert.equal(shell.getAttribute("data-theme"),"classic");
    assert.equal(storage.get(panel.themeStorageKey()),"classic");
    assert.equal(panel.tab,"internet");
    assert.equal(shadow.querySelector("main.detail").innerHTML,html);
    assert.equal(shadow.querySelector("nav"),nav);
    assert.equal(shadow.mounts,1);
    panel.hass=panel._hass;
    assert.equal(select.value,"classic");
    assert.equal(shadow.mounts,1);
    select.value="modern";
    select.emit("change");
    assert.equal(shell.getAttribute("data-theme"),"modern");
    assert.equal(storage.get(panel.themeStorageKey()),"modern");
});

test("appearance persists across new panel instances and separates user and integration", () => {
    const {panel,storage}=makePanel(new ShadowFixture());
    panel._panel.config.entry_id="entry1";
    panel._hass.user={id:"user1"};
    panel.setDisplayTheme("classic");
    const savedKey=panel.themeStorageKey();
    assert.equal(storage.get(savedKey),"classic");
    const reloaded=new panel.constructor();
    reloaded._panel=panel._panel;
    reloaded._hass=panel._hass;
    assert.equal(reloaded.displayTheme(),"classic");
    reloaded._hass={...panel._hass,user:{id:"user2"}};
    assert.equal(reloaded.displayTheme(),"modern");
    reloaded._hass=panel._hass;
    reloaded._panel={config:{entry_id:"entry2"}};
    assert.equal(reloaded.displayTheme(),"modern");
    reloaded._panel=panel._panel;
    storage.set(savedKey,"invalid");
    assert.equal(reloaded.displayTheme(),"modern");
    reloaded.setDisplayTheme("invalid");
    assert.equal(storage.get(savedKey),"modern");
});

test("appearance remains usable when browser storage is unavailable", () => {
    const shadow=new ShadowFixture();
    const {panel,storage}=makePanel(shadow);
    storage.get=()=>{throw new Error("blocked");};
    storage.set=()=>{throw new Error("blocked");};
    panel.render();
    assert.equal(panel.displayTheme(),"modern");
    panel.setDisplayTheme("classic");
    assert.equal(panel.displayTheme(),"classic");
    panel.render();
    assert.equal(shadow.querySelector(".shell").getAttribute("data-theme"),"classic");
});

test("compact overview starts with fiber topology, separates OLT and SFP, and preserves health history", () => {
    const shadow=new ShadowFixture();
    const {panel}=makePanel(shadow);
    panel._panel.config.device_name="Test Fiber <Modem>";
    for(const [key,value] of Object.entries({
        fiber_internet_status:"aktiv",module_manufacturer:"SFP Example",olt_manufacturer:"OLT Example",
        olt_version:"10",pon_id:"test-pon",ipv4_address:"192.0.2.10"
    })){
        const id="sensor.test_"+key;
        panel._panel.config.entities[key]=id;
        panel._hass.states[id]={state:value,attributes:{}};
    }
    const now=Math.floor(Date.now()/1000);
    panel._panel.config.entities.health_index="sensor.health_index";
    panel._hass.states["sensor.health_index"]={state:"97",attributes:{coverage:100,category:"Sehr gut",history:[[now,97,100]]}};
    panel.render();
    const body=shadow.querySelector("main.detail");
    const modern=body.innerHTML;
    assert.ok(modern.indexOf("Glasfaser-Gesundheit")<modern.indexOf("data-metric="));
    assert.doesNotMatch(modern,/class="router-overview"/);
    const select=shadow.querySelector("#dashboard-theme");
    select.value="classic";
    select.emit("change");
    const compact=body.innerHTML;
    assert.ok(compact.indexOf('class="fiber-hero"')<compact.indexOf("Glasfaser-Gesundheit"));
    assert.match(compact,/class="fiber-line active"/);
    assert.match(compact,/Test Fiber &lt;Modem&gt;/);
    const device=compact.match(/class="card router-device">([\s\S]*?)<\/article>/)[1];
    const operator=compact.match(/class="card router-operator">([\s\S]*?)<\/article>/)[1];
    assert.match(device,/SFP Example/);
    assert.doesNotMatch(device,/OLT Example/);
    assert.match(operator,/OLT Example/);
    assert.match(operator,/Versionsnummer.*10/);
    assert.match(operator,/test-pon/);
    assert.doesNotMatch(operator,/SFP Example/);
    assert.match(compact,/class="health-chart"/);
    assert.match(compact,/data-metric="rx_power"/);
    assert.doesNotMatch(compact,/192\.0\.2\.10|Internet-Bandbreite/);
    panel._hass.states["sensor.test_fiber_internet_status"].state="inaktiv";
    panel.render();
    assert.match(body.innerHTML,/class="fiber-line inactive"/);
    panel._hass.states["sensor.test_fiber_internet_status"].state="unknown";
    panel.render();
    assert.match(body.innerHTML,/class="fiber-line"/);
    assert.doesNotMatch(body.innerHTML,/class="fiber-line active"/);
    select.value="modern";
    select.emit("change");
    assert.doesNotMatch(body.innerHTML,/class="router-overview"/);
    assert.equal(shadow.mounts,1);
});

test("compact fiber tab retains rate cards, modern layout and other tabs are not replaced", () => {
    const {panel}=makePanel(new ShadowFixture());
    panel.render();
    const modern=panel.fiberOverview();
    assert.match(modern,/class="fiber-detail-grid"/);
    panel.setDisplayTheme("classic");
    assert.match(panel.fiberOverview(),/class="router-details"/);
    assert.match(panel.fiberOverview(),/GPON-Empfangsrate/);
    assert.match(panel.fiberOverview(),/Optische Sendeleistung/);
    assert.match(panel.internetOverview(),/Internet-Bandbreite/);
    assert.match(panel.diagnosisOverview(),/Glasfaser-Gesundheit/);
    panel.setDisplayTheme("modern");
    assert.equal(panel.fiberOverview(),modern);
});

test("long-term chart requests authenticated backend data, shows gaps and keeps the selected range", async () => {
    const {panel, storage} = makePanel();
    const start = Date.now() - 365 * 86400000, step = 86400000;
    let requests = [];
    panel._panel.config.entry_id = "entry-1";
    panel._hass.user = {id:"user-1"};
    panel._hass.callWS = async msg => {
        requests.push(msg);
        return {unit:"dBm", start_ms:start, end_ms:Date.now(), step_ms:step, count:3,
            mean:-12, min:-15, max:-10,
            points:[[start,-12,-12,-12,1],[start+step,-10,-10,-10,1],[start+4*step,-15,-15,-15,1]]};
    };
    panel.render = () => {};
    panel.activeMetric = "rx_power";
    panel.metricRange = "365d";
    assert.match(panel.metricModal(), /wird geladen/);
    await new Promise(resolve => setImmediate(resolve));
    const html = panel.metricModal();
    assert.match(html, /365 Tage/);
    assert.match(html, /Tagesmittel/);
    assert.match(html, /value="365d" selected/);
    assert.equal((html.match(/<polyline/g)||[]).length,2);
    assert.equal((html.match(/<circle/g)||[]).length,3);
    assert.equal(requests.length,1);
    assert.equal(requests[0].entry_id,"entry-1");
    assert.equal(requests[0].period,"365d");
    assert.equal(requests[0].key,"rx_power");
    assert.equal(storage.size,0);
});

test("backend failure is explicit and never falls back to another user's cached history", async () => {
    const {panel, storage} = makePanel();
    panel._panel.config.entry_id = "entry-1";
    panel._hass.user = {id:"user-1"};
    storage.set(panel.historyStorageKey("rx_power"),JSON.stringify([[Date.now(),-10]]));
    panel._hass.callWS = async () => { throw Error("unauthorized"); };
    panel.render = () => {};
    panel.activeMetric = "rx_power";
    panel.metricModal();
    await new Promise(resolve => setImmediate(resolve));
    assert.match(panel.metricModal(), /Messwertverlauf nicht verfügbar/);
    assert.doesNotMatch(panel.metricModal(), /<polyline/);
    panel._hass.user = {id:"user-2"};
    assert.match(panel.metricModal(), /wird geladen/);
});

test("long-term statistics use backend count and native unit, not browser samples", async () => {
    const {panel} = makePanel();
    panel._panel.config.entry_id = "entry-1";
    panel._hass.callWS = async () => ({unit:"Mbit/s", start_ms:Date.now()-86400000,
        end_ms:Date.now(), step_ms:60000, count:20, mean:1100, min:1000, max:1200, points:[]});
    panel.render = () => {};
    assert.match(panel.metricStatistics(["internet_bandwidth_download"]), /wird geladen/);
    await new Promise(resolve => setImmediate(resolve));
    const html=panel.metricStatistics(["internet_bandwidth_download"]);
    assert.match(html, /1\.100 Mbit\/s/);
    assert.match(html, /20 Beobachtungen/);
});

test("optical trend distinguishes warming up and confirmed deterioration, with clickable reserve history", () => {
    const {panel} = makePanel();
    for (const [key,state,attributes] of [
        ["rx_trend_status","Verschlechterung",{baseline_db:5.5,recent_db:4,baseline_hours:144,recent_hours:24,reference_period:"older_7d"}],
        ["rx_trend_change","-1.5",{unit_of_measurement:"dB"}],
        ["tx_trend_status","Lernphase",{baseline_hours:10,recent_hours:12}]
    ]) {
        const id="sensor.test_"+key;
        panel._panel.config.entities[key]=id;
        panel._hass.states[id]={state,attributes};
    }
    const html=panel.trendPanel();
    assert.match(html,/monitor-warn">Verschlechterung/);
    assert.match(html,/-1,5 dB/);
    assert.match(html,/ältere 7 Tage/);
    assert.match(html,/monitor-neutral">Lernphase/);
    assert.match(html,/data-metric="rx_signal_margin"/);
    assert.match(html,/data-metric="tx_signal_margin"/);
    assert.match(panel.diagnosisOverview(),/Optischer Langzeittrend/);
    assert.match(panel.detail("optics"),/Optischer Langzeittrend/);
    assert.doesNotMatch(panel.internetOverview(),/Optischer Langzeittrend/);
});

test("missing trend data does not turn green or fabricate zero reserves", () => {
    const {panel}=makePanel();
    const html=panel.trendPanel();
    assert.match(html,/Nicht verfügbar/);
    assert.doesNotMatch(html,/monitor-good|NaN|undefined|>0 dB/);
});

test("gigabit profile override, live measurement, statistics and warning display", async () => {
    const {panel} = makePanel();
    panel._panel.config.entry_id="entry-1";
    panel._panel.config.entities.speedtest_status="sensor.status";
    panel._panel.config.entities.speedtest_performance_status="sensor.performance";
    panel._hass.user={is_admin:true};
    panel._hass.states["sensor.status"]={state:"idle",attributes:{profile:"standard",statistics:{"30":{count:2,download:{avg:900,min:800,max:1000}}}}};
    panel._hass.states["sensor.performance"]={state:"Download wiederholt niedrig",attributes:{}};
    assert.match(panel.speedtestOverview(), /900 MB/);
    assert.match(panel.speedtestOverview(), /value="standard" selected/);
    assert.match(panel.speedtestOverview(), /900 Mbit\/s/);
    assert.match(panel.speedtestOverview(), /Download wiederholt niedrig/);
    panel._speedtestProfile="gigabit_5";
    assert.match(panel.speedtestOverview(), /value="gigabit_5" selected/);
    panel.render=()=>{};
    panel._hass.callService=async(_domain,_service,data)=>assert.equal(data.profile,"gigabit_5");
    await panel.runSpeedtest();
    panel._hass.states["sensor.status"]={state:"running",attributes:{progress:{phase:"download",rate:980}}};
    const live=panel.speedtestOverview();
    assert.match(live, /Download messen/);
    assert.match(live, /980 Mbit\/s/);
    assert.match(live, /id="speedtest-profile" disabled/);
    panel._hass.states["sensor.status"].state="error";
    assert.doesNotMatch(panel.speedtestOverview(), /class="speedtest-live"/);
});

function monthlyFixture(month, complete, value=-11.2) {
    return {month, timezone:"UTC", complete_month:complete, calendar_days:31,
        generated_at:"2027-01-02T00:00:00Z",
        metrics:{rx_power:{unit:"dBm",count:5,days:2,mean:value,min:-12,max:-10}},
        speedtest:{count:1,metrics:{download:{unit:"Mbit/s",count:1,days:1,mean:950,min:950,max:950}}}};
}

test("monthly report loads once, selects archived month and renders preview and exports", async () => {
    const {panel}=makePanel();
    panel._panel.config.entry_id="entry-1";
    panel._hass.user={id:"admin",is_admin:true};
    panel.render=()=>{};
    let calls=0;
    panel._hass.callWS=async msg=>{
        calls++;
        assert.equal(msg.type,"fritzbox_gpon/monthly_reports");
        assert.equal(msg.entry_id,"entry-1");
        return {current:monthlyFixture("2027-01",false),archive:[monthlyFixture("2026-12",true)]};
    };
    assert.match(panel.monthlyReportOverview(),/werden geladen/);
    await new Promise(resolve=>setImmediate(resolve));
    const html=panel.monthlyReportOverview();
    assert.match(html,/value="2026-12" selected/);
    assert.match(html,/-11,2 dBm/);
    assert.match(html,/2 \/ 31/);
    assert.match(html,/950 Mbit\/s/);
    assert.match(html,/JSON herunterladen/);
    assert.match(html,/CSV herunterladen/);
    assert.match(panel.monthlyCSV(panel.selectedMonthlyReport()),/"2026-12";"RX-Leistung";"dBm";"-11,2"/);
    panel._monthlySelection="2027-01";
    assert.match(panel.monthlyReportOverview(),/Laufender Monat · Vorschau/);
    assert.equal(calls,1);
    let output;
    panel.downloadDiagnosis=(data,filename)=>output={data,filename};
    panel.downloadMonthly("json");
    assert.equal(output.filename,"fritzbox-gpon-monatsbericht-2027-01-vorschau.json");
    panel._hass.user.is_admin=false;
    assert.match(panel.monthlyReportOverview(),/Administratoren vorbehalten/);
    assert.equal(panel.selectedMonthlyReport(),null);
    panel.downloadMonthly("json");
    assert.equal(calls,1);
});

test("monthly report cache does not expose a previous entry/user or missing values", async () => {
    const {panel}=makePanel();
    panel._panel.config.entry_id="old";
    panel._hass.user={id:"one",is_admin:true};
    panel.render=()=>{};
    let finish;
    panel._hass.callWS=()=>new Promise(resolve=>{finish=resolve;});
    panel.monthlyReportOverview();
    await new Promise(resolve=>setImmediate(resolve));
    const oldFinish=finish;
    panel._hass.user={id:"two",is_admin:true};
    panel._panel.config.entry_id="new";
    panel.monthlyReportOverview();
    await new Promise(resolve=>setImmediate(resolve));
    oldFinish({current:monthlyFixture("2027-01",false,-99),archive:[]});
    await new Promise(resolve=>setImmediate(resolve));
    assert.equal(panel.selectedMonthlyReport(),null);
    finish({current:{...monthlyFixture("2027-01",false),metrics:{},speedtest:{count:0,metrics:{}}},archive:[]});
    await new Promise(resolve=>setImmediate(resolve));
    const html=panel.monthlyReportOverview();
    assert.match(html,/Noch keine Messwerte/);
    assert.doesNotMatch(html,/-99|undefined|NaN/);
    assert.match(html,/>—<\/td>/);
});
