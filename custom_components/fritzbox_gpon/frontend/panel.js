const DIAGNOSIS_STATES={
 good:["Unauffällig","monitor-good"],fiber_inactive:["Glasfaser-Internet inaktiv","monitor-bad"],
 optical_critical:["Optischer Grenzwert erreicht","monitor-bad"],optical_warning:["Optische Signalwarnung","monitor-warn"],
 target_down_fiber_active:["Prüfziel ohne Antwort (Glasfaser aktiv)","monitor-bad"],
 target_down_fiber_unknown:["Prüfziel ohne Antwort (Glasfaserstatus unbekannt)","monitor-bad"],
 quality_critical:["ICMP-Qualität kritisch","monitor-bad"],quality_warning:["ICMP-Qualitätswarnung","monitor-warn"],
 unknown:["Unvollständige Messdaten","monitor-neutral"],disabled:["ICMP-Prüfung deaktiviert","monitor-neutral"]
};
const DIAGNOSIS_WINDOWS=[["24h","24 Stunden"],["7d","7 Tage"],["30d","30 Tage"]];
const DIAGNOSIS_METRICS=[
 ["reachability","Erreichbare Messrunden","%"],["packet_loss","Paketverlust (Ø)","%"],
 ["ping_avg","Ping (Ø)","ms"],["jitter_avg","Jitter (Ø)","ms"],
 ["interruptions","Phasen ohne Antwort",""],["no_reply_seconds","Beobachtete Zeit ohne Antwort","s"]
];
const DIAGNOSIS_EVIDENCE={
 fiber:["aktiv","inaktiv","Unbekannt"],optical:["Normal","Warnung","Kritisch","Unbekannt"],
 icmp:["Gut","Warnung","Kritisch","Keine Antwort","Unbekannt","Deaktiviert"]
};
const META = {
 rx_signal_margin:["RX-Signalreserve","activity"],tx_signal_margin:["TX-Signalreserve","activity"],
 health_index:["Glasfaser-Gesundheitsindex","activity"],
 speedtest_download:["Download","download"],speedtest_upload:["Upload","upload"],
 speedtest_latency:["HTTP-Latenz","timer"],speedtest_jitter:["HTTP-Jitter","activity"],
 speedtest_download_pct:["Anteil gemeldete Download-Bandbreite","download"],speedtest_upload_pct:["Anteil gemeldete Upload-Bandbreite","upload"],

 internet_ping:["Ping aktuell","timer"],internet_ping_avg:["Ping Durchschnitt","timer"],
 internet_ping_min:["Ping Minimum","timer"],internet_ping_max:["Ping Maximum","timer"],
 internet_jitter:["Jitter","activity"],internet_packet_loss:["Paketverlust","activity"],
 internet_quality_status:["Internetqualität","activity"],internet_reachable:["Prüfziel erreichbar","network"],
 connection_rate_down:["GPON Download","download"],connection_rate_up:["GPON Upload","upload"],
 internet_provider:["Internetanbieter","network"],
 ipv4_connection_status:["IPv4-Status","network"],ipv4_connection_uptime:["IPv4-Verbindungsdauer","timer"],
 ipv4_connected_since:["IPv4 verbunden seit","timer"],ipv4_address:["IPv4-Adresse","network"],
 ipv6_connection_status:["IPv6-Status","network"],ipv6_connection_uptime:["IPv6-Verbindungsdauer","timer"],
 ipv6_connected_since:["IPv6 verbunden seit","timer"],ipv6_address:["IPv6-Adresse","network"],ipv6_prefix:["IPv6-Präfix","network"],
 ipv6_address_valid_lifetime:["IPv6-Adresse gültig für","timer"],ipv6_address_preferred_lifetime:["IPv6-Adresse bevorzugt für","timer"],
 ipv6_prefix_valid_lifetime:["IPv6-Präfix gültig für","timer"],ipv6_prefix_preferred_lifetime:["IPv6-Präfix bevorzugt für","timer"],
 dns_ipv4_server_1:["DNS IPv4 Server 1","network"],dns_ipv4_server_2:["DNS IPv4 Server 2","network"],
 dns_ipv6_server_1:["DNS IPv6 Server 1","network"],dns_ipv6_server_2:["DNS IPv6 Server 2","network"],
 internet_bandwidth_download:["Internet-Bandbreite Download (max.)","download"],internet_bandwidth_upload:["Internet-Bandbreite Upload (max.)","upload"],
 rx_power:["RX-Leistung","target"],tx_power:["TX-Leistung","target"],
 sfp_temperature:["SFP-Lasertemperatur","activity"],sfp_voltage:["SFP-Versorgungsspannung","activity"],
 sfp_tx_bias_current:["SFP-Sendestrom","activity"],sfp_connector:["SFP-Steckverbinder","network"],
 sfp_connection_status:["SFP-Verbindungsstatus","network"],pon_id:["PON-ID","barcode"],
 ploam_status:["PLOAM-Status","network"],equalization_delay:["Equalization Delay","timer"],
 gem_ports_upstream:["GEM-Ports Upstream","layers"],gem_ports_downstream:["GEM-Ports Downstream","layers"],
 omci_packets_upstream:["OMCI-Pakete Upstream","chart"],omci_packets_downstream:["OMCI-Pakete Downstream","chart"],
 multicast_packets_upstream:["Multicast-Pakete Upstream","network"],multicast_packets_downstream:["Multicast-Pakete Downstream","network"],
 unicast_packets_upstream:["Unicast-Pakete Upstream","network"],unicast_packets_downstream:["Unicast-Pakete Downstream","network"],
 fec_upstream:["FEC Upstream","activity"],fec_downstream:["FEC Downstream","activity"],
 pon_encryption_upstream:["PON-Verschlüsselung Upstream","cpu"],pon_encryption_downstream:["PON-Verschlüsselung Downstream","cpu"],
 rx_power_min:["RX Minimum","activity"],rx_power_max:["RX Maximum","activity"],
 tx_power_min:["TX Minimum","activity"],tx_power_max:["TX Maximum","activity"],
 modem_software_version:["Modem-Software-Version","cpu"],fiber_connection_uptime:["Internet-Verbindungsdauer","timer"],
 fiber_internet_status:["Glasfaser-Internetstatus","network"],fiber_line_state:["Leitungsstatus","layers"],
 fiber_mode:["Glasfasermodus","wifi"],best_train_state:["Trainingsstatus","layers"],
 minutes_in_showtime:["Showtime","timer"],module_manufacturer:["Hersteller","factory"],
 module_type:["Modultyp","cpu"],module_serial_number:["SFP-Seriennummer","barcode"],
 gpon_serial:["GPON-Seriennummer","barcode"],onu_id:["ONU-ID","user"],uni_type:["UNI-Typ","network"],
 tx_wavelength:["Wellenlänge TX","activity"],rx_wavelength:["Wellenlänge RX","activity"],gem_port_count:["GEM Ports","layers"],
 traffic_download_bps:["Aktueller Download","download"],traffic_upload_bps:["Aktueller Upload","upload"],
 packets_received:["Empfangene Pakete","layers"],packets_sent:["Gesendete Pakete","layers"],
 packet_errors_received:["Empfangsfehler","alert"],packet_errors_sent:["Sendefehler","alert"],
 packets_multicast:["Multicast-Pakete","network"],resyncs:["Resyncs","refresh"],
 bytes_received:["Bytes empfangen","download"],bytes_sent:["Bytes gesendet","upload"],
 utilization_total_download_pct:["Gesamt Download","chart"],utilization_total_upload_pct:["Gesamt Upload","chart"],
 utilization_own_download_pct:["Eigener Anteil Download","chart"],utilization_own_upload_pct:["Eigener Anteil Upload","chart"]
};
const MONTHLY_METRICS=[
 ["fiber_active_sample","Aktiv-Anteil der beobachteten Glasfaserstatus"],
 ["health_index","Glasfaser-Gesundheitsindex (vollständig bewertet)"],
 ["rx_power","RX-Leistung"],["tx_power","TX-Leistung"],
 ["rx_signal_margin","RX-Signalreserve"],["tx_signal_margin","TX-Signalreserve"],
 ["sfp_temperature","SFP-Lasertemperatur"],["connection_rate_down","GPON Download"],
 ["connection_rate_up","GPON Upload"],["internet_bandwidth_download","Gemeldete Internet-Bandbreite Download"],
 ["internet_bandwidth_upload","Gemeldete Internet-Bandbreite Upload"],["internet_ping","ICMP-Ping"],
 ["internet_jitter","ICMP-Jitter"],["internet_packet_loss","ICMP-Paketverlust"]
];
const MONTHLY_SPEED=[
 ["download","Speedtest Download"],["upload","Speedtest Upload"],["latency","HTTP-Latenz"],
 ["jitter","HTTP-Jitter"],["download_pct","Download-Anteil gemeldete Bandbreite"],
 ["upload_pct","Upload-Anteil gemeldete Bandbreite"]
];
const GPON_METRIC_HISTORY_KEYS=["connection_rate_down","connection_rate_up","rx_power","tx_power"];
const INTERNET_METRIC_HISTORY_KEYS=["internet_bandwidth_download","internet_bandwidth_upload"];
const QUALITY_HISTORY_KEYS=["internet_ping","internet_jitter","internet_packet_loss"];
const METRIC_HISTORY_KEYS=[...GPON_METRIC_HISTORY_KEYS,...INTERNET_METRIC_HISTORY_KEYS,...QUALITY_HISTORY_KEYS];
const HISTORY_RANGES={"15m":"15 Minuten","1h":"1 Stunde","6h":"6 Stunden","24h":"24 Stunden","7d":"7 Tage","30d":"30 Tage","365d":"365 Tage"};
const HISTORY_DURATION={"15m":900000,"1h":3600000,"6h":21600000,"24h":86400000,"7d":604800000,"30d":2592000000,"365d":31536000000};
const ICONS={
 download:'<path d="M12 3v12m-5-5 5 5 5-5M4 20h16"/>',
 upload:'<path d="M12 21V9m-5 5 5-5 5 5M4 4h16"/>',
 target:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/>',
 activity:'<path d="M3 12h4l3-8 4 16 3-8h4"/>',
 wifi:'<path d="M3 9a14 14 0 0 1 18 0M6 12a9 9 0 0 1 12 0m-9 3a4 4 0 0 1 6 0"/>',
 layers:'<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5"/>',
 timer:'<circle cx="12" cy="13" r="8"/><path d="M12 13V8m-3-7h6"/>',
 factory:'<path d="M3 21V8l6 4V8l6 4V4h6v17H3Z"/>',
 cpu:'<rect x="5" y="5" width="14" height="14" rx="2"/><path d="M9 1v4m6-4v4M9 19v4m6-4v4"/>',
 barcode:'<path d="M4 5v14m4-14v14m3-14v14m4-14v14m2-14v14m3-14v14"/>',
 user:'<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
 network:'<circle cx="12" cy="5" r="2"/><circle cx="5" cy="19" r="2"/><circle cx="19" cy="19" r="2"/><path d="m11 7-5 10m7-10 5 10M7 19h10"/>',
 fiber:'<path d="M4 20h16M7 20V9m5 11V4m5 16v-8M7 9l-3-3m3 3 3-3m2-2-3-3m3 3 3-3m2 11-3-3m3 3 3-3"/>',
 alert:'<path d="m12 3 10 18H2L12 3Zm0 6v5m0 3h.01"/>',
 refresh:'<path d="M20 7v5h-5M4 17v-5h5m-4-3a8 8 0 0 1 13-3l2 1m-16 8-2 2"/>',
 chart:'<path d="M3 3v18h18M7 14l4-4 4 3 6-7"/>',
 entities:'<path d="M9 5h12M9 12h12M9 19h12"/><rect x="3" y="3" width="3" height="3" rx=".5"/><rect x="3" y="10.5" width="3" height="3" rx=".5"/><rect x="3" y="17.5" width="3" height="3" rx=".5"/>',
 menu:'<path d="M3 6h18M3 12h18M3 18h18"/>'
};
class FritzboxGponPanel extends HTMLElement {
 constructor(){super();this.attachShadow({mode:"open"});this.tab="overview";this.chartRange="1h";this.activeMetric=null;this.metricRange="1h";this._lastMetricSample=0;this._historyCache=new Map();}
 set hass(v){const previous=this.monthlyReportContext();this._hass=v;if(typeof v?.callWS!=="function")this.recordMetricHistory();const sameContext=previous===this.monthlyReportContext();if(sameContext&&["chart-range","metric-range","monthly-month"].includes(this.shadowRoot?.activeElement?.id))return;this.render();}
 set panel(v){this._panel=v;this.render();}
 set narrow(v){this._narrow=v;this.render();}
 // Appearance is a presentation preference, independent of measurements and HA options.
 themeStorageKey(){
  return "fritzbox-gpon-cockpit-theme:"+JSON.stringify([this._hass?.user?.id||"",this._panel?.config?.entry_id||""]);
 }
 displayTheme(){
  const key=this.themeStorageKey();
  if(this._themePreference?.key===key)return this._themePreference.value;
  let value;
  try{value=localStorage.getItem(key);}catch{}
  return value==="classic"?"classic":"modern";
 }
 setDisplayTheme(value){
  const key=this.themeStorageKey();
  value=value==="classic"?"classic":"modern";
  this._themePreference={key,value};
  try{localStorage.setItem(key,value);}catch{}
  this.applyDisplayTheme();
  if(this.shadowRoot?.querySelector(".shell"))this.render();
 }
 applyDisplayTheme(){
  const value=this.displayTheme(),shell=this.shadowRoot?.querySelector(".shell"),select=this.shadowRoot?.querySelector("#dashboard-theme");
  if(shell&&shell.getAttribute("data-theme")!==value)shell.setAttribute("data-theme",value);
  if(select&&select.value!==value)select.value=value;
 }
 icon(n){return '<svg viewBox="0 0 24 24" aria-hidden="true">'+(ICONS[n]||ICONS.activity)+'</svg>';}
 entity(k){const id=this._panel&&this._panel.config&&this._panel.config.entities&&this._panel.config.entities[k];return id&&this._hass&&this._hass.states[id];}
 val(k){const s=this.entity(k);if(!s||s.state==="unknown"||s.state==="unavailable")return "—";if(k.endsWith("_connected_since")){const d=new Date(s.state);return Number.isFinite(d.getTime())?new Intl.DateTimeFormat("de-DE",{dateStyle:"short",timeStyle:"short"}).format(d):"—";}const n=Number(s.state),u=s.attributes.unit_of_measurement||"";if(!Number.isFinite(n))return s.state;
  if(k.endsWith("_connection_uptime")&&u==="s"&&n>=0){const seconds=Math.floor(n);return [Math.floor(seconds/86400)+" T",Math.floor(seconds%86400/3600)+" h",Math.floor(seconds%3600/60)+" min",seconds%60+" s"].join(" ");}
  const rateUnits={"bit/s":1,"kbit/s":1e3,"Mbit/s":1e6,"Gbit/s":1e9,"Tbit/s":1e12};
  if(Object.prototype.hasOwnProperty.call(rateUnits,u)){
   const bits=n*rateUnits[u],abs=Math.abs(bits);let divisor=1,unit="bit/s";
   if(abs>=1e9){divisor=1e9;unit="Gbit/s";}else if(abs>=1e6){divisor=1e6;unit="Mbit/s";}else if(abs>=1e3){divisor=1e3;unit="kbit/s";}
   const value=bits/divisor,decimals=k.startsWith("internet_bandwidth_")?(unit==="Gbit/s"?2:1):unit==="bit/s"?0:(Math.abs(value)>=100?0:Math.abs(value)>=10?1:2);
   return new Intl.NumberFormat("de-DE",{maximumFractionDigits:decimals}).format(value)+" "+unit;
  }
  return new Intl.NumberFormat("de-DE",{maximumFractionDigits:Math.abs(n)<10?2:1}).format(n)+(u?" "+u:"");
 }
 esc(s){return String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
 row(k){if(!META[k]||!this.entity(k))return "";return '<div class="row"><span>'+this.esc(META[k][0])+'</span><b>'+this.esc(this.val(k))+'</b></div>';}
 tile(k,t,label=META[k][0]){return '<button type="button" class="metric '+t+'" data-metric="'+k+'" aria-label="Verlauf für '+META[k][0]+' öffnen"><div class="mi">'+this.icon(META[k][1])+'</div><div><small>'+this.esc(label)+'</small><strong>'+this.esc(this.val(k))+'</strong><em>Verlauf anzeigen</em></div><i class="spark"></i></button>';}
historyStorageKey(key){
  const entityId=this._panel?.config?.entities?.[key]||key;
  const target=QUALITY_HISTORY_KEYS.includes(key)?(this.entity(key)?.attributes?.target||this.entity("internet_quality_status")?.attributes?.target):null;
  return "fritzbox-gpon-cockpit-history:"+entityId+(target?":"+target:"");
 }
 recordMetricHistory(){
  if(!this._hass||!this._panel)return;
  const now=Date.now();if(now-this._lastMetricSample<30000)return;this._lastMetricSample=now;
  for(const key of METRIC_HISTORY_KEYS){
   const entity=this.entity(key),value=Number(entity?.state);if(!entity||!Number.isFinite(value)||["unknown","unavailable"].includes(entity.state))continue;
   const quality=QUALITY_HISTORY_KEYS.includes(key),sampleTime=quality?Date.parse(entity.attributes?.measured_at):now;
   if(quality&&(!Number.isFinite(sampleTime)||!entity.attributes?.target))continue;
   const storageKey=this.historyStorageKey(key);
   try{const points=JSON.parse(localStorage.getItem(storageKey)||"[]");if(quality&&points.some(p=>p[0]===sampleTime))continue;points.push([sampleTime,value]);const cutoff=now-7*24*60*60*1000;localStorage.setItem(storageKey,JSON.stringify(points.filter(p=>Array.isArray(p)&&Number(p[0])>=cutoff).slice(-2000)));}
   catch(err){console.warn("FRITZ!Box GPON: Cockpit-Verlauf konnte nicht gespeichert werden",err);}
  }
 }
 metricHistory(key){
  try{return JSON.parse(localStorage.getItem(this.historyStorageKey(key))||"[]").map(p=>({time:Number(p[0]),value:Number(p[1])})).filter(p=>Number.isFinite(p.time)&&Number.isFinite(p.value));}catch{return [];}
 }
 historyContext(){
  return JSON.stringify([this._hass?.user?.id||"",this._panel?.config?.entry_id||""]);
 }
 serverHistory(key,period){
  if(typeof this._hass?.callWS!=="function"||!this._panel?.config?.entry_id)return null;
  const context=this.historyContext();
  if(this._historyContext!==context){this._historyContext=context;this._historyCache.clear();}
  const target=QUALITY_HISTORY_KEYS.includes(key)?(this.entity(key)?.attributes?.target||this.entity("internet_quality_status")?.attributes?.target||""):"";
  const a=(key==="rx_signal_margin"||key==="tx_signal_margin")?this.entity(key)?.attributes:null;
  const reference=a?[a.measurement_source,a.lower_threshold_dbm,a.upper_threshold_dbm]:null;
  const cacheKey=JSON.stringify([key,period,target,reference]),now=Date.now();
  const cached=this._historyCache.get(cacheKey);
  if(cached&&(cached.pending||now-cached.requested<60000))return cached;
  const item=cached?{...cached,pending:true,requested:now}:{pending:true,requested:now};
  this._historyCache.set(cacheKey,item);
  // Limit history requests to visible charts, not every hass state event.
  if(this._historyCache.size>100)this._historyCache.delete(this._historyCache.keys().next().value);
  const entry=this._panel.config.entry_id,hass=this._hass;
  Promise.resolve().then(()=>hass.callWS({type:"fritzbox_gpon/metric_history",entry_id:entry,key,period})).then(data=>{
   if(!data||!Array.isArray(data.points)||!Number.isFinite(data.step_ms)||data.step_ms<=0||
      !Number.isFinite(data.start_ms)||!Number.isFinite(data.end_ms)||data.end_ms<=data.start_ms)throw Error("Invalid history");
   if(this.historyContext()!==context||this._historyCache.get(cacheKey)!==item)return;
   item.data=data;item.pending=false;item.error=false;this.render();
  }).catch(()=>{
   if(this.historyContext()!==context||this._historyCache.get(cacheKey)!==item)return;
   item.pending=false;item.error=true;item.data=null;this.render();
  });
  return item;
 }
 connectionEventsPanel(){
  const sensor=this.entity("resyncs"),attrs=sensor?.attributes||{},events=Array.isArray(attrs.connection_events)?attrs.connection_events:[];
  const status=attrs.fiber_connection_status||"Status unbekannt";
  const last=attrs.last_reconnect;
  const lastText=last?new Intl.DateTimeFormat("de-DE",{dateStyle:"medium",timeStyle:"medium"}).format(new Date(last)):"Noch keine Wiederverbindung erfasst";
  const rows=events.slice().reverse().slice(0,8).map(event=>{
   const date=event.timestamp?new Intl.DateTimeFormat("de-DE",{dateStyle:"short",timeStyle:"medium"}).format(new Date(event.timestamp)):"";
   return '<div class="connection-event"><span class="event-dot"></span><div><b>'+this.esc(event.title||"Verbindungsereignis")+'</b><small>'+this.esc(date)+' · '+this.esc(event.description||"")+'</small></div></div>';
  }).join("");
  return '<div class="connection-monitor"><div class="connection-status"><span class="status-pulse"></span><b>'+this.esc(status)+'</b></div><div class="connection-last">Letzte erkannte Wiederverbindung: '+this.esc(lastText)+'</div><div class="connection-events">'+(rows||'<p class="monitor-note">Noch keine Wiederverbindung seit Aktivierung dieser Funktion erfasst. Der Zähler wird ab jetzt überwacht.</p>')+'</div><p class="monitor-note">Ereignisse werden erkannt, wenn der Resynchronisierungszähler steigt oder die Showtime-Dauer gegenüber der letzten Messung zurückspringt. Angezeigt wird der Zeitpunkt der Erkennung; der tatsächliche Ausfallbeginn und die Ausfalldauer lassen sich aus den regelmäßigen Abfragen nicht exakt bestimmen.</p></div>';
 }
 connectionStatisticsPanel(){
  const attrs=this.entity("resyncs")?.attributes||{},stats=attrs.connection_statistics||{};
  const labels=[["24h","Letzte 24 Stunden"],["7d","Letzte 7 Tage"],["30d","Letzte 30 Tage"]];
  const fmtSeconds=value=>{const n=Math.max(0,Number(value)||0),h=Math.floor(n/3600),m=Math.floor((n%3600)/60);return h?h+" h "+m+" min":m+" min";};
  const cards=labels.map(([key,label])=>{const item=stats[key];if(!item)return '<div class="stat-card"><small>'+label+'</small><strong>—</strong><span>Keine Statistik verfügbar</span></div>';return '<div class="stat-card"><small>'+label+'</small><strong>'+this.esc(item.availability_percent)+' %</strong><span>Ausfallzeit: '+this.esc(fmtSeconds(item.downtime_seconds))+'</span><span>Unterbrechungen: '+this.esc(item.interruptions)+'</span><span>Ø Dauer: '+this.esc(fmtSeconds(item.average_downtime_seconds))+'</span></div>';}).join("");
  return '<div class="stats-grid">'+cards+'</div><p class="monitor-note">Näherungswerte anhand fehlgeschlagener und erfolgreicher Integrationsabfragen. Beginn und Ende können zwischen zwei Abfragen liegen. Noch laufende Unterbrechungen werden berücksichtigt.</p>';
 }
 metricStatistics(metrics=GPON_METRIC_HISTORY_KEYS){
  const cards=metrics.map(key=>{
   const meta=META[key],server=this.serverHistory(key,"24h"),fmt=n=>new Intl.NumberFormat("de-DE",{maximumFractionDigits:2}).format(n);
   const empty=message=>'<div class="stat-card"><small>'+this.esc(meta[0])+' · 24 h</small><strong>—</strong><span>'+message+'</span></div>';
   if(server){
    const d=server.data;
    if(server.error)return empty("Verlauf nicht verfügbar");
    if(!d)return empty("Verlauf wird geladen …");
    if(!d.count||![d.mean,d.min,d.max].every(Number.isFinite))return empty("Noch keine Verlaufsdaten");
    return '<div class="stat-card"><small>'+this.esc(meta[0])+' · 24 h</small><strong>'+fmt(d.mean)+' '+this.esc(d.unit)+'</strong><span>Min. '+fmt(d.min)+' · Max. '+fmt(d.max)+'</span><span>'+this.esc(d.count)+' Beobachtungen</span></div>';
   }
   const points=this.metricHistory(key).filter(p=>p.time>=Date.now()-86400000),unit=this.entity(key)?.attributes?.unit_of_measurement||"";
   if(!points.length)return empty("Noch keine Verlaufsdaten");
   const values=points.map(p=>p.value),avg=values.reduce((a,b)=>a+b,0)/values.length,min=Math.min(...values),max=Math.max(...values);
   return '<div class="stat-card"><small>'+this.esc(meta[0])+' · 24 h</small><strong>'+fmt(avg)+' '+this.esc(unit)+'</strong><span>Min. '+fmt(min)+' · Max. '+fmt(max)+'</span><span>'+points.length+' Messpunkte · Browser</span></div>';
  }).join("");
  return '<div class="stats-grid">'+cards+'</div>';
 }
 opticalDiagnosticsPanel(){
  const states={"Normal":"monitor-good","Warnung":"monitor-warn","Kritisch":"monitor-bad"};
  const statusValue=key=>{
   const value=this.entity(key)?.state;
   return Object.prototype.hasOwnProperty.call(states,value)?value:null;
  };
  const formatted=(value,unit)=>typeof value==="number"&&Number.isFinite(value)?new Intl.NumberFormat("de-DE",{maximumFractionDigits:3}).format(value)+" "+unit:"—";
  const cards=[["rx","Empfang (RX)"],["tx","Senden (TX)"]].map(([direction,label])=>{
   const margin=this.entity(direction+"_signal_margin"),diagnosed=statusValue(direction+"_signal_status"),attributes=margin?.attributes||this.entity(direction+"_signal_status")?.attributes||{};
   const raw=margin?.state,valid=raw!=null&&String(raw).trim()!==""&&Number.isFinite(Number(raw))&&margin.attributes?.unit_of_measurement==="dB";
   const value=valid?formatted(Number(raw),"dB"):"—",state=diagnosed||"Nicht verfügbar";
   const actual=valid?formatted(attributes.measured_power_dbm,"dBm"):"—";
   const lower=valid?formatted(attributes.lower_threshold_dbm,"dBm"):"—",upper=valid?formatted(attributes.upper_threshold_dbm,"dBm"):"—";
   return '<div class="stat-card optical-diagnostic"><div class="diagnostic-heading"><b>'+label+'</b><b class="'+(states[diagnosed]||"monitor-neutral")+'">'+state+'</b></div><small>Signalreserve</small><strong class="'+(states[diagnosed]||"")+'">'+this.esc(value)+'</strong><div class="diagnostic-row"><span>Bewerteter Pegel</span><b>'+this.esc(actual)+'</b></div><div class="diagnostic-row"><span>Unterer Grenzwert</span><b>'+this.esc(lower)+'</b></div><div class="diagnostic-row"><span>Oberer Grenzwert</span><b>'+this.esc(upper)+'</b></div></div>';
  }).join("");
  const overall=statusValue("optical_signal_status"),partial=!overall&&["rx","tx"].some(direction=>statusValue(direction+"_signal_status"));
  return '<div class="monitor-row"><span>Optischer Qualitätsstatus</span><b class="'+(states[overall]||"monitor-neutral")+'">'+(overall||(partial?"Teilweise verfügbar":"Nicht verfügbar"))+'</b></div><div class="optical-diagnostics-grid">'+cards+'</div><p class="monitor-note">Vorwarnung bei höchstens 1 dB Reserve; kritisch ab Erreichen einer gemeldeten Leistungsgrenze (0 dB oder weniger). Die Vorwarnung ist eine Bewertung dieser Integration, kein FRITZ!OS-Alarm. Keine Bewertung ohne aktuellen TR-064-/FRITZ!OS-Pegel und gültiges Grenzwertpaar.</p>';
 }
 trendPanel(){
  const states={"Verschlechterung":"monitor-warn","Beobachten":"monitor-warn","Unauffällig":"monitor-good","Lernphase":"monitor-neutral","Nicht verfügbar":"monitor-neutral"};
  const fmt=(n,unit="")=>typeof n==="number"&&Number.isFinite(n)?new Intl.NumberFormat("de-DE",{maximumFractionDigits:2}).format(n)+(unit?" "+unit:""):"—";
  const cards=[["rx","Empfang (RX)"],["tx","Senden (TX)"]].map(([direction,label])=>{
   const entity=this.entity(direction+"_trend_status"),a=entity?.attributes||{},status=Object.prototype.hasOwnProperty.call(states,entity?.state)?entity.state:"Nicht verfügbar",raw=this.entity(direction+"_trend_change")?.state;
   const change=typeof raw==="string"&&raw.trim()!==""&&Number.isFinite(Number(raw))?Number(raw):null;
   const reference=a.reference_period==="older_7d"?"Referenz · ältere 7 Tage":"Referenz · vorherige 72 h";
   const changeText=change!==null?(change>0?"+":"")+fmt(change,"dB"):"—";
   const warning=status==="Verschlechterung"?"Signalreserve nachhaltig gesunken. Optische Verbindung prüfen; Ursache nicht ableitbar.":status==="Beobachten"?"Schwankungen erkannt; noch kein ausreichend anhaltender Rückgang.":status==="Unauffällig"?"Kein anhaltender Rückgang nach den Trendregeln.":status==="Lernphase"?"Weitere vergleichbare Messstunden erforderlich.":"Kein aktueller, validierter Messwert.";
   return '<div class="stat-card optical-diagnostic"><div class="diagnostic-heading"><b>'+label+'</b><b class="'+states[status]+'">'+status+'</b></div><small>Änderung der Signalreserve</small><strong class="'+states[status]+'">'+this.esc(changeText)+'</strong><div class="diagnostic-row"><span>'+reference+'</span><b>'+fmt(a.baseline_db,"dB")+'</b></div><div class="diagnostic-row"><span>Letzte 24 h</span><b>'+fmt(a.recent_db,"dB")+'</b></div><div class="diagnostic-row"><span>Messstunden Referenz / aktuell</span><b>'+fmt(a.baseline_hours)+' / '+fmt(a.recent_hours)+'</b></div><small>'+warning+'</small><button type="button" class="history-open" data-metric="'+direction+'_signal_margin">Signalreserve-Verlauf</button></div>';
  }).join("");
  return '<div class="optical-diagnostics-grid">'+cards+'</div><p class="monitor-note">Eine negative Änderung bedeutet weniger Abstand zum nächsten gemeldeten Leistungsgrenzwert. Warnung ab 1 dB Rückgang, anhaltend in mindestens drei von vier 6-Stunden-Abschnitten. Vergleich abgeschlossener Messstunden. Die kurze Referenz umfasst die vorherigen 72 Stunden, die längere zusätzlich eine ältere Woche (7–14 Tage vor Beginn des aktuellen 24-h-Fensters). Mindestens vier Tage Vergleichszeitraum für die kurze Referenz. Fehlende Messstunden werden nicht geschätzt. Die Trendwarnung ist eine Integrationsregel, kein FRITZ!OS-Alarm und löst keine automatische Störungsmeldung aus.</p>';
 }
 monitoringPanel(){
  return '<div class="monitor-box"><div class="monitor-heading">Optische Signalüberwachung</div>'+this.opticalDiagnosticsPanel()+'<h3>Optischer Langzeittrend</h3>'+this.trendPanel()+'<div class="monitor-row"><span>Resynchronisierungen gesamt</span><b>'+this.esc(this.val("resyncs"))+'</b></div></div>';
 }
 metricModal(){
  if(!this.activeMetric||!META[this.activeMetric])return "";
  const key=this.activeMetric,meta=META[key],server=this.serverHistory(key,this.metricRange),d=server?.data;
  const unit=d?.unit??this.entity(key)?.attributes?.unit_of_measurement??"";
  const duration=HISTORY_DURATION[this.metricRange]||3600000,end=d?.end_ms??Date.now(),start=d?.start_ms??end-duration;
  const points=d?d.points.filter(p=>Array.isArray(p)&&p.length===5&&p.every(Number.isFinite)&&p[0]>=start&&p[0]<=end&&p[2]<=p[3]&&p[4]>0).map(p=>({time:p[0],value:p[1],min:p[2],max:p[3],count:p[4]})):
   server?[]:this.metricHistory(key).filter(p=>p.time>=start&&p.time<=end).map(p=>({...p,min:p.value,max:p.value,count:1}));
  points.sort((a,b)=>a.time-b.time);
  const fmt=n=>new Intl.NumberFormat("de-DE",{maximumFractionDigits:2}).format(n);
  let graph='<div class="empty">'+(server?.error?"Messwertverlauf nicht verfügbar. Bitte später erneut versuchen.":server?.pending&&!d?"Messwertverlauf wird geladen …":"Noch keine Verlaufsdaten vorhanden. Die Aufzeichnung beginnt mit den nächsten gültigen Messungen.")+'</div>';
  if(points.length){
   const min=Math.min(...points.map(p=>p.min)),max=Math.max(...points.map(p=>p.max)),span=max-min||Math.max(Math.abs(max)*.1,1),lo=min-span*.1,hi=max+span*.1,w=this._narrow?460:760,h=260,l=65,r=42,t=14,b=34,pw=w-l-r,ph=h-t-b;
   const x=p=>l+(p.time-start)/Math.max(1,end-start)*pw,y=v=>t+(hi-v)/(hi-lo)*ph;
   const grid=[0,1,2,3,4].map(i=>{const yy=t+i*ph/4,v=hi-i*(hi-lo)/4;return '<line x1="'+l+'" y1="'+yy+'" x2="'+(w-r)+'" y2="'+yy+'" stroke="currentColor" opacity=".14"/><text x="'+(l-9)+'" y="'+(yy+4)+'" text-anchor="end" fill="currentColor" font-size="12">'+fmt(v)+'</text>';}).join("");
   const ticks=(this._narrow?[0,2,4]:[0,1,2,3,4]).map(i=>{const date=new Date(start+(end-start)*i/4),df=duration>7*86400000?{day:"2-digit",month:"2-digit",year:"2-digit"}:duration>86400000?{day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"}:{hour:"2-digit",minute:"2-digit"};return '<text x="'+(l+i*pw/4)+'" y="'+(h-8)+'" text-anchor="middle" fill="currentColor" font-size="11">'+new Intl.DateTimeFormat("de-DE",df).format(date)+'</text>';}).join("");
   const color=(key==="connection_rate_up"||key==="tx_power"||key==="internet_bandwidth_upload")?"#10b981":"#0877d9";
   const groups=[];const gap=d?d.step_ms*1.01:120000;
   for(const p of points){const group=groups[groups.length-1];if(!group||p.time-group[group.length-1].time>gap)groups.push([p]);else group.push(p);}
   const lines=groups.map(group=>'<polyline points="'+group.map(p=>x(p).toFixed(1)+","+y(p.value).toFixed(1)).join(" ")+'" fill="none" stroke="'+color+'" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>').join("");
   const dots=points.map(p=>'<g><title>'+this.esc(new Date(p.time).toLocaleString("de-DE"))+' · Ø '+fmt(p.value)+' '+this.esc(unit)+' · Min. '+fmt(p.min)+' · Max. '+fmt(p.max)+' · '+p.count+' Beobachtung(en)</title>'+(p.min!==p.max?'<path d="M'+x(p).toFixed(1)+' '+y(p.min).toFixed(1)+' V'+y(p.max).toFixed(1)+'" stroke="'+color+'" opacity=".35"/>':"")+'<circle cx="'+x(p).toFixed(1)+'" cy="'+y(p.value).toFixed(1)+'" r="'+(points.length>180?1.5:3)+'" fill="'+color+'" stroke="none"/></g>').join("");
   const count=points.reduce((sum,p)=>sum+p.count,0),avg=points.reduce((sum,p)=>sum+p.value*p.count,0)/count;
   graph='<svg class="metric-chart" viewBox="0 0 '+w+' '+h+'" role="img" aria-label="Verlauf '+this.esc(meta[0])+'">'+grid+lines+dots+ticks+'</svg><div class="history-meta">'+this.esc(count)+' Beobachtungen · Ø '+fmt(avg)+' '+this.esc(unit)+' · Min. '+fmt(min)+' · Max. '+fmt(max)+'</div>';
  }
  const periodOptions=Object.entries(HISTORY_RANGES).map(([v,label])=>'<option value="'+v+'" '+(this.metricRange===v?"selected":"")+'>'+label+'</option>').join("");
  const resolution=d?d.step_ms===60000?"Minutenwerte":d.step_ms===300000?"5-Minuten-Mittel":d.step_ms===3600000?"Stundenmittel":"Tagesmittel":"";
  const note=server?"Lokal in Home Assistant · bis zu 365 Tage"+(resolution?" · "+resolution:""):"Lokaler Browser-Verlauf · bis zu 7 Tage";
  return '<div class="modal-backdrop"><section class="history-modal" role="dialog" aria-modal="true"><header><div><h2>'+this.esc(meta[0])+' – Verlauf</h2><p>'+note+'</p></div><button type="button" class="modal-close" aria-label="Schließen">×</button></header><div class="chart-toolbar"><span>Zeitraum</span><select id="metric-range" aria-label="Verlaufszeitraum">'+periodOptions+'</select></div>'+graph+'<p class="monitor-note">Nur beobachtete Werte; leere Intervalle bleiben Lücken. '+(key==="health_index"?"Langzeitverlauf nur bei vollständiger Datenabdeckung.":"")+'</p></section></div>';
 }
  chart(keys){
  const ranges={"15m":15*60*1000,"1h":60*60*1000,"6h":6*60*60*1000,"24h":24*60*60*1000};
  const cutoff=ranges[this.chartRange]?Date.now()-ranges[this.chartRange]:0;
  const series=keys.map(k=>{
   const entity=this.entity(k),values=entity?.attributes?.history||[],timestamps=entity?.attributes?.history_timestamps||[];
   return values.map((value,index)=>({time:Number(timestamps[index]),value:Number(value)}))
    .filter(point=>Number.isFinite(point.value)&&(!cutoff||!Number.isFinite(point.time)||point.time>=cutoff));
  });
  const selector='<div class="chart-toolbar"><span>Zeitraum</span><select id="chart-range" aria-label="Diagramm-Zeitraum"><option value="15m" '+(this.chartRange==="15m"?"selected":"")+'>15 Minuten</option><option value="1h" '+(this.chartRange==="1h"?"selected":"")+'>1 Stunde</option><option value="6h" '+(this.chartRange==="6h"?"selected":"")+'>6 Stunden</option><option value="24h" '+(this.chartRange==="24h"?"selected":"")+'>24 Stunden</option><option value="all" '+(this.chartRange==="all"?"selected":"")+'>Gesamter Verlauf</option></select></div>';
  if(!series.some(values=>values.length))return selector+'<div class="empty">Verlaufswerte werden gesammelt oder sind nicht verfügbar.</div>';
  const points=series.flat(),maxValue=Math.max(1,...points.map(point=>point.value)),axisMax=Math.max(1,Math.ceil(maxValue/5)*5);
  const times=points.map(point=>point.time).filter(Number.isFinite),minTime=times.length?Math.min(...times):0,maxTime=times.length?Math.max(...times):0;
  const height=152,bottom=164,width=690;
  const yLabels=[4,3,2,1,0].map(i=>{const y=bottom-i*height/4;return '<text x="50" y="'+(y+4)+'" text-anchor="end">'+new Intl.NumberFormat("de-DE",{maximumFractionDigits:1}).format(axisMax*i/4)+' %</text>';}).join("");
  const grid=[0,1,2,3,4].map(i=>{const y=bottom-i*height/4;return '<line x1="60" y1="'+y+'" x2="750" y2="'+y+'"/>';}).join("");
  const lines=series.map((values,index)=>{
   if(!values.length)return "";
   const coords=values.map((point,i)=>{const x=60+(Number.isFinite(point.time)&&maxTime>minTime?(point.time-minTime)/(maxTime-minTime)*width:i*width/Math.max(1,values.length-1));const y=bottom-(Math.max(0,Math.min(axisMax,point.value))/axisMax)*height;return x.toFixed(1)+","+y.toFixed(1);}).join(" ");
   return '<polyline class="series-line" fill="none" stroke="'+(index?"#10b981":"#0877d9")+'" points="'+coords+'"/>';
  }).join("");
  const xLabels=times.length?[0,1,2,3,4].map(i=>{const time=minTime+(maxTime-minTime)*i/4,date=new Date(time),format=maxTime-minTime>86400000?{day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"}:{hour:"2-digit",minute:"2-digit"};return '<text x="'+(60+i*width/4)+'" y="194" text-anchor="middle">'+new Intl.DateTimeFormat("de-DE",format).format(date)+'</text>';}).join(""):'<text x="405" y="194" text-anchor="middle">Keine Zeitstempel verfügbar</text>';
  return selector+'<div class="chart-layout"><svg class="chart" viewBox="0 0 760 205" role="img" aria-label="Glasfaser-Auslastung mit Zeitachse">'+grid+yLabels+lines+xLabels+'</svg></div>';
 }
 section(title,ico,body){return '<article class="card"><h2>'+this.icon(ico)+title+'</h2>'+body+'</article>';}
 internetBandwidthPanel(){
  return '<section class="bandwidth-summary"><h2>Internet-Bandbreite (max.)</h2><div class="metrics internet-metrics">'+this.tile("internet_bandwidth_download","blue","Download")+this.tile("internet_bandwidth_upload","green","Upload")+'</div></section>';
 }
 internetDetailsPanel(){
  const groups=[["Internet, IPv4",["ipv4_connection_status","ipv4_connected_since","ipv4_connection_uptime","ipv4_address"]],["Internet, IPv6",["ipv6_connection_status","ipv6_connected_since","ipv6_connection_uptime","ipv6_address","ipv6_prefix","ipv6_address_valid_lifetime","ipv6_address_preferred_lifetime","ipv6_prefix_valid_lifetime","ipv6_prefix_preferred_lifetime"]],["DNS-Server",["dns_ipv4_server_1","dns_ipv4_server_2","dns_ipv6_server_1","dns_ipv6_server_2"]]];
  return this.section("Internet-Verbindungsdetails","network",this.row("internet_provider")+'<div class="internet-details-grid">'+groups.map(([label,keys])=>'<div class="internet-details-group"><h3>'+this.esc(label)+'</h3>'+keys.map(k=>this.row(k)).join("")+'</div>').join("")+'</div>');
 }
 usageValue(key){
  const entity=this.entity(key),raw=entity?.state;
  if(raw==null||String(raw).trim()===""||!Number.isFinite(Number(raw))||Number(raw)<0)return "—";
  const factors={B:1,kB:1e3,KB:1e3,MB:1e6,GB:1e9,TB:1e12,PB:1e15,EB:1e18,KiB:1024,MiB:1024**2,GiB:1024**3,TiB:1024**4,PiB:1024**5,EiB:1024**6};
  const factor=factors[entity.attributes?.unit_of_measurement],bytes=Number(raw)*factor;
  if(!Number.isFinite(bytes))return "—";
  const units=["B","kB","MB","GB","TB","PB","EB"],index=bytes<1?0:Math.max(0,Math.min(units.length-1,Math.floor(Math.log10(bytes)/3)));
  return new Intl.NumberFormat("de-DE",{maximumFractionDigits:index===0?0:2}).format(bytes/1000**index)+" "+units[index];
 }
 dataUsagePanel(){
  const periods=[["day","Heute"],["week","Diese Woche"],["month","Diesen Monat"],["year","Dieses Jahr"]];
  const cards=periods.map(([period,label])=>{
   const keys=["download","upload","total"].map(direction=>"data_usage_"+period+"_"+direction),rows=keys.map((key,i)=>'<div class="usage-row"><span>'+["Download","Upload","Gesamt"][i]+'</span><b>'+this.esc(this.usageValue(key))+'</b></div>').join("");
   const attributes=keys.filter(key=>this.usageValue(key)!=="—").map(key=>this.entity(key)?.attributes||{});
   const notes=[attributes.some(a=>a.partial===true)?"Teilzeitraum / Zählerlücke":"",attributes.some(a=>a.estimated===true)?"Zeitanteilig geschätzt":""].filter(Boolean).join(" · ");
   return '<div class="stat-card usage-card"><h3>'+label+'</h3>'+rows+(notes?'<small>'+this.esc(notes)+'</small>':"")+'</div>';
  }).join("");
  return this.section("Datenverbrauch","chart",'<div class="usage-grid">'+cards+'</div><p class="monitor-note">Aufzeichnung ab der ersten gültigen Messung der 64-Bit-Internetzähler. Kalenderwoche ab Montag, Zeitzone von Home Assistant. Periodenwechsel zwischen zwei Messungen werden zeitanteilig geschätzt; nicht rekonstruierbare Zählerlücken werden ausgelassen. Keine Abrechnungsdaten des Anbieters.</p>');
 }
 internetQualityPanel(){
  const state=this.entity("internet_quality_status"),status=state?.state;
  const styles={"Gut":"monitor-good","Warnung":"monitor-warn","Kritisch":"monitor-bad","Keine Antwort":"monitor-bad"};
  const valid=Object.prototype.hasOwnProperty.call(styles,status);
  const reach=this.entity("internet_reachable")?.state;
  const target=valid?state.attributes?.target:null;
  const tiles=QUALITY_HISTORY_KEYS.map(k=>this.tile(k,"blue")).join("");
  return this.section("Internetqualität · ICMP","activity",
   '<div class="monitor-row"><span>Qualitätsstatus</span><b class="'+(valid?styles[status]:"monitor-neutral")+'">'+this.esc(valid?status:"Nicht verfügbar")+'</b></div>'+
   '<div class="monitor-row"><span>Prüfziel erreichbar</span><b class="'+(reach==="on"?"monitor-good":reach==="off"?"monitor-bad":"monitor-neutral")+'">'+(reach==="on"?"Ja":reach==="off"?"Keine Antwort":"Nicht verfügbar")+'</b></div>'+
   (target?'<div class="monitor-row"><span>Prüfziel</span><b>'+this.esc(target)+'</b></div>':"")+
   '<div class="metrics internet-metrics">'+tiles+'</div>'+
   ["internet_ping_avg","internet_ping_min","internet_ping_max"].map(k=>this.row(k)).join("")+
   '<p class="monitor-note">5 ICMP-Pakete je Minute von Home Assistant zum eingestellten Prüfziel. Ping aktuell = letzte erfolgreiche Antwort; Jitter = mittlere Differenz aufeinanderfolgender erfolgreicher Laufzeiten. Keine Antwort bedeutet nicht zwingend Internetausfall. Die Verlaufsdiagramme werden lokal in Home Assistant aufgezeichnet.</p>');
 }
 internetOverview(){
  return '<div class="internet-view">'+this.internetBandwidthPanel()+this.internetQualityPanel()+this.dataUsagePanel()+this.internetDetailsPanel()+this.section("Internet-Bandbreite · letzte 24 Stunden","chart",this.metricStatistics(INTERNET_METRIC_HISTORY_KEYS))+'</div>';
 }
 healthPanel(){
  const entity=this.entity("health_index"),state=entity?.state,a=entity?.attributes||{};
  const valid=typeof state==="string"&&state.trim()!==""&&Number.isFinite(Number(state))&&Number(state)>=0&&Number(state)<=100;
  const score=valid?Number(state):null;
  const coverage=typeof a.coverage==="number"&&a.coverage>=0&&a.coverage<=100?a.coverage:null;
  const status=this.entity("health_status")?.state;
  const style=status==="Kritisch"?"monitor-bad":status==="Warnung"?"monitor-warn":status==="Normal"?"monitor-good":"monitor-neutral";
  const labels={optical:"Optische Signalqualität",stability:"Verbindungsstabilität",errors:"Paketfehler",quality:"Latenz und Paketverlust",speed:"Speedtest-Ergebnisse"};
  const components=a.components&&typeof a.components==="object"?a.components:{};
  const rows=Object.entries(labels).map(([key,label])=>{
   const item=components[key],v=item?.score,ok=typeof v==="number"&&Number.isFinite(v)&&v>=0&&v<=100;
   const weight=typeof item?.weight==="number"?item.weight:null;
   return '<div class="health-part"><div class="row"><span>'+this.esc(label)+(weight!==null?' · '+this.esc(weight)+' % Gewicht':'')+'</span><b>'+(ok?this.esc(v)+' / 100':'—')+'</b></div>'+
    (ok?'<div class="health-track" role="meter" aria-label="'+this.esc(label)+'" aria-valuemin="0" aria-valuemax="100" aria-valuenow="'+v+'"><div class="health-fill" style="width:'+v+'%;background:'+(v>=75?'#168553':v>=50?'#b57b15':'#d13b3b')+'"></div></div>':'')+
    '<small>'+this.esc(typeof item?.reason==="string"?item.reason:"Keine verwertbaren Messdaten.")+'</small></div>';
  }).join("");
  const points=Array.isArray(a.history)?a.history.slice(-144).filter(p=>Array.isArray(p)&&p.length===3&&typeof p[0]==="number"&&Number.isFinite(p[0])&&typeof p[1]==="number"&&p[1]>=0&&p[1]<=100):[];
  const now=Date.now()/1000,visible=points.filter(p=>p[0]>=now-86400&&p[0]<=now);
  // Keep the plot in CSS pixels: the generic icon SVG rule sets 20px height.
  // Percentage coordinates fill the responsive plot without scaling its labels or dots.
  const x=p=>Math.max(0,Math.min(100,(p[0]-(now-86400))/86400*100)),y=n=>5+(100-n)*.9;
  const levels=[100,75,50,25,0];
  const graph=visible.length?'<div class="health-chart-grid"><div class="health-y-axis" aria-hidden="true">'+levels.map(n=>'<span style="top:'+y(n)+'%">'+n+'</span>').join("")+'</div>'+
   '<svg class="health-chart" role="img" aria-label="Gesundheitsindex: Messpunkte der letzten 24 Stunden">'+levels.map(n=>'<line x1="0%" x2="100%" y1="'+y(n)+'%" y2="'+y(n)+'%" stroke="currentColor" stroke-width="1" opacity=".17"/>').join("")+
   [0,25,50,75,100].map(n=>'<line x1="'+n+'%" x2="'+n+'%" y1="5%" y2="95%" stroke="currentColor" stroke-width="1" opacity=".08"/>').join("")+
   visible.map(p=>'<circle cx="'+x(p).toFixed(2)+'%" cy="'+y(p[1]).toFixed(2)+'%" r="3.5" fill="'+(p[2]===100?'#168553':'#b57b15')+'"><title>'+this.esc(new Date(p[0]*1000).toLocaleString("de-DE"))+' · '+this.esc(p[1])+' Punkte</title></circle>').join("")+'</svg>'+
   '<div class="health-x-axis" aria-hidden="true"><span>vor 24 h</span><span>18 h</span><span>12 h</span><span>6 h</span><span>jetzt</span></div></div>':'<p class="monitor-note">Noch keine verwertbaren Verlaufsdaten.</p>';
  const labelsStatus=["Normal","Warnung","Kritisch","Unvollständig","Unbekannt"];
  const category=typeof a.category==="string"?a.category:"Nicht verfügbar";
  return this.section("Glasfaser-Gesundheit","activity",'<div class="health-layout"><div class="health-summary"><div class="health-score '+style+'">'+(valid?this.esc(score):"—")+'<small> / 100 Punkte</small></div>'+
   '<b class="'+style+'">'+this.esc(valid?(coverage!==100?"Teilbewertung: ":"")+category:"Nicht verfügbar")+'</b><p>Datenabdeckung: '+this.esc(coverage===null?"—":coverage+" %")+'</p><div>Status: <b class="'+style+'">'+this.esc(labelsStatus.includes(status)?status:"Unbekannt")+'</b></div><p class="monitor-note">Warnung unter '+this.esc(a.warning_threshold??"—")+' · kritisch unter '+this.esc(a.critical_threshold??"—")+' Punkten. Optische Grenzwertverletzung oder inaktive Glasfaser bleiben kritisch.</p></div><div class="health-parts">'+rows+'</div></div>'+
   '<h3>Verlauf · 24 Stunden</h3>'+graph+'<button type="button" class="history-open" data-metric="health_index">Langzeitverlauf öffnen</button>'+'<p class="monitor-note">10-Minuten-Messpunkte, grün = vollständig, orange = teilweise; keine Verbindung über fehlende Werte. Der Index ist eine Orientierung, kein offizieller GPON-Standard. Fehlende Daten werden nicht als 0 oder 100 gewertet; unter 50 % Abdeckung keine Gesamtbewertung, außer bei nachgewiesenem kritischem Glasfaserzustand.</p>');
 }
 overview(){
 const compact=this.displayTheme()==="classic";
 const optical=["rx_power","tx_power","rx_power_min","rx_power_max","tx_power_min","tx_power_max"].map(k=>this.row(k)).join("");
 const gpon=["sfp_temperature","sfp_voltage","sfp_tx_bias_current","sfp_connector","sfp_connection_status","module_manufacturer","module_type","gpon_serial","onu_id","pon_id","ploam_status","equalization_delay","uni_type","tx_wavelength","rx_wavelength","gem_port_count","gem_ports_upstream","gem_ports_downstream","fiber_mode","best_train_state","minutes_in_showtime","fec_upstream","fec_downstream","pon_encryption_upstream","pon_encryption_downstream"].map(k=>this.row(k)).join("");
 const traffic=["traffic_download_bps","traffic_upload_bps","packets_received","packets_sent","packet_errors_received","resyncs"].map(k=>'<div class="stat"><small>'+META[k][0]+'</small><b>'+this.esc(this.val(k))+'</b></div>').join("");
 return (compact?this.fiberOverview(true,false):this.healthPanel())+'<div class="metrics">'+this.tile("connection_rate_down","blue")+this.tile("connection_rate_up","green")+this.tile("rx_power","blue")+this.tile("tx_power","green")+'</div>'+
 '<div class="grid"><div>'+this.section("Glasfaser-Auslastung","chart",'<h3 class="utilization-heading">Eigene Auslastung</h3>'+this.chart(["utilization_own_download_pct","utilization_own_upload_pct"])+'<div class="legend"><span><i class="legend-blue"></i> Eigener Download</span><span><i class="legend-green"></i> Eigener Upload</span></div><h3 class="utilization-heading">Gesamte Auslastung</h3>'+this.chart(["utilization_total_download_pct","utilization_total_upload_pct"])+'<div class="legend"><span><i class="legend-blue"></i> Gesamt Download</span><span><i class="legend-green"></i> Gesamt Upload</span></div>')+'</div><div>'+this.section("Verbindung","network",this.row("fiber_mode")+this.row("fiber_internet_status")+this.row("fiber_line_state")+this.row("fiber_connection_uptime")+this.row("best_train_state")+this.row("minutes_in_showtime"))+'</div></div>'+
 '<div class="grid two"><div>'+this.section("Optische Signalwerte","activity",'<div class="two">'+optical+'</div>')+'</div><div>'+this.section("GPON / SFP Informationen","cpu",'<div class="two">'+gpon+'</div>')+'</div></div>'+
 (compact?this.healthPanel():"")+this.section("Datenverkehr & Fehler","refresh",'<div class="stats">'+traffic+'</div>')+
 this.section("Verbindungsereignisse","network",this.connectionEventsPanel())+
 this.section("Intelligente Überwachung","activity",this.monitoringPanel())+
 this.section("Verfügbarkeit und Ausfallzeiten","chart",this.connectionStatisticsPanel())+this.section("Erweiterte Statistiken · letzte 24 Stunden","chart",this.metricStatistics());
 }
 fiberOverview(compact=this.displayTheme()==="classic",includeRateCards=true){
  const model=this._panel?.config?.device_name||"FRITZ!Box Fiber";
  const connection=this.entity("resyncs")?.attributes||{};
  const internetStatus=this.val("fiber_internet_status");
  const status=internetStatus!=="—"?internetStatus:(connection.fiber_connection_status||"Status unbekannt");
  const statusClass=internetStatus.trim().toLowerCase()==="aktiv"?" active":internetStatus.trim().toLowerCase()==="inaktiv"?" inactive":"";
  const details=[
   ["Modem",compact?model:"FRITZ!Box 5590 Fiber"],
   ["Modem-Software-Version",this.val("modem_software_version")],
   ["SFP-Modul",this.val("module_type")],
   ["SFP-Hersteller",this.val("module_manufacturer")],
   ["GPON-Seriennummer",this.val("gpon_serial")],
   ["Steckverbinder",this.val("sfp_connector")],
   ["Laser-Temperatur",this.val("sfp_temperature")],
   ["Versorgungsspannung",this.val("sfp_voltage")]
  ];
  const network=[
   ["Hersteller / Modell",this.val("olt_manufacturer")],
   ["Versionsnummer",this.val("olt_version")],
   ["PON-ID",this.val("pon_id")],
   ["GPON-Modus",this.val("fiber_mode")],
   ["Leitungsstatus",this.val("fiber_line_state")],
   ["Internet-Verbindungsdauer",this.val("fiber_connection_uptime")],
   ["Trainingsstatus",this.val("best_train_state")],
   ["Showtime",this.val("minutes_in_showtime")]
  ];
  const list=items=>items.map(([label,value])=>'<div class="fiber-info-row"><span>'+this.esc(label)+'</span><b>'+this.esc(value)+'</b></div>').join("");
  const rate=(key,label,dir)=>'<div class="fiber-rate '+dir+'"><span>'+label+'</span><strong>'+this.esc(this.val(key))+'</strong></div>';
  const hero='<section class="fiber-hero"><div class="fiber-flow"><div class="fiber-endpoint"><div class="fiber-house"><svg viewBox="0 0 120 100" aria-hidden="true"><path d="M12 46 60 8l48 38v43H12Z"/><rect x="34" y="48" width="52" height="27" rx="4"/><path d="M42 54h36M44 69v5m7-5v5m7-5v5m7-5v5m7-5v5"/></svg></div><b>'+this.esc(compact?model:"FRITZ!Box 5590 Fiber")+'</b><small>Glasfaser-Modem</small></div><div class="fiber-cable"><div class="fiber-rates">'+rate("connection_rate_down","← Empfang (Rx)","rx")+rate("connection_rate_up","→ Senden (Tx)","tx")+'</div><div class="fiber-line'+(compact?statusClass:"")+'"><i></i></div><span class="fiber-status'+statusClass+'"><i></i>'+this.esc(status)+'</span></div><div class="fiber-endpoint"><div class="fiber-rack"><svg viewBox="0 0 100 110" aria-hidden="true"><rect x="12" y="5" width="76" height="100" rx="7"/><path d="M21 20h58v12H21zM21 39h58v12H21zM21 58h58v12H21zM21 77h58v12H21z"/><path d="M28 24h7m-7 19h7m-7 19h7m-7 19h7"/></svg></div><b>Glasfasernetz</b><small>'+this.esc(this.val("olt_manufacturer")!=="—"?this.val("olt_manufacturer"):"OLT / Netzbetreiber")+'</small></div></div></section>';
  const rateCards='<div class="fiber-rate-cards">'+rate("connection_rate_down","GPON-Empfangsrate (Download)","rx")+rate("connection_rate_up","GPON-Senderate (Upload)","tx")+rate("rx_power","Optische Empfangsleistung","rx")+rate("tx_power","Optische Sendeleistung","tx")+'</div>';
  const direction='<div class="fiber-direction"><div><b>← Empfangsrichtung (Rx)</b><span>Wellenlänge: '+this.esc(this.val("rx_wavelength"))+'</span><span>Empfangsleistung: '+this.esc(this.val("rx_power"))+'</span></div><div><b>→ Senderichtung (Tx)</b><span>Wellenlänge: '+this.esc(this.val("tx_wavelength"))+'</span><span>Sendeleistung: '+this.esc(this.val("tx_power"))+'</span></div></div>';
  if(compact){
   const connectionRows=[["Verbindungsstatus",status],...network.slice(3)];
   const operatorRows=network.slice(0,3);
   const compactDetails='<div class="router-details">'+
    '<article class="card router-connection"><h2>'+this.icon("network")+'Glasfaser-Verbindung</h2>'+list(connectionRows)+direction+'</article>'+
    '<article class="card router-device"><h2>'+this.icon("activity")+'Modem und SFP</h2>'+list(details)+'</article>'+
    '<article class="card router-operator"><h2>'+this.icon("cpu")+'OLT und Netzbetreiber</h2>'+list(operatorRows)+'</article></div>';
   return '<div class="router-overview"><h1>Glasfaser im Überblick</h1>'+hero+compactDetails+(includeRateCards?rateCards:"")+'</div>';
  }
  return hero+rateCards+'<div class="fiber-detail-grid"><article class="card"><h2>'+this.icon("activity")+'Details zur FRITZ!Box</h2>'+list(details)+'</article><article class="card"><h2>'+this.icon("network")+'Informationen zur Glasfaser-Verbindung</h2><div class="fiber-connection-state'+statusClass+'"><i></i><b>'+this.esc(status)+'</b></div>'+list(network)+direction+'</article></div>';
 }
 diagnosisReport(){
  // Deliberately allowlist only fixed diagnoses and numeric summaries, never
  // raw entity attributes, configured target, addresses, identifiers or logs.
  const entity=this.entity("diagnosis_status");
  const attrs=entity&&!["unknown","unavailable"].includes(entity.state)?entity.attributes||{}:{};
  const code=Object.prototype.hasOwnProperty.call(DIAGNOSIS_STATES,attrs.code)?attrs.code:"unknown";
  const evidence={};
  for(const key of Object.keys(DIAGNOSIS_EVIDENCE))evidence[key]=DIAGNOSIS_EVIDENCE[key].includes(attrs[key])?attrs[key]:"Unbekannt";
  const statistics={};
  for(const [window] of DIAGNOSIS_WINDOWS){
   const values={};
   for(const [field,,expectedUnit] of DIAGNOSIS_METRICS){
    const metric=this.entity("diagnosis_"+window+"_"+field);
    const raw=metric?.state,n=Number(raw);
    const unit=metric?.attributes?.unit_of_measurement||"";
    const timeScales={ms:.001,s:1,min:60,h:3600,d:86400};
    const scale=unit===expectedUnit?1:((expectedUnit==="ms"||expectedUnit==="s")&&Object.prototype.hasOwnProperty.call(timeScales,unit)?timeScales[unit]/timeScales[expectedUnit]:null);
    if(raw!=null&&String(raw).trim()!==""&&Number.isFinite(n)&&n>=0&&scale!==null)values[field]=Math.round(n*scale*1000)/1000;
    const rounds=metric?.attributes?.rounds;
    if(Number.isInteger(rounds)&&rounds>0)values.rounds=rounds;
   }
   statistics[window]=values;
  }
  const events=(Array.isArray(attrs.events)?attrs.events:[]).filter(event=>{
   const states=event&&Object.prototype.hasOwnProperty.call(DIAGNOSIS_EVIDENCE,event.kind)?DIAGNOSIS_EVIDENCE[event.kind]:null;
   return states&&typeof event.time==="number"&&Number.isFinite(event.time)&&event.time>0&&event.time<=Date.now()/1000+60&&states.includes(event.before)&&states.includes(event.after);
  }).slice(-12).map(e=>({time:e.time,kind:e.kind,before:e.before,after:e.after}));
  return {version:1,diagnosis:code,evidence,statistics,events};
 }
 downloadDiagnosis(report=this.diagnosisReport(),filename="fritzbox-gpon-diagnose.json"){
  const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));
  const link=document.createElement("a");link.href=url;link.download=filename;
  document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
 }
 faultReportPanel(){
  const entity=this.entity("diagnosis_status"),a=entity?.attributes?.fault_report;
  if(!a||["unknown","unavailable"].includes(entity.state))return '<p class="monitor-note">Störungsmeldung nicht verfügbar.</p>';
  const labels={none:"Noch keine Meldung",local:"Lokal erstellt",queued:"Versand ausstehend",retry:"Übergabe fehlgeschlagen – erneuter Versuch",handed_off:"An Meldeskript übergeben",queue_full:"Warteschlange voll – Bericht lokal erstellt",discarded:"Abgelaufene oder deaktivierte Meldung verworfen"};
  const time=v=>typeof v==="number"&&Number.isFinite(v)&&v>0?new Date(v*1000).toLocaleString("de-DE"):"—";
  const canReport=this._hass?.user?.is_admin===true&&typeof this._panel?.config?.entry_id==="string";
  return '<div class="row"><span>Automatischer Versand</span><b>'+(a.auto===true?"Aktiv":"Deaktiviert")+'</b></div>'+
   '<div class="row"><span>Meldeskript eingerichtet</span><b>'+(a.configured===true?"Ja":"Nein")+'</b></div>'+
   '<div class="row"><span>Auslösedauer</span><b>'+this.esc(typeof a.delay_minutes==="number"?a.delay_minutes+" min":"—")+'</b></div>'+
   '<div class="row"><span>Warteschlange</span><b>'+this.esc(Number.isInteger(a.pending)?a.pending:"—")+'</b></div>'+
   '<div class="row"><span>Status</span><b>'+this.esc(Object.prototype.hasOwnProperty.call(labels,a.status)?labels[a.status]:"—")+'</b></div>'+
   '<div class="row"><span>Letzter Bericht</span><b>'+this.esc(time(a.last_report_at))+'</b></div>'+
   '<div class="row"><span>Letzte Skript-Übergabe</span><b>'+this.esc(time(a.last_handoff_at))+'</b></div>'+
   (canReport?'<button type="button" class="diagnosis-download fault-report" '+(this._reportBusy?'disabled':'')+'>'+(a.configured===true?"Störung melden":"Störungsbericht lokal erstellen")+'</button>':'')+
   (a.last_report&&typeof a.last_report==="object"?'<button type="button" class="diagnosis-download fault-download">Letzten Störungsbericht herunterladen</button>':'')+
   (this._reportFeedback?'<p role="status" class="monitor-note">'+this.esc(this._reportFeedback)+'</p>':'')+
   '<p class="monitor-note">Versand nur über ein in den Integrationsoptionen eingerichtetes Home-Assistant-Skript. Übergabe bestätigt keine Zustellung beim Netzbetreiber. Bei Fehlern wird bis zu 24 Stunden erneut versucht.</p>';
 }
 async reportFault(){
  if(this._reportBusy||this._hass?.user?.is_admin!==true||!this._panel?.config?.entry_id)return;
  this._reportBusy=true;this._reportFeedback="";this.render();
  try{
   await this._hass.callService("fritzbox_gpon","report_fault",{entry_id:this._panel.config.entry_id});
   this._reportFeedback="Störungsbericht erstellt. Versandstatus siehe oben.";
  }catch(e){this._reportFeedback="Meldung nicht erstellt. Bitte später erneut versuchen.";}
  finally{this._reportBusy=false;this.render();}
 }
 speedtestOverview(){
  const entity=this.entity("speedtest_status"),a=entity?.attributes||{};
  const states={idle:"Bereit",running:"Messung läuft …",success:"Messung abgeschlossen",error:"Messung fehlgeschlagen"};
  const status=Object.hasOwn(states,entity?.state)?states[entity.state]:"Nicht verfügbar";
  const canRun=this._hass?.user?.is_admin===true&&typeof this._panel?.config?.entry_id==="string"&&Object.hasOwn(states,entity?.state);
  const choices={auto:"Automatisch (niedrigste HTTP-Latenz)"};
  const known=["cloudflare","custom1","custom2","custom3"];
  for(const key of known){if(typeof a.server_choices?.[key]==="string")choices[key]=a.server_choices[key];}
  if(!choices.cloudflare)choices.cloudflare="Cloudflare";
  const configured=Object.hasOwn(choices,a.server_mode)?a.server_mode:"auto";
  const selected=Object.hasOwn(choices,this._speedtestSelection)?this._speedtestSelection:configured;
  const serverOptions=Object.entries(choices).map(([key,label])=>'<option value="'+this.esc(key)+'" '+(key===selected?'selected':'')+'>'+this.esc(label)+'</option>').join("");
  const profiles={standard:"Standard · bis 97 MB",gigabit_3:"Gigabit · 3 s je Richtung",gigabit_5:"Gigabit · 5 s je Richtung",gigabit_10:"Gigabit · 10 s je Richtung"};
  const configuredProfile=Object.hasOwn(profiles,a.profile)?a.profile:"standard";
  const selectedProfile=Object.hasOwn(profiles,this._speedtestProfile)?this._speedtestProfile:configuredProfile;
  const profileOptions=Object.entries(profiles).map(([key,label])=>'<option value="'+key+'" '+(key===selectedProfile?'selected':'')+'>'+this.esc(label)+'</option>').join("");
  const phases={server:"Messserver auswählen",latency:"HTTP-Latenz messen",download:"Download messen",upload:"Upload messen"};
  const number=(v,u)=>typeof v==="number"&&Number.isFinite(v)?new Intl.NumberFormat("de-DE",{maximumFractionDigits:2}).format(v)+" "+u:"—";
  const date=v=>typeof v==="string"&&Number.isFinite(Date.parse(v))?new Date(v).toLocaleString("de-DE"):"—";
  const history=Array.isArray(a.history)?a.history.slice(-20).reverse().filter(v=>v&&typeof v==="object"):[];
  const cards=[["speedtest_download","Download"],["speedtest_upload","Upload"],["speedtest_latency","HTTP-Latenz"],["speedtest_jitter","HTTP-Jitter"]].map(([key,label])=>'<div class="usage-card"><div class="row"><span>'+this.esc(label)+'</span><b>'+this.esc(this.val(key))+'</b></div></div>').join("");
  const rows=history.map(v=>'<div class="speedtest-history-row"><b>'+this.esc(date(v.measured_at))+' · '+this.esc(typeof v.server==="string"?v.server:"Cloudflare")+' · '+this.esc(Object.hasOwn(profiles,v.profile)?profiles[v.profile]:"Standard")+'</b><span>↓ '+this.esc(number(v.download,"Mbit/s"))+'</span><span>↑ '+this.esc(number(v.upload,"Mbit/s"))+'</span><span>Latenz '+this.esc(number(v.latency,"ms"))+'</span><span>Jitter '+this.esc(number(v.jitter,"ms"))+'</span></div>').join("");
  const live=entity?.state==="running"&&Object.hasOwn(phases,a.progress?.phase)?
    '<div class="speedtest-live" role="status"><b>'+this.esc(phases[a.progress.phase])+'</b><span>'+this.esc(number(a.progress.rate,"Mbit/s"))+'</span><progress aria-label="Messung läuft"></progress></div>':"";
  const stats=["30","90","365"].map(days=>{
    const v=a.statistics?.[days];
    const summary=key=>v?.[key]&&Number.isFinite(v[key].avg)?this.esc(number(v[key].avg,"Mbit/s"))+
      ' · Min. '+this.esc(number(v[key].min,"Mbit/s"))+' · Max. '+this.esc(number(v[key].max,"Mbit/s")):"—";
    return '<div class="usage-card"><div class="row"><b>'+days+' Tage</b><span>'+this.esc(Number.isInteger(v?.count)?String(v.count)+" Tests":"—")+'</span></div>'+
      '<div class="row"><span>Ø Download</span><b>'+summary("download")+'</b></div><div class="row"><span>Ø Upload</span><b>'+summary("upload")+'</b></div></div>';
  }).join("");
  return '<div class="internet-view">'+
   this.section("Internet-Speedtest","activity",'<div class="row"><span>Status</span><b role="status">'+this.esc(status)+'</b></div>'+live+
    '<div class="row"><span>Standard-Messserver</span><b>'+this.esc(choices[configured])+'</b></div>'+
    '<div class="row"><span>Letzter Messserver</span><b>'+this.esc(this.val("speedtest_server"))+'</b></div>'+
    (canRun?'<div class="row"><label for="speedtest-server">Server für diese Messung</label><select id="speedtest-server" '+(this._speedtestBusy||entity.state==="running"?'disabled':'')+'>'+serverOptions+'</select></div>':'')+
    '<div class="row"><span>Standardprofil</span><b>'+this.esc(profiles[configuredProfile])+'</b></div>'+
    (canRun?'<div class="row"><label for="speedtest-profile">Profil für diese Messung</label><select id="speedtest-profile" '+(this._speedtestBusy||entity.state==="running"?'disabled':'')+'>'+profileOptions+'</select></div>':'')+
    '<div class="row"><span>Automatische Messung</span><b>'+(!entity?"—":a.auto===true?"Alle "+this.esc(number(a.interval_hours,"h")):"Deaktiviert")+'</b></div>'+
    '<div class="row"><span>Letzte erfolgreiche Messung</span><b>'+this.esc(date(this.entity("speedtest_measured_at")?.state))+'</b></div>'+
    (canRun?'<button type="button" class="speedtest-start" '+(this._speedtestBusy||entity.state==="running"?'disabled':'')+'>'+(this._speedtestBusy||entity.state==="running"?"Messung läuft …":"Speedtest starten")+'</button>':'')+
    (this._speedtestFeedback?'<p role="status" class="monitor-note">'+this.esc(this._speedtestFeedback)+'</p>':'')+
    '<p class="monitor-note">Misst vom Home-Assistant-Host über HTTPS. Standard: bis 97 MB; Gigabit: vier parallele Verbindungen, bis 900 MB je Test, zuzüglich Proben und Protokoll-Overhead. Dauer ist ein Zielwert je Richtung; Datenlimit oder langsame Übertragung können die Dauer verändern. Messserver sehen die öffentliche IP-Adresse. Zeitplan, Standardprofil und Server in den Integrationsoptionen einstellen.</p>')+
   this.section("Letzte erfolgreiche Messwerte","chart",'<div class="speedtest-grid">'+cards+'</div>'+this.row("speedtest_download_pct")+this.row("speedtest_upload_pct")+
    '<p class="monitor-note">Vergleich zur von der FRITZ!Box gemeldeten maximalen Internet-Bandbreite zum Messzeitpunkt. HTTP-Latenz ist kein ICMP-Ping. Auch parallele Messungen können durch Messserver, Home-Assistant-Host, WLAN und Netzlast begrenzt sein. Kein Nachweis der vertraglichen Tarifleistung.</p>')+
   this.section("Langzeitstatistik","chart",'<div class="speedtest-grid">'+stats+'</div><p class="monitor-note">Erfolgreiche gespeicherte Messungen aller Profile und Server zum Auswertungszeitpunkt '+this.esc(date(a.statistics?.as_of))+' (max. 1.500 Tests / 365 Tage). Keine Hochrechnung fehlender Tests.</p>'+
    '<div class="row"><span>Bewertung der letzten drei erfolgreichen Tests</span><b>'+this.esc(this.val("speedtest_performance_status"))+'</b></div><p class="monitor-note">Hinweis bei drei vergleichbaren Ergebnissen unter 80 % der gemeldeten Bandbreite in derselben Richtung. Nicht die vertragliche Tarifgeschwindigkeit; kein automatischer Störungsversand.</p>')+
   this.section("Messverlauf (letzte 20 Tests)","chart",rows||'<p class="empty">Noch keine erfolgreiche Messung.</p>')+'</div>';
 }
 async runSpeedtest(){
  if(this._speedtestBusy||this._hass?.user?.is_admin!==true||!this._panel?.config?.entry_id||this.entity("speedtest_status")?.state==="running")return;
  this._speedtestBusy=true;this._speedtestFeedback="";this.render();
  try{
   const data={entry_id:this._panel.config.entry_id};
   const available=this.entity("speedtest_status")?.attributes?.server_choices||{};
   if(this._speedtestSelection==="auto"||this._speedtestSelection==="cloudflare"||Object.hasOwn(available,this._speedtestSelection))data.server_mode=this._speedtestSelection;
   if(["standard","gigabit_3","gigabit_5","gigabit_10"].includes(this._speedtestProfile))data.profile=this._speedtestProfile;
   await this._hass.callService("fritzbox_gpon","run_speedtest",data);
  }catch(e){this._speedtestFeedback="Messung nicht abgeschlossen. Bei einem kürzlich gestarteten Test bitte fünf Minuten warten.";}
  finally{this._speedtestBusy=false;this.render();}
 }
 monthlyReportContext(){
  return JSON.stringify([this.historyContext(),this._hass?.user?.is_admin===true]);
 }
 monthlyReports(force=false){
  if(this._hass?.user?.is_admin!==true||typeof this._hass?.callWS!=="function"||!this._panel?.config?.entry_id){
   this._monthlyCache=null;return null;
  }
  const context=this.monthlyReportContext(),now=Date.now();
  if(this._monthlyCache?.context!==context){this._monthlyCache=null;this._monthlySelection=null;}
  const old=this._monthlyCache;
  if(old&&(old.pending||(!force&&now-old.requested<60000)))return old;
  const item={context,requested:now,pending:true,data:old?.data||null};
  this._monthlyCache=item;
  const hass=this._hass,entry=this._panel.config.entry_id;
  Promise.resolve().then(()=>hass.callWS({type:"fritzbox_gpon/monthly_reports",entry_id:entry})).then(data=>{
   const valid=r=>r&&/^\d{4}-\d{2}$/.test(r.month)&&r.timezone==="UTC"&&r.metrics&&r.speedtest?.metrics;
   if(!data||!valid(data.current)||!Array.isArray(data.archive)||data.archive.length>12||!data.archive.every(valid))throw Error("Invalid report");
   if(this.monthlyReportContext()!==context||this._monthlyCache!==item)return;
   item.data=data;item.pending=false;item.error=false;this.render();
  }).catch(()=>{
   if(this.monthlyReportContext()!==context||this._monthlyCache!==item)return;
   item.pending=false;item.error=true;item.data=null;this.render();
  });
  return item;
 }
 selectedMonthlyReport(){
  const item=this._monthlyCache;
  if(this._hass?.user?.is_admin!==true||item?.context!==this.monthlyReportContext()||!item?.data||item.error)return null;
  const reports=[item.data.current,...item.data.archive];
  return reports.find(r=>r.month===this._monthlySelection)||item.data.archive[0]||item.data.current;
 }
 monthlyReportOverview(){
  if(this._hass?.user?.is_admin!==true)return this.section("Monatsberichte","chart",'<p class="monitor-note">Monatsberichte sind Administratoren vorbehalten.</p>');
  const item=this.monthlyReports();
  if(!item||item.error)return this.section("Monatsberichte","chart",'<p role="status">Monatsberichte nicht verfügbar.</p><button type="button" class="monthly-refresh history-open">Erneut laden</button>');
  const report=this.selectedMonthlyReport();
  if(!report)return this.section("Monatsberichte","chart",'<p role="status">Monatsberichte werden geladen …</p>');
  const fmt=(v,u="")=>typeof v==="number"&&Number.isFinite(v)?new Intl.NumberFormat("de-DE",{maximumFractionDigits:2}).format(v)+(u?" "+u:""):"—";
  const monthLabel=r=>r.month+(r.complete_month?"":" · Vorschau");
  const options=[item.data.current,...item.data.archive].map(r=>'<option value="'+this.esc(r.month)+'" '+(report.month===r.month?"selected":"")+'>'+this.esc(monthLabel(r))+'</option>').join("");
  const table=(labels,values)=>{
   const rows=labels.map(([key,label])=>{
    const v=values?.[key];
    return '<tr><th scope="row">'+this.esc(label)+'</th><td>'+this.esc(fmt(v?.mean,v?.unit))+'</td><td>'+this.esc(fmt(v?.min,v?.unit))+'</td><td>'+this.esc(fmt(v?.max,v?.unit))+'</td><td>'+this.esc(fmt(v?.days))+' / '+this.esc(fmt(report.calendar_days))+'</td><td>'+this.esc(fmt(v?.count))+'</td></tr>';
   }).join("");
   return '<div class="monthly-table-wrap"><table class="monthly-table"><thead><tr><th>Messgröße</th><th>Mittel</th><th>Minimum</th><th>Maximum</th><th>Messtage</th><th>Messwerte</th></tr></thead><tbody>'+rows+'</tbody></table></div>';
  };
  const observations=Object.values(report.metrics||{}).some(v=>v?.count>0)||report.speedtest?.count>0;
  const date=typeof report.generated_at==="string"&&Number.isFinite(Date.parse(report.generated_at))?new Date(report.generated_at).toLocaleString("de-DE",{timeZone:"UTC"})+" UTC":"—";
  return '<div class="internet-view">'+
   this.section("Monatsberichte","chart",'<div class="row"><label for="monthly-month">Kalendermonat (UTC)</label><select id="monthly-month">'+options+'</select></div>'+
    '<div class="row"><span>Berichtsstatus</span><b>'+(report.complete_month?"Archiviert · Monat beendet":"Laufender Monat · Vorschau")+'</b></div>'+
    '<div class="row"><span>Erstellt / ausgewertet</span><b>'+this.esc(date)+'</b></div>'+
    (!observations?'<p role="status" class="monitor-note">Noch keine Messwerte in diesem Zeitraum.</p>':'')+
    '<div class="monthly-actions"><button type="button" class="monthly-refresh history-open">Aktualisieren</button><button type="button" class="monthly-json diagnosis-download">JSON herunterladen</button><button type="button" class="monthly-csv diagnosis-download">CSV herunterladen</button></div>'+
    '<p class="monitor-note">Abgeschlossene Monate werden automatisch lokal archiviert (bis zu 12 Monate). Keine neuen Routerabfragen oder Speedtests, kein Versand. Fehlende Messwerte werden nicht ergänzt.</p>')+
   this.section("Glasfaser und Internetqualität","activity",table(MONTHLY_METRICS,report.metrics)+
    '<p class="monitor-note">Messtage: Tage mit mindestens einer Beobachtung / Kalendertage. Mittelwerte sind Mittel beobachteter Messwerte, keine zeitgewichteten Werte. Der Aktiv-Anteil ist keine Uptime. Optische Reserven und ICMP-Werte können nach Quellen- bzw. Zielwechsel eine verkürzte Messreihe enthalten.</p>')+
   this.section("Speedtest","chart",'<div class="row"><span>Gespeicherte erfolgreiche Tests</span><b>'+this.esc(fmt(report.speedtest?.count))+'</b></div>'+table(MONTHLY_SPEED,report.speedtest?.metrics)+
    '<p class="monitor-note">Alle gespeicherten Profile und Server zusammen. Bandbreitenanteile beziehen sich auf die gemeldete Internet-Bandbreite, nicht den Tarifvertrag.</p>')+'</div>';
 }
 monthlyCSV(report){
  // Static labels and finite numeric values; never export arbitrary text or server identifiers.
  const quoted=value=>'"'+String(value).replaceAll('"','""')+'"';
  const num=value=>typeof value==="number"&&Number.isFinite(value)?String(value).replace(".",","):"";
  const lines=[["Monat UTC","Messgröße","Einheit","Mittel","Minimum","Maximum","Messtage","Kalendertage","Messwerte"]];
  const append=(labels,values)=>{for(const [key,label] of labels){
   const v=values?.[key]||{};
   const units={"fiber_active_sample":"%","health_index":"Punkte","rx_power":"dBm","tx_power":"dBm","rx_signal_margin":"dB","tx_signal_margin":"dB","sfp_temperature":"°C","connection_rate_down":"Gbit/s","connection_rate_up":"Gbit/s","internet_bandwidth_download":"Mbit/s","internet_bandwidth_upload":"Mbit/s","internet_ping":"ms","internet_jitter":"ms","internet_packet_loss":"%","download":"Mbit/s","upload":"Mbit/s","latency":"ms","jitter":"ms","download_pct":"%","upload_pct":"%"};
   lines.push([report.month,label,units[key],num(v.mean),num(v.min),num(v.max),num(v.days),num(report.calendar_days),num(v.count)]);
  }};
  append(MONTHLY_METRICS,report.metrics);append(MONTHLY_SPEED,report.speedtest?.metrics);
  return lines.map(row=>row.map(quoted).join(";")).join("\r\n")+"\r\n";
 }
 downloadMonthly(format){
  const report=this.selectedMonthlyReport();
  if(!report||!/^\d{4}-\d{2}$/.test(report.month))return;
  const filename="fritzbox-gpon-monatsbericht-"+report.month+(report.complete_month?"":"-vorschau");
  if(format==="json"){this.downloadDiagnosis(report,filename+".json");return;}
  if(format!=="csv")return;
  const url=URL.createObjectURL(new Blob(["\ufeff",this.monthlyCSV(report)],{type:"text/csv;charset=utf-8"}));
  const link=document.createElement("a");link.href=url;link.download=filename+".csv";
  document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
 }
 diagnosisOverview(){
  const report=this.diagnosisReport(),[label,style]=DIAGNOSIS_STATES[report.diagnosis];
  const names={fiber:"Glasfaser-Internet",optical:"Optische Signalqualität",icmp:"ICMP-Prüfziel"};
  const evidence=Object.entries(report.evidence).map(([key,state])=>'<div class="row"><span>'+names[key]+'</span><b>'+this.esc(state)+'</b></div>').join("");
  const warnings=[["diagnosis_high_ping","Ping ab 50 ms"],["diagnosis_high_jitter","Jitter ab 15 ms"],["diagnosis_packet_loss","Paketverlust über 0 %"]].map(([key,name])=>{
   const state=this.entity(key)?.state;
   return '<div class="monitor-row"><span>'+name+'</span><b class="'+(state==="on"?"monitor-warn":state==="off"?"monitor-good":"monitor-neutral")+'">'+(state==="on"?"Warnung":state==="off"?"Unauffällig":"Nicht verfügbar")+'</b></div>';
  }).join("");
  const fmt=(n,unit)=>typeof n==="number"?new Intl.NumberFormat("de-DE",{maximumFractionDigits:2}).format(n)+(unit?" "+unit:""):"—";
  const cards=DIAGNOSIS_WINDOWS.map(([key,title])=>{
   const metrics=report.statistics[key];
   return '<div class="stat-card"><h3>'+title+'</h3><small>'+fmt(metrics.rounds,"Messrunden")+'</small>'+
   DIAGNOSIS_METRICS.map(([field,name,unit])=>'<div class="row"><span>'+name+'</span><b>'+fmt(metrics[field],unit)+'</b></div>').join("")+'</div>';
  }).join("");
  const events=report.events.slice().reverse().map(e=>'<div class="connection-event"><span class="event-dot"></span><div><b>'+names[e.kind]+': '+this.esc(e.after)+'</b><small>'+this.esc(new Date(e.time*1000).toLocaleString("de-DE"))+' · vorher '+this.esc(e.before)+'</small></div></div>').join("");
  return '<div class="internet-view">'+this.healthPanel()+this.section("Verbindungsdiagnose","activity",'<div class="monitor-row"><span>Diagnose</span><strong class="'+style+'">'+this.esc(label)+'</strong></div>'+evidence+
   '<p class="monitor-note">Bewertung aus FRITZ!Box-Status, optischen Grenzwerten und ICMP-Proben. Ein nicht erreichbares Prüfziel beweist keinen Internetausfall; fehlende Werte führen nicht zu einer Entwarnung.</p>')+
   this.section("Optischer Langzeittrend","chart",this.trendPanel())+this.section("Qualitätswarnungen","alert",warnings)+
   this.section("ICMP-Statistik","chart",'<div class="diagnosis-grid">'+cards+'</div><p class="monitor-note">Nur erfasste Messrunden, stündlich gruppiert (Zeitfenster können bis zu eine Stunde abweichen). Zeit ohne Antwort ist die geschätzte Spanne zwischen aufeinanderfolgenden Proben ohne Antwort; Messlücken werden nicht gezählt. Keine garantierte Internet-Verfügbarkeit.</p>')+
   this.section("Diagnose-Ereignisse","network",events||'<p class="monitor-note">Noch keine Statusänderungen erfasst.</p>')+
   this.section("Störungsmeldung","alert",this.faultReportPanel())+
   this.section("Diagnose-Export","download",'<button type="button" class="diagnosis-download">Bereinigte Diagnose herunterladen</button><p class="monitor-note">JSON mit Status, Messstatistik und Statuswechseln. Keine IP-Adressen, Zugangsdaten, Geräte-IDs oder Rohprotokolle.</p>')+'</div>';
 }
 detail(tab){const groups={optics:["rx_power","tx_power","rx_power_min","rx_power_max","tx_power_min","tx_power_max","sfp_temperature","sfp_voltage","sfp_tx_bias_current","sfp_connector","sfp_connection_status"],gpon:["fiber_mode","fiber_internet_status","fiber_line_state","fiber_connection_uptime","modem_software_version","best_train_state","module_manufacturer","module_type","module_serial_number","gpon_serial","onu_id","pon_id","ploam_status","equalization_delay","uni_type","tx_wavelength","rx_wavelength","gem_port_count","gem_ports_upstream","gem_ports_downstream","fec_upstream","fec_downstream","pon_encryption_upstream","pon_encryption_downstream","minutes_in_showtime"],stats:["traffic_download_bps","traffic_upload_bps","bytes_received","bytes_sent","packets_received","packets_sent","packet_errors_received","packet_errors_sent","packets_multicast","omci_packets_upstream","omci_packets_downstream","multicast_packets_upstream","multicast_packets_downstream","unicast_packets_upstream","unicast_packets_downstream","resyncs"]};const title={optics:"Optische Signalwerte",gpon:"GPON / SFP Informationen",stats:"Statistik"}[tab];return (tab==="optics"?this.section("Optische Signalüberwachung","activity",this.opticalDiagnosticsPanel())+this.section("Optischer Langzeittrend","chart",this.trendPanel())+this.tile("sfp_temperature","blue"):"")+this.section(title,tab==="optics"?"activity":tab==="gpon"?"cpu":"chart",(groups[tab]||[]).map(k=>this.row(k)).join("")||'<p class="empty">Keine passenden Sensoren verfügbar.</p>')+(tab==="stats"?this.section("Erweiterte Statistiken · letzte 24 Stunden","chart",this.metricStatistics())+this.section("Intelligente Überwachung","activity",this.monitoringPanel()):"");}
 render(){
 if(!this._hass||!this.shadowRoot)return;
 const ids=Object.values(this._panel?.config?.entities||{}),found=ids.filter(id=>this._hass.states[id]&&!["unknown","unavailable"].includes(this._hass.states[id].state)).length;
 // Keep the navigation mounted: hass updates can arrive while a user is swiping it.
 if(!this.shadowRoot.querySelector(".shell")){
 const tabs=[["overview","Übersicht","network"],["internet","Internet","network"],["fiber","Glasfaser","fiber"],["optics","Optik","activity"],["gpon","GPON","cpu"],["stats","Statistik","chart"],["diagnosis","Diagnose","alert"],["speedtest","Speedtest","activity"],["reports","Berichte","chart"]];
 this.shadowRoot.innerHTML='<style>'+
 '.fiber-hero{background:linear-gradient(180deg,#fff 0%,#f4f6f1 76%,#e9e9e5 100%);border:1px solid #dfe7f0;border-radius:16px;padding:22px;margin:20px 0 14px;overflow:hidden}.fiber-flow{display:grid;grid-template-columns:190px minmax(100px,1fr) 190px;align-items:center;gap:18px;min-height:180px}.fiber-endpoint{text-align:center;display:grid;justify-items:center;gap:6px;color:#34465c}.fiber-endpoint small{color:#718096}.fiber-house,.fiber-rack{width:125px;height:112px;display:grid;place-items:center}.fiber-house svg,.fiber-rack svg{width:100%;height:100%;fill:none;stroke:#8b969b;stroke-width:2}.fiber-house svg rect{fill:#fff}.fiber-rack svg rect{fill:#f4f6f7}.fiber-cable{position:relative;display:grid;gap:14px;justify-items:center}.fiber-rates{display:flex;justify-content:center;gap:24px;flex-wrap:wrap;color:#34465c;font-size:14px}.fiber-rate{display:grid;gap:5px;min-width:0}.fiber-rate strong{font-size:23px;white-space:nowrap}.fiber-rate.rx strong{color:#0877d9}.fiber-rate.tx strong{color:#0b9e75}.fiber-line{height:20px;width:100%;display:flex;align-items:center;position:relative}.fiber-line:before{content:"";height:5px;width:100%;border-radius:8px;background:#86c443;box-shadow:0 0 0 5px #86c44325}.fiber-line i{position:absolute;left:0;width:18px;height:18px;border-radius:50%;background:#fff;border:4px solid #86c443;box-shadow:0 0 0 4px #86c44325}.fiber-status,.fiber-connection-state{display:flex;align-items:center;gap:8px;color:inherit;font-weight:650;font-size:13px}.fiber-status.active,.fiber-connection-state.active{color:#16834b}.fiber-status.inactive,.fiber-connection-state.inactive{color:#c24141}.fiber-status i,.fiber-connection-state i{width:8px;height:8px;border-radius:50%;background:#8892a0}.fiber-status.active i,.fiber-connection-state.active i{background:#22a447}.fiber-status.inactive i,.fiber-connection-state.inactive i{background:#c24141}.fiber-rate-cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:14px 0}.fiber-rate-cards>.fiber-rate{background:#fff;border:1px solid #dfe7f0;border-radius:14px;padding:16px;box-shadow:0 3px 12px #253c5510}.fiber-rate-cards>.fiber-rate span{font-size:13px;color:#68788e}.fiber-detail-grid{display:grid;grid-template-columns:1fr 1.5fr;gap:14px}.fiber-detail-grid .card{min-width:0}.fiber-info-row{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;padding:12px 2px;border-bottom:1px solid #e8edf3;font-size:14px}.fiber-info-row span{color:#68788e}.fiber-info-row b{text-align:right;overflow-wrap:anywhere}.fiber-connection-state{margin:0 0 10px}.fiber-direction{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:16px;padding-top:16px;border-top:1px solid #e8edf3}.fiber-direction>div{display:grid;gap:10px;font-size:13px}.fiber-direction span{color:#68788e}@media(prefers-color-scheme:dark){.fiber-hero{background:linear-gradient(180deg,#1b2733 0%,#17232e 76%,#202a31 100%);border-color:#344454}.fiber-endpoint{color:#e5edf5}.fiber-endpoint small,.fiber-info-row span,.fiber-direction span,.fiber-rate-cards>.fiber-rate span{color:#a8b8c9}.fiber-house svg,.fiber-rack svg{stroke:#a8b8c9}.fiber-house svg rect,.fiber-rack svg rect{fill:#263541}.fiber-rates{color:#e5edf5}.fiber-rate-cards>.fiber-rate{background:#1b2733;border-color:#344454}.fiber-info-row,.fiber-direction{border-color:#344454}}@media(max-width:850px){.fiber-flow{grid-template-columns:1fr;gap:14px}.fiber-cable{width:100%;order:2}.fiber-endpoint:last-child{order:3}.fiber-line{max-width:90%}.fiber-rate-cards{grid-template-columns:repeat(2,minmax(0,1fr))}.fiber-detail-grid{grid-template-columns:1fr}}@media(max-width:520px){.fiber-direction{grid-template-columns:1fr}.fiber-rate strong{font-size:19px}.fiber-rate-cards>.fiber-rate{padding:12px}}:host{display:block;min-height:100%;background:#f3f6fa;color:#17263a;font-family:Roboto,"Segoe UI",sans-serif}*{box-sizing:border-box}.menu-toggle{display:none;border:0;background:transparent;color:inherit;padding:8px;border-radius:10px;cursor:pointer;flex:none}.menu-toggle svg{width:24px;height:24px;margin:0}.shell{max-width:1700px;margin:auto;padding:22px 28px 36px}.top{display:flex;align-items:center;gap:15px;padding:4px 4px 20px;border-bottom:1px solid #dce5ef}.brand{width:55px;height:55px;border-radius:16px;background:linear-gradient(145deg,#22b7aa,#087d8d);display:grid;place-items:center;color:white}.brand svg{width:30px;height:30px;fill:none;stroke:currentColor;stroke-width:1.8}.name{font-size:24px;font-weight:750}.model{color:#66758a;font-size:13px;margin-top:3px}.status{margin-left:10px;color:#16733c;font-weight:650}.status:before{content:"";display:inline-block;width:9px;height:9px;border-radius:50%;background:#22a447;margin-right:8px}.status.waiting{color:#a16b12}.status.waiting:before{background:#e4a126}.count{margin-left:auto;color:#68778a;font-size:13px}.refresh{border:0;background:#e8eef5;border-radius:10px;padding:10px;cursor:pointer;color:#34465c}.refresh svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2}nav{display:flex;gap:8px;padding:12px 0 18px;border-bottom:1px solid #dce5ef;overflow-x:auto;overflow-y:hidden}nav button{flex:none;border:0;background:transparent;color:#536176;padding:12px 18px;border-radius:12px;font-size:15px;font-weight:650;cursor:pointer;white-space:nowrap}nav button.active{background:#e2f1ff;color:#0875cc;box-shadow:inset 0 -3px #0875cc}svg{width:20px;height:20px;vertical-align:middle;fill:none;stroke:currentColor;stroke-width:2;margin-right:8px}.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:20px 0}.metric,.card{background:white;border:1px solid #dfe7f0;border-radius:19px;box-shadow:0 3px 12px #253c5510}.metric{min-height:105px;padding:17px;display:flex;align-items:center;gap:13px;position:relative;overflow:hidden}.metric{width:100%;text-align:left;color:inherit;font:inherit;cursor:pointer;transition:transform .15s,box-shadow .15s}.metric:hover{transform:translateY(-2px);box-shadow:0 7px 20px #253c5520}.metric:focus-visible{outline:3px solid #168be0;outline-offset:3px}.metric em{display:block;font-size:11px;font-style:normal;color:#718096;margin-top:4px}.mi{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:#e4f4ff;color:#0877d9;flex:none}.mi svg{width:24px;height:24px}.green .mi{background:#e1faf2;color:#0b9e75}.metric small{display:block;color:#58677b;font-size:13px;margin-bottom:7px}.metric strong{font-size:23px;white-space:nowrap}.spark{position:absolute;width:35%;height:28px;right:0;bottom:0;border-bottom:3px solid #0877d9;border-radius:70% 0 0 0;opacity:.5}.green .spark{border-color:#10b981}.grid{display:grid;grid-template-columns:1.5fr 1fr;gap:14px;margin-bottom:14px}.grid.two{grid-template-columns:1fr 1fr}.card{padding:20px;min-width:0}h2{font-size:19px;margin:0 0 16px;font-weight:720}h2 svg{color:#53677f}.chart-toolbar{display:flex;align-items:center;justify-content:flex-end;gap:10px;margin:-4px 0 12px;color:#68788e;font-size:13px}.chart-toolbar select{max-width:100%;border:1px solid #d5dee8;border-radius:9px;padding:8px 30px 8px 11px;background:#fff;color:#26384d;font:inherit;cursor:pointer}.chart-toolbar select:focus{outline:2px solid #168be0;outline-offset:2px}.chart-layout{display:flex;align-items:stretch;gap:8px;min-width:0}.y-axis{width:48px;flex:none;height:170px;display:flex;flex-direction:column;justify-content:space-between;text-align:right;color:#68788e;font-size:12px;line-height:1;white-space:nowrap;padding:1px 0}.chart{width:100%;height:auto;display:block}.chart text,.metric-chart text{font-family:Roboto,"Segoe UI",sans-serif;font-size:12px;font-weight:400;fill:#68788e;stroke:none;paint-order:normal}.chart line{stroke:#e8edf3;stroke-width:1}.chart .series-line{stroke-width:3;stroke-linecap:round;stroke-linejoin:round}.empty{height:150px;display:grid;place-items:center;color:#8794a5;font-size:14px}.utilization-heading{font-size:14px;font-weight:700;margin:8px 0 2px;color:#536176}.legend{display:flex;gap:20px;color:#617086;font-size:12px;margin-top:8px}.legend span{display:flex;align-items:center;gap:7px}.legend i{width:9px;height:9px;border-radius:50%;display:inline-block}.legend-blue{background:#0877d9}.legend-green{background:#10b981}.row{display:flex;justify-content:space-between;gap:12px;padding:10px 2px;border-bottom:1px solid #edf1f5;font-size:13px}.row:last-child{border:0}.row span{color:#5d6c80}.row b{text-align:right;overflow-wrap:anywhere}.two{display:grid;grid-template-columns:1fr 1fr;gap:0 16px}.stats{display:grid;grid-template-columns:repeat(6,1fr);gap:10px}.stat{padding:8px;border-right:1px solid #e6ecf2;display:grid;gap:8px;min-width:0}.stat small{font-size:12px;color:#637187}.stat b{font-size:17px;overflow-wrap:anywhere}.detail{margin-top:20px}.modal-backdrop{position:fixed;inset:0;z-index:1000;background:#101b2bcc;display:grid;place-items:center;padding:20px}.history-modal{width:min(900px,100%);max-height:90vh;overflow:auto;background:white;color:#17263a;border:1px solid #dfe7f0;border-radius:20px;padding:22px;box-shadow:0 20px 70px #0005}.history-modal header{display:flex;justify-content:space-between;align-items:flex-start;gap:15px;margin-bottom:18px}.history-modal h2{margin:0 0 5px}.history-modal p,.history-meta{color:#718096;font-size:13px}.history-modal p{margin:0}.modal-close{border:0;background:#edf2f7;border-radius:50%;width:36px;height:36px;font-size:25px;line-height:1;cursor:pointer;color:inherit}.metric-chart{width:100%;height:auto;min-height:180px;display:block}.history-open{font:inherit;color:inherit;background:transparent;border:1px solid currentColor;border-radius:8px;padding:8px 12px;margin:12px 0;cursor:pointer}.metric-chart text{fill:currentColor;stroke:none;font-family:Roboto,"Segoe UI",sans-serif;font-weight:400;font-size:12px}.metric-chart line{stroke:currentColor;stroke-width:1;opacity:.14}.connection-monitor{display:grid;gap:10px}.connection-status{display:flex;align-items:center;gap:9px;color:#16834b}.status-pulse,.event-dot{width:9px;height:9px;border-radius:50%;background:#16a36a;display:inline-block;flex:0 0 auto}.connection-last{font-size:13px;color:#68788e}.connection-events{display:grid;gap:0}.connection-event{display:flex;align-items:flex-start;gap:10px;padding:10px 0;border-bottom:1px solid #edf1f5}.connection-event small{display:block;color:#718096;font-size:12px;margin-top:3px}.event-dot{margin-top:5px;background:#0877d9}@media(prefers-color-scheme:dark){.connection-last,.connection-event small{color:#a8b8c9}.connection-event{border-color:#344454}}.stats-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.stat-card{background:#f7f9fc;border:1px solid #e4eaf1;border-radius:12px;padding:13px;display:grid;gap:7px;min-width:0}.stat-card small,.stat-card span{color:#68788e;font-size:12px}.stat-card strong{font-size:20px;overflow-wrap:anywhere}.monitor-box{display:grid;gap:0}.monitor-heading{font-weight:700;margin-bottom:8px}.monitor-row{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:11px 2px;border-bottom:1px solid #edf1f5;font-size:13px}.monitor-row small{color:#718096}.monitor-good{color:#16834b}.monitor-warn{color:#b7791f}.monitor-bad{color:#c53030}.monitor-neutral{color:#718096}.monitor-note{font-size:12px;color:#718096;margin:12px 0 0}@media(max-width:1000px){.stats-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(prefers-color-scheme:dark){.stat-card{background:#17232e;border-color:#344454}.stat-card small,.stat-card span,.monitor-note,.monitor-row small{color:#a8b8c9}.monitor-row{border-color:#344454}}.history-meta{margin-top:8px}.history-modal .empty{min-height:180px;text-align:center;padding:20px}@media(prefers-color-scheme:dark){.history-modal{background:#1b2733;color:#e5edf5;border-color:#344454}.history-modal p,.history-meta{color:#a8b8c9}.modal-close{background:#293847;color:#e5edf5}}@media(max-width:1000px){.metrics{grid-template-columns:repeat(2,1fr)}.grid,.grid.two{grid-template-columns:1fr}.stats{grid-template-columns:repeat(3,1fr)}}@media(max-width:600px){.menu-toggle{display:grid;place-items:center}.shell{padding:12px}.name{font-size:18px}.brand{width:42px;height:42px}.count{display:none}.status{margin-left:auto;font-size:12px}.metric{padding:11px;gap:8px;min-height:85px}.mi{width:34px;height:34px}.metric strong{font-size:17px}.metric small{font-size:11px}.card{padding:15px}h2{font-size:16px}.stats{grid-template-columns:repeat(2,1fr)}}@media(prefers-color-scheme:dark){.chart-toolbar{color:#a8b8c9}.chart-toolbar select{background:#1b2733;color:#e5edf5;border-color:#46596c}:host{background:#101820;color:#e5edf5}.metric,.card{background:#1b2733;border-color:#344454;box-shadow:0 3px 14px #0005}.model,.count,.metric small,.row span,.optics small,.traffic small,.legend,.y-axis{color:#a8b8c9}.top,nav{border-color:#344454}.refresh{background:#293847;color:#e5edf5}nav button{color:#b6c4d2}nav button.active{background:#123b59;color:#65baff;box-shadow:inset 0 -3px #168be0}.mi{background:#153a55;color:#69bdff}.green .mi{background:#123e36;color:#52d6ae}.metric .spark{opacity:.9}.row{border-color:#344454}.two-col .data-row:nth-child(odd){border-color:#344454}.optics>div+div{border-color:#344454}.traffic>div{border-color:#344454}.status{color:#70d69a!important}.status:before{background:#35c779}.chart-layout .chart line{stroke:#344454!important}.empty{color:#9aabba}.brand{box-shadow:0 6px 16px #0005}}'+
 '.optical-diagnostics-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-top:12px}.optical-diagnostic{gap:7px}.diagnostic-heading,.diagnostic-row{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:13px}.diagnostic-heading b:last-child,.diagnostic-row b{text-align:right;overflow-wrap:anywhere}@media(prefers-color-scheme:dark){.optical-diagnostic .monitor-good{color:#70d69a}.optical-diagnostic .monitor-warn{color:#f3be66}.optical-diagnostic .monitor-bad{color:#ff9797}}@media(max-width:520px){.optical-diagnostics-grid{grid-template-columns:1fr}}.usage-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.usage-card h3{margin:0 0 4px;font-size:15px}.usage-row{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:13px}.usage-row b{text-align:right;overflow-wrap:anywhere}.usage-row:last-of-type{border-top:1px solid currentColor;padding-top:8px}.usage-row:last-of-type b{font-size:17px}@media(max-width:1000px){.usage-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:520px){.usage-grid{grid-template-columns:1fr}}.internet-view{display:grid;gap:14px}.internet-view .bandwidth-summary{margin:0}.internet-view .stats-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.internet-details-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-top:12px}.internet-details-group{min-width:0}.internet-details-group h3{font-size:14px;margin:6px 0}.internet-details-group .row{align-items:flex-start;gap:8px}.internet-details-group .row b{min-width:0;overflow-wrap:anywhere;white-space:normal;text-align:right}@media(max-width:1000px){.internet-details-grid{grid-template-columns:1fr}}'+
 '.bandwidth-summary{margin:20px 0}.bandwidth-summary h2{font-size:17px;font-weight:650;margin:0 0 10px}.metrics.internet-metrics{grid-template-columns:repeat(2,minmax(0,1fr));margin:0}.internet-metrics .metric strong{white-space:normal}@media(max-width:520px){.metrics.internet-metrics,.internet-view .stats-grid{grid-template-columns:1fr}}'+
 '.entities-link{align-items:center;justify-content:center;gap:6px;flex:none;padding:10px 12px;border-radius:10px;background:#e8eef5;color:#34465c;text-decoration:none;font-size:13px;font-weight:650;white-space:nowrap;min-height:40px}.entities-link:not([hidden]){display:inline-flex}.entities-link svg{margin:0;width:20px;height:20px}.entities-link:hover{background:#dce9f5}.entities-link:focus-visible{outline:2px solid #168be0;outline-offset:3px}@media(prefers-color-scheme:dark){.entities-link{background:#293847;color:#e5edf5}.entities-link:hover{background:#344454}}@media(max-width:760px){.top{flex-wrap:wrap;gap:9px}.top .count{margin-left:0}.entities-link{margin-left:auto}}'+
 '.diagnosis-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.diagnosis-grid h3{margin:0;font-size:15px}.diagnosis-download{background:#0877d9;color:#fff;border:0;border-radius:10px;padding:12px 16px;font:inherit;font-weight:650;cursor:pointer}.diagnosis-download:focus-visible{outline:2px solid #168be0;outline-offset:3px}@media(max-width:950px){.diagnosis-grid{grid-template-columns:1fr}}'+
 '@media(max-width:760px){.card .two{grid-template-columns:minmax(0,1fr)}.row,.fiber-info-row{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);align-items:baseline;gap:8px}.row span,.fiber-info-row span{min-width:0;overflow-wrap:break-word}.row b,.fiber-info-row b{min-width:0;word-break:normal;overflow-wrap:break-word;white-space:normal}}'+
 '.monthly-table-wrap{overflow-x:auto}.monthly-table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}.monthly-table th,.monthly-table td{padding:10px 8px;text-align:right;border-bottom:1px solid var(--divider-color,#d7e0e8);white-space:nowrap}.monthly-table th:first-child{text-align:left;white-space:normal;min-width:145px}.monthly-table thead th{font-weight:650}.monthly-actions{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:12px}.monthly-actions .history-open{margin:0}'+
 '.speedtest-history-row b{overflow-wrap:anywhere}#speedtest-server,#speedtest-profile,#monthly-month{max-width:60%;min-width:0;padding:8px;color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color,#d7e0e8);border-radius:8px}.speedtest-live{display:grid;grid-template-columns:1fr auto;gap:8px;padding:12px 0}.speedtest-live progress{grid-column:1/-1;width:100%;accent-color:var(--primary-color,#0877d9)}.speedtest-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.speedtest-grid .row{gap:8px}.speedtest-grid .row b{white-space:normal;overflow-wrap:anywhere;text-align:right}.speedtest-start{background:#0877d9;color:#fff;border:0;border-radius:10px;padding:12px 16px;font:inherit;font-weight:650;cursor:pointer}.speedtest-start:disabled{opacity:.55;cursor:default}.speedtest-start:focus-visible{outline:2px solid #168be0;outline-offset:3px}.speedtest-history-row{display:grid;grid-template-columns:1.4fr repeat(4,minmax(0,1fr));gap:8px;padding:12px 0;border-bottom:1px solid var(--divider-color,#d7e0e8);font-size:13px;overflow-wrap:anywhere}@media(max-width:660px){.speedtest-grid{grid-template-columns:1fr}.speedtest-history-row{grid-template-columns:repeat(2,minmax(0,1fr))}.speedtest-history-row b{grid-column:1/-1}}'+
 '.health-layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr);gap:20px;align-items:start}.health-summary{padding:10px 0}.health-score{font-size:clamp(34px,5vw,56px);font-weight:750;line-height:1.2;font-variant-numeric:tabular-nums}.health-score small{font-size:15px;font-weight:500;white-space:nowrap}.health-parts{display:grid;gap:12px;min-width:0}.health-part .row{gap:10px;align-items:baseline}.health-part .row b{white-space:nowrap}.health-part small{display:block;opacity:.8;margin-top:5px;line-height:1.4;overflow-wrap:anywhere}.health-track{height:7px;border-radius:8px;background:rgba(127,127,127,.2);overflow:hidden}.health-fill{height:100%;border-radius:8px}.health-chart-grid{display:grid;grid-template-columns:32px minmax(0,1fr);grid-template-rows:auto auto;column-gap:8px;row-gap:6px;min-width:0;margin:12px 0}.health-y-axis{position:relative;font-size:12px;line-height:1;color:var(--secondary-text-color,#53677f);font-variant-numeric:tabular-nums}.health-y-axis span{position:absolute;right:0;transform:translateY(-50%)}.health-chart{width:100%;height:clamp(220px,27vw,320px);max-width:none;max-height:none;min-width:0;display:block;margin:0;fill:none;stroke:none;overflow:visible}.health-x-axis{grid-column:2;display:flex;justify-content:space-between;gap:4px;font-size:12px;color:var(--secondary-text-color,#53677f);font-variant-numeric:tabular-nums;white-space:nowrap}@media(max-width:480px){.health-chart-grid{grid-template-columns:24px minmax(0,1fr);column-gap:6px}.health-x-axis{font-size:10px}.health-chart{height:220px}}@media(max-width:710px){.health-layout{grid-template-columns:1fr;gap:12px}}'+
 `
.dashboard-theme{display:inline-flex;align-items:center;gap:6px;flex:none;font-size:13px;font-weight:600;color:inherit;white-space:nowrap}
#dashboard-theme{font:inherit;min-height:40px;padding:7px 8px;max-width:100%;border:1px solid #c9d5df;border-radius:8px;color:#34465c;background:#fff;cursor:pointer}
#dashboard-theme:focus-visible{outline:2px solid #168be0;outline-offset:2px}
.top{flex-wrap:wrap}
@media(prefers-color-scheme:dark){#dashboard-theme{background:#293847;color:#e5edf5;border-color:#46596c}
}
@media(max-width:600px){.dashboard-theme{margin-right:auto;white-space:normal}
#dashboard-theme{min-height:36px}
}
/* Compact router-style theme: intentionally independent visual identity. */.shell[data-theme="classic"]{--compact-surface:#fff;--compact-secondary:#eef2f4;--compact-border:#b9c9d2;--compact-nav:#e4ebef;--compact-accent:#126878;--compact-heading:#294d60;--compact-active:#d2e6e9;--compact-fg:#243f4e;background:var(--compact-secondary);color:var(--compact-fg);max-width:1700px;min-height:100vh;padding:14px 18px 24px;box-sizing:border-box}
[data-theme="classic"] .top{background:#263e62;color:#f4f8fc;border:0;border-bottom:4px solid #53b0b1;padding:13px 15px;gap:12px;border-radius:4px}
[data-theme="classic"] .brand{width:42px;height:42px;border-radius:4px;background:var(--compact-accent);box-shadow:none}
[data-theme="classic"] .name{font-size:22px;color:#fff}
[data-theme="classic"] .top .model,[data-theme="classic"] .top .count{color:#d8e6f4}
[data-theme="classic"] .top .status{color:#9fe0ad!important}
[data-theme="classic"] .top .status.waiting{color:#ffdc95!important}
[data-theme="classic"] .top .brand{background:#38577b;border:1px solid #9bb9d2}
[data-theme="classic"] .refresh,[data-theme="classic"] .entities-link,[data-theme="classic"] #dashboard-theme{border-radius:4px}
[data-theme="classic"] nav{margin-top:12px;background:var(--compact-nav);border:1px solid var(--compact-border);padding:4px;gap:3px}
[data-theme="classic"] nav button{border-radius:2px;padding:10px 12px;font-size:14px;text-align:left;color:var(--compact-fg)}
[data-theme="classic"] nav button:hover{background:var(--compact-active)}
[data-theme="classic"] nav button.active{background:var(--compact-active);color:var(--compact-heading);box-shadow:inset 0 -3px var(--compact-accent)}
[data-theme="classic"] nav button:focus-visible{outline:2px solid var(--compact-accent);outline-offset:-2px}
[data-theme="classic"] .detail{min-width:0;margin-top:12px}
[data-theme="classic"] .card,[data-theme="classic"] .metric,[data-theme="classic"] .fiber-hero,[data-theme="classic"] .history-modal{border-radius:4px;box-shadow:none;border-color:var(--compact-border);background:var(--compact-surface)}
[data-theme="classic"] .card{padding:14px 16px}
[data-theme="classic"] h2{color:var(--compact-heading);font-size:16px}
[data-theme="classic"] .card h2,[data-theme="classic"] .bandwidth-summary h2{border-bottom:1px solid var(--compact-border);padding-bottom:9px}
[data-theme="classic"] .metric{min-height:78px;padding:10px 12px;gap:9px}
[data-theme="classic"] .metric:hover{transform:none;box-shadow:inset 0 0 0 1px var(--compact-accent)}
[data-theme="classic"] .mi{border-radius:4px}
[data-theme="classic"] .metric>div{min-width:0}
[data-theme="classic"] .metric strong{font-size:19px;white-space:normal;overflow-wrap:anywhere}
[data-theme="classic"] .metric small{margin-bottom:4px}
[data-theme="classic"] .metrics{grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:8px;margin:12px 0}
[data-theme="classic"] .grid,[data-theme="classic"] .stats-grid,[data-theme="classic"] .usage-grid{gap:8px}
[data-theme="classic"] .stat-card{border-radius:3px;background:var(--compact-secondary);border-color:var(--compact-border)}
[data-theme="classic"] .row{padding:7px 2px}
[data-theme="classic"] .diagnosis-download,[data-theme="classic"] .speedtest-start{border-radius:4px;background:var(--compact-accent)}
[data-theme="classic"] .health-chart{width:100%;height:clamp(220px,27vw,320px)}
[data-theme="classic"] .router-overview h1{font-size:20px;font-weight:650;margin:4px 0 12px;color:var(--compact-heading)}
[data-theme="classic"] .router-overview .fiber-hero{margin:0 0 12px;padding:14px 18px}
[data-theme="classic"] .router-overview .fiber-flow{grid-template-columns:minmax(0,1fr) minmax(0,2fr) minmax(0,1fr);gap:12px;min-height:145px}
[data-theme="classic"] .router-overview .fiber-endpoint{min-width:0;overflow-wrap:anywhere}
[data-theme="classic"] .router-overview .fiber-rates{min-width:0}
[data-theme="classic"] .router-overview .fiber-rate strong{overflow-wrap:anywhere;white-space:normal}
[data-theme="classic"] .router-overview .fiber-house,[data-theme="classic"] .router-overview .fiber-rack{max-width:100%}
[data-theme="classic"] .router-overview .fiber-line{--line-color:#8997a2;--line-halo:#8997a225}
[data-theme="classic"] .router-overview .fiber-line.active{--line-color:#218d59;--line-halo:#218d5925}
[data-theme="classic"] .router-overview .fiber-line.inactive{--line-color:#c24141;--line-halo:#c2414125}
[data-theme="classic"] .router-overview .fiber-line:before{background:var(--line-color);box-shadow:0 0 0 3px var(--line-halo)}
[data-theme="classic"] .router-overview .fiber-line i{border-color:var(--line-color);box-shadow:none;background:var(--compact-surface)}
[data-theme="classic"] .router-details{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:10px;align-items:start}
[data-theme="classic"] .router-details .card{padding:0 12px 12px;overflow:hidden}
[data-theme="classic"] .router-details h2{margin:0 -12px 5px;padding:12px;background:var(--compact-nav);border-left:4px solid var(--compact-accent);font-size:15px}
[data-theme="classic"] .router-details .fiber-info-row{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:8px;padding:7px 0;font-size:13px}
[data-theme="classic"] .router-details .fiber-info-row>*{min-width:0;overflow-wrap:anywhere;white-space:normal}
[data-theme="classic"] .router-details .fiber-direction{grid-template-columns:minmax(0,1fr);gap:10px}
[data-theme="classic"] .router-overview .fiber-rate-cards>.fiber-rate{border-radius:4px;box-shadow:none;border-color:var(--compact-border);background:var(--compact-surface)}
@media(max-width:850px){[data-theme="classic"] .router-overview .fiber-flow{grid-template-columns:minmax(0,1fr);gap:10px}
}

@media(min-width:1360px){.shell[data-theme="classic"]{display:grid;grid-template-columns:178px minmax(0,1fr);grid-template-rows:auto 1fr;gap:12px;align-items:start}
[data-theme="classic"] .top{grid-column:1/-1}
[data-theme="classic"] nav{grid-column:1;grid-row:2;flex-direction:column;margin:0;padding:5px;overflow:visible}
[data-theme="classic"] nav button.active{box-shadow:inset 3px 0 var(--compact-accent)}
[data-theme="classic"] .detail{grid-column:2;grid-row:2;margin:0}
[data-theme="classic"] .metric-modal-slot{grid-column:1/-1;height:0}
[data-theme="classic"] .grid,[data-theme="classic"] .grid.two{grid-template-columns:repeat(2,minmax(0,1fr))}
[data-theme="classic"] .grid>*{min-width:0}
}
@media(max-width:760px){.shell[data-theme="classic"]{padding:8px}
[data-theme="classic"] .card{padding:12px}
[data-theme="classic"] .top{padding:8px}
}
@media(prefers-color-scheme:dark){.shell[data-theme="classic"]{--compact-surface:#1d2b33;--compact-secondary:#152129;--compact-border:#475e69;--compact-nav:#22353e;--compact-accent:#236f7e;--compact-heading:#b5dce2;--compact-active:#30535d;--compact-fg:#e5edf5}
}

`+
 '</style><div class="shell"><header class="top"><button class="menu-toggle" title="Seitenleiste öffnen" aria-label="Seitenleiste öffnen"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg></button><div class="brand">'+this.icon("activity")+'</div><div><div class="name">FRITZ!Box GPON</div><div class="model"></div></div><div class="status"></div><div class="count"></div><label class="dashboard-theme" for="dashboard-theme">Design <select id="dashboard-theme"><option value="modern">Modern</option><option value="classic">Router kompakt</option></select></label><a class="entities-link" hidden title="Gerät mit Sensoren und Aktivität in Home Assistant öffnen" aria-label="Gerät mit Sensoren und Aktivität in Home Assistant öffnen">'+this.icon("entities")+'<span>Sensoren</span></a><button class="refresh" title="Aktualisieren">'+this.icon("refresh")+'</button></header><nav aria-label="Cockpit-Navigation">'+tabs.map(t=>'<button type="button" data-tab="'+t[0]+'">'+this.icon(t[2])+t[1]+'</button>').join("")+'</nav><main class="detail"></main><div class="metric-modal-slot"></div></div>';
 this.shadowRoot.querySelectorAll("[data-tab]").forEach(b=>b.addEventListener("click",()=>{this.tab=b.dataset.tab;this.activeMetric=null;this.render();}));
 this.shadowRoot.querySelector("#dashboard-theme").addEventListener("change",e=>this.setDisplayTheme(e.target.value));
 this.shadowRoot.querySelector(".menu-toggle").addEventListener("click",()=>{this.dispatchEvent(new CustomEvent("hass-toggle-menu",{bubbles:true,composed:true}));});
 this.shadowRoot.querySelector(".refresh").addEventListener("click",()=>{
  const entityIds=Object.values(this._panel?.config?.entities||{});
  if(entityIds.length)this._hass.callService("homeassistant","update_entity",{entity_id:entityIds});
 });
 }
 this.applyDisplayTheme();
 const setText=(selector,value)=>{
  const element=this.shadowRoot.querySelector(selector);
  if(element.textContent!==value)element.textContent=value;
 };
 // The panel config arrives independently from hass; update the existing link in place.
 const deviceId=this._panel?.config?.device_id;
 const entitiesLink=this.shadowRoot.querySelector(".entities-link");
 const canOpenEntities=typeof deviceId==="string"&&deviceId.length>0&&this._hass.user?.is_admin!==false;
 entitiesLink.hidden=!canOpenEntities;
 if(canOpenEntities){
  const href="/config/devices/device/"+encodeURIComponent(deviceId);
  if(entitiesLink.getAttribute("href")!==href)entitiesLink.setAttribute("href",href);
 }else entitiesLink.removeAttribute("href");
 setText(".model",this._panel?.config?.device_name||"FRITZ!Box Fiber");
 setText(".status",found?"Verbunden":"Warte auf Sensoren");
 this.shadowRoot.querySelector(".status").classList.toggle("waiting",!found);
 setText(".count",found+" / "+ids.length+" Sensoren verfügbar");
 this.shadowRoot.querySelectorAll("[data-tab]").forEach(b=>{
  const active=this.tab===b.dataset.tab;
  b.classList.toggle("active",active);
  b.setAttribute("aria-pressed",String(active));
 });
 const body=this.tab==="overview"?this.overview():this.tab==="internet"?this.internetOverview():this.tab==="fiber"?this.fiberOverview():this.tab==="diagnosis"?this.diagnosisOverview():this.tab==="speedtest"?this.speedtestOverview():this.tab==="reports"?this.monthlyReportOverview():this.detail(this.tab);
 if(body!==this._renderedBody){
  this.shadowRoot.querySelector("main.detail").innerHTML=body;
  this._renderedBody=body;
  this.shadowRoot.querySelectorAll("[data-metric]").forEach(b=>b.addEventListener("click",()=>{this.activeMetric=b.dataset.metric;this.metricRange="1h";this.render();}));
  this.shadowRoot.querySelector(".diagnosis-download:not(.fault-report):not(.fault-download):not(.monthly-json):not(.monthly-csv)")?.addEventListener("click",()=>this.downloadDiagnosis());
  this.shadowRoot.querySelector("#monthly-month")?.addEventListener("change",e=>{this._monthlySelection=e.target.value;this.render();});
  this.shadowRoot.querySelector(".monthly-refresh")?.addEventListener("click",()=>{this.monthlyReports(true);this.render();});
  this.shadowRoot.querySelector(".monthly-json")?.addEventListener("click",()=>this.downloadMonthly("json"));
  this.shadowRoot.querySelector(".monthly-csv")?.addEventListener("click",()=>this.downloadMonthly("csv"));
  this.shadowRoot.querySelector("#speedtest-server")?.addEventListener("change",e=>{this._speedtestSelection=e.target.value;});
  this.shadowRoot.querySelector("#speedtest-profile")?.addEventListener("change",e=>{this._speedtestProfile=e.target.value;});
  this.shadowRoot.querySelector(".speedtest-start")?.addEventListener("click",()=>this.runSpeedtest());
  this.shadowRoot.querySelector(".fault-report")?.addEventListener("click",()=>this.reportFault());
  this.shadowRoot.querySelector(".fault-download")?.addEventListener("click",()=>{
   const report=this.entity("diagnosis_status")?.attributes?.fault_report?.last_report;
   if(report)this.downloadDiagnosis(report,"fritzbox-gpon-stoerungsbericht.json");
  });
  this.shadowRoot.querySelector("#chart-range")?.addEventListener("change",e=>{this.chartRange=e.target.value;this.render();});
 }
 const modal=this.metricModal();
 if(modal!==this._renderedModal){
  this.shadowRoot.querySelector(".metric-modal-slot").innerHTML=modal;
  this._renderedModal=modal;
  this.shadowRoot.querySelector(".modal-close")?.addEventListener("click",()=>{this.activeMetric=null;this.render();});
  this.shadowRoot.querySelector(".modal-backdrop")?.addEventListener("click",e=>{if(e.target.classList.contains("modal-backdrop")){this.activeMetric=null;this.render();}});
  this.shadowRoot.querySelector("#metric-range")?.addEventListener("change",e=>{this.metricRange=e.target.value;this.render();});
 }
 }
}
if(!customElements.get("fritzbox-gpon-panel"))customElements.define("fritzbox-gpon-panel",FritzboxGponPanel);
