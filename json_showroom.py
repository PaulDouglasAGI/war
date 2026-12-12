#!/usr/bin/env python3
"""
JSON Showroom - turn any JSON file (up to 600 KB) into a polished, interactive page.

One file, standard library only. Run it and a page opens in your browser:

    python json_showroom.py                    # opens the drop-zone page
    python json_showroom.py data.json          # opens with data.json already loaded
    python json_showroom.py data.json --export showroom.html   # standalone HTML, no server
    python json_showroom.py --port 9000 --no-browser

Views (picked automatically, switchable in the header):
    Store  - online-marketplace look: product cards, search, facets, price filter,
             sorting, watchlist, cart, item detail pages
    Bank   - online-banking look: balance tiles, running-balance chart,
             spending by category, searchable transaction ledger, CSV export
    Table  - every field as a sortable, searchable spreadsheet
    Tree   - collapsible raw JSON explorer with path search

The page guesses which fields are the title, price/amount, date, image, category
and so on. If it guesses wrong, click "Fields" in the header and remap them.
Nothing leaves your machine: the server listens on 127.0.0.1 only.
"""

import argparse
import http.server
import json
import os
import pathlib
import socket
import sys
import threading
import webbrowser

DEFAULT_MAX_KB = 600
DEFAULT_PORT = 8765


# --------------------------------------------------------------------------- #
#  The page                                                                    #
# --------------------------------------------------------------------------- #

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JSON Showroom</title>
<style>
:root{
  color-scheme: light;
  --page:#f9f9f9; --surface:#ffffff; --surface-2:#f3f4f6; --surface-3:#e9ebef;
  --border:rgba(11,11,11,.10); --border-strong:rgba(11,11,11,.18);
  --text:#191919; --text-2:#666666; --text-3:#8a8a8a;
  --grid:#e7e7e7; --axis:#c2c2c2;
  --accent:#2457e6; --accent-ink:#ffffff; --accent-soft:rgba(36,87,230,.10);
  --pos:#006c10; --neg:#c8292a;
  --s1:#257de0; --s2:#f47230; --s3:#00b894; --s4:#f2a600;
  --s5:#ee7fac; --s6:#008a17; --s7:#6a4ce2; --s8:#ec4647; --s-other:#9a9a9a;
  --good:#0aac23; --warning:#fbb315; --serious:#f18a59; --critical:#dc3c3d;
  --shadow:0 1px 2px rgba(0,0,0,.05),0 4px 16px rgba(0,0,0,.06);
  --shadow-lg:0 10px 40px rgba(0,0,0,.18);
  --radius:14px;
  --bank-1:#0b2a4a; --bank-2:#0f6b6b;
}
:root[data-theme="dark"]{
  color-scheme: dark;
  --page:#0b0b0b; --surface:#191919; --surface-2:#222222; --surface-3:#2c2c2c;
  --border:rgba(255,255,255,.10); --border-strong:rgba(255,255,255,.18);
  --text:#efefef; --text-2:#9c9c9c; --text-3:#7a7a7a;
  --grid:#303030; --axis:#474747;
  --accent:#6b8cff; --accent-ink:#0b0b0b; --accent-soft:rgba(107,140,255,.16);
  --pos:#53c556; --neg:#ff7a72;
  --s1:#338ced; --s2:#e76624; --s3:#00a888; --s4:#d28e05;
  --s5:#e24d8b; --s6:#0aac23; --s7:#9887ef; --s8:#eb6263; --s-other:#6f6f6f;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 4px 16px rgba(0,0,0,.35);
  --bank-1:#0d2440; --bank-2:#0c5656;
}
*{box-sizing:border-box}
html,body{margin:0;height:100%}
body{font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;background:var(--page);color:var(--text);-webkit-font-smoothing:antialiased}
button,input,select,textarea{font:inherit;color:inherit}
button{cursor:pointer}
a{color:var(--accent)}
.hidden{display:none!important}
.muted{color:var(--text-2)}
.num{font-variant-numeric:tabular-nums}
.btn{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--border-strong);background:var(--surface);padding:7px 14px;border-radius:999px;font-weight:600;transition:background .15s,border-color .15s,transform .05s}
.btn:hover{background:var(--surface-2)}
.btn:active{transform:translateY(1px)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--accent-ink)}
.btn.primary:hover{filter:brightness(1.08)}
.btn.ghost{border-color:transparent;background:transparent}
.btn.ghost:hover{background:var(--surface-2)}
.btn.sm{padding:4px 10px;font-size:13px}
.input{border:1px solid var(--border-strong);background:var(--surface);border-radius:10px;padding:8px 12px;outline:none;min-width:0}
.input:focus{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}
.chip{display:inline-flex;align-items:center;gap:6px;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600;background:var(--surface-2);border:1px solid var(--border);white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis}
.dot{width:8px;height:8px;border-radius:50%;flex:none;display:inline-block}
.card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);box-shadow:var(--shadow)}

/* ---------- landing ---------- */
#landing{min-height:100%;display:grid;place-items:center;padding:40px 20px;background:
  radial-gradient(1200px 600px at 10% -10%,rgba(36,87,230,.14),transparent 60%),
  radial-gradient(900px 500px at 110% 110%,rgba(0,184,148,.14),transparent 60%),var(--page)}
.land-wrap{width:min(760px,100%);text-align:center}
.logo{display:inline-flex;align-items:baseline;gap:2px;font-weight:800;letter-spacing:-.03em}
.logo span:nth-child(1){color:var(--s1)} .logo span:nth-child(2){color:var(--s2)}
.logo span:nth-child(3){color:var(--s3)} .logo span:nth-child(4){color:var(--s7)}
.land-wrap .logo{font-size:56px}
.land-wrap h2{font-size:20px;font-weight:500;color:var(--text-2);margin:6px 0 28px}
#drop{border:2px dashed var(--border-strong);border-radius:22px;padding:46px 24px;background:var(--surface);box-shadow:var(--shadow);transition:all .2s;cursor:pointer}
#drop.over{border-color:var(--accent);background:var(--accent-soft);transform:scale(1.01)}
#drop .big{font-size:44px;line-height:1}
#drop h3{margin:14px 0 4px;font-size:20px}
.land-actions{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:20px}
.land-feats{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-top:30px;text-align:left}
.land-feats .card{padding:14px 16px}
.land-feats b{display:block;margin-bottom:2px}
#err{margin-top:16px;color:var(--neg);font-weight:600;min-height:1.4em}
#pasteBox{margin-top:16px;text-align:left}
#pasteBox textarea{width:100%;height:180px;border-radius:12px;border:1px solid var(--border-strong);background:var(--surface);padding:12px;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px}

/* ---------- app shell ---------- */
#app{min-height:100%;display:flex;flex-direction:column}
.topbar{position:sticky;top:0;z-index:30;background:var(--surface);border-bottom:1px solid var(--border)}
.topbar-in{max-width:1400px;margin:0 auto;padding:10px 20px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.topbar .logo{font-size:26px;cursor:pointer}
.filepill{display:flex;align-items:center;gap:8px;padding:5px 12px;border-radius:999px;background:var(--surface-2);font-size:13px;max-width:320px}
.filepill b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tabs{display:flex;gap:4px;background:var(--surface-2);padding:4px;border-radius:999px}
.tab{border:0;background:transparent;padding:6px 14px;border-radius:999px;font-weight:600;color:var(--text-2)}
.tab.on{background:var(--surface);color:var(--text);box-shadow:var(--shadow)}
.tab:disabled{opacity:.4;cursor:not-allowed}
.spacer{flex:1}
main{flex:1;width:100%;max-width:1400px;margin:0 auto;padding:20px}

/* ---------- store ---------- */
.store-search{display:flex;gap:0;flex:1;min-width:260px;max-width:780px;border:2px solid var(--text);border-radius:999px;overflow:hidden;background:var(--surface)}
.store-search input{flex:1;border:0;outline:0;padding:10px 18px;background:transparent;min-width:0}
.store-search select{border:0;border-left:1px solid var(--border-strong);background:transparent;padding:0 12px;outline:0;max-width:180px}
.store-search button{border:0;background:var(--accent);color:var(--accent-ink);font-weight:700;padding:0 26px}
.store-head{display:flex;align-items:center;gap:12px;margin:0 0 16px;flex-wrap:wrap}
.store-head h1{font-size:22px;margin:0;font-weight:700}
.store-grid-wrap{display:grid;grid-template-columns:240px 1fr;gap:24px}
@media (max-width:860px){.store-grid-wrap{grid-template-columns:1fr}.facets{order:2}}
.facets{display:flex;flex-direction:column;gap:18px}
.facet h4{margin:0 0 8px;font-size:15px}
.facet label{display:flex;align-items:center;gap:8px;padding:3px 0;cursor:pointer;font-size:14px}
.facet label span.c{margin-left:auto;color:var(--text-3);font-size:12px}
.facet .range{display:flex;gap:6px;align-items:center}
.facet .range .input{width:100%;padding:6px 10px}
.facet .more{border:0;background:none;color:var(--accent);padding:4px 0;font-weight:600}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:18px}
.grid.list{grid-template-columns:1fr}
.item{position:relative;display:flex;flex-direction:column;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);overflow:hidden;cursor:pointer;transition:transform .15s,box-shadow .15s}
.item:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg)}
.item .img{aspect-ratio:1/1;background:var(--surface-2);display:grid;place-items:center;overflow:hidden;position:relative}
.item .img img{width:100%;height:100%;object-fit:cover}
.ph{width:100%;height:100%;display:grid;place-items:center;color:#fff;font-weight:800;font-size:54px;letter-spacing:-.04em;text-shadow:0 2px 12px rgba(0,0,0,.2)}
.item .body{padding:12px 14px 14px;display:flex;flex-direction:column;gap:5px;flex:1}
.item .t{font-weight:600;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:2.9em}
.item .sub{color:var(--text-2);font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.item .price{font-size:22px;font-weight:800;letter-spacing:-.02em;margin-top:auto}
.item .meta{display:flex;gap:6px;flex-wrap:wrap;align-items:center;font-size:12px;color:var(--text-2)}
.heart{position:absolute;top:10px;right:10px;width:36px;height:36px;border-radius:50%;border:0;background:rgba(255,255,255,.92);color:#191919;display:grid;place-items:center;font-size:18px;box-shadow:0 2px 8px rgba(0,0,0,.15);z-index:2}
.heart.on{color:#e0245e}
.grid.list .item{flex-direction:row}
.grid.list .item .img{width:180px;aspect-ratio:auto;flex:none}
.grid.list .item .t{-webkit-line-clamp:1;min-height:0;font-size:16px}
.stars{color:#f2a600;letter-spacing:1px}
.pager{display:flex;gap:6px;justify-content:center;margin:26px 0 8px;flex-wrap:wrap}
.pager button{min-width:38px;height:38px;border-radius:999px;border:1px solid var(--border-strong);background:var(--surface);font-weight:600}
.pager button.on{background:var(--text);color:var(--surface);border-color:var(--text)}
.pager button:disabled{opacity:.35;cursor:default}
.empty{padding:60px 20px;text-align:center;color:var(--text-2)}
.empty .big{font-size:40px}
.counter{position:relative}
.counter i{position:absolute;top:-6px;right:-8px;background:var(--neg);color:#fff;font-style:normal;font-size:11px;font-weight:700;border-radius:999px;padding:0 6px;line-height:18px}

/* ---------- bank ---------- */
.bank-hero{display:grid;grid-template-columns:minmax(280px,360px) 1fr;gap:20px;margin-bottom:20px}
@media (max-width:900px){.bank-hero{grid-template-columns:1fr}}
.acct{position:relative;border-radius:20px;padding:22px 24px;color:#fff;overflow:hidden;min-height:200px;display:flex;flex-direction:column;background:linear-gradient(135deg,var(--bank-1),var(--bank-2));box-shadow:var(--shadow-lg)}
.acct::after{content:"";position:absolute;width:320px;height:320px;border-radius:50%;right:-120px;top:-140px;background:rgba(255,255,255,.08)}
.acct::before{content:"";position:absolute;width:240px;height:240px;border-radius:50%;right:-40px;bottom:-150px;background:rgba(255,255,255,.06)}
.acct .lbl{opacity:.75;font-size:13px;letter-spacing:.04em;text-transform:uppercase}
.acct .bal{font-size:38px;font-weight:800;letter-spacing:-.02em;margin:6px 0 auto}
.acct .row{display:flex;justify-content:space-between;align-items:flex-end;font-size:13px;opacity:.9;position:relative;z-index:1}
.acct .name{font-weight:700;font-size:15px;max-width:230px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px}
.kpi{padding:16px 18px}
.kpi .k{color:var(--text-2);font-size:13px;font-weight:600;display:flex;align-items:center;gap:6px}
.kpi .v{font-size:26px;font-weight:800;letter-spacing:-.02em;margin-top:4px}
.kpi .d{font-size:12px;color:var(--text-2);margin-top:2px}
.bank-charts{display:grid;grid-template-columns:1.6fr 1fr;gap:20px;margin-bottom:20px}
@media (max-width:1000px){.bank-charts{grid-template-columns:1fr}}
.panel{padding:18px 20px}
.panel h3{margin:0 0 2px;font-size:16px}
.panel .sub{color:var(--text-2);font-size:13px;margin-bottom:12px}
.chart{position:relative;width:100%}
.chart svg{display:block;width:100%;overflow:visible}
.tip{position:absolute;pointer-events:none;background:var(--surface);color:var(--text);border:1px solid var(--border-strong);border-radius:10px;padding:8px 10px;font-size:12px;box-shadow:var(--shadow-lg);white-space:nowrap;z-index:5;transform:translate(-50%,-110%)}
.tip b{display:block;font-size:14px}
.bars .bar-row{display:grid;grid-template-columns:minmax(80px,140px) 1fr auto;gap:10px;align-items:center;padding:5px 0;border-radius:8px;cursor:pointer}
.bars .bar-row:hover{background:var(--surface-2)}
.bars .bar-row.on{background:var(--accent-soft)}
.bars .lab{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bars .track{height:14px;border-radius:0 4px 4px 0;background:transparent;position:relative}
.bars .fill{height:100%;border-radius:0 4px 4px 0;background:var(--s1);min-width:2px}
.bars .val{font-size:13px;font-weight:600;text-align:right}
.ledger-tools{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:12px}
.ledger-tools .input{padding:7px 12px}
.ledger{width:100%;border-collapse:separate;border-spacing:0}
.ledger th{position:sticky;top:var(--topbar,57px);background:var(--surface);text-align:left;font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:var(--text-2);padding:10px 12px;border-bottom:1px solid var(--border);cursor:pointer;user-select:none;white-space:nowrap;z-index:2}
.ledger th.r,.ledger td.r{text-align:right}
.ledger td{padding:11px 12px;border-bottom:1px solid var(--border);vertical-align:middle}
.ledger tbody tr{cursor:pointer;transition:background .1s}
.ledger tbody tr:hover{background:var(--surface-2)}
.ledger .desc b{display:block;font-weight:600;max-width:440px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ledger .desc span{color:var(--text-2);font-size:12px}
.ledger .ico{width:36px;height:36px;border-radius:12px;display:grid;place-items:center;font-weight:800;color:#fff;font-size:14px;flex:none}
.amt{font-weight:700;white-space:nowrap}
.amt.pos{color:var(--pos)} .amt.neg{color:var(--text)}
.dayhead td{background:var(--surface-2);font-size:12px;font-weight:700;color:var(--text-2);padding:6px 12px;cursor:default}

/* ---------- table ---------- */
.tbl-wrap{overflow:auto;max-height:calc(100vh - 210px);border-radius:var(--radius)}
.tbl{border-collapse:separate;border-spacing:0;font-size:13px;min-width:100%}
.tbl th{position:sticky;top:0;background:var(--surface-2);text-align:left;padding:9px 12px;border-bottom:1px solid var(--border);white-space:nowrap;cursor:pointer;user-select:none;z-index:1}
.tbl td{padding:8px 12px;border-bottom:1px solid var(--border);white-space:nowrap;max-width:340px;overflow:hidden;text-overflow:ellipsis}
.tbl tbody tr:hover{background:var(--surface-2);cursor:pointer}
.tbl td.n{text-align:right;font-variant-numeric:tabular-nums}

/* ---------- tree ---------- */
.tree{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px;padding:14px 18px;overflow:auto}
.tree ul{list-style:none;margin:0;padding-left:20px;border-left:1px dashed var(--border-strong)}
.tree>ul{border-left:0;padding-left:0}
.tree li{padding:1px 0}
.tree .tg{display:inline-block;width:16px;color:var(--text-3);cursor:pointer;user-select:none}
.tree .k{color:var(--s7)} .tree .str{color:var(--s6)} .tree .nm{color:var(--s1)}
.tree .bool{color:var(--s2)} .tree .nul{color:var(--text-3)} .tree .sum{color:var(--text-3)}
.tree .row{cursor:pointer;border-radius:4px;padding:0 4px}
.tree .row:hover{background:var(--surface-2)}
.tree .flash{background:var(--accent-soft);outline:1px solid var(--accent)}
.tree-layout{display:grid;grid-template-columns:1fr 340px;gap:20px}
@media (max-width:1000px){.tree-layout{grid-template-columns:1fr}}
.hits{max-height:calc(100vh - 260px);overflow:auto}
.hit{padding:8px 10px;border-bottom:1px solid var(--border);cursor:pointer;font-size:12px}
.hit:hover{background:var(--surface-2)}
.hit code{display:block;color:var(--text-2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

/* ---------- overlays ---------- */
.scrim{position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:50;display:flex;justify-content:center;align-items:flex-start;padding:5vh 16px;overflow:auto;animation:fade .15s}
.scrim.right{justify-content:flex-end;padding:0;align-items:stretch}
@keyframes fade{from{opacity:0}}
@keyframes slide{from{transform:translateX(30px);opacity:0}}
@keyframes pop{from{transform:translateY(12px) scale(.98);opacity:0}}
.modal{width:min(1040px,100%);background:var(--surface);border-radius:20px;box-shadow:var(--shadow-lg);animation:pop .2s;overflow:hidden}
.drawer{width:min(480px,100%);height:100%;background:var(--surface);box-shadow:var(--shadow-lg);animation:slide .2s;display:flex;flex-direction:column}
.drawer .dh{padding:18px 20px;border-bottom:1px solid var(--border);display:flex;align-items:center;gap:10px}
.drawer .db{padding:18px 20px;overflow:auto;flex:1}
.x{margin-left:auto;width:36px;height:36px;border-radius:50%;border:0;background:var(--surface-2);font-size:18px}
.detail{display:grid;grid-template-columns:1.1fr 1fr;gap:28px;padding:26px}
@media (max-width:820px){.detail{grid-template-columns:1fr}}
.detail .hero{border-radius:16px;overflow:hidden;aspect-ratio:1/1;background:var(--surface-2)}
.detail .hero img{width:100%;height:100%;object-fit:contain;background:var(--surface-2)}
.detail h2{margin:0 0 8px;font-size:24px;line-height:1.25}
.detail .price{font-size:34px;font-weight:800;letter-spacing:-.02em;margin:14px 0}
.detail .cta{display:flex;flex-direction:column;gap:10px;margin:16px 0}
.detail .cta .btn{justify-content:center;padding:12px}
.thumbs{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}
.thumbs img{width:62px;height:62px;object-fit:cover;border-radius:10px;border:2px solid transparent;cursor:pointer;background:var(--surface-2)}
.thumbs img.on{border-color:var(--accent)}
.specs{width:100%;border-collapse:collapse;font-size:13px}
.specs td{padding:8px 4px;border-bottom:1px solid var(--border);vertical-align:top;word-break:break-word}
.specs td:first-child{color:var(--text-2);width:38%;padding-right:12px}
pre.raw{background:var(--surface-2);border-radius:12px;padding:14px;font-size:12px;overflow:auto;max-height:340px;margin:0;white-space:pre-wrap;word-break:break-word}
details summary{cursor:pointer;font-weight:600;margin:14px 0 8px}
.fields-grid{display:grid;grid-template-columns:150px 1fr;gap:10px 14px;align-items:center;padding:22px 26px}
.fields-grid select,.fields-grid input{width:100%}
.toast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:var(--text);color:var(--surface);padding:10px 18px;border-radius:999px;font-weight:600;z-index:80;box-shadow:var(--shadow-lg);animation:pop .2s}
.cart-line{display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid var(--border)}
.cart-line .th{width:54px;height:54px;border-radius:10px;overflow:hidden;flex:none;background:var(--surface-2)}
.cart-line .th img{width:100%;height:100%;object-fit:cover}
.cart-line .ph{font-size:22px}
kbd{border:1px solid var(--border-strong);border-bottom-width:2px;border-radius:5px;padding:0 5px;font-size:11px;background:var(--surface-2)}
@media (forced-colors:active){.dot,.bars .fill{forced-color-adjust:none}}
</style>
</head>
<body>

<!-- ======================= LANDING ======================= -->
<section id="landing">
  <div class="land-wrap">
    <div class="logo"><span>J</span><span>S</span><span>O</span><span>N</span>&nbsp;<span style="color:var(--text)">Showroom</span></div>
    <h2>Drop in any JSON. Get a store page, a bank statement, a spreadsheet and an explorer.</h2>
    <div id="drop" tabindex="0" role="button" aria-label="Choose a JSON file">
      <div class="big">&#128230;</div>
      <h3>Drop a .json file here</h3>
      <div class="muted">or click to browse &middot; up to <b id="maxLbl"></b></div>
    </div>
    <input id="file" type="file" accept=".json,application/json,.txt" class="hidden">
    <div class="land-actions">
      <button class="btn" id="pasteBtn">&#128203; Paste JSON</button>
      <button class="btn" id="demoStore">&#128717; Try a store demo</button>
      <button class="btn" id="demoBank">&#127974; Try a bank demo</button>
      <button class="btn ghost" id="themeBtn0">&#127763; Theme</button>
    </div>
    <div id="pasteBox" class="hidden">
      <textarea id="pasteArea" placeholder='[{"title":"Vintage camera","price":129.99,"category":"Electronics"}]'></textarea>
      <div style="display:flex;justify-content:flex-end;margin-top:8px"><button class="btn primary" id="pasteGo">Show it</button></div>
    </div>
    <div id="err"></div>
    <div class="land-feats">
      <div class="card"><b>&#128717; Store</b><span class="muted">Product cards, filters, watchlist and cart</span></div>
      <div class="card"><b>&#127974; Bank</b><span class="muted">Balance, money in/out, spending chart, ledger</span></div>
      <div class="card"><b>&#128202; Table</b><span class="muted">Every field, sortable and searchable</span></div>
      <div class="card"><b>&#127795; Tree</b><span class="muted">Raw structure with path search</span></div>
    </div>
  </div>
</section>

<!-- ======================= APP ======================= -->
<section id="app" class="hidden">
  <header class="topbar">
    <div class="topbar-in">
      <div class="logo" id="homeLogo" title="Load another file"><span>J</span><span>S</span><span>O</span><span>N</span></div>
      <div class="filepill"><span>&#128196;</span><b id="fName"></b><span class="muted" id="fMeta"></span></div>
      <nav class="tabs" id="tabs">
        <button class="tab" data-view="store">&#128717; Store</button>
        <button class="tab" data-view="bank">&#127974; Bank</button>
        <button class="tab" data-view="table">&#128202; Table</button>
        <button class="tab" data-view="tree">&#127795; Tree</button>
      </nav>
      <div class="spacer"></div>
      <button class="btn ghost sm counter" id="watchBtn" title="Watchlist">&#9825; Watchlist<i id="watchN" class="hidden"></i></button>
      <button class="btn ghost sm counter" id="cartBtn" title="Cart">&#128722; Cart<i id="cartN" class="hidden"></i></button>
      <button class="btn sm" id="fieldsBtn" title="Choose which field is the title, price, date...">&#9881; Fields</button>
      <button class="btn ghost sm" id="themeBtn" title="Toggle theme">&#127763;</button>
      <button class="btn sm" id="newBtn">&#8682; New file</button>
    </div>
  </header>
  <main id="view"></main>
</section>

<input id="file2" type="file" accept=".json,application/json,.txt" class="hidden">
<script type="application/json" id="preload">__PRELOAD__</script>
<script>
"use strict";
const MAX_BYTES = __MAX_BYTES__;

/* ===================================================================
   Small helpers
   =================================================================== */
const $ = (s, r=document) => r.querySelector(s);
const $$ = (s, r=document) => Array.from(r.querySelectorAll(s));
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmtBytes = b => b < 1024 ? b + " B" : (b/1024).toFixed(b < 10240 ? 1 : 0) + " KB";
const nf0 = new Intl.NumberFormat(undefined, {maximumFractionDigits: 0});
const nf2 = new Intl.NumberFormat(undefined, {maximumFractionDigits: 2});
const isObj = v => v !== null && typeof v === "object" && !Array.isArray(v);
const SLOTS = ["var(--s1)","var(--s2)","var(--s3)","var(--s4)","var(--s5)","var(--s6)","var(--s7)","var(--s8)"];
const LS = {
  get(k, d){ try { const v = localStorage.getItem("jsonshowroom:" + k); return v ? JSON.parse(v) : d; } catch(e){ return d; } },
  set(k, v){ try { localStorage.setItem("jsonshowroom:" + k, JSON.stringify(v)); } catch(e){} }
};
function toast(msg){
  const t = document.createElement("div"); t.className = "toast"; t.textContent = msg;
  document.body.appendChild(t); setTimeout(() => t.remove(), 1800);
}
function hashStr(s){ let h = 2166136261; for (let i = 0; i < s.length; i++){ h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
function debounce(fn, ms){ let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }

/* ===================================================================
   Theme
   =================================================================== */
function applyTheme(t){ document.documentElement.setAttribute("data-theme", t); LS.set("theme", t); }
applyTheme(LS.get("theme", matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
function toggleTheme(){
  applyTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
  if (S.view === "bank") renderView();
}

/* ===================================================================
   State
   =================================================================== */
const S = {
  raw: null, name: "", bytes: 0,
  records: [], recordsPath: "$",
  fields: [], profile: {}, roles: {}, money: true, currency: "USD",
  catColor: {}, view: "store",
  store: {q:"", cat:"", facets:{}, min:"", max:"", sort:"best", page:1, layout:"grid"},
  bank:  {q:"", cat:"", from:"", to:"", sort:"date", dir:-1, page:1},
  table: {q:"", sort:null, dir:1, page:1},
  tree:  {q:""},
  watch: new Set(), cart: []
};

/* ===================================================================
   Loading
   =================================================================== */
$("#maxLbl").textContent = fmtBytes(MAX_BYTES);
function showErr(m){ $("#err").textContent = m || ""; }

function readFile(file){
  showErr("");
  if (!file) return;
  if (file.size > MAX_BYTES){ showErr(`"${file.name}" is ${fmtBytes(file.size)}. The limit is ${fmtBytes(MAX_BYTES)}.`); return; }
  const r = new FileReader();
  r.onload = () => loadText(String(r.result), file.name, file.size);
  r.onerror = () => showErr("Could not read that file.");
  r.readAsText(file);
}
function loadText(text, name, bytes){
  bytes = bytes || new TextEncoder().encode(text).length;
  if (bytes > MAX_BYTES){ showErr(`That JSON is ${fmtBytes(bytes)}. The limit is ${fmtBytes(MAX_BYTES)}.`); return; }
  let data;
  try { data = JSON.parse(text.replace(/^\uFEFF/, "")); }
  catch(e){
    // Try JSON Lines (one object per line)
    const lines = text.split(/\r?\n/).filter(l => l.trim());
    try { data = lines.map(l => JSON.parse(l)); if (!lines.length) throw e; }
    catch(_){ showErr("That isn't valid JSON: " + e.message); return; }
  }
  loadData(data, name, bytes);
}

function loadData(data, name, bytes){
  S.raw = data; S.name = name || "data.json"; S.bytes = bytes || 0;
  const found = findRecords(data);
  S.records = found.items; S.recordsPath = found.path;
  profileFields();
  guessRoles();
  assignCategoryColors();
  S.watch = new Set(LS.get("watch:" + S.name, []));
  S.cart = LS.get("cart:" + S.name, []);
  Object.assign(S.store, {q:"", cat:"", facets:{}, min:"", max:"", sort:"best", page:1});
  Object.assign(S.bank,  {q:"", cat:"", from:"", to:"", sort:"date", dir:-1, page:1});
  Object.assign(S.table, {q:"", sort:null, dir:1, page:1});
  S.tree.q = "";
  S.view = S.records.length ? pickView() : "tree";
  $("#landing").classList.add("hidden");
  $("#app").classList.remove("hidden");
  $("#fName").textContent = S.name;
  $("#fMeta").textContent = (S.bytes ? fmtBytes(S.bytes) + " · " : "") + (S.records.length ? nf0.format(S.records.length) + " records" : "no record list");
  updateCounters();
  renderView();
  window.scrollTo(0, 0);
}

/* Find the main list of records anywhere in the document. */
function findRecords(root){
  const asRecords = arr => arr.map((v, i) => isObj(v) ? v : {value: v, _index: i});
  if (Array.isArray(root)){
    const objs = root.filter(isObj).length;
    if (root.length && objs >= root.length * 0.5) return {path: "$", items: root.filter(isObj)};
  }
  // breadth-first search for the largest array of objects
  let best = null;
  const queue = [[root, "$", 0]];
  let visited = 0;
  while (queue.length && visited < 20000){
    const [node, path, depth] = queue.shift(); visited++;
    if (Array.isArray(node)){
      const objs = node.filter(isObj);
      if (objs.length >= 2 && objs.length >= node.length * 0.5 && (!best || objs.length > best.items.length)) best = {path, items: objs};
      if (depth < 6) node.slice(0, 50).forEach((v, i) => { if (v && typeof v === "object") queue.push([v, path + "[" + i + "]", depth + 1]); });
    } else if (isObj(node)){
      const vals = Object.values(node);
      // dictionary of objects, e.g. {"id1": {...}, "id2": {...}}
      if (vals.length >= 3 && vals.every(isObj) && (!best || vals.length > best.items.length)){
        const keys = Object.keys(node);
        const shared = Object.keys(vals[0]).filter(k => vals.every(v => k in v)).length;
        if (shared >= 1) best = {path, items: keys.map(k => Object.assign({_key: k}, node[k]))};
      }
      if (depth < 6) for (const [k, v] of Object.entries(node)) if (v && typeof v === "object") queue.push([v, path + "." + k, depth + 1]);
    }
  }
  if (best) return best;
  if (Array.isArray(root) && root.length) return {path: "$", items: asRecords(root)};
  return {path: "$", items: []};
}

/* Get a (possibly nested "a.b") field from a record. */
function getF(rec, key){
  if (!key) return undefined;
  if (key in rec) return rec[key];
  if (key.indexOf(".") < 0) return undefined;
  let v = rec;
  for (const p of key.split(".")){ if (v == null || typeof v !== "object") return undefined; v = v[p]; }
  return v;
}
function scalarKeys(rec, prefix, out, depth){
  for (const [k, v] of Object.entries(rec)){
    const key = prefix ? prefix + "." + k : k;
    if (isObj(v) && depth < 2) scalarKeys(v, key, out, depth + 1);
    else out.add(key);
  }
}

/* ===================================================================
   Field profiling and role guessing
   =================================================================== */
const CURRENCY_RX = /^\s*\(?\s*[-+]?\s*(?:[$€£¥₹]|USD|EUR|GBP|CAD|AUD)?\s*[-+]?\d[\d,]*(?:\.\d+)?\s*(?:[$€£¥₹]|USD|EUR|GBP)?\s*\)?\s*$/i;
function toNum(v){
  if (typeof v === "number") return isFinite(v) ? v : null;
  if (typeof v === "string" && v.length < 40 && CURRENCY_RX.test(v)){
    const neg = /\(|-/.test(v);
    const n = parseFloat(v.replace(/[^\d.]/g, ""));
    return isNaN(n) ? null : (neg ? -n : n);
  }
  if (isObj(v)){ // {value: 12.5, currency: "USD"} / {amount: ...}
    for (const k of ["value","amount","price","__value__"]) if (k in v) return toNum(v[k]);
  }
  return null;
}
const MON = "(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\\.?";
const DATE_RX = new RegExp("^\\d{4}-\\d{2}-\\d{2}|^\\d{1,2}[\\/.-]\\d{1,2}[\\/.-]\\d{2,4}$|^\\d{1,2}[\\/.-]\\d{1,2}[\\/.-]\\d{2,4}[ T]\\d|^(?:(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*,? )?" + MON + " \\d{1,2}(?:,? \\d{4})?|^\\d{1,2} " + MON + "(?: \\d{4})?", "i");
function toDate(v, keyHint){
  if (typeof v === "string" && v.length <= 40 && DATE_RX.test(v)){
    const t = Date.parse(v);
    if (!isNaN(t)) return new Date(t);
  }
  if (typeof v === "number" && keyHint){
    if (v > 1e12 && v < 4e12) return new Date(v);
    if (v > 1e9 && v < 4e9) return new Date(v * 1000);
  }
  return null;
}
const IMG_RX = /\.(png|jpe?g|gif|webp|avif|svg|bmp)(\?|#|$)/i;
function safeImg(u){
  if (typeof u !== "string") return null;
  u = u.trim();
  if (/^data:image\//i.test(u)) return u;
  if (/^https?:\/\//i.test(u) || /^\/\//.test(u)) return u;
  return null;
}
function imagesOf(rec){
  const k = S.roles.image; if (!k) return [];
  let v = getF(rec, k);
  const out = [];
  const push = x => { if (isObj(x)) x = x.url || x.src || x.href || x.imageUrl; const s = safeImg(x); if (s) out.push(s); };
  if (Array.isArray(v)) v.slice(0, 8).forEach(push); else push(v);
  return out;
}

function profileFields(){
  const keys = new Set();
  const sample = S.records.length > 800 ? S.records.filter((_, i) => i % Math.ceil(S.records.length / 800) === 0) : S.records;
  sample.forEach(r => scalarKeys(r, "", keys, 0));
  const prof = {};
  for (const k of keys){
    const p = {key: k, n: 0, num: 0, date: 0, str: 0, bool: 0, img: 0, url: 0, arr: 0, obj: 0, neg: 0, cur: 0,
               len: 0, distinct: new Map(), min: Infinity, max: -Infinity};
    const hint = /date|time|_at$|At$|created|updated|posted|timestamp|when|day/i.test(k);
    for (const r of sample){
      const v = getF(r, k);
      if (v === undefined || v === null || v === "") continue;
      p.n++;
      if (Array.isArray(v)){ p.arr++; if (v.some(x => typeof x === "string" && (IMG_RX.test(x) || /^data:image/.test(x)))) p.img++; continue; }
      if (isObj(v)){ p.obj++; if (toNum(v) != null) p.num++; continue; }
      if (typeof v === "boolean"){ p.bool++; p.distinct.set(String(v), (p.distinct.get(String(v)) || 0) + 1); continue; }
      const d = toDate(v, hint);
      if (d){ p.date++; continue; }
      const n = toNum(v);
      if (n != null){ p.num++; if (n < 0) p.neg++; p.min = Math.min(p.min, n); p.max = Math.max(p.max, n);
        if (typeof v === "string" && /[$€£¥₹]|USD|EUR|GBP/.test(v)) p.cur++; }
      if (typeof v === "string"){
        p.str++; p.len += v.length;
        if (/^(https?:)?\/\//i.test(v)){ p.url++; if (IMG_RX.test(v) || /image|img|photo|picsum|unsplash|placehold/i.test(v)) p.img++; }
        if (/^data:image\//.test(v)) p.img++;
      }
      if (p.distinct.size < 400){ const s = String(v); p.distinct.set(s, (p.distinct.get(s) || 0) + 1); }
    }
    p.avgLen = p.str ? p.len / p.str : 0;
    p.card = p.distinct.size;
    prof[k] = p;
  }
  S.profile = prof;
  S.sampleN = sample.length;
  S.fields = Object.keys(prof).sort((a, b) => prof[b].n - prof[a].n);
}

function guessRoles(){
  const P = S.profile, F = S.fields, N = Math.max(1, S.sampleN || 0);
  const nameScore = (k, rx) => { const last = k.split(".").pop(); return rx.test(last) ? 3 : rx.test(k) ? 1 : 0; };
  const pick = (score) => {
    let best = null, bs = 0;
    for (const k of F){ if (!P[k].n) continue; const s = score(P[k], k); if (s > bs){ bs = s; best = k; } }
    return best;
  };
  const used = new Set();
  const take = k => { if (k) used.add(k); return k; };
  const R = {};

  R.amount = take(pick((p, k) => {
    if (p.num < p.n * 0.7 || p.n < N * 0.3) return 0;
    let s = nameScore(k, /^(price|amount|amt|cost|total|value|sum|fee|charge|payment|subtotal|current_?price|sale_?price|buy_?it_?now|bid|salary|balance_?change|debit|credit|net)$/i) * 3
          + nameScore(k, /price|amount|cost|total|fee|usd|eur|gbp|value|cvss|score|rating/i);
    if (p.cur) s += 4;
    if (/id$|^id|index|_?num(ber)?$|count|qty|quantity|year|zip|phone|^lat|^lng|^lon|phase|page|port|rank|order|version|balance$/i.test(k.split(".").pop())) s -= 6;
    return s;
  }));
  R.balance = take(pick((p, k) => p.num >= p.n * 0.7 && k !== R.amount && /balance/i.test(k) ? 5 : 0));
  R.date = take(pick((p, k) => {
    if (p.date < p.n * 0.6 || p.n < N * 0.3) return 0;
    return 1 + nameScore(k, /^(date|time|timestamp|created(_at)?|posted(_at)?|transaction_?date|booked|listed(_at)?|start(ed)?_at|updated(_at)?)$/i) + (p.date / p.n);
  }));
  R.image = take(pick((p, k) => {
    const s = nameScore(k, /image|img|thumb|thumbnail|photo|picture|pic|avatar|logo|cover|icon|images|gallery/i);
    if (p.img >= p.n * 0.3) return 3 + s;
    if (s && (p.url || p.arr)) return s;
    return 0;
  }));
  const title = pick((p, k) => {
    if (used.has(k) || p.str < p.n * 0.7 || p.n < N * 0.3) return 0;
    let s = nameScore(k, /^(title|name|product(_?name)?|item(_?name)?|label|headline|subject|merchant|payee|description|desc|memo|narrative|summary|full_?name|display_?name)$/i) * 2;
    if (/^(title|name|product_?name|item_?name|merchant|payee)$/i.test(k.split(".").pop())) s += 3;
    if (p.avgLen >= 6 && p.avgLen <= 140) s += 2;
    if (p.card >= Math.min(p.n, 400) * 0.5) s += 1;
    if (p.url >= p.n * 0.5 || p.date) s -= 5;
    if (/id$|uuid|hash|key$/i.test(k)) s -= 3;
    if (k.indexOf(".") >= 0) s -= 2;
    return s;
  });
  R.title = take(title);
  const isCatLike = (p) => (p.str || p.bool) >= p.n * 0.8 && p.card >= 2 && p.card <= Math.max(3, Math.min(40, p.n * 0.6)) && p.avgLen < 40;
  R.category = take(pick((p, k) => {
    if (used.has(k) || !isCatLike(p) || p.bool) return 0;
    return 1 + nameScore(k, /^(category|categories|cat|type|kind|severity|status|condition|department|section|group|class|genre|tag|segment|tier|plan|level|risk|priority|tool|state)$/i) * 2
             + nameScore(k, /category|type|severity|status|group|class/i) + nameScore(k, /categor|severity/i)
             - (/^(type|kind|state)$/i.test(k.split(".").pop()) && p.card <= 2 ? 2 : 0) - p.card / 50;
  }));
  R.subtitle = take(pick((p, k) => {
    if (used.has(k) || p.str < p.n * 0.6 || p.url >= p.n * 0.5) return 0;
    let s = nameScore(k, /^(seller|merchant|vendor|brand|author|owner|store|shop|target|host|user|username|company|location|city|payee|counterparty|account|maker|manufacturer|artist|publisher|source)$/i) * 2;
    s += nameScore(k, /seller|brand|vendor|merchant|location|author|target|company/i);
    return s;
  }));
  R.description = take(pick((p, k) => {
    if (used.has(k) || p.str < p.n * 0.5) return 0;
    let s = nameScore(k, /^(description|desc|details|body|summary|notes?|memo|evidence|text|content|about|overview)$/i) * 2;
    if (p.avgLen > 40) s += 2;
    return s;
  }));
  R.rating = take(pick((p, k) => p.num >= p.n * 0.7 && p.max <= 5 && p.min >= 0 && /rating|stars|score|review/i.test(k) && k !== R.amount ? 3 : 0));
  R.id = pick((p, k) => !used.has(k) && /^(id|_id|sku|uuid|ref|reference|item_?id|transaction_?id|txn_?id|code|_key)$/i.test(k.split(".").pop()) ? 2 : 0);
  R.currency = pick((p, k) => /^(currency|currency_?code|ccy)$/i.test(k.split(".").pop()) ? 2 : 0);
  // a "direction" field like type: debit/credit
  R.direction = pick((p, k) => {
    if (!isCatLike(p)) return 0;
    const vals = [...p.distinct.keys()];
    const hits = vals.filter(v => /^(debit|credit|dr|cr|withdrawals?|deposits?|expenses?|income|in|out|inflow|outflow|purchases?|refunds?|payments?|sent|received|charge|fee|transfer[ _-]?(in|out))$/i.test(v.trim())).length;
    return hits >= 2 && hits >= vals.length * 0.5 ? 2 + hits / vals.length : 0;
  });
  S.roles = R;
  // money or plain number?
  const ap = R.amount ? P[R.amount] : null;
  S.money = !!ap && (ap.cur > 0 || /price|amount|cost|total|fee|charge|payment|salary|balance|debit|credit|usd|eur|gbp|bid|spend|paid/i.test(R.amount));
  S.currency = detectCurrency();
}
function detectCurrency(){
  const R = S.roles;
  if (R.currency){ const v = S.records.map(r => getF(r, R.currency)).find(v => typeof v === "string" && /^[A-Z]{3}$/i.test(v)); if (v) return v.toUpperCase(); }
  if (R.amount){
    const v = S.records.slice(0, 50).map(r => getF(r, R.amount));
    const s = v.map(x => isObj(x) ? (x.currency || x.currencyCode || "") : String(x)).join(" ");
    if (/€|EUR/.test(s)) return "EUR"; if (/£|GBP/.test(s)) return "GBP"; if (/¥|JPY/.test(s)) return "JPY";
    if (/₹|INR/.test(s)) return "INR"; if (/CAD/.test(s)) return "CAD"; if (/AUD/.test(s)) return "AUD";
  }
  return "USD";
}
function pickView(){
  const R = S.roles, P = S.profile;
  if (R.amount && R.date && (P[R.amount].neg > 0 || R.direction || R.balance || /amount|debit|credit|transaction|balance|payment/i.test(R.amount + " " + S.name))) return "bank";
  if (R.image || (R.amount && S.money)) return "store";
  if (R.title) return "store";
  return "table";
}

/* Category colors: assigned once per load by frequency, so filtering never repaints them. */
const SEVERITY = {critical:"var(--critical)", high:"var(--serious)", medium:"var(--warning)", low:"var(--good)", info:"var(--s-other)", informational:"var(--s-other)"};
const SEV_ICON = {critical:"⛔", high:"▲", medium:"◆", low:"●", info:"ℹ", informational:"ℹ"};
const sevRank = v => ["critical","high","medium","low","info","informational"].indexOf(String(v).toLowerCase());
function assignCategoryColors(){
  S.catColor = {};
  const k = S.roles.category; if (!k) return;
  const counts = categoryCounts(S.records, k);
  const vals = Object.keys(counts);
  const isSev = vals.length && vals.every(v => v.toLowerCase() in SEVERITY);
  counts && Object.entries(counts).sort((a, b) => b[1] - a[1]).forEach(([v], i) => {
    S.catColor[v] = isSev ? SEVERITY[v.toLowerCase()] : (i < 8 ? SLOTS[i] : "var(--s-other)");
  });
  S.sevMode = isSev;
}
function catOf(rec, key){
  key = key || S.roles.category;
  const v = getF(rec, key);
  if (v == null || v === "") return "";
  if (Array.isArray(v)) return v.length ? String(isObj(v[0]) ? (v[0].name || JSON.stringify(v[0])) : v[0]) : "";
  if (isObj(v)) return String(v.name || v.label || v.title || JSON.stringify(v));
  return String(v);
}
function categoryCounts(recs, key){
  const c = {}; if (!key) return c;
  for (const r of recs){ const v = catOf(r, key); if (v) c[v] = (c[v] || 0) + 1; }
  return c;
}
function catChip(v){
  if (!v) return "";
  const col = S.catColor[v] || "var(--s-other)";
  const ic = S.sevMode ? (SEV_ICON[v.toLowerCase()] || "") + " " : "";
  return `<span class="chip"><span class="dot" style="background:${col}"></span>${ic}${esc(v)}</span>`;
}

/* ===================================================================
   Formatting record values
   =================================================================== */
function textOf(v){
  if (v == null) return "";
  if (typeof v === "string") return v;
  if (typeof v === "number" || typeof v === "boolean") return String(v);
  if (Array.isArray(v)) return v.map(textOf).join(", ");
  if (isObj(v)) return v.name || v.title || v.label || v.value || JSON.stringify(v);
  return String(v);
}
function titleOf(rec, i){
  const t = textOf(getF(rec, S.roles.title));
  if (t) return t;
  const firstStr = S.fields.map(k => getF(rec, k)).find(v => typeof v === "string" && v.length > 1 && v.length < 120);
  return firstStr || ("Item #" + (i + 1));
}
function amountOf(rec){
  const k = S.roles.amount; if (!k) return null;
  let n = toNum(getF(rec, k));
  if (n == null) return null;
  const d = S.roles.direction;
  if (d && n > 0){
    const dv = String(getF(rec, d) || "");
    if (/debit|withdraw|expense|purchase|payment|charge|fee|out\b|sent|transfer.?out/i.test(dv)) n = -n;
  }
  return n;
}
function dateOf(rec){
  const k = S.roles.date; if (!k) return null;
  return toDate(getF(rec, k), true);
}
function currencyOf(rec){
  const k = S.roles.currency;
  const v = k ? getF(rec, k) : null;
  if (typeof v === "string" && /^[A-Z]{3}$/i.test(v)) return v.toUpperCase();
  const a = S.roles.amount ? getF(rec, S.roles.amount) : null;
  if (isObj(a) && typeof (a.currency || a.currencyCode) === "string") return (a.currency || a.currencyCode).toUpperCase();
  return S.currency;
}
const fmtCache = {};
function money(n, cur, signed){
  if (n == null) return "";
  if (!S.money){ const s = nf2.format(n); return signed && n > 0 ? "+" + s : s; }
  cur = cur || S.currency;
  const key = cur + (signed ? "s" : "");
  if (!fmtCache[key]){
    try { fmtCache[key] = new Intl.NumberFormat(undefined, {style:"currency", currency:cur, signDisplay: signed ? "exceptZero" : "auto"}); }
    catch(e){ fmtCache[key] = new Intl.NumberFormat(undefined, {style:"currency", currency:"USD", signDisplay: signed ? "exceptZero" : "auto"}); }
  }
  return fmtCache[key].format(n);
}
function compactMoney(n){
  if (!S.money) return new Intl.NumberFormat(undefined, {notation:"compact", maximumFractionDigits:1}).format(n);
  try { return new Intl.NumberFormat(undefined, {style:"currency", currency:S.currency, notation:"compact", maximumFractionDigits:1}).format(n); }
  catch(e){ return nf0.format(n); }
}
const dfDay = new Intl.DateTimeFormat(undefined, {year:"numeric", month:"short", day:"numeric"});
const dfShort = new Intl.DateTimeFormat(undefined, {month:"short", day:"numeric"});
const dfLong = new Intl.DateTimeFormat(undefined, {weekday:"long", year:"numeric", month:"long", day:"numeric"});
function ago(d){
  const s = (Date.now() - d.getTime()) / 1000;
  if (s < 0) return dfDay.format(d);
  if (s < 3600) return Math.max(1, Math.round(s / 60)) + "m ago";
  if (s < 86400) return Math.round(s / 3600) + "h ago";
  if (s < 86400 * 30) return Math.round(s / 86400) + "d ago";
  return dfDay.format(d);
}
function placeholder(text, seed){
  const h = hashStr(seed || text);
  const a = h % 360, b = (a + 40 + (h >> 8) % 60) % 360;
  const letters = String(text).replace(/[^\p{L}\p{N} ]/gu, "").trim().split(/\s+/).slice(0, 2).map(w => w[0] || "").join("").toUpperCase() || "#";
  return `<div class="ph" style="background:linear-gradient(135deg,hsl(${a} 70% 55%),hsl(${b} 75% 42%))">${esc(letters)}</div>`;
}
function imgTag(src, alt, seed){
  return `<img loading="lazy" src="${esc(src)}" alt="${esc(alt)}" referrerpolicy="no-referrer" data-ph="${esc(alt)}" data-seed="${esc(seed)}">`;
}
// swap broken images for a placeholder
document.addEventListener("error", e => {
  const el = e.target;
  if (el.tagName === "IMG" && el.dataset.ph != null){
    const wrap = document.createElement("div"); wrap.style.cssText = "width:100%;height:100%";
    wrap.innerHTML = placeholder(el.dataset.ph, el.dataset.seed); el.replaceWith(wrap);
  }
}, true);
function stars(r){
  const full = Math.round(r * 2) / 2;
  let s = "";
  for (let i = 1; i <= 5; i++) s += full >= i ? "★" : full >= i - .5 ? "⯪" : "☆";
  return `<span class="stars" title="${r} out of 5">${s}</span>`;
}
function searchText(rec){
  if (!rec.__s) Object.defineProperty(rec, "__s", {value: JSON.stringify(rec).toLowerCase(), enumerable: false});
  return rec.__s;
}
function matchQ(rec, q){
  if (!q) return true;
  const s = searchText(rec);
  return q.toLowerCase().split(/\s+/).filter(Boolean).every(w => s.includes(w));
}
function pager(page, pages, onGo){
  if (pages <= 1) return "";
  const btn = (p, label, dis, on) => `<button data-p="${p}" ${dis ? "disabled" : ""} class="${on ? "on" : ""}">${label}</button>`;
  let h = btn(page - 1, "‹", page <= 1);
  const set = new Set([1, pages, page - 2, page - 1, page, page + 1, page + 2].filter(p => p >= 1 && p <= pages));
  let prev = 0;
  [...set].sort((a, b) => a - b).forEach(p => { if (p - prev > 1) h += `<button disabled>…</button>`; h += btn(p, p, false, p === page); prev = p; });
  h += btn(page + 1, "›", page >= pages);
  return `<div class="pager">${h}</div>`;
}
function bindPager(root, fn){ $$(".pager button[data-p]", root).forEach(b => b.onclick = () => { fn(+b.dataset.p); window.scrollTo({top: 0, behavior: "smooth"}); }); }

/* ===================================================================
   Router
   =================================================================== */
function renderView(){
  requestAnimationFrame(() => document.documentElement.style.setProperty("--topbar", $(".topbar").offsetHeight + "px"));
  $$("#tabs .tab").forEach(t => {
    t.classList.toggle("on", t.dataset.view === S.view);
    const needs = t.dataset.view !== "tree" && !S.records.length;
    t.disabled = needs;
  });
  const showShop = S.view === "store";
  $("#watchBtn").classList.toggle("hidden", !showShop);
  $("#cartBtn").classList.toggle("hidden", !showShop);
  ({store: renderStore, bank: renderBank, table: renderTable, tree: renderTree})[S.view]();
}

/* ===================================================================
   STORE VIEW
   =================================================================== */
function facetKeys(){
  const P = S.profile, N = S.sampleN || 0;
  return S.fields.filter(k => {
    const p = P[k];
    if (k === S.roles.category || k === S.roles.title || k === S.roles.id || k === S.roles.description) return false;
    const catLike = (p.str || p.bool) >= p.n * 0.8 && p.card >= 2 && p.card <= 15 && p.avgLen < 30 && p.n >= N * 0.3;
    return catLike;
  }).slice(0, 4);
}
function storeFiltered(){
  const st = S.store, R = S.roles;
  const min = st.min === "" ? null : +st.min, max = st.max === "" ? null : +st.max;
  let list = S.records.map((r, i) => ({r, i})).filter(({r}) => {
    if (st.cat && catOf(r) !== st.cat) return false;
    for (const [k, set] of Object.entries(st.facets)) if (set.length && !set.includes(catOf(r, k))) return false;
    if (min != null || max != null){
      const a = amountOf(r);
      if (a == null) return false;
      if (min != null && a < min) return false;
      if (max != null && a > max) return false;
    }
    return matchQ(r, st.q);
  });
  const by = st.sort;
  const cmpNum = (f, dir) => (a, b) => { const x = f(a.r), y = f(b.r); if (x == null) return 1; if (y == null) return -1; return (x - y) * dir; };
  if (by === "priceAsc") list.sort(cmpNum(amountOf, 1));
  else if (by === "priceDesc") list.sort(cmpNum(amountOf, -1));
  else if (by === "new") list.sort(cmpNum(r => { const d = dateOf(r); return d ? d.getTime() : null; }, -1));
  else if (by === "az") list.sort((a, b) => titleOf(a.r, a.i).localeCompare(titleOf(b.r, b.i)));
  else if (by === "rating") list.sort(cmpNum(r => toNum(getF(r, R.rating)), -1));
  return list;
}
function renderStore(){
  const st = S.store, R = S.roles;
  const cats = categoryCounts(S.records, R.category);
  const catOpts = Object.entries(cats).sort(S.sevMode ? (a, b) => sevRank(a[0]) - sevRank(b[0]) : (a, b) => b[1] - a[1]);
  const list = storeFiltered();
  const per = 48, pages = Math.max(1, Math.ceil(list.length / per));
  st.page = Math.min(st.page, pages);
  const slice = list.slice((st.page - 1) * per, st.page * per);
  const fk = facetKeys();
  const amounts = S.records.map(amountOf).filter(n => n != null);
  const lo = amounts.length ? Math.min(...amounts) : 0, hi = amounts.length ? Math.max(...amounts) : 0;
  const v = $("#view");
  v.innerHTML = `
    <div class="store-head">
      <form class="store-search" id="sForm">
        <input id="sQ" placeholder="Search for anything" value="${esc(st.q)}" autocomplete="off">
        ${R.category ? `<select id="sCat"><option value="">All categories</option>${catOpts.map(([c]) => `<option ${c === st.cat ? "selected" : ""}>${esc(c)}</option>`).join("")}</select>` : ""}
        <button type="submit">Search</button>
      </form>
    </div>
    <div class="store-grid-wrap">
      <aside class="facets">
        ${R.category ? `<div class="facet"><h4>${esc(prettyKey(R.category))}</h4>
          <label><input type="radio" name="fcat" value="" ${!st.cat ? "checked" : ""}> All <span class="c">${nf0.format(S.records.length)}</span></label>
          ${catOpts.slice(0, st.allCats ? 999 : 10).map(([c, n]) => `<label><input type="radio" name="fcat" value="${esc(c)}" ${c === st.cat ? "checked" : ""}><span class="dot" style="background:${S.catColor[c]}"></span>${esc(c)}<span class="c">${nf0.format(n)}</span></label>`).join("")}
          ${catOpts.length > 10 ? `<button class="more" id="moreCats">${st.allCats ? "Show less" : "See all " + catOpts.length}</button>` : ""}
        </div>` : ""}
        ${R.amount ? `<div class="facet"><h4>${S.money ? "Price" : esc(prettyKey(R.amount))}</h4>
          <div class="range"><input class="input" id="pMin" type="number" step="any" placeholder="${esc(compactMoney(lo))}" value="${esc(st.min)}">
          <span class="muted">to</span><input class="input" id="pMax" type="number" step="any" placeholder="${esc(compactMoney(hi))}" value="${esc(st.max)}"></div></div>` : ""}
        ${fk.map(k => { const c = categoryCounts(S.records, k); const sel = st.facets[k] || [];
          return `<div class="facet"><h4>${esc(prettyKey(k))}</h4>${Object.entries(c).sort((a, b) => b[1] - a[1]).map(([val, n]) =>
            `<label><input type="checkbox" data-facet="${esc(k)}" value="${esc(val)}" ${sel.includes(val) ? "checked" : ""}> ${esc(val)}<span class="c">${nf0.format(n)}</span></label>`).join("")}</div>`; }).join("")}
        ${(st.q || st.cat || st.min || st.max || Object.values(st.facets).some(a => a.length)) ? `<button class="btn sm" id="clearF">Clear all filters</button>` : ""}
      </aside>
      <section>
        <div class="store-head">
          <h1>${nf0.format(list.length)} result${list.length === 1 ? "" : "s"}${st.q ? ` for <span style="color:var(--accent)">${esc(st.q)}</span>` : ""}</h1>
          <div class="spacer"></div>
          <select class="input" id="sSort" style="padding:6px 10px">
            <option value="best">Sort: Best match</option>
            ${R.amount ? `<option value="priceAsc">${S.money ? "Price" : "Value"}: lowest first</option><option value="priceDesc">${S.money ? "Price" : "Value"}: highest first</option>` : ""}
            ${R.date ? `<option value="new">Newest first</option>` : ""}
            ${R.rating ? `<option value="rating">Top rated</option>` : ""}
            <option value="az">Name: A–Z</option>
          </select>
          <div class="tabs"><button class="tab ${st.layout === "grid" ? "on" : ""}" data-lay="grid" title="Grid">▦</button><button class="tab ${st.layout === "list" ? "on" : ""}" data-lay="list" title="List">☰</button></div>
        </div>
        ${slice.length ? `<div class="grid ${st.layout === "list" ? "list" : ""}">${slice.map(({r, i}) => itemCard(r, i)).join("")}</div>`
          : `<div class="empty"><div class="big">🔍</div><h3>No matches</h3><p>Try fewer words or clear the filters.</p></div>`}
        ${pager(st.page, pages)}
      </section>
    </div>`;
  $("#sSort").value = st.sort;
  $("#sForm").onsubmit = e => { e.preventDefault(); st.q = $("#sQ").value.trim(); if ($("#sCat")) st.cat = $("#sCat").value; st.page = 1; renderStore(); };
  $("#sQ").oninput = debounce(() => { st.q = $("#sQ").value.trim(); st.page = 1; const pos = $("#sQ").selectionStart; renderStore(); const q = $("#sQ"); q.focus(); q.setSelectionRange(pos, pos); }, 250);
  if ($("#sCat")) $("#sCat").onchange = () => { st.cat = $("#sCat").value; st.page = 1; renderStore(); };
  $$('input[name="fcat"]').forEach(x => x.onchange = () => { st.cat = x.value; st.page = 1; renderStore(); });
  $$("input[data-facet]").forEach(x => x.onchange = () => {
    const k = x.dataset.facet, arr = new Set(st.facets[k] || []);
    x.checked ? arr.add(x.value) : arr.delete(x.value); st.facets[k] = [...arr]; st.page = 1; renderStore();
  });
  const pr = debounce(() => { st.min = $("#pMin").value; st.max = $("#pMax").value; st.page = 1; renderStore(); }, 500);
  if ($("#pMin")){ $("#pMin").oninput = pr; $("#pMax").oninput = pr; }
  if ($("#moreCats")) $("#moreCats").onclick = () => { st.allCats = !st.allCats; renderStore(); };
  if ($("#clearF")) $("#clearF").onclick = () => { Object.assign(st, {q:"", cat:"", facets:{}, min:"", max:"", page:1}); renderStore(); };
  $("#sSort").onchange = () => { st.sort = $("#sSort").value; st.page = 1; renderStore(); };
  $$("[data-lay]").forEach(b => b.onclick = () => { st.layout = b.dataset.lay; renderStore(); });
  $$(".item").forEach(el => el.onclick = e => {
    const i = +el.dataset.i;
    if (e.target.closest(".heart")){ toggleWatch(i); e.target.closest(".heart").classList.toggle("on", S.watch.has(i)); e.target.closest(".heart").innerHTML = S.watch.has(i) ? "♥" : "♡"; return; }
    openItem(i);
  });
  bindPager(v, p => { st.page = p; renderStore(); });
}
function prettyKey(k){
  const parts = k.split(".");
  let last = parts.pop().replace(/^_+/, "");
  if (parts.length && /^(name|value|id|code|label|title|type|amount)$/i.test(last)) last = parts.pop() + " " + last;
  return last.replace(/([a-z])([A-Z])/g, "$1 $2").replace(/[_-]+/g, " ").replace(/^\w/, c => c.toUpperCase());
}
function itemCard(r, i){
  const R = S.roles, t = titleOf(r, i), imgs = imagesOf(r), a = amountOf(r), d = dateOf(r);
  const cat = catOf(r), sub = textOf(getF(r, R.subtitle)), rating = R.rating ? toNum(getF(r, R.rating)) : null;
  const w = S.watch.has(i);
  return `<article class="item" data-i="${i}">
    <div class="img">${imgs[0] ? imgTag(imgs[0], t, String(i)) : placeholder(t, String(i))}
      <button class="heart ${w ? "on" : ""}" title="Watch" aria-label="Watch">${w ? "♥" : "♡"}</button></div>
    <div class="body">
      <div class="t">${esc(t)}</div>
      ${sub ? `<div class="sub">${esc(sub)}</div>` : ""}
      ${rating != null ? `<div class="meta">${stars(rating)} <span>${nf2.format(rating)}</span></div>` : ""}
      <div class="meta">${catChip(cat)}${d ? `<span>· ${esc(ago(d))}</span>` : ""}</div>
      ${a != null ? `<div class="price num">${esc(money(a, currencyOf(r)))}</div>` : ""}
    </div></article>`;
}
function toggleWatch(i){
  S.watch.has(i) ? S.watch.delete(i) : S.watch.add(i);
  LS.set("watch:" + S.name, [...S.watch]); updateCounters();
  toast(S.watch.has(i) ? "Added to your watchlist" : "Removed from watchlist");
}
function addToCart(i){
  const line = S.cart.find(l => l.i === i);
  line ? line.q++ : S.cart.push({i, q: 1});
  LS.set("cart:" + S.name, S.cart); updateCounters(); toast("Added to cart");
}
function updateCounters(){
  const w = S.watch.size, c = S.cart.reduce((s, l) => s + l.q, 0);
  $("#watchN").textContent = w; $("#watchN").classList.toggle("hidden", !w);
  $("#cartN").textContent = c; $("#cartN").classList.toggle("hidden", !c);
}

function specRows(rec){
  const rows = [];
  const walk = (v, key, depth) => {
    if (isObj(v) && depth < 2 && Object.keys(v).length <= 12){ for (const [k, x] of Object.entries(v)) walk(x, key ? key + "." + k : k, depth + 1); return; }
    let shown;
    if (v == null || v === "") shown = `<span class="muted">—</span>`;
    else if (typeof v === "boolean") shown = v ? "✅ Yes" : "❌ No";
    else if (Array.isArray(v) && v.every(x => typeof x !== "object")) shown = v.length ? v.map(x => `<span class="chip">${esc(x)}</span>`).join(" ") : `<span class="muted">none</span>`;
    else if (typeof v === "object") shown = `<code style="font-size:12px">${esc(JSON.stringify(v).slice(0, 300))}${JSON.stringify(v).length > 300 ? "…" : ""}</code>`;
    else if (typeof v === "string" && /^https?:\/\//i.test(v)) shown = `<a href="${esc(v)}" target="_blank" rel="noopener noreferrer">${esc(v.length > 70 ? v.slice(0, 70) + "…" : v)}</a>`;
    else { const d = toDate(v, /date|time|_at$|At$/i.test(key)); shown = d && typeof v !== "number" ? esc(dfLong.format(d)) + ` <span class="muted">(${esc(v)})</span>` : esc(String(v)).replace(/\n/g, "<br>"); }
    rows.push(`<tr><td>${esc(prettyKey(key))}<div class="muted" style="font-size:11px">${esc(key)}</div></td><td>${shown}</td></tr>`);
  };
  for (const [k, v] of Object.entries(rec)) walk(v, k, 0);
  return rows.join("");
}

function openItem(i){
  const r = S.records[i], R = S.roles, t = titleOf(r, i), imgs = imagesOf(r), a = amountOf(r), d = dateOf(r);
  const sub = textOf(getF(r, R.subtitle)), desc = textOf(getF(r, R.description)), rating = R.rating ? toNum(getF(r, R.rating)) : null;
  const html = `<div class="modal" role="dialog" aria-label="${esc(t)}">
    <div style="display:flex;align-items:center;padding:14px 20px;border-bottom:1px solid var(--border)">
      <span class="muted">${R.category ? esc(prettyKey(R.category)) + " › " + esc(catOf(r) || "—") : "Item " + (i + 1) + " of " + nf0.format(S.records.length)}</span>
      <button class="x" data-close>✕</button></div>
    <div class="detail">
      <div>
        <div class="hero" id="heroBox">${imgs[0] ? `<img src="${esc(imgs[0])}" alt="${esc(t)}" referrerpolicy="no-referrer" data-ph="${esc(t)}" data-seed="${i}">` : placeholder(t, String(i))}</div>
        ${imgs.length > 1 ? `<div class="thumbs">${imgs.map((s, j) => `<img src="${esc(s)}" data-src="${esc(s)}" class="${j ? "" : "on"}" referrerpolicy="no-referrer" alt="">`).join("")}</div>` : ""}
      </div>
      <div>
        <h2>${esc(t)}</h2>
        ${sub ? `<div class="muted">${esc(prettyKey(R.subtitle))}: <b style="color:var(--text)">${esc(sub)}</b></div>` : ""}
        ${rating != null ? `<div style="margin-top:6px">${stars(rating)} <span class="muted">${nf2.format(rating)} / 5</span></div>` : ""}
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:10px">${catChip(catOf(r))}${d ? `<span class="chip">🕒 ${esc(dfDay.format(d))}</span>` : ""}${R.id && getF(r, R.id) != null ? `<span class="chip"># ${esc(textOf(getF(r, R.id)))}</span>` : ""}</div>
        ${a != null ? `<div class="price num">${esc(money(a, currencyOf(r)))}</div>` : `<div style="height:14px"></div>`}
        <div class="cta">
          <button class="btn primary" data-buy>Buy It Now</button>
          <button class="btn" data-cart>🛒 Add to cart</button>
          <button class="btn" data-watch>${S.watch.has(i) ? "♥ Watching" : "♡ Add to watchlist"}</button>
        </div>
        ${desc ? `<p style="white-space:pre-wrap">${esc(desc.length > 900 ? desc.slice(0, 900) + "…" : desc)}</p>` : ""}
        <details open><summary>Item specifics</summary><table class="specs">${specRows(r)}</table></details>
        <details><summary>Raw JSON</summary><pre class="raw">${esc(JSON.stringify(r, null, 2))}</pre>
          <button class="btn sm" data-copy style="margin-top:8px">Copy JSON</button></details>
        <div style="display:flex;justify-content:space-between;margin-top:16px">
          <button class="btn sm" data-nav="-1" ${i <= 0 ? "disabled" : ""}>‹ Previous</button>
          <button class="btn sm" data-nav="1" ${i >= S.records.length - 1 ? "disabled" : ""}>Next ›</button></div>
      </div>
    </div></div>`;
  const sc = overlay(html);
  $$(".thumbs img", sc).forEach(im => im.onclick = () => {
    $$(".thumbs img", sc).forEach(x => x.classList.remove("on")); im.classList.add("on");
    $("#heroBox", sc).innerHTML = `<img src="${esc(im.dataset.src)}" alt="" referrerpolicy="no-referrer" data-ph="${esc(t)}" data-seed="${i}">`;
  });
  $("[data-buy]", sc).onclick = () => { addToCart(i); closeOverlay(); openCart(); };
  $("[data-cart]", sc).onclick = () => addToCart(i);
  $("[data-watch]", sc).onclick = e => { toggleWatch(i); e.target.textContent = S.watch.has(i) ? "♥ Watching" : "♡ Add to watchlist"; if (S.view === "store") renderStore(); };
  $("[data-copy]", sc).onclick = () => navigator.clipboard.writeText(JSON.stringify(r, null, 2)).then(() => toast("Copied"));
  $$("[data-nav]", sc).forEach(b => b.onclick = () => { closeOverlay(); openItem(i + +b.dataset.nav); });
}
function overlay(inner, right){
  closeOverlay();
  const sc = document.createElement("div");
  sc.className = "scrim" + (right ? " right" : ""); sc.id = "scrim";
  sc.innerHTML = inner;
  sc.addEventListener("click", e => { if (e.target === sc || e.target.closest("[data-close]")) closeOverlay(); });
  document.body.appendChild(sc); document.body.style.overflow = "hidden";
  return sc;
}
function closeOverlay(){ const s = $("#scrim"); if (s){ s.remove(); document.body.style.overflow = ""; } }
document.addEventListener("keydown", e => {
  if (e.key === "Escape") closeOverlay();
  if (e.key === "/" && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)){
    const q = $("#sQ") || $("#bQ") || $("#tQ") || $("#trQ"); if (q){ e.preventDefault(); q.focus(); }
  }
});

function openCart(){
  const lines = S.cart.filter(l => S.records[l.i]);
  const total = lines.reduce((s, l) => s + (amountOf(S.records[l.i]) || 0) * l.q, 0);
  const sc = overlay(`<div class="drawer"><div class="dh"><b style="font-size:18px">🛒 Your cart</b><span class="muted">${lines.reduce((s, l) => s + l.q, 0)} items</span><button class="x" data-close>✕</button></div>
    <div class="db">${lines.length ? lines.map(l => { const r = S.records[l.i], t = titleOf(r, l.i), im = imagesOf(r)[0], a = amountOf(r);
      return `<div class="cart-line"><div class="th">${im ? imgTag(im, t, String(l.i)) : placeholder(t, String(l.i))}</div>
        <div style="flex:1;min-width:0"><div style="font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(t)}</div>
        <div class="muted" style="display:flex;gap:6px;align-items:center;margin-top:4px">Qty <button class="btn sm" data-dec="${l.i}">−</button><b>${l.q}</b><button class="btn sm" data-inc="${l.i}">+</button></div></div>
        <b class="num">${a != null ? esc(money(a * l.q, currencyOf(r))) : ""}</b></div>`; }).join("")
      : `<div class="empty"><div class="big">🛒</div><p>Your cart is empty.</p></div>`}</div>
    ${lines.length ? `<div style="padding:18px 20px;border-top:1px solid var(--border)"><div style="display:flex;justify-content:space-between;font-size:18px;margin-bottom:12px"><span>Subtotal</span><b class="num">${esc(money(total))}</b></div>
      <button class="btn primary" style="width:100%;justify-content:center;padding:12px" data-checkout>Check out</button>
      <button class="btn ghost sm" style="width:100%;justify-content:center;margin-top:6px" data-clear>Empty cart</button></div>` : ""}</div>`, true);
  const save = () => { S.cart = S.cart.filter(l => l.q > 0); LS.set("cart:" + S.name, S.cart); updateCounters(); openCart(); };
  $$("[data-inc]", sc).forEach(b => b.onclick = () => { S.cart.find(l => l.i === +b.dataset.inc).q++; save(); });
  $$("[data-dec]", sc).forEach(b => b.onclick = () => { S.cart.find(l => l.i === +b.dataset.dec).q--; save(); });
  if ($("[data-clear]", sc)) $("[data-clear]", sc).onclick = () => { S.cart = []; save(); };
  if ($("[data-checkout]", sc)) $("[data-checkout]", sc).onclick = () => { S.cart = []; LS.set("cart:" + S.name, []); updateCounters(); closeOverlay(); toast("🎉 Order placed (just for fun — nothing was bought)"); };
}
function openWatch(){
  const ids = [...S.watch].filter(i => S.records[i]);
  overlay(`<div class="drawer"><div class="dh"><b style="font-size:18px">♥ Watchlist</b><span class="muted">${ids.length}</span><button class="x" data-close>✕</button></div>
    <div class="db">${ids.length ? ids.map(i => { const r = S.records[i], t = titleOf(r, i), im = imagesOf(r)[0], a = amountOf(r);
      return `<div class="cart-line" data-open="${i}" style="cursor:pointer"><div class="th">${im ? imgTag(im, t, String(i)) : placeholder(t, String(i))}</div>
      <div style="flex:1;min-width:0;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(t)}</div><b class="num">${a != null ? esc(money(a, currencyOf(r))) : ""}</b></div>`; }).join("")
      : `<div class="empty"><div class="big">♡</div><p>Tap the heart on any item to watch it.</p></div>`}</div></div>`, true);
  $$("[data-open]").forEach(el => el.onclick = () => openItem(+el.dataset.open));
}

/* ===================================================================
   BANK VIEW
   =================================================================== */
function bankRows(){
  return S.records.map((r, i) => ({r, i, a: amountOf(r), d: dateOf(r), c: catOf(r), t: titleOf(r, i)}));
}
function renderBank(){
  const R = S.roles, st = S.bank;
  if (!R.amount){
    $("#view").innerHTML = `<div class="card empty"><div class="big">🏦</div><h3>No amount field found</h3><p>The bank view needs a numeric field (amount, price, value…). Click <b>⚙ Fields</b> to pick one.</p></div>`;
    return;
  }
  const all = bankRows();
  // running balance: chronological order
  // files are often newest-first; keep same-day entries in true time order
  const dated = all.filter(x => x.d);
  const newestFirst = dated.length > 1 && dated[0].d > dated[dated.length - 1].d;
  const tie = (x, y) => newestFirst ? y.i - x.i : x.i - y.i;
  const chrono = all.slice().sort((x, y) => (x.d && y.d && x.d - y.d) || tie(x, y));
  let run = 0;
  const hasBal = !!R.balance;
  chrono.forEach(x => {
    if (hasBal){ const b = toNum(getF(x.r, R.balance)); x.bal = b != null ? b : (run += (x.a || 0)); if (b != null) run = b; }
    else { run += (x.a || 0); x.bal = run; }
  });
  const allPos = all.every(x => (x.a || 0) >= 0);
  const inflow = all.reduce((s, x) => s + (x.a > 0 ? x.a : 0), 0);
  const outflow = all.reduce((s, x) => s + (x.a < 0 ? -x.a : 0), 0);
  const closing = chrono.length ? chrono[chrono.length - 1].bal : 0;
  const dates = all.map(x => x.d).filter(Boolean);
  const dMin = dates.length ? new Date(Math.min(...dates)) : null, dMax = dates.length ? new Date(Math.max(...dates)) : null;
  // filter
  const from = st.from ? new Date(st.from + "T00:00:00") : null, to = st.to ? new Date(st.to + "T23:59:59") : null;
  let rows = all.filter(x => (!st.cat || x.c === st.cat) && (!from || (x.d && x.d >= from)) && (!to || (x.d && x.d <= to)) && matchQ(x.r, st.q));
  const dir = st.dir;
  const key = {date: x => x.d ? x.d.getTime() : x.i, amount: x => x.a == null ? -Infinity : x.a, desc: x => x.t.toLowerCase(), cat: x => x.c.toLowerCase(), bal: x => x.bal}[st.sort] || (x => x.i);
  rows.sort((p, q) => { const a = key(p), b = key(q); return (a < b ? -1 : a > b ? 1 : 0) * dir || p.i - q.i; });
  const fIn = rows.reduce((s, x) => s + (x.a > 0 ? x.a : 0), 0), fOut = rows.reduce((s, x) => s + (x.a < 0 ? -x.a : 0), 0);
  const per = 100, pages = Math.max(1, Math.ceil(rows.length / per));
  st.page = Math.min(st.page, pages);
  const slice = rows.slice((st.page - 1) * per, st.page * per);
  // category totals for the bar chart
  const catTot = {};
  all.forEach(x => { if (x.a == null) return; const v = allPos ? x.a : (x.a < 0 ? -x.a : 0); if (!v) return; const c = x.c || "Uncategorized"; catTot[c] = (catTot[c] || 0) + v; });
  const catList = Object.entries(catTot).sort((a, b) => b[1] - a[1]);
  const top = catList.slice(0, 7); if (catList.length > 7) top.push(["Other", catList.slice(7).reduce((s, x) => s + x[1], 0)]);
  const topMax = top.length ? Math.max(...top.map(x => x[1])) : 1;
  const acctName = S.name.replace(/\.(json|txt)$/i, "").replace(/[_-]+/g, " ");
  const last4 = String(hashStr(S.name) % 10000).padStart(4, "0");
  const groupByDay = st.sort === "date" && R.date;

  $("#view").innerHTML = `
    <div class="bank-hero">
      <div class="acct">
        <div class="row" style="align-items:flex-start"><span class="lbl">${hasBal ? "Current balance" : allPos ? "Total" : "Net balance"}</span><span style="font-size:22px">◉◉</span></div>
        <div class="bal num">${esc(money(closing))}</div>
        <div class="row"><div><div class="name">${esc(acctName)}</div><div style="opacity:.7">•••• ${last4}</div></div>
          <div style="text-align:right;opacity:.85">${dMin ? esc(dfShort.format(dMin)) + " – " + esc(dfDay.format(dMax)) : nf0.format(all.length) + " entries"}</div></div>
      </div>
      <div class="kpis">
        <div class="card kpi"><div class="k">⬇ Money in</div><div class="v num" style="color:var(--pos)">${esc(money(inflow))}</div><div class="d">${nf0.format(all.filter(x => x.a > 0).length)} credits</div></div>
        <div class="card kpi"><div class="k">⬆ Money out</div><div class="v num">${esc(money(outflow))}</div><div class="d">${nf0.format(all.filter(x => x.a < 0).length)} debits</div></div>
        <div class="card kpi"><div class="k">⇄ Transactions</div><div class="v num">${nf0.format(all.length)}</div><div class="d">${dMin ? Math.max(1, Math.round((dMax - dMin) / 864e5)) + " days of history" : "no dates found"}</div></div>
        <div class="card kpi"><div class="k">Ø Average</div><div class="v num">${esc(money(all.length ? all.reduce((s, x) => s + (x.a || 0), 0) / all.length : 0))}</div><div class="d">per transaction</div></div>
      </div>
    </div>
    <div class="bank-charts">
      <div class="card panel"><h3>${hasBal ? "Balance" : allPos ? "Cumulative total" : "Running balance"}</h3>
        <div class="sub">${R.date ? "Over time · hover for details" : "In file order · hover for details"}</div>
        <div class="chart" id="balChart"></div></div>
      <div class="card panel"><h3>${allPos ? "Total by " : "Spending by "}${esc(R.category ? prettyKey(R.category).toLowerCase() : "category")}</h3>
        <div class="sub">${R.category ? "Click a bar to filter the ledger" : "No category field — pick one in ⚙ Fields"}</div>
        <div class="bars">${top.map(([c, v]) => `<div class="bar-row ${st.cat === c ? "on" : ""}" data-cat="${esc(c)}" title="${esc(c)}: ${esc(money(v))}">
          <div class="lab">${esc(c)}</div><div class="track"><div class="fill" style="width:${(v / topMax * 100).toFixed(1)}%"></div></div><div class="val num">${esc(compactMoney(v))}</div></div>`).join("") || `<div class="muted">Nothing to show</div>`}</div>
      </div>
    </div>
    <div class="card panel">
      <div class="ledger-tools">
        <h3 style="margin:0 8px 0 0">Transactions</h3>
        <input class="input" id="bQ" placeholder="Search transactions  ( / )" value="${esc(st.q)}" style="flex:1;min-width:200px">
        ${R.category ? `<select class="input" id="bCat"><option value="">Any ${esc(prettyKey(R.category).toLowerCase())}</option>${Object.keys(categoryCounts(S.records, R.category)).sort().map(c => `<option ${c === st.cat ? "selected" : ""}>${esc(c)}</option>`).join("")}</select>` : ""}
        ${R.date ? `<input class="input" type="date" id="bFrom" value="${esc(st.from)}" title="From"><input class="input" type="date" id="bTo" value="${esc(st.to)}" title="To">` : ""}
        <button class="btn sm" id="bCsv">⇩ CSV</button>
      </div>
      <div class="muted" style="margin-bottom:8px">${nf0.format(rows.length)} shown · <span style="color:var(--pos)">+${esc(money(fIn))}</span> in · −${esc(money(fOut))} out
        ${(st.q || st.cat || st.from || st.to) ? ` · <a href="#" id="bClear">clear filters</a>` : ""}</div>
      <table class="ledger">
        <thead><tr>
          ${R.date ? `<th data-s="date">Date ${arrow("date")}</th>` : ""}
          <th data-s="desc">Description ${arrow("desc")}</th>
          ${R.category ? `<th data-s="cat">${esc(prettyKey(R.category))} ${arrow("cat")}</th>` : ""}
          <th data-s="amount" class="r">Amount ${arrow("amount")}</th>
          <th data-s="bal" class="r">Balance ${arrow("bal")}</th>
        </tr></thead>
        <tbody>${ledgerRows(slice, groupByDay)}</tbody>
      </table>
      ${rows.length ? "" : `<div class="empty"><div class="big">🧾</div><p>No transactions match.</p></div>`}
      ${pager(st.page, pages)}
    </div>`;

  drawBalance($("#balChart"), chrono);
  const rer = () => { st.page = 1; renderBank(); };
  $("#bQ").oninput = debounce(() => { st.q = $("#bQ").value.trim(); const pos = $("#bQ").selectionStart; rer(); const q = $("#bQ"); q.focus(); q.setSelectionRange(pos, pos); }, 250);
  if ($("#bCat")) $("#bCat").onchange = () => { st.cat = $("#bCat").value; rer(); };
  if ($("#bFrom")){ $("#bFrom").onchange = () => { st.from = $("#bFrom").value; rer(); }; $("#bTo").onchange = () => { st.to = $("#bTo").value; rer(); }; }
  if ($("#bClear")) $("#bClear").onclick = e => { e.preventDefault(); Object.assign(st, {q:"", cat:"", from:"", to:""}); rer(); };
  $$(".bar-row[data-cat]").forEach(b => b.onclick = () => { if (!R.category || b.dataset.cat === "Other" || b.dataset.cat === "Uncategorized") return; st.cat = st.cat === b.dataset.cat ? "" : b.dataset.cat; rer(); });
  $$(".ledger th[data-s]").forEach(th => th.onclick = () => { const s = th.dataset.s; if (st.sort === s) st.dir *= -1; else { st.sort = s; st.dir = s === "desc" || s === "cat" ? 1 : -1; } renderBank(); });
  $$(".ledger tbody tr[data-i]").forEach(tr => tr.onclick = () => openTxn(+tr.dataset.i, all));
  $("#bCsv").onclick = () => downloadCSV(rows.map(x => x.r), S.name.replace(/\.\w+$/, "") + "-transactions.csv");
  bindPager($("#view"), p => { st.page = p; renderBank(); });
}
function arrow(k){ return S.bank.sort === k ? (S.bank.dir > 0 ? "▲" : "▼") : ""; }
function ledgerRows(slice, groupByDay){
  const R = S.roles; let lastDay = "", h = "";
  const cols = 3 + (R.date ? 1 : 0) + (R.category ? 1 : 0);
  for (const x of slice){
    if (groupByDay && x.d){
      const day = dfLong.format(x.d);
      if (day !== lastDay){ h += `<tr class="dayhead"><td colspan="${cols}">${esc(day)}</td></tr>`; lastDay = day; }
    }
    const sub = textOf(getF(x.r, R.subtitle)) || (R.id ? textOf(getF(x.r, R.id)) : "");
    const col = x.c ? (S.catColor[x.c] || "var(--s-other)") : "var(--s-other)";
    const cls = x.a > 0 ? "pos" : "neg";
    h += `<tr data-i="${x.i}">
      ${R.date ? `<td class="muted num" style="white-space:nowrap">${x.d ? esc(dfShort.format(x.d)) : "—"}</td>` : ""}
      <td><div style="display:flex;gap:12px;align-items:center"><div class="ico" style="background:${col}">${esc((x.t.match(/[\p{L}\p{N}]/u) || ["#"])[0].toUpperCase())}</div>
        <div class="desc" style="min-width:0"><b>${esc(x.t)}</b>${sub ? `<span>${esc(sub)}</span>` : ""}</div></div></td>
      ${R.category ? `<td>${catChip(x.c)}</td>` : ""}
      <td class="r"><span class="amt num ${cls}">${x.a == null ? "—" : (x.a > 0 ? "↓ " : "↑ ") + esc(money(x.a, currencyOf(x.r), true))}</span></td>
      <td class="r muted num">${esc(money(x.bal))}</td></tr>`;
  }
  return h;
}
function openTxn(i, all){
  const x = all.find(y => y.i === i), r = x.r;
  overlay(`<div class="drawer"><div class="dh"><b style="font-size:18px">Transaction details</b><button class="x" data-close>✕</button></div>
    <div class="db">
      <div style="text-align:center;padding:10px 0 20px">
        <div class="ico" style="width:56px;height:56px;border-radius:18px;margin:0 auto 10px;display:grid;place-items:center;color:#fff;font-weight:800;font-size:22px;background:${x.c ? (S.catColor[x.c] || "var(--s-other)") : "var(--s-other)"}">${esc((x.t.match(/[\p{L}\p{N}]/u) || ["#"])[0].toUpperCase())}</div>
        <div style="font-size:18px;font-weight:700">${esc(x.t)}</div>
        <div class="amt num ${x.a > 0 ? "pos" : "neg"}" style="font-size:34px;margin:6px 0">${x.a == null ? "—" : esc(money(x.a, currencyOf(r), true))}</div>
        <div class="muted">${x.d ? esc(dfLong.format(x.d)) : ""}</div>
        <div style="margin-top:8px">${catChip(x.c)}</div>
      </div>
      <table class="specs">${specRows(r)}</table>
      <details><summary>Raw JSON</summary><pre class="raw">${esc(JSON.stringify(r, null, 2))}</pre></details>
    </div></div>`, true);
}

/* Running-balance line chart (SVG), with a crosshair tooltip. */
function drawBalance(el, chrono){
  const pts = chrono.map((x, k) => ({x: x.d ? x.d.getTime() : k, y: x.bal, row: x})).filter(p => p.y != null && isFinite(p.y));
  if (pts.length < 2){ el.innerHTML = `<div class="muted" style="padding:30px 0">Not enough points to draw.</div>`; return; }
  const W = Math.max(320, el.clientWidth || 640), H = 240, m = {l: 64, r: 14, t: 12, b: 28};
  const xs = pts.map(p => p.x), ys = pts.map(p => p.y);
  let x0 = Math.min(...xs), x1 = Math.max(...xs); if (x0 === x1) x1 = x0 + 1;
  let y0 = Math.min(0, ...ys), y1 = Math.max(0, ...ys); if (y0 === y1) y1 = y0 + 1;
  const pad = (y1 - y0) * 0.08; y1 += pad; if (y0 < 0) y0 -= pad;
  const X = v => m.l + (v - x0) / (x1 - x0) * (W - m.l - m.r);
  const Y = v => m.t + (1 - (v - y0) / (y1 - y0)) * (H - m.t - m.b);
  const ticks = niceTicks(y0, y1, 4);
  const isTime = !!chrono[0].d;
  const xt = []; for (let k = 0; k <= 4; k++) xt.push(x0 + (x1 - x0) * k / 4);
  // step line: balance holds until the next transaction
  let d = `M${X(pts[0].x).toFixed(1)},${Y(pts[0].y).toFixed(1)}`;
  for (let k = 1; k < pts.length; k++) d += `L${X(pts[k].x).toFixed(1)},${Y(pts[k - 1].y).toFixed(1)}L${X(pts[k].x).toFixed(1)},${Y(pts[k].y).toFixed(1)}`;
  const area = d + `L${X(pts[pts.length - 1].x).toFixed(1)},${Y(Math.max(0, y0)).toFixed(1)}L${X(pts[0].x).toFixed(1)},${Y(Math.max(0, y0)).toFixed(1)}Z`;
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="Balance chart">
    <defs><linearGradient id="ga" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--s1)" stop-opacity=".22"/><stop offset="1" stop-color="var(--s1)" stop-opacity="0"/></linearGradient></defs>
    ${ticks.map(t => `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(t)}" y2="${Y(t)}" stroke="var(--grid)" stroke-width="1"/>
      <text x="${m.l - 8}" y="${Y(t) + 4}" text-anchor="end" font-size="11" fill="var(--text-2)">${esc(compactMoney(t))}</text>`).join("")}
    ${y0 < 0 ? `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--axis)" stroke-width="1"/>` : ""}
    ${xt.map((t, k) => `<text x="${X(t)}" y="${H - 8}" text-anchor="${k === 0 ? "start" : k === 4 ? "end" : "middle"}" font-size="11" fill="var(--text-2)">${isTime ? esc(dfShort.format(new Date(t))) : "#" + Math.round(t + 1)}</text>`).join("")}
    <path d="${area}" fill="url(#ga)"/>
    <path d="${d}" fill="none" stroke="var(--s1)" stroke-width="2" stroke-linejoin="round"/>
    <line id="cx" y1="${m.t}" y2="${H - m.b}" stroke="var(--axis)" stroke-width="1" visibility="hidden"/>
    <circle id="cd" r="5" fill="var(--s1)" stroke="var(--surface)" stroke-width="2" visibility="hidden"/>
    <rect x="${m.l}" y="${m.t}" width="${W - m.l - m.r}" height="${H - m.t - m.b}" fill="transparent" id="hit"/>
  </svg><div class="tip hidden" id="ctip"></div>`;
  const svg = $("svg", el), tip = $("#ctip", el), cx = $("#cx", el), cd = $("#cd", el);
  const move = e => {
    const rect = svg.getBoundingClientRect();
    const px = (e.clientX - rect.left) * (W / rect.width);
    const xv = x0 + (px - m.l) / (W - m.l - m.r) * (x1 - x0);
    let lo = 0, hi = pts.length - 1;
    while (lo < hi){ const mid = (lo + hi + 1) >> 1; if (pts[mid].x <= xv) lo = mid; else hi = mid - 1; }
    const p = pts[lo];
    const sx = X(p.x), sy = Y(p.y);
    cx.setAttribute("x1", sx); cx.setAttribute("x2", sx); cx.setAttribute("visibility", "visible");
    cd.setAttribute("cx", sx); cd.setAttribute("cy", sy); cd.setAttribute("visibility", "visible");
    tip.classList.remove("hidden");
    tip.style.left = (sx / W * rect.width) + "px"; tip.style.top = (sy / H * rect.height) + "px";
    const a = p.row.a;
    tip.innerHTML = `<b class="num">${esc(money(p.y))}</b>${p.row.d ? esc(dfDay.format(p.row.d)) : "Entry #" + (p.row.i + 1)}<br>
      <span class="muted">${esc(p.row.t.slice(0, 40))}</span>${a != null ? ` <span class="num" style="font-weight:700;color:${a > 0 ? "var(--pos)" : "var(--text)"}">${esc(money(a, null, true))}</span>` : ""}`;
  };
  const leave = () => { tip.classList.add("hidden"); cx.setAttribute("visibility", "hidden"); cd.setAttribute("visibility", "hidden"); };
  $("#hit", el).addEventListener("mousemove", move);
  $("#hit", el).addEventListener("mouseleave", leave);
}
function niceTicks(lo, hi, n){
  const span = hi - lo, step0 = span / n, mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const step = [1, 2, 2.5, 5, 10].map(s => s * mag).find(s => span / s <= n) || step0;
  const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(10));
  return out;
}
function downloadCSV(recs, filename){
  const keys = new Set(); recs.forEach(r => scalarKeys(r, "", keys, 0));
  const cols = [...keys];
  const cell = v => { v = v == null ? "" : typeof v === "object" ? JSON.stringify(v) : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
  const csv = [cols.map(cell).join(","), ...recs.map(r => cols.map(k => cell(getF(r, k))).join(","))].join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], {type: "text/csv"})); a.download = filename; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

/* ===================================================================
   TABLE VIEW
   =================================================================== */
function renderTable(){
  const st = S.table, P = S.profile;
  const cols = S.fields.slice(0, 40);
  let rows = S.records.map((r, i) => ({r, i})).filter(x => matchQ(x.r, st.q));
  if (st.sort){
    const k = st.sort, numeric = P[k] && P[k].num >= P[k].n * 0.7;
    rows.sort((a, b) => {
      let x = getF(a.r, k), y = getF(b.r, k);
      if (numeric){ x = toNum(x); y = toNum(y); if (x == null) return 1; if (y == null) return -1; return (x - y) * st.dir; }
      return textOf(x).localeCompare(textOf(y), undefined, {numeric: true}) * st.dir;
    });
  }
  const per = 200, pages = Math.max(1, Math.ceil(rows.length / per));
  st.page = Math.min(st.page, pages);
  const slice = rows.slice((st.page - 1) * per, st.page * per);
  const cell = (v, k) => {
    if (v == null) return `<td class="muted">—</td>`;
    if (typeof v === "number") return `<td class="n">${esc(nf2.format(v))}</td>`;
    if (typeof v === "boolean") return `<td>${v ? "✅" : "❌"}</td>`;
    if (k === S.roles.category) return `<td>${catChip(catOf({[k]: v}, k))}</td>`;
    const s = typeof v === "object" ? JSON.stringify(v) : String(v);
    return `<td title="${esc(s.slice(0, 500))}">${esc(s.slice(0, 200))}</td>`;
  };
  $("#view").innerHTML = `
    <div class="ledger-tools">
      <input class="input" id="tQ" placeholder="Filter rows  ( / )" value="${esc(st.q)}" style="flex:1;min-width:220px">
      <span class="muted">${nf0.format(rows.length)} rows · ${cols.length}${S.fields.length > 40 ? " of " + S.fields.length : ""} columns · from <code>${esc(S.recordsPath)}</code></span>
      <button class="btn sm" id="tCsv">⇩ CSV</button>
    </div>
    <div class="card tbl-wrap"><table class="tbl">
      <thead><tr><th>#</th>${cols.map(k => `<th data-k="${esc(k)}">${esc(k)} ${st.sort === k ? (st.dir > 0 ? "▲" : "▼") : ""}</th>`).join("")}</tr></thead>
      <tbody>${slice.map(x => `<tr data-i="${x.i}"><td class="muted n">${x.i + 1}</td>${cols.map(k => cell(getF(x.r, k), k)).join("")}</tr>`).join("")}</tbody>
    </table></div>
    ${pager(st.page, pages)}`;
  $("#tQ").oninput = debounce(() => { st.q = $("#tQ").value.trim(); st.page = 1; const pos = $("#tQ").selectionStart; renderTable(); const q = $("#tQ"); q.focus(); q.setSelectionRange(pos, pos); }, 250);
  $$(".tbl th[data-k]").forEach(th => th.onclick = () => { const k = th.dataset.k; if (st.sort === k) st.dir *= -1; else { st.sort = k; st.dir = 1; } renderTable(); });
  $$(".tbl tbody tr").forEach(tr => tr.onclick = () => openItem(+tr.dataset.i));
  $("#tCsv").onclick = () => downloadCSV(rows.map(x => x.r), S.name.replace(/\.\w+$/, "") + ".csv");
  bindPager($("#view"), p => { st.page = p; renderTable(); });
}

/* ===================================================================
   TREE VIEW
   =================================================================== */
function renderTree(){
  $("#view").innerHTML = `
    <div class="tree-layout">
      <div class="card"><div class="ledger-tools" style="padding:14px 18px 0">
        <b>Structure</b><div class="spacer"></div>
        <button class="btn sm" id="trExp">Expand 3 levels</button><button class="btn sm" id="trCol">Collapse</button>
        <button class="btn sm" id="trCopy">Copy all</button></div>
        <div class="tree" id="treeRoot"></div></div>
      <div class="card" style="padding:14px 0 0;align-self:start">
        <div style="padding:0 14px 10px"><input class="input" id="trQ" placeholder="Search keys and values  ( / )" style="width:100%" value="${esc(S.tree.q)}"></div>
        <div class="hits" id="hits"></div></div>
    </div>`;
  const root = $("#treeRoot");
  TREE_STORE = {};
  root.innerHTML = `<ul>${treeNode(S.raw, null, "$", true)}</ul>`;
  root.onclick = e => {
    const row = e.target.closest(".row"); if (!row) return;
    const li = row.parentElement; toggleNode(li);
  };
  $("#trExp").onclick = () => { root.innerHTML = `<ul>${treeNode(S.raw, null, "$", true)}</ul>`; expandDepth(root.firstElementChild.firstElementChild, 3); };
  $("#trCol").onclick = () => { root.innerHTML = `<ul>${treeNode(S.raw, null, "$", true)}</ul>`; };
  $("#trCopy").onclick = () => navigator.clipboard.writeText(JSON.stringify(S.raw, null, 2)).then(() => toast("Copied"));
  const runSearch = () => {
    const q = $("#trQ").value.trim().toLowerCase(); S.tree.q = q;
    const box = $("#hits");
    if (!q){ box.innerHTML = `<div class="muted" style="padding:10px 14px">Type to find keys or values. Click a result to jump to it.</div>`; return; }
    const hits = []; let total = 0;
    const walk = (v, path, parts) => {
      if (v && typeof v === "object"){
        for (const [k, x] of Object.entries(v)){
          const p = Array.isArray(v) ? path + "[" + k + "]" : path + "." + k;
          const np = parts.concat([k]);
          if (String(k).toLowerCase().includes(q) && !Array.isArray(v)){ total++; if (hits.length < 300) hits.push({p, np, v: x}); }
          else if (x === null || typeof x !== "object"){ if (String(x).toLowerCase().includes(q)){ total++; if (hits.length < 300) hits.push({p, np, v: x}); } }
          if (x && typeof x === "object") walk(x, p, np);
        }
      }
    };
    walk(S.raw, "$", []);
    box.innerHTML = `<div class="muted" style="padding:6px 14px">${nf0.format(total)} match${total === 1 ? "" : "es"}${total > 300 ? " (showing 300)" : ""}</div>` +
      hits.map((h, j) => `<div class="hit" data-j="${j}"><code>${esc(h.p)}</code>${esc(typeof h.v === "object" ? (Array.isArray(h.v) ? "[" + h.v.length + " items]" : "{…}") : String(h.v).slice(0, 120))}</div>`).join("");
    $$(".hit", box).forEach(el => el.onclick = () => revealPath(hits[+el.dataset.j].np));
  };
  $("#trQ").oninput = debounce(runSearch, 200);
  runSearch();
}
function summary(v){
  if (Array.isArray(v)) return `<span class="sum">[ ${v.length} item${v.length === 1 ? "" : "s"} ]</span>`;
  const ks = Object.keys(v);
  return `<span class="sum">{ ${ks.slice(0, 4).map(esc).join(", ")}${ks.length > 4 ? ", … +" + (ks.length - 4) : ""} }</span>`;
}
function leaf(v){
  if (v === null) return `<span class="nul">null</span>`;
  if (typeof v === "string"){
    const s = v.length > 300 ? v.slice(0, 300) + "…" : v;
    if (/^https?:\/\//i.test(v)) return `<a class="str" href="${esc(v)}" target="_blank" rel="noopener noreferrer">"${esc(s)}"</a>`;
    return `<span class="str">"${esc(s)}"</span>`;
  }
  if (typeof v === "number") return `<span class="nm">${v}</span>`;
  if (typeof v === "boolean") return `<span class="bool">${v}</span>`;
  return esc(String(v));
}
// Nodes render their children lazily on first expand.
function treeNode(v, key, path, open){
  const k = key == null ? "" : `<span class="k">${esc(key)}</span>: `;
  if (v && typeof v === "object"){
    const id = "n" + Math.random().toString(36).slice(2);
    TREE_STORE[id] = v;
    return `<li data-id="${id}" data-path="${esc(path)}"><span class="row"><span class="tg">▸</span>${k}${summary(v)}</span></li>`;
  }
  return `<li data-path="${esc(path)}"><span class="tg"></span>${k}${leaf(v)}</li>`;
}
let TREE_STORE = {};
function toggleNode(li, forceOpen){
  const id = li.dataset.id; if (!id) return;
  const ul = li.querySelector(":scope > ul");
  const tg = li.querySelector(":scope > .row > .tg");
  if (ul){
    const show = forceOpen || ul.classList.contains("hidden");
    ul.classList.toggle("hidden", !show); tg.textContent = show ? "▾" : "▸"; return;
  }
  const v = TREE_STORE[id], path = li.dataset.path;
  const entries = Object.entries(v);
  const LIMIT = 500;
  let h = entries.slice(0, LIMIT).map(([k, x]) => treeNode(x, Array.isArray(v) ? k : k, Array.isArray(v) ? path + "[" + k + "]" : path + "." + k)).join("");
  if (entries.length > LIMIT) h += `<li class="muted">… ${entries.length - LIMIT} more (use search to reach them)</li>`;
  const u = document.createElement("ul"); u.innerHTML = h; li.appendChild(u); tg.textContent = "▾";
}
function expandDepth(li, depth){
  if (!li || depth <= 0) return;
  toggleNode(li, true);
  const ul = li.querySelector(":scope > ul"); if (!ul) return;
  Array.from(ul.children).slice(0, 60).forEach(c => expandDepth(c, depth - 1));
}
function revealPath(parts){
  const root = $("#treeRoot");
  let li = root.firstElementChild.firstElementChild;
  let v = S.raw;
  for (const p of parts){
    if (!li.dataset.id) break;
    toggleNode(li, true);
    const keys = Object.keys(v), idx = keys.indexOf(String(p));
    if (idx >= 500){ toast("That item is deep in a long list; showing its parent."); break; }
    li = li.querySelector(":scope > ul").children[idx];
    v = v[p];
    if (!li) break;
  }
  if (li){
    $$(".flash", root).forEach(x => x.classList.remove("flash"));
    const target = li.querySelector(":scope > .row") || li; target.classList.add("flash");
    target.scrollIntoView({block: "center", behavior: "smooth"});
  }
}

/* ===================================================================
   Fields dialog
   =================================================================== */
function openFields(){
  const roles = [["title","Title / name"],["amount","Price / amount"],["date","Date"],["image","Image"],["category","Category"],["subtitle","Subtitle (seller, merchant…)"],["description","Description"],["rating","Rating (0–5)"],["balance","Balance"],["direction","Debit/credit field"],["id","ID"],["currency","Currency field"]];
  const opt = sel => `<option value="">— none —</option>` + S.fields.map(k => `<option value="${esc(k)}" ${k === sel ? "selected" : ""}>${esc(k)}</option>`).join("");
  const sc = overlay(`<div class="modal" style="width:min(640px,100%)">
    <div style="display:flex;align-items:center;padding:16px 26px;border-bottom:1px solid var(--border)"><b style="font-size:18px">⚙ Fields</b>
      <span class="muted" style="margin-left:10px">Tell the page what each field means</span><button class="x" data-close>✕</button></div>
    <div class="fields-grid">
      ${roles.map(([r, l]) => `<label for="role-${r}">${l}</label><select class="input" id="role-${r}" data-role="${r}">${opt(S.roles[r])}</select>`).join("")}
      <label>Show as money</label><div style="display:flex;gap:10px;align-items:center"><input type="checkbox" id="fMoney" ${S.money ? "checked" : ""} style="width:auto">
        <input class="input" id="fCur" value="${esc(S.currency)}" maxlength="3" style="width:90px" title="Currency code, e.g. USD, EUR, GBP"></div>
      <label>Records from</label><code>${esc(S.recordsPath)}</code>
    </div>
    <div style="display:flex;justify-content:flex-end;gap:10px;padding:0 26px 22px">
      <button class="btn" id="fAuto">Re-guess</button><button class="btn primary" id="fSave">Apply</button></div></div>`);
  $("#fSave", sc).onclick = () => {
    $$("[data-role]", sc).forEach(s => S.roles[s.dataset.role] = s.value || null);
    S.money = $("#fMoney", sc).checked;
    const c = $("#fCur", sc).value.trim().toUpperCase(); if (/^[A-Z]{3}$/.test(c)) S.currency = c;
    Object.keys(fmtCache).forEach(k => delete fmtCache[k]);
    assignCategoryColors(); closeOverlay(); renderView(); toast("Fields updated");
  };
  $("#fAuto", sc).onclick = () => { guessRoles(); assignCategoryColors(); closeOverlay(); openFields(); };
}

/* ===================================================================
   Demo data
   =================================================================== */
function rnd(seed){ let s = seed; return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; }
function demoStore(){
  const R = rnd(7);
  const cats = {"Electronics":["Wireless Headphones","Mechanical Keyboard","4K Action Camera","Smart Watch","Bluetooth Speaker","Retro Game Console","USB-C Hub","Noise-Cancelling Earbuds"],
    "Collectibles":["Vintage Comic #12","Signed Baseball","Rare Coin Set","Enamel Pin Lot","First-Edition Trading Card","Die-cast Model Car"],
    "Fashion":["Leather Jacket","Running Sneakers","Silk Scarf","Denim Jeans","Wool Beanie","Aviator Sunglasses"],
    "Home & Garden":["Ceramic Planter","Cast Iron Skillet","Espresso Machine","Linen Throw","Desk Lamp","Herb Garden Kit"],
    "Sports":["Carbon Road Bike","Yoga Mat","Climbing Shoes","Tennis Racket","Camping Tent"]};
  const sellers = ["northwind_goods","pixel_attic","bluefin_traders","oak&ember","retro_vault","sunny_side_shop","metro_finds"];
  const conds = ["New","Open box","Used","Refurbished"];
  const out = []; let id = 1000;
  for (let k = 0; k < 96; k++){
    const cat = Object.keys(cats)[Math.floor(R() * 5)], name = cats[cat][Math.floor(R() * cats[cat].length)];
    const base = {"Electronics":120,"Collectibles":60,"Fashion":70,"Home & Garden":55,"Sports":180}[cat];
    out.push({id: "SKU-" + (id++), title: name + (R() > .6 ? " — " + ["Limited","Bundle","Pro","Classic","2025 Edition"][Math.floor(R() * 5)] : ""),
      price: {value: +(base * (0.3 + R() * 2.4)).toFixed(2), currency: "USD"}, category: cat, condition: conds[Math.floor(R() * 4)],
      seller: {name: sellers[Math.floor(R() * sellers.length)], feedback: +(95 + R() * 5).toFixed(1)},
      rating: +(3 + R() * 2).toFixed(1), free_shipping: R() > .4,
      listed_at: new Date(Date.now() - R() * 40 * 864e5).toISOString(),
      image: `https://picsum.photos/seed/${encodeURIComponent(name.replace(/\W/g, "") + k)}/480/480`,
      description: `${name} in ${["great","excellent","like-new","good"][Math.floor(R() * 4)]} shape. Ships within 2 business days.`});
  }
  return {marketplace: "Demo Market", generated: new Date().toISOString(), listings: out};
}
function demoBank(){
  const R = rnd(42);
  const merchants = {"Groceries":["Fresh Market","Green Grocer","Corner Deli"],"Dining":["Taco Spot","Sushi Bar","Coffee House","Pizza Palace"],
    "Transport":["Metro Transit","RideShare","Fuel Stop"],"Shopping":["Online Store","Bookshop","Hardware Hub"],"Bills":["Power & Light Co.","Water Utility","Mobile Carrier","Internet Provider"],
    "Entertainment":["Streaming+","Cinema 8","Concert Tix"],"Health":["Pharmacy","Gym Membership"]};
  const tx = []; let bal = 2450.00;
  const start = Date.now() - 90 * 864e5;
  for (let day = 0; day < 90; day++){
    const date = new Date(start + day * 864e5);
    if (day % 14 === 3) tx.push({date, description: "Payroll — ACME Corp", category: "Income", type: "credit", amount: 2380.00});
    if (day % 30 === 1) tx.push({date, description: "Rent — Maple Apartments", category: "Housing", type: "debit", amount: 1450.00});
    const n = Math.floor(R() * 3);
    for (let j = 0; j < n; j++){
      const cat = Object.keys(merchants)[Math.floor(R() * 7)], m = merchants[cat][Math.floor(R() * merchants[cat].length)];
      const amt = {"Groceries":60,"Dining":28,"Transport":22,"Shopping":75,"Bills":90,"Entertainment":18,"Health":40}[cat] * (0.4 + R() * 1.4);
      tx.push({date, description: m, category: cat, type: "debit", amount: +amt.toFixed(2)});
    }
    if (R() > .93) tx.push({date, description: "Refund — Online Store", category: "Shopping", type: "credit", amount: +(20 + R() * 60).toFixed(2)});
  }
  tx.forEach((t, k) => { bal += t.type === "credit" ? t.amount : -t.amount; t.balance = +bal.toFixed(2); t.id = "TXN" + (100000 + k); t.date = t.date.toISOString().slice(0, 10); t.currency = "USD"; });
  return {account: {holder: "Demo Checking", number: "****4821"}, transactions: tx.reverse()};
}

/* ===================================================================
   Wiring
   =================================================================== */
const drop = $("#drop");
drop.onclick = () => $("#file").click();
drop.onkeydown = e => { if (e.key === "Enter" || e.key === " ") $("#file").click(); };
$("#file").onchange = e => readFile(e.target.files[0]);
$("#file2").onchange = e => { const f = e.target.files[0]; if (f){ if (f.size > MAX_BYTES){ toast(`Too big: ${fmtBytes(f.size)} (limit ${fmtBytes(MAX_BYTES)})`); return; } readFile(f); } e.target.value = ""; };
["dragenter","dragover"].forEach(ev => document.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave","drop"].forEach(ev => document.addEventListener(ev, e => { e.preventDefault(); if (ev === "drop" || e.target === document.documentElement) drop.classList.remove("over"); }));
document.addEventListener("drop", e => { const f = e.dataTransfer && e.dataTransfer.files[0]; if (f){ if ($("#app").classList.contains("hidden")) readFile(f); else if (f.size > MAX_BYTES) toast(`Too big: ${fmtBytes(f.size)}`); else readFile(f); } });
$("#pasteBtn").onclick = () => { $("#pasteBox").classList.toggle("hidden"); $("#pasteArea").focus(); };
$("#pasteGo").onclick = () => loadText($("#pasteArea").value, "pasted.json");
$("#demoStore").onclick = () => loadData(demoStore(), "demo-market.json", 0);
$("#demoBank").onclick = () => loadData(demoBank(), "demo-checking.json", 0);
$("#themeBtn0").onclick = toggleTheme;
$("#themeBtn").onclick = toggleTheme;
$("#newBtn").onclick = () => $("#file2").click();
$("#homeLogo").onclick = () => { $("#app").classList.add("hidden"); $("#landing").classList.remove("hidden"); showErr(""); };
$("#fieldsBtn").onclick = openFields;
$("#cartBtn").onclick = openCart;
$("#watchBtn").onclick = openWatch;
$$("#tabs .tab").forEach(t => t.onclick = () => { if (t.disabled) return; S.view = t.dataset.view; renderView(); window.scrollTo(0, 0); });
window.addEventListener("resize", debounce(() => { if (S.view === "bank" && $("#balChart")) renderBank(); }, 200));

// Data passed in by the Python launcher, if any.
try {
  const pre = JSON.parse($("#preload").textContent);
  if (pre && pre.data !== undefined) loadData(pre.data, pre.name, pre.bytes);
} catch(e){ showErr("Could not read the preloaded file: " + e.message); }
</script>
</body>
</html>
"""


# --------------------------------------------------------------------------- #
#  Python side: validate the file, build the page, serve it                    #
# --------------------------------------------------------------------------- #

def load_json_file(path, max_bytes):
    """Read and parse a JSON (or JSON Lines) file, enforcing the size limit."""
    size = os.path.getsize(path)
    if size > max_bytes:
        raise ValueError(
            f"{os.path.basename(path)} is {size / 1024:.0f} KB; the limit is {max_bytes / 1024:.0f} KB "
            f"(change it with --max-kb)."
        )
    with open(path, "r", encoding="utf-8-sig") as fh:
        text = fh.read()
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        lines = [ln for ln in text.splitlines() if ln.strip()]
        try:
            data = [json.loads(ln) for ln in lines]
            if not lines:
                raise exc
        except json.JSONDecodeError:
            raise ValueError(f"{os.path.basename(path)} is not valid JSON: {exc}") from None
    return data, size


def build_page(data=None, name=None, size=0, max_bytes=DEFAULT_MAX_KB * 1024):
    """Return the full HTML page, optionally with a dataset embedded."""
    if data is None:
        preload = "null"
    else:
        preload = json.dumps({"name": name, "bytes": size, "data": data}, ensure_ascii=False)
        # Keep the embedded JSON from ever closing the <script> tag.
        preload = (preload.replace("<", "\\u003c").replace(">", "\\u003e")
                   .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))
    return PAGE.replace("__MAX_BYTES__", str(int(max_bytes))).replace("__PRELOAD__", preload)


def free_port(preferred):
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    raise RuntimeError("No free port available")


def serve(page_bytes, port, open_browser):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.split("?")[0] in ("/", "/index.html"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page_bytes)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(page_bytes)
            elif self.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
            else:
                self.send_error(404)

        def log_message(self, fmt, *args):  # keep the console quiet
            pass

    port = free_port(port)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"\n  JSON Showroom is running at {url}")
    print("  Press Ctrl+C to stop.\n")
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")
    finally:
        httpd.server_close()


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Turn a JSON file into an interactive store / bank / table / tree page.")
    ap.add_argument("file", nargs="?", help="JSON file to open (optional; you can also drop one on the page)")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"port to use (default {DEFAULT_PORT})")
    ap.add_argument("--max-kb", type=int, default=DEFAULT_MAX_KB, help=f"size limit in KB (default {DEFAULT_MAX_KB})")
    ap.add_argument("--no-browser", action="store_true", help="don't open a browser window")
    ap.add_argument("--export", metavar="OUT.html",
                    help="write a standalone HTML file (with the data built in) instead of starting a server")
    args = ap.parse_args(argv)

    max_bytes = args.max_kb * 1024
    data, name, size = None, None, 0
    if args.file:
        try:
            data, size = load_json_file(args.file, max_bytes)
        except (OSError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        name = os.path.basename(args.file)

    page = build_page(data, name, size, max_bytes)

    if args.export:
        with open(args.export, "w", encoding="utf-8") as fh:
            fh.write(page)
        print(f"Wrote {args.export} ({len(page.encode('utf-8')) / 1024:.0f} KB). Open it in any browser.")
        if not args.no_browser:
            webbrowser.open(pathlib.Path(args.export).resolve().as_uri())
        return 0

    serve(page.encode("utf-8"), args.port, not args.no_browser)
    return 0


if __name__ == "__main__":
    sys.exit(main())
