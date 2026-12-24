"""NULLWAVE — local, read-only Windows network dashboard.
Run: py -3 nullwave.py
Uses Windows PowerShell read-only adapter queries and optional pyserial for device status.
Install serial support: py -3 -m pip install pyserial
Windows Mobile Hotspot is configured separately in Settings.
"""
import argparse
import ipaddress
import math
import shutil
import urllib.request
import urllib.error
import json
import platform
import re
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import serial
except ImportError:
    serial = None

PS = r"""
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$adapters = @(Get-NetAdapter -IncludeHidden | Where-Object {
    $_.InterfaceDescription -match 'Wi-Fi Direct' -or
    $_.Name -match 'Ethernet|Wi-Fi|WLAN' -or
    $_.Status -eq 'Up'
} | Select-Object -First 30)
$result = @(foreach ($a in $adapters) {
    $s = $null
    try { $s = Get-NetAdapterStatistics -Name $a.Name -ErrorAction Stop | Select-Object -First 1 } catch {}
    [pscustomobject]@{
        name = [string]$a.Name
        description = [string]$a.InterfaceDescription
        status = [string]$a.Status
        speed = [string]$a.LinkSpeed
        hotspot = ($a.InterfaceDescription -match 'Wi-Fi Direct')
        received = if ($null -ne $s) { [long]$s.ReceivedBytes } else { $null }
        sent = if ($null -ne $s) { [long]$s.SentBytes } else { $null }
    }
})
ConvertTo-Json -InputObject $result -Compress -Depth 4
"""

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NULLWAVE — Network Console</title>
<style>
:root{color-scheme:dark;--bg:#080b0a;--panel:#101512;--line:#26372c;--muted:#8a9e90;--green:#4dff99;--white:#e2ede5;--orange:#f5bb74}
*{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--white);font:14px/1.5 ui-monospace,Consolas,'Cascadia Mono',monospace}
main{max-width:1120px;margin:auto;padding:32px 24px} header{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:4px 0 20px;border-bottom:1px solid var(--line)}
h1{font-size:28px;letter-spacing:5px;margin:0;color:var(--green);line-height:1.45} .subtitle{color:var(--muted);font-size:11px;letter-spacing:2px}.status{border:1px solid var(--line);color:var(--green);padding:7px 13px;border-radius:3px;font-size:11px;white-space:nowrap}
.dot{display:inline-block;width:7px;height:7px;background:var(--green);border-radius:50%;margin-right:8px;box-shadow:0 0 12px #39ff8570}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:20px 0}.card,.panel{background:var(--panel);border:1px solid var(--line);border-radius:4px;padding:17px}
.label{font-size:10px;letter-spacing:1.3px;color:var(--muted);margin-bottom:8px}.value{font-size:21px;color:var(--green);overflow-wrap:anywhere;font-weight:700}.sub{font-size:11px;color:var(--muted);margin-top:7px}
h2{font-weight:600;letter-spacing:1.1px;font-size:12px;margin:0;text-transform:uppercase}.panelhead{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:14px}
select{border:1px solid var(--line);background:var(--bg);color:var(--white);padding:7px 10px;border-radius:3px;font:inherit;max-width:100%}
.chart{width:100%;height:190px;background:#0b100d;border:1px solid var(--line);border-radius:3px;display:block}
.legend{display:flex;gap:16px;font-size:11px;color:var(--muted);margin:9px 0 0}.legend b{color:var(--green)}.legend i{color:#97c3a6;font-style:normal}
.panel{margin:12px 0}.tablewrap{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap}th{text-align:left;font-size:10px;letter-spacing:1px;color:var(--muted);font-weight:400;border-bottom:1px solid var(--line);padding:8px 10px}td{padding:10px;border-bottom:1px solid #1a281e;font-size:12px}td:last-child,th:last-child{text-align:right}.up{color:var(--green)}.quiet{color:var(--muted)}
footer{display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap;color:var(--muted);font-size:11px;border-top:1px solid var(--line);padding-top:15px;margin-top:18px}.warn{color:var(--orange)}.note{font-size:11px;color:var(--muted);margin-top:12px}
@media(max-width:760px){main{padding:22px 14px}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}h1{font-size:22px;letter-spacing:3px}.value{font-size:18px}} 
.controls{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}.controls button{cursor:pointer;font:inherit;font-size:11px;padding:8px 11px;border:1px solid #395b45;background:#122018;color:var(--green);border-radius:3px}.controls button:hover{background:#203e2b}.controls button:disabled{opacity:.35;cursor:default}.controls button.stop{color:var(--orange);border-color:#66563a}.telemetry{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-top:14px}.telemetry .card{padding:12px;background:#0b110d}.telemetry .value{font-size:15px}.events{max-height:150px;overflow:auto;background:#0b100d;border:1px solid var(--line);padding:8px 11px;margin-top:12px}.events div{padding:4px 0;font-size:11px;overflow-wrap:anywhere}.evt-time{color:var(--muted);margin-right:8px}.metricstrip{display:flex;gap:14px;flex-wrap:wrap;color:var(--muted);font-size:11px;margin-top:10px}.metricstrip b{color:var(--green)}@media(max-width:760px){.telemetry{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style></head><body><main>
<header><div><h1>NULLWAVE<span style="color:#739b80">_</span></h1><div class="subtitle">WIRELESS LAB / LOCAL CONSOLE</div></div><div class="status" id="status"><span class="dot"></span>CONNECTING</div></header>
<div class="grid"><div class="card"><div class="label">LAB SSID</div><div class="value" id="ssid">—</div><div class="sub">Configured label • 2.4 GHz intended</div></div>
<div class="card"><div class="label">HOTSPOT INTERFACE</div><div class="value" id="hotspot">—</div><div class="sub">Windows virtual adapter state</div></div>
<div class="card"><div class="label">RECEIVE RATE</div><div class="value" id="rx">—</div><div class="sub">Selected adapter</div></div>
<div class="card"><div class="label">TRANSMIT RATE</div><div class="value" id="tx">—</div><div class="sub">Selected adapter</div></div></div>
<section class="panel"><div class="panelhead"><h2>Interface throughput</h2><select id="adapter" aria-label="Select adapter"></select></div>
<svg id="chart" class="chart" viewBox="0 0 800 190" preserveAspectRatio="none" aria-label="Live throughput line chart">
<g stroke="#203026" stroke-width="1"><path d="M0 38H800 M0 76H800 M0 114H800 M0 152H800 M0 189H800"/><path d="M100 0V190 M200 0V190 M300 0V190 M400 0V190 M500 0V190 M600 0V190 M700 0V190"/></g>
<polyline id="rxline" fill="none" stroke="#4dff99" stroke-width="2" vector-effect="non-scaling-stroke"/><polyline id="txline" fill="none" stroke="#97c3a6" stroke-width="2" stroke-dasharray="5 4" vector-effect="non-scaling-stroke"/></svg>
<div class="legend"><span><b>●</b> RX</span><span><i>┄</i> TX</span><span id="scale">Awaiting samples</span></div></section>
<section class="panel"><div class="panelhead"><h2>Marauder / Device Link</h2><span id="mState" class="quiet">DISCONNECTED</span></div>
<div class="telemetry">
<div class="card"><div class="label">SERIAL PORT</div><div class="value" id="mPort">COM3</div><div class="sub">115200 baud</div></div>
<div class="card"><div class="label">FIRMWARE</div><div class="value" id="mFirmware">—</div><div class="sub">Read from device</div></div>
<div class="card"><div class="label">HARDWARE</div><div class="value" id="mHardware">—</div><div class="sub">Read from device</div></div>
<div class="card"><div class="label">SERIAL RX</div><div class="value" id="mBytes">—</div><div class="sub">Bytes received this session</div></div>
</div>
<div class="controls">
<button type="button" data-action="connect">Connect USB</button><button type="button" data-action="info" disabled>Refresh device info</button><button type="button" data-action="pause" disabled>Pause telemetry</button><button type="button" data-action="resume" disabled>Resume telemetry</button><button type="button" data-action="stop" class="stop" disabled>Stop device activity</button><button type="button" data-action="disconnect" disabled>Disconnect</button>
</div>
<div class="metricstrip" id="mMetrics"><span>No aggregate radio counters received.</span></div>
<div class="events" id="mEvents"><div class="quiet">Waiting for USB connection.</div></div>
<div class="note">Device controls are restricted to connection, read-only device information and stopping activity. Raw serial data, credentials, network identifiers and packet contents are never displayed or retained. Aggregate radio counters appear only if the firmware emits compatible summary lines.</div></section>
<section class="panel"><div class="panelhead"><h2>Device health / Storage</h2><span class="quiet">MANUAL CHECKS</span></div>
<div class="telemetry"><div class="card"><div class="label">HTTP DEVICE</div><div class="value" id="hIp">NOT SET</div><div class="sub">Confirmed private IPv4</div></div>
<div class="card"><div class="label">CLIENT COUNT</div><div class="value" id="hClients">—</div><div class="sub">Aggregate, device-reported</div></div>
<div class="card"><div class="label">DEVICE UPTIME</div><div class="value" id="hUptime">—</div><div class="sub">Reported value; units API-defined</div></div>
<div class="card"><div class="label">SD READER</div><div class="value" id="hDrive">NOT SET</div><div class="sub">Label must be MARAUDER</div></div></div>
<div class="controls"><button type="button" id="httpHealth" disabled>Check device HTTP</button><button type="button" id="sdHealth" disabled>Check SD capacity</button></div>
<div class="metricstrip" id="hMemory"><span>Memory and device SD: not reported.</span></div>
<div class="metricstrip" id="hStorage"><span>Windows SD usage: not checked.</span></div>
<div class="events" id="hEvents"><div class="quiet">No checks performed.</div></div>
<div class="note">The /status route is experimental and may be unavailable on Marauder. Checks contact only the explicitly configured private IP. Windows SD capacity requires the card to be mounted in a reader; it cannot access the card via COM3. No files are opened or listed.</div></section>
<section class="panel"><div class="panelhead"><h2>Windows network interfaces</h2><span class="quiet" id="count">—</span></div><div class="tablewrap"><table><thead><tr><th>INTERFACE</th><th>STATE</th><th>LINK SPEED</th><th>RX TOTAL</th><th>TX TOTAL</th></tr></thead><tbody id="rows"><tr><td colspan="5" class="quiet">Awaiting telemetry...</td></tr></tbody></table></div><div class="note">Read-only local adapter statistics. Verify hotspot SSID, band and connected-client count in Windows Mobile Hotspot settings. Marauder USB status is shown above.</div></section>
<section class="panel">
    <div class="panelhead">
        <h2>Device Health</h2>
        <span id="healthState">CONNECTING</span>
    </div>

    <div class="telemetry">
        <div class="card">
            <div class="label">CONNECTION</div>
            <div class="value" id="healthConnection">—</div>
        </div>

        <div class="card">
            <div class="label">SERIAL PORT</div>
            <div class="value" id="healthPort">—</div>
        </div>

        <div class="card">
            <div class="label">BAUD RATE</div>
            <div class="value" id="healthBaud">—</div>
        </div>

        <div class="card">
            <div class="label">BYTES RECEIVED</div>
            <div class="value" id="healthBytes">—</div>
        </div>
    </div>
</section>
<section class="panel">
    <div class="panelhead">
        <h2>Wireless Event Monitor</h2>
        <span id="wirelessStatus">CONNECTING</span>
    </div>

    <div class="tablewrap">
        <table>
            <thead>
                <tr>
                    <th>Timestamp</th>
                    <th>Event ID</th>
                    <th>Severity</th>
                </tr>
            </thead>

            <tbody id="wirelessEvents"></tbody>
        </table>
    </div>
</section>
<section class="panel">
    <div class="panelhead">
        <h2>ARP / Neighbor Cache</h2>
        <span id="arpStatus">CONNECTING</span>
    </div>

    <div class="telemetry">
        <div class="card">
            <div class="label">REACHABLE</div>
            <div class="value" id="arpReachable">—</div>
        </div>

        <div class="card">
            <div class="label">STALE</div>
            <div class="value" id="arpStale">—</div>
        </div>

        <div class="card">
            <div class="label">UNREACHABLE</div>
            <div class="value" id="arpUnreachable">—</div>
        </div>

        <div class="card">
            <div class="label">PERMANENT</div>
            <div class="value" id="arpPermanent">—</div>
        </div>
    </div>
</section>
<footer><span>PASSIVE / NO PACKET CAPTURE / LOCALHOST ONLY</span><span id="updated">Awaiting update</span></footer>
</main><script>
const $=id=>document.getElementById(id);
let previous={},history=[],selected='',lastTimestamp=0;
const format=(v,rate=false)=>{if(v===null||v===undefined||!Number.isFinite(v))return '—';const units=rate?['B/s','KB/s','MB/s','GB/s']:['B','KB','MB','GB','TB'];let i=0;while(v>=1024&&i<units.length-1){v/=1024;i++}return (i?v.toFixed(1):v.toFixed(0))+' '+units[i]};
function selectAdapter(){selected=$('adapter').value;history=[];$('rx').textContent='—';$('tx').textContent='—';draw()}
$('adapter').addEventListener('change',selectAdapter);
function draw(){const maxi=Math.max(1,...history.flatMap(s=>[s.rx,s.tx]));const points=k=>history.map((s,i)=>((history.length===1?800:i*800/(history.length-1)).toFixed(1))+','+(185-178*s[k]/maxi).toFixed(1)).join(' ');$('rxline').setAttribute('points',points('rx'));$('txline').setAttribute('points',points('tx'));$('scale').textContent=history.length?'Scale '+format(maxi,true):'Awaiting samples'}
function render(d){
$('ssid').textContent=d.ssid;$('status').textContent=d.error?'TELEMETRY UNAVAILABLE':'■ LIVE';$('status').classList.toggle('warn',!!d.error);
$('updated').textContent=d.error?d.error:'Updated '+new Date(d.timestamp*1000).toLocaleTimeString();
if(d.error){$('count').textContent='Unavailable';$('hotspot').textContent='—';$('rx').textContent='—';$('tx').textContent='—';$('rows').replaceChildren();const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=5;td.className='quiet';td.textContent='No verified live telemetry';tr.append(td);$('rows').append(tr);previous={};history=[];draw();return}
const a=d.adapters||[];const hs=a.filter(x=>x.hotspot);$('hotspot').textContent=hs.some(x=>x.status==='Up')?'UP':hs.length?'DOWN':'NOT FOUND';$('count').textContent=a.length+' INTERFACES';
const options=$('adapter'),old=selected;options.replaceChildren();for(const x of a){const o=document.createElement('option');o.value=x.name;o.textContent=x.name+(x.hotspot?' · Hotspot virtual adapter':'');options.append(o)}
selected=a.some(x=>x.name===old)?old:(a.find(x=>x.hotspot&&x.status==='Up')||a.find(x=>x.status==='Up')||a[0]||{}).name||'';options.value=selected;
if(old!==selected)history=[];
const elapsed=d.timestamp-lastTimestamp;const rows=$('rows');rows.replaceChildren();let rate=null;
for(const x of a){const tr=document.createElement('tr');for(const [i,v] of [x.name,x.status,x.speed||'—',format(x.received),format(x.sent)].entries()){const td=document.createElement('td');td.textContent=v;if(i===1)td.className=x.status==='Up'?'up':'quiet';tr.append(td)}rows.append(tr);
const oldVal=previous[x.name];if(x.name===selected&&oldVal&&elapsed>0&&x.received!==null&&x.sent!==null&&oldVal.received!==null&&oldVal.sent!==null){rate={rx:Math.max(0,(x.received-oldVal.received)/elapsed),tx:Math.max(0,(x.sent-oldVal.sent)/elapsed)}}}
if(rate){$('rx').textContent=format(rate.rx,true);$('tx').textContent=format(rate.tx,true);history.push(rate);history=history.slice(-45)}else{$('rx').textContent='—';$('tx').textContent='—'}
previous=Object.fromEntries(a.map(x=>[x.name,x]));lastTimestamp=d.timestamp;draw()
}
async function tick(){try{const r=await fetch('/api/status',{cache:'no-store'});if(!r.ok)throw Error();render(await r.json())}catch(e){$('status').textContent='OFFLINE';$('status').classList.add('warn');$('updated').textContent='Cannot reach local dashboard server'}finally{setTimeout(tick,3000)}}
tick();
function renderMarauder(d){
  $('mPort').textContent=d.port;
  $('mState').textContent=d.connected?(d.paused?'PAUSED':'USB CONNECTED'):'DISCONNECTED';
  $('mState').className=d.connected?'up':'quiet';
  $('mFirmware').textContent=d.info.firmware||'—';
  $('mHardware').textContent=d.info.hardware||'—';
  $('mBytes').textContent=d.connected?format(d.bytes):'—';
  for(const b of document.querySelectorAll('[data-action]')){
    const a=b.dataset.action;
    b.disabled=a==='connect'?d.connected:a==='resume'?(!d.connected||!d.paused):a==='pause'?(!d.connected||d.paused):!d.connected;
  }
  const metrics=$('mMetrics');metrics.replaceChildren();
  const entries=Object.entries(d.metrics);
  if(!entries.length){const t=document.createElement('span');t.textContent='No aggregate radio counters received.';metrics.append(t)}
  for(const [k,v] of entries){const t=document.createElement('span'),value=document.createElement('b');t.textContent=k+' ';value.textContent=v;t.append(value);metrics.append(t)}
  const events=$('mEvents');events.replaceChildren();
  if(!d.events.length){const e=document.createElement('div');e.className='quiet';e.textContent='Waiting for USB connection.';events.append(e)}
  for(const event of d.events.slice().reverse()){const row=document.createElement('div'),t=document.createElement('span');t.className='evt-time';t.textContent=new Date(event.time*1000).toLocaleTimeString();row.append(t,document.createTextNode(event.message));events.append(row)}
}
let marauderBusy=false;
async function mPoll(){if(!marauderBusy){try{const r=await fetch('/api/marauder',{cache:'no-store'});renderMarauder(await r.json())}catch(e){$('mState').textContent='LOCAL API OFFLINE'}}setTimeout(mPoll,1100)}
for(const b of document.querySelectorAll('[data-action]'))b.addEventListener('click',async()=>{if(marauderBusy)return;marauderBusy=true;try{const r=await fetch('/api/marauder/'+b.dataset.action,{method:'POST',headers:{'X-Nullwave-Action':'local'}});if(!r.ok)throw Error();renderMarauder(await r.json())}catch(e){$('mState').textContent='ACTION FAILED'}finally{marauderBusy=false}});
mPoll();
function renderHealth(d){
 $('hIp').textContent=d.device_ip||'NOT SET';$('hDrive').textContent=d.sd_drive||'NOT SET';
 $('httpHealth').disabled=!d.device_ip;$('sdHealth').disabled=!d.sd_drive;
 const w=d.web||{},c=d.card||{};
 $('hClients').textContent=w.clients_connected??'—';$('hUptime').textContent=w.uptime??'—';
 const mem=$('hMemory');mem.replaceChildren();
 const fields=[...Object.entries(w.memory_usage||{}).map(([k,v])=>['Memory '+k,v]),...Object.entries(w.sd_card_usage||{}).map(([k,v])=>['Device SD '+k,v])];
 if(!fields.length){const e=document.createElement('span');e.textContent='Memory and device SD: not reported.';mem.append(e)}
 for(const [k,v] of fields){const e=document.createElement('span'),b=document.createElement('b');e.textContent=k+' ';b.textContent=v;e.append(b);mem.append(e)}
 const storage=$('hStorage');storage.replaceChildren();
 if(c.total_bytes){for(const [k,v] of [['Total',c.total_bytes],['Used',c.used_bytes],['Free',c.free_bytes]]){const e=document.createElement('span'),b=document.createElement('b');e.textContent=k+' ';b.textContent=format(v);e.append(b);storage.append(e)}}else{const e=document.createElement('span');e.textContent='Windows SD usage: not available.';storage.append(e)}
 const ev=$('hEvents');ev.replaceChildren();
 for(const [label,item] of [['HTTP',w],['SD',c]]){const e=document.createElement('div');e.textContent=label+': '+(item.message||'Not checked');ev.append(e)}
}
async function loadHealth(action){
 const url='/api/health'+(action?'/'+action:'');
 const opts=action?{method:'POST',headers:{'X-Nullwave-Action':'local'}}:{cache:'no-store'};
 $('httpHealth').disabled=true;$('sdHealth').disabled=true;
 try{const r=await fetch(url,opts);if(!r.ok)throw Error();renderHealth(await r.json())}catch(e){$('hEvents').textContent='Local health API unavailable. Refresh the page to retry.'}
}
$('httpHealth').addEventListener('click',()=>loadHealth('http'));
$('sdHealth').addEventListener('click',()=>loadHealth('sd'));
loadHealth();
async function pollDeviceHealth() {
    try {
        const response = await fetch('/api/device-health', {
            cache: 'no-store'
        });

        if (!response.ok) throw new Error('API unavailable');

        const data = await response.json();

        $('healthState').textContent = 'LIVE';
        $('healthConnection').textContent = data.connected
            ? (data.paused ? 'PAUSED' : 'CONNECTED')
            : 'DISCONNECTED';

        $('healthPort').textContent = data.serial_port ?? '—';
        $('healthBaud').textContent = data.baud_rate ?? '—';
        $('healthBytes').textContent = format(data.bytes_received);

    } catch (error) {
        $('healthState').textContent = 'API OFFLINE';
    } finally {
        setTimeout(pollDeviceHealth, 2000);
    }
}

pollDeviceHealth();
async function pollWirelessEvents() {
    try {
        const response = await fetch('/api/wireless-events', {
            cache: 'no-store'
        });

        if (!response.ok) throw new Error('API unavailable');

        const data = await response.json();

        if (data.error) throw new Error(data.error);

        const table = $('wirelessEvents');
        table.replaceChildren();

        for (const event of data.events) {
            const row = document.createElement('tr');

            for (const value of [
                new Date(event.time).toLocaleString(),
                event.event_id,
                event.level
            ]) {
                const cell = document.createElement('td');
                cell.textContent = value;
                row.appendChild(cell);
            }

            if (event.level === 'Error') {
                row.style.color = '#ff5555';
            }

            table.appendChild(row);
        }

        $('wirelessStatus').textContent =
            'LIVE | ' + data.events.length + ' EVENTS';

    } catch (error) {
        $('wirelessStatus').textContent = 'UNAVAILABLE';
    } finally {
        setTimeout(pollWirelessEvents, 10000);
    }
}

pollWirelessEvents();
async function pollArpStats() {
    try {
        const response = await fetch('/api/arp-stats', {
            cache: 'no-store'
        });

        if (!response.ok) throw new Error('API unavailable');

        const data = await response.json();

        if (data.error) throw new Error(data.error);

        const stats = Object.fromEntries(
            data.stats.map(item => [item.state, item.count])
        );

        $('arpReachable').textContent = stats.Reachable ?? 0;
        $('arpStale').textContent = stats.Stale ?? 0;
        $('arpUnreachable').textContent = stats.Unreachable ?? 0;
        $('arpPermanent').textContent = stats.Permanent ?? 0;

        $('arpStatus').textContent = 'LIVE';

    } catch (error) {
        $('arpStatus').textContent = 'UNAVAILABLE';
    } finally {
        setTimeout(pollArpStats, 5000);
    }
}

pollArpStats();
</script></body></html>"""
def get_wireless_events():
    script = r"""
    $ErrorActionPreference = 'Stop'
    $events = @(Get-WinEvent `
        -LogName 'Microsoft-Windows-WLAN-AutoConfig/Operational' `
        -MaxEvents 25 | ForEach-Object {
            [pscustomobject]@{
                time = $_.TimeCreated.ToString('o')
                event_id = $_.Id
                level = $_.LevelDisplayName
            }
        })

    ConvertTo-Json -InputObject $events -Compress
    """

    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", script],
            capture_output=True,
            text=True,
            timeout=10,
            check=True
        )

        return {
            "events": json.loads(result.stdout.lstrip("\ufeff"))
        }

    except (OSError, subprocess.SubprocessError, ValueError):
        return {
            "events": [],
            "error": "Wireless event log unavailable"
        }


def get_arp_stats():
    script = r"""
    $ErrorActionPreference = 'Stop'
    $stats = @(Get-NetNeighbor -AddressFamily IPv4 |
        Group-Object State |
        ForEach-Object {
            [pscustomobject]@{
                state = $_.Name
                count = $_.Count
            }
        })

    ConvertTo-Json -InputObject $stats -Compress
    """

    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", script],
            capture_output=True,
            text=True,
            timeout=10,
            check=True
        )

        return {
            "stats": json.loads(result.stdout.lstrip("\ufeff"))
        }

    except (OSError, subprocess.SubprocessError, ValueError):
        return {"stats": [], "error": "ARP statistics unavailable"}
def collect(ssid):
    data = {"ssid": ssid, "timestamp": time.time(), "adapters": [], "error": None}
    if platform.system() != "Windows":
        data["error"] = "Windows telemetry requires Windows 11."
        return data
    try:
        result = subprocess.run(["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", PS], capture_output=True, text=True, errors="replace", timeout=12, check=True)
        adapters = json.loads(result.stdout.lstrip("\ufeff"))
        data["adapters"] = adapters if isinstance(adapters, list) else [adapters]
        data["timestamp"] = time.time()
    except (subprocess.SubprocessError, OSError, ValueError):
        data["error"] = "Unable to read Windows adapter counters."
    return data


class MarauderLink:
    """Local serial link: fixed device-status commands, sanitized aggregates only."""
    def __init__(self, port):
        self.port = port
        self.ser = None
        self.lock = threading.RLock()
        self.reader = None
        self.paused = False
        self.bytes = 0
        self.info = {}
        self.metrics = {}
        self.events = []
        self.pending = b""

        self.client_monitor = {}  # MAC -> {"last_seen": timestamp, "state": "connected"/"disconnected", "reconnect_time": None}
        self.handshake_captures = []  # List of captured handshakes
        self.deauth_attacks = []  # Active deauth attacks
        self.last_scan_results = []  # Latest scan results

    def event(self, message):
        self.events.append({"time": time.time(), "message": message})
        self.events = self.events[-40:]

    def parse(self, line):
        # Reject all arbitrary text; only accept tightly bounded device fields and counts.
        fw = re.search(r"(?i)^(?:firmware(?: version)?|marauder version|version)\s*[:=]\s*(v?\d+\.\d+\.\d+(?:[-.][A-Za-z0-9]+)?)\s*$", line)
        hw = re.search(r"(?i)^(?:hardware(?: name)?|board)\s*[:=]\s*(CYD 2432S028(?: 2USB)?|CYD 2432S024 GUITION|CYD 3\.5inch|ESP32)\s*$", line)
        if fw:
            self.info["firmware"] = fw.group(1)
        if hw:
            self.info["hardware"] = hw.group(1)
        count = re.fullmatch(r"(?i)(CH|Channel|Mgmt|Data|Beacon|Probe Req|Probe Res|Deauth|Packet Count)\s*[:=]\s*(\d{1,12})", line)
        if count:
            self.metrics[count.group(1).title()] = int(count.group(2))

        # Detect client connections/disconnections
        client_match = re.search(r"(?i)(?:client|station)\s+([0-9A-Fa-f:]{17})\s+(connected|disconnected|authenticated)", line)
        if client_match:
            mac = client_match.group(1).upper()
            state = client_match.group(2).lower()

            if mac not in self.client_monitor:
                self.client_monitor[mac] = {
                    "first_seen": time.time(),
                    "last_seen": time.time(),
                    "state": state,
                    "reconnection_count": 0,
                    "events": []
                }
            else:
                old_state = self.client_monitor[mac]["state"]
                if old_state != state:
                    if old_state == "disconnected" and state == "connected":
                        self.client_monitor[mac]["reconnection_count"] += 1
                        reconnect_time = time.time() - self.client_monitor[mac].get("disconnect_time", time.time())
                        self.client_monitor[mac]["last_reconnect_time"] = reconnect_time
                    
                    if state == "disconnected":
                        self.client_monitor[mac]["disconnect_time"] = time.time()
                    
                    self.client_monitor[mac]["state"] = state
                
                self.client_monitor[mac]["last_seen"] = time.time()
            
            # Add to events for UI display
            self.event(f"Client {mac} {state}")
        
        # ✅ DETECT HANDSHAKE CAPTURES:
        handshake_match = re.search(r"(?i)(handshake|capture)\s+(?:for|of)\s+([0-9A-Fa-f:]{17})\s+(?:saved|captured)", line)
        if handshake_match:
            mac = handshake_match.group(2).upper()
            capture = {
                "mac": mac,
                "timestamp": time.time(),
                "type": "WPA handshake",
                "file": f"handshake_{mac.replace(':', '')}_{int(time.time())}.pcap"
            }
            self.handshake_captures.append(capture)
            self.event(f"Handshake captured for {mac}")
    def _read_loop(self, handle):
        while True:
            with self.lock:
                if self.ser is not handle:
                    return
            try:
                chunk = handle.read(512)
            except Exception:
                with self.lock:
                    if self.ser is handle:
                        self.ser = None
                        self.event("USB serial connection lost.")
                try: handle.close()
                except Exception: pass
                return
            if not chunk:
                continue
            with self.lock:
                if self.ser is not handle:
                    return
                if self.paused:
                    self.pending = b""
                    continue
                self.bytes += len(chunk)
                self.pending += chunk
                # No raw-log storage; bound transient memory and discard unstructured frames.
                lines = self.pending.split(b"\n")
                self.pending = lines.pop()[-2048:]
                for raw in lines:
                    if len(raw) <= 256:
                        self.parse(raw.decode("utf-8", errors="replace").strip())

    def connect(self):
        with self.lock:
            if self.ser is not None:
                return
            if serial is None:
                self.event("Serial support missing. Install the pyserial package.")
                return
            try:
                handle = serial.Serial()
                handle.port = self.port
                handle.baudrate = 115200
                handle.timeout = 0.25
                handle.write_timeout = 1
                handle.dtr = False
                handle.rts = False
                handle.open()
            except Exception:
                self.event("Unable to open serial port. Check USB and close other serial applications.")
                return
            self.ser = handle
            self.paused = False
            self.bytes = 0
            self.info = {}
            self.metrics = {}
            self.pending = b""
            self.event("USB serial port opened.")
            self.reader = threading.Thread(target=self._read_loop, args=(handle,), daemon=True)
            self.reader.start()

    def disconnect(self):
        with self.lock:
            handle, self.ser = self.ser, None
            if handle is None:
                return
            self.pending = b""
            self.event("USB serial port closed.")
        try: handle.close()
        except Exception: pass

    def command(self, action, param=None):
        commands = {
            "info" : b"info\r\n",
            "stop" : b"STOP\n",
            "scan" : b"SCAN\n",
            "deauth" : b"DEAUTH\n",
            "beacon" : b"BEACON\n",
            "probe" : b"PROBE\n",
            "evilportal" : b"EVILPORTAL\n",
            "btscan" : b"BTSCAN\n",
            "bt": b"bt\n",
            "wardrive" : b"WARDRIVE\n",
            "handshake" : b"HANDSHAKE\n",
        }
        if action not in commands:
            return
        with self.lock:
            if self.ser is None:
                self.event("Not connected.")
                return
            try:
                if action == "info":
                    self.paused = False
                self.ser.write(commands[action])
                self.event("Device info requested." if action == "info" else "Stop requested; verify the device screen.")
            except Exception:
                self.event("Serial write failed.")

    def action(self, action):
        if action == "connect":
            self.connect()
        elif action == "disconnect":
            self.disconnect()
        elif action in ("info", "stop"):
            self.command(action)
        elif action in ("pause", "resume"):
            with self.lock:
                if self.ser is not None:
                    self.paused = action == "pause"
                    self.pending = b""
                    self.event("Telemetry paused." if self.paused else "Telemetry resumed.")

    def status(self):
        with self.lock:
            return {"port": self.port, "connected": self.ser is not None, "paused": self.paused,
                    "bytes": self.bytes, "info": dict(self.info), "metrics": dict(self.metrics),
                    "events": list(self.events)}

    def get_client_stats(self):
        """Get statistics about monitored clients"""
        with self.lock:
            if not hasattr(self, 'client_monitor'):
                return {
                    "total_clients": 0,
                    "connected_clients": 0,
                    "disconnected_clients": 0,
                    "reconnection_events": 0,
                    "handshakes_captured": len(getattr(self, 'handshake_captures', [])),
                    "clients": []
                }
            
            connected = [mac for mac, data in self.client_monitor.items() 
                        if data.get("state") == "connected"]
            disconnected = [mac for mac, data in self.client_monitor.items() 
                          if data.get("state") == "disconnected"]
            
            return {
                "total_clients": len(self.client_monitor),
                "connected_clients": len(connected),
                "disconnected_clients": len(disconnected),
                "reconnection_events": sum(data.get("reconnection_count", 0) 
                                         for data in self.client_monitor.values()),
                "handshakes_captured": len(getattr(self, 'handshake_captures', [])),
                "clients": list(self.client_monitor.keys())[:20]  # First 20 clients
            }
    
    def get_attack_status(self):
        """Get current attack status"""
        with self.lock:
            if not hasattr(self, 'deauth_attacks'):
                return {
                    "deauth_active": False,
                    "beacon_active": False,
                    "active_attacks": 0,
                    "attack_types": []
                }
            
            deauth_active = any("deauth" in str(a.get("type", "")).lower() 
                              for a in self.deauth_attacks)
            beacon_active = any("beacon" in str(a.get("type", "")).lower() 
                               for a in self.deauth_attacks)
            
            return {
                "deauth_active": deauth_active,
                "beacon_active": beacon_active,
                "active_attacks": len(self.deauth_attacks),
                "attack_types": list(set([a.get("type", "unknown") 
                                         for a in self.deauth_attacks]))
            }
    
    def start_attack(self, attack_type, target=None):
        """Start an attack and track it"""
        with self.lock:
            if not hasattr(self, 'deauth_attacks'):
                self.deauth_attacks = []
            
            attack = {
                "type": attack_type,
                "target": target,
                "start_time": time.time(),
                "id": len(self.deauth_attacks) + 1
            }
            self.deauth_attacks.append(attack)
            return attack
    
    def stop_attack(self, attack_id):
        """Stop a specific attack"""
        with self.lock:
            if not hasattr(self, 'deauth_attacks'):
                return None
            
            for i, attack in enumerate(self.deauth_attacks):
                if attack.get("id") == attack_id:
                    attack["end_time"] = time.time()
                    attack["duration"] = attack["end_time"] - attack["start_time"]
                    self.deauth_attacks.pop(i)
                    return attack
            return None


_PRIVATE_NETS = tuple(ipaddress.IPv4Network(s) for s in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))

def confirmed_private_ip(value):
    """Accept only a manually supplied, numeric private IPv4 address."""
    ip = ipaddress.IPv4Address(value)
    if not any(ip in n for n in _PRIVATE_NETS):
        raise ValueError("Use the device's confirmed private IPv4 address.")
    return str(ip)

def safe_number(value):
    if type(value) in (int, float) and 0 <= value <= 10**18 and math.isfinite(value):
        return value
    return None

def safe_health_fields(data):
    # Strict allowlist: counts and device health only, never raw API content.
    if not isinstance(data, dict):
        return {}
    result = {}
    for key, source in (("clients_connected", "clients"), ("uptime", "uptime")):
        n = safe_number(data.get(source))
        if n is not None:
            result[key] = n
    for key, source in (("memory_usage", "memory"), ("sd_card_usage", "sd_card")):
        obj = data.get(source)
        if isinstance(obj, dict):
            fields = {}
            for name in ("total", "used", "free", "total_bytes", "used_bytes", "free_bytes", "usage_percent"):
                n = safe_number(obj.get(name))
                if n is not None:
                    fields[name] = n
            if fields:
                result[key] = fields
    return result

class RejectRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Redirect rejected", headers, fp)

def get_marauder_web_status(device_ip):
    """Optional read-only check of one explicitly confirmed local device."""
    if not device_ip:
        return {"message": "Configure a confirmed device IP before checking."}
    try:
        ip = confirmed_private_ip(device_ip)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), RejectRedirect())
        req = urllib.request.Request("http://" + ip + "/status", headers={"Accept": "application/json"})
        with opener.open(req, timeout=3) as response:
            if response.status != 200:
                return {"message": "Device status API unavailable."}
            if response.headers.get_content_type() != "application/json":
                return {"message": "The endpoint did not return application/json."}
            raw = response.read(32769)
            if len(raw) > 32768:
                return {"message": "Status response exceeded the size limit."}
            data = json.loads(raw)
        result = safe_health_fields(data)
        result["message"] = "Health data received." if result else "JSON received, but no recognized health fields."
        return result
    except (OSError, ValueError, urllib.error.URLError, urllib.error.HTTPError, OverflowError, TypeError):
        return {"message": "No compatible /status API response; verify the device IP and firmware support."}

def get_sd_card_status(drive):
    """Inspect capacity of the explicitly selected Windows MARAUDER volume only."""
    if not drive:
        return {"message": "Configure the card-reader drive letter before checking."}
    if platform.system() != "Windows":
        return {"message": "Card-reader capacity requires Windows."}
    if not re.fullmatch(r"[A-Z]:", drive):
        return {"message": "Invalid drive letter."}
    try:
        # The validated single letter is the only substitution. No file enumeration.
        letter = drive[0]
        ps = ("$ErrorActionPreference='Stop'; "
              "Get-Volume -DriveLetter '" + letter + "' | "
              "Select-Object FileSystemLabel,DriveType | ConvertTo-Json -Compress")
        result = subprocess.run(["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", ps],
                                capture_output=True, text=True, errors="replace", timeout=8, check=True)
        vol = json.loads(result.stdout.lstrip("\ufeff"))
        if not isinstance(vol, dict) or vol.get("FileSystemLabel", "").upper() != "MARAUDER" or str(vol.get("DriveType", "")).lower() not in ("removable", "2"):
            return {"message": "Selected volume is not the verified removable MARAUDER card."}
        usage = shutil.disk_usage(drive + "\\")
        return {"total_bytes": usage.total, "used_bytes": usage.used, "free_bytes": usage.free,
                "message": "Card-reader capacity verified."}
    except (subprocess.SubprocessError, OSError, ValueError, TypeError, AttributeError):
        return {"message": "Card-reader volume is unavailable."}


def make_server(port, ssid, device_port="COM3", device_ip=None, sd_drive=None):
    link = MarauderLink(device_port)
    health = {"device_ip": device_ip, "sd_drive": sd_drive, "web": {}, "card": {}}
    health_lock = threading.Lock()
    cache = {"value": None, "age": 0}
    lock = threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def send_payload(self, body, content_type):
            try:
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self.end_headers()
                self.wfile.write(body)
            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                # A closed browser tab or canceled poll is not a server failure.
                self.close_connection = True
        def do_GET(self):
            if self.path == "/":
                self.send_payload(PAGE.encode("utf-8"), "text/html; charset=utf-8")
            elif self.path == "/api/status":
                with lock:
                    if time.monotonic() - cache["age"] > 2 or cache["value"] is None:
                        cache["value"] = collect(ssid)
                        cache["age"] = time.monotonic()
                    payload = json.dumps(cache["value"]).encode("utf-8")
                self.send_payload(payload, "application/json; charset=utf-8")
            elif self.path == "/api/marauder":
                self.send_payload(json.dumps(link.status()).encode("utf-8"), "application/json; charset=utf-8")
            elif self.path == "/api/health":
                with health_lock:
                    body = json.dumps(health).encode("utf-8")
                self.send_payload(body, "application/json; charset=utf-8")
            elif self.path == "/api/arp-stats":
                data = get_arp_stats()
                self.send_payload(
                    json.dumps(data).encode("utf-8"),
                    "application/json; charset=utf-8"
                )
            elif self.path == "/api/wireless-events":
                data = get_wireless_events()
                self.send_payload(
                    json.dumps(data).encode("utf-8"),
                    "application/json; charset=utf-8"
                )
            elif self.path == "/api/device-health":
                status = link.status()
                data = {
                    "connected": status.get("connected", False),
                    "serial_port": status.get("port"),
                    "baud_rate": 115200,
                    "paused": status.get("paused", False),
                    "bytes_received": status.get("bytes", 0)
                }
                self.send_payload(
                    json.dumps(data).encode("utf-8"),
                    "application/json; charset=utf-8"
                )
            else:
                self.send_error(404)
        def do_POST(self):
            permitted = {"connect", "disconnect", "info", "pause", "resume", "stop"}
            origin = self.headers.get("Origin")
            expected = "http://127.0.0.1:%d" % self.server.server_port
            if self.headers.get("X-Nullwave-Action") != "local" or origin != expected or self.headers.get("Content-Length", "0") != "0":
                self.send_error(403)
                return
            if self.path in ("/api/health/http", "/api/health/sd"):
                with health_lock:
                    if self.path.endswith("/http"):
                        health["web"] = get_marauder_web_status(device_ip)
                    else:
                        health["card"] = get_sd_card_status(sd_drive)
                    body = json.dumps(health).encode("utf-8")
                self.send_payload(body, "application/json; charset=utf-8")
                return
            prefix = "/api/marauder/"
            action = self.path[len(prefix):] if self.path.startswith(prefix) else ""
            if action not in permitted:
                self.send_error(404)
                return
            link.action(action)
            self.send_payload(json.dumps(link.status()).encode("utf-8"), "application/json; charset=utf-8")
        def log_message(self, *args):
            pass
    class LocalServer(ThreadingHTTPServer):
        def handle_error(self, request, client_address):
            err = sys.exc_info()[1]
            if isinstance(err, (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
                return
            super().handle_error(request, client_address)
    server = LocalServer(("127.0.0.1", port), Handler)
    server.marauder_link = link
    return server

def main():
    parser = argparse.ArgumentParser(description="NULLWAVE Windows local network console")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--ssid", default="NULLWAVE", help="Display label for your own lab SSID")
    parser.add_argument("--serial-port", default="COM3", help="Confirmed CYD serial port")
    parser.add_argument("--device-ip", help="Optional confirmed private IPv4 address for read-only HTTP health check")
    parser.add_argument("--sd-drive", help="Optional Windows card-reader drive letter, e.g. F:")
    parser.add_argument("--no-open", action="store_true", help="Do not open a browser automatically")
    args = parser.parse_args()
    if not re.fullmatch(r"COM[1-9]\d{0,3}", args.serial_port, re.I):
        parser.error("Use a Windows COM port, e.g. COM3.")
    device_ip = None
    if args.device_ip:
        try:
            device_ip = confirmed_private_ip(args.device_ip)
        except ValueError:
            parser.error("Device IP must be an explicitly confirmed private IPv4 address.")
    sd_drive = None
    if args.sd_drive:
        if not re.fullmatch(r"[A-Za-z]:?", args.sd_drive):
            parser.error("SD drive must be a Windows drive letter, e.g. F:")
        sd_drive = args.sd_drive[0].upper() + ":"
    server = make_server(args.port, args.ssid, args.serial_port.upper(), device_ip, sd_drive)
    url = "http://127.0.0.1:%d" % server.server_port
    print("NULLWAVE online:", url)
    print("Localhost only. Press Ctrl+C to stop.")
    if not args.no_open:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nNULLWAVE offline.")
    finally:
        server.marauder_link.disconnect()
        server.server_close()

if __name__ == "__main__":
    main()
