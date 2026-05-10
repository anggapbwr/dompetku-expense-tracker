from flask import Flask, jsonify, request, render_template_string, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
import os
from datetime import datetime

app = Flask(__name__)

database_url = os.environ.get("DATABASE_URL", "sqlite:///expenses.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Expense(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    title      = db.Column(db.String(100), nullable=False)
    amount     = db.Column(db.Integer, nullable=False)
    category   = db.Column(db.String(50), nullable=False)
    note       = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


with app.app_context():
    db.create_all()


CATEGORY_ICONS = {
    "Makanan":      "🍜",
    "Transportasi": "🚗",
    "Pendidikan":   "📚",
    "Hiburan":      "🎮",
    "Kesehatan":    "💊",
    "Belanja":      "🛍️",
    "Tagihan":      "📄",
    "Lainnya":      "📦",
}

CATEGORY_COLORS = {
    "Makanan":      "#f97316",
    "Transportasi": "#3b82f6",
    "Pendidikan":   "#8b5cf6",
    "Hiburan":      "#ec4899",
    "Kesehatan":    "#10b981",
    "Belanja":      "#f59e0b",
    "Tagihan":      "#6366f1",
    "Lainnya":      "#6b7280",
}


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>DompetKu – Pencatat Pengeluaran</title>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after { margin: 0; padding: 0; box-sizing: border-box; }

    :root {
      --sidebar-w : 232px;
      --bg        : #f4f6fb;
      --surface   : #ffffff;
      --surface2  : #f0f3fa;
      --border    : #e4e8f0;
      --accent    : #5a67f2;
      --accent-lt : #eef0fe;
      --text      : #1a1d2e;
      --sub       : #5b6478;
      --danger    : #ef4444;
      --success   : #10b981;
      --radius    : 14px;
      --shadow    : 0 1px 4px rgba(0,0,0,.05), 0 4px 16px rgba(80,90,180,.07);
    }

    body {
      font-family: 'Plus Jakarta Sans', sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      font-size: 14px;
      line-height: 1.5;
    }

    a { text-decoration: none; }

    /* ── LAYOUT ── */
    .layout { display: flex; min-height: 100vh; }

    /* ── SIDEBAR ── */
    .sidebar {
      width: var(--sidebar-w);
      background: var(--surface);
      border-right: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      padding: 24px 14px 32px;
      position: fixed;
      top: 0; left: 0; bottom: 0;
      overflow-y: auto;
      z-index: 200;
    }

    .logo {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 4px 8px 28px;
    }

    .logo-icon {
      width: 36px; height: 36px;
      background: linear-gradient(135deg, #5a67f2, #8b5cf6);
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 17px;
      flex-shrink: 0;
    }

    .logo-name {
      font-size: 17px;
      font-weight: 800;
      color: var(--text);
      letter-spacing: -.3px;
    }

    .logo-name span { color: var(--accent); }

    .nav-group { margin-bottom: 22px; }

    .nav-label {
      font-size: 10px;
      font-weight: 700;
      letter-spacing: .12em;
      text-transform: uppercase;
      color: var(--sub);
      padding: 0 10px;
      margin-bottom: 5px;
    }

    .nav-link {
      display: flex;
      align-items: center;
      gap: 9px;
      padding: 9px 10px;
      border-radius: 9px;
      color: var(--sub);
      font-size: 13.5px;
      font-weight: 500;
      transition: background .15s, color .15s;
      margin-bottom: 1px;
    }

    .nav-link .ni { font-size: 15px; width: 20px; text-align: center; flex-shrink: 0; }
    .nav-link:hover  { background: var(--surface2); color: var(--text); }
    .nav-link.active { background: var(--accent-lt); color: var(--accent); font-weight: 700; }

    .nav-chip {
      margin-left: auto;
      width: 7px; height: 7px;
      background: var(--success);
      border-radius: 50%;
      animation: blink 2s infinite;
    }

    @keyframes blink { 0%,100%{opacity:1} 50%{opacity:.3} }

    .nav-info {
      display: flex;
      align-items: center;
      gap: 9px;
      padding: 7px 10px;
      color: var(--sub);
      font-size: 12.5px;
    }

    .nav-info .ni { font-size: 14px; width: 20px; text-align: center; }

    /* ── MAIN ── */
    .main {
      margin-left: var(--sidebar-w);
      flex: 1;
      min-width: 0;
      padding: 32px 28px 48px;
    }

    /* ── PAGE HEADER ── */
    .page-header { margin-bottom: 22px; }
    .page-header h1 { font-size: 22px; font-weight: 800; letter-spacing: -.4px; }
    .page-header p  { color: var(--sub); font-size: 13.5px; margin-top: 3px; }

    /* ── STATS ── */
    .stats-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 14px;
      margin-bottom: 22px;
    }

    .stat-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px 18px 16px;
      box-shadow: var(--shadow);
      position: relative;
      overflow: hidden;
    }

    .stat-card::after {
      content: '';
      position: absolute;
      top: 0; left: 0; right: 0;
      height: 3px;
    }

    .stat-card:nth-child(1)::after { background: linear-gradient(90deg,#5a67f2,#8b5cf6); }
    .stat-card:nth-child(2)::after { background: linear-gradient(90deg,#10b981,#06b6d4); }
    .stat-card:nth-child(3)::after { background: linear-gradient(90deg,#f59e0b,#f97316); }
    .stat-card:nth-child(4)::after { background: linear-gradient(90deg,#ec4899,#f43f5e); }

    .stat-label {
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: .07em;
      color: var(--sub);
      margin-bottom: 8px;
    }

    .stat-value {
      font-family: 'JetBrains Mono', monospace;
      font-size: 21px;
      font-weight: 600;
      color: var(--text);
      line-height: 1;
    }

    .stat-sub { font-size: 11.5px; color: var(--sub); margin-top: 5px; }

    /* ── CONTENT GRID ── */
    .content-grid {
      display: grid;
      grid-template-columns: 310px 1fr;
      gap: 18px;
      align-items: start;
    }

    /* ── CARD ── */
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
    }

    .card-head { padding: 18px 20px 0; }

    .card-title {
      font-size: 14px;
      font-weight: 700;
      color: var(--text);
      display: flex;
      align-items: center;
      gap: 7px;
    }

    .card-body { padding: 14px 20px 20px; }

    /* ── FORM ── */
    .form-field { margin-bottom: 13px; }

    .form-field label {
      display: block;
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: .08em;
      color: var(--sub);
      margin-bottom: 5px;
    }

    .form-field input,
    .form-field textarea {
      width: 100%;
      background: var(--surface2);
      border: 1px solid var(--border);
      border-radius: 9px;
      color: var(--text);
      padding: 10px 12px;
      font-size: 13.5px;
      font-family: 'Plus Jakarta Sans', sans-serif;
      outline: none;
      transition: border-color .2s, box-shadow .2s, background .2s;
    }

    .form-field input:focus,
    .form-field textarea:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(90,103,242,.11);
      background: #fff;
    }

    .form-field textarea { resize: vertical; min-height: 62px; }

    .cat-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 6px;
    }

    .cat-opt {
      background: var(--surface2);
      border: 1.5px solid var(--border);
      border-radius: 9px;
      padding: 8px 4px 7px;
      text-align: center;
      cursor: pointer;
      font-size: 11px;
      font-weight: 600;
      color: var(--sub);
      font-family: 'Plus Jakarta Sans', sans-serif;
      transition: all .14s;
      user-select: none;
      line-height: 1.3;
    }

    .cat-opt .ci { font-size: 16px; display: block; margin-bottom: 3px; }
    .cat-opt:hover { border-color: var(--accent); color: var(--text); background: var(--accent-lt); }
    .cat-opt.sel   { border-color: var(--accent); background: var(--accent-lt); color: var(--accent); }

    .btn-save {
      width: 100%;
      background: var(--accent);
      color: #fff;
      border: none;
      border-radius: 9px;
      padding: 12px;
      font-size: 14px;
      font-weight: 700;
      cursor: pointer;
      font-family: 'Plus Jakarta Sans', sans-serif;
      transition: background .15s, transform .1s;
      margin-top: 6px;
      letter-spacing: .01em;
    }

    .btn-save:hover  { background: #4754d6; }
    .btn-save:active { transform: scale(.99); }

    /* ── TABLE ── */
    .tbl-toolbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 18px 20px 14px;
    }

    .search-wrap { position: relative; }

    .search-wrap::before {
      content: '🔍';
      position: absolute;
      left: 10px; top: 50%;
      transform: translateY(-50%);
      font-size: 11px;
      pointer-events: none;
    }

    .search-input {
      background: var(--surface2);
      border: 1px solid var(--border);
      border-radius: 8px;
      color: var(--text);
      padding: 8px 12px 8px 28px;
      font-size: 13px;
      outline: none;
      font-family: 'Plus Jakarta Sans', sans-serif;
      width: 185px;
      transition: border-color .2s, box-shadow .2s;
    }

    .search-input:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(90,103,242,.10);
    }

    .tbl-wrap { overflow-x: auto; }

    table { width: 100%; border-collapse: collapse; }

    thead th {
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: .07em;
      color: var(--sub);
      padding: 0 16px 10px;
      text-align: left;
      border-bottom: 1px solid var(--border);
      white-space: nowrap;
    }

    tbody tr { transition: background .12s; }
    tbody tr:hover { background: #f6f8fd; }

    tbody td {
      padding: 12px 16px;
      vertical-align: middle;
      border-bottom: 1px solid var(--border);
    }

    tbody tr:last-child td { border-bottom: none; }

    .t-title { font-weight: 600; color: var(--text); }
    .t-date  { font-size: 11.5px; color: var(--sub); margin-top: 2px; }
    .t-note  { font-size: 11.5px; color: var(--sub); font-style: italic; margin-top: 2px; }

    .badge {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 4px 10px;
      border-radius: 20px;
      font-size: 12px;
      font-weight: 600;
      white-space: nowrap;
    }

    .t-amount {
      font-family: 'JetBrains Mono', monospace;
      font-size: 13px;
      font-weight: 600;
      color: var(--text);
      white-space: nowrap;
    }

    .btn-del {
      background: transparent;
      border: 1px solid #fca5a5;
      color: var(--danger);
      border-radius: 7px;
      padding: 5px 11px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      font-family: 'Plus Jakarta Sans', sans-serif;
      transition: background .14s, border-color .14s;
      white-space: nowrap;
    }

    .btn-del:hover { background: #fef2f2; border-color: var(--danger); }

    .empty-state {
      text-align: center;
      padding: 52px 20px;
      color: var(--sub);
    }

    .empty-state .ei { font-size: 36px; margin-bottom: 10px; }
    .empty-state p   { font-size: 13.5px; line-height: 1.6; }

    /* ── BOTTOM GRID ── */
    .bottom-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
      margin-top: 18px;
    }

    /* ── CATEGORY SUMMARY ── */
    .cat-list { display: flex; flex-direction: column; }

    .cat-row {
      display: flex;
      align-items: center;
      gap: 11px;
      padding: 10px 0;
      border-bottom: 1px solid var(--border);
    }

    .cat-row:last-child { border-bottom: none; }

    .cat-emoji { font-size: 18px; width: 26px; text-align: center; flex-shrink: 0; }
    .cat-info  { flex: 1; min-width: 0; }
    .cat-name  { font-size: 13px; font-weight: 600; }

    .cat-bar-bg {
      background: var(--surface2);
      border-radius: 4px;
      height: 5px;
      margin-top: 5px;
      overflow: hidden;
    }

    .cat-bar { height: 100%; border-radius: 4px; }

    .cat-amt {
      font-family: 'JetBrains Mono', monospace;
      font-size: 12.5px;
      font-weight: 600;
      color: var(--text);
      white-space: nowrap;
    }

    /* ── API LIST ── */
    .api-list {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
    }

    .api-item {
      background: var(--surface2);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px 12px;
      display: flex;
      align-items: center;
      gap: 9px;
    }

    .method {
      font-family: 'JetBrains Mono', monospace;
      font-size: 10px;
      font-weight: 700;
      padding: 3px 7px;
      border-radius: 5px;
      flex-shrink: 0;
      letter-spacing: .03em;
    }

    .m-get    { background: #d1fae5; color: #059669; }
    .m-post   { background: #e0e7ff; color: #4338ca; }
    .m-delete { background: #fee2e2; color: #dc2626; }

    .api-path {
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      color: var(--text);
    }

    /* ── TOAST ── */
    .toast {
      position: fixed;
      bottom: 24px; right: 24px;
      background: var(--success);
      color: #fff;
      padding: 12px 20px;
      border-radius: 10px;
      font-size: 13.5px;
      font-weight: 600;
      z-index: 9999;
      transform: translateY(70px);
      opacity: 0;
      transition: transform .3s, opacity .3s;
      box-shadow: 0 4px 16px rgba(16,185,129,.28);
    }

    .toast.show { transform: translateY(0); opacity: 1; }

    /* ── RESPONSIVE ── */
    @media (max-width: 1120px) {
      .stats-grid   { grid-template-columns: repeat(2, 1fr); }
      .content-grid { grid-template-columns: 1fr; }
      .bottom-grid  { grid-template-columns: 1fr; }
    }

    @media (max-width: 680px) {
      .sidebar { display: none; }
      .main    { margin-left: 0; padding: 20px 16px 40px; }
      .stats-grid   { grid-template-columns: 1fr 1fr; }
      .api-list     { grid-template-columns: 1fr; }
      .search-input { width: 100%; }
      .tbl-toolbar  { flex-direction: column; align-items: stretch; }
    }
  </style>
</head>
<body>
<div class="layout">

  <!-- SIDEBAR -->
  <aside class="sidebar">
    <div class="logo">
      <div class="logo-icon">💸</div>
      <span class="logo-name">Dompet<span>Ku</span></span>
    </div>

    <div class="nav-group">
      <div class="nav-label">Menu</div>
      <a href="/" class="nav-link active">
        <span class="ni">🏠</span> Dashboard
      </a>
      <a href="/expenses" class="nav-link" target="_blank">
        <span class="ni">📋</span> API Data
      </a>
      <a href="/summary" class="nav-link" target="_blank">
        <span class="ni">📊</span> API Summary
      </a>
      <a href="/health" class="nav-link" target="_blank">
        <span class="ni">❤️</span> Health Check
        <span class="nav-chip"></span>
      </a>
    </div>

    <div class="nav-group">
      <div class="nav-label">Stack</div>
      <div class="nav-info"><span class="ni">🐍</span> Flask + SQLAlchemy</div>
      <div class="nav-info"><span class="ni">🗄️</span> SQLite / PostgreSQL</div>
      <div class="nav-info"><span class="ni">☁️</span> Railway PaaS</div>
    </div>
  </aside>

  <!-- MAIN -->
  <main class="main">

    <div class="page-header">
      <h1>Dashboard Pengeluaran 💰</h1>
      <p>Kelola dan pantau pengeluaran harian kamu dengan mudah.</p>
    </div>

    <!-- STATS -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-label">Total Pengeluaran</div>
        <div class="stat-value">Rp {{ "{:,}".format(total).replace(",",".") }}</div>
        <div class="stat-sub">Semua waktu</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Jumlah Transaksi</div>
        <div class="stat-value">{{ expenses|length }}</div>
        <div class="stat-sub">Data tercatat</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Rata-rata</div>
        <div class="stat-value">Rp {{ "{:,}".format((total // expenses|length) if expenses else 0).replace(",",".") }}</div>
        <div class="stat-sub">Per transaksi</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Kategori Aktif</div>
        <div class="stat-value">{{ category_totals|length }}<span style="font-size:13px;color:var(--sub);font-family:sans-serif;font-weight:500;"> / 8</span></div>
        <div class="stat-sub">Kategori digunakan</div>
      </div>
    </div>

    <!-- FORM + TABLE -->
    <div class="content-grid">

      <!-- FORM -->
      <div class="card">
        <div class="card-head">
          <div class="card-title">➕ Tambah Pengeluaran</div>
        </div>
        <div class="card-body">
          <form action="/add" method="POST" id="addForm">

            <div class="form-field">
              <label>Nama Pengeluaran</label>
              <input type="text" name="title"
                     placeholder="Contoh: Makan siang di warteg"
                     required autocomplete="off">
            </div>

            <div class="form-field">
              <label>Nominal (Rp)</label>
              <input type="number" name="amount"
                     placeholder="Contoh: 25000" min="1" required>
            </div>

            <div class="form-field">
              <label>Kategori</label>
              <input type="hidden" name="category" id="cat-val">
              <div class="cat-grid">
                {% for cat, icon in category_icons.items() %}
                <div class="cat-opt" data-cat="{{ cat }}"
                     onclick="pickCat('{{ cat }}', this)">
                  <span class="ci">{{ icon }}</span>{{ cat }}
                </div>
                {% endfor %}
              </div>
            </div>

            <div class="form-field">
              <label>Catatan &nbsp;<span style="font-weight:400;text-transform:none;letter-spacing:0;">(opsional)</span></label>
              <textarea name="note" placeholder="Tambahkan catatan singkat..."></textarea>
            </div>

            <button type="submit" class="btn-save">💾 &nbsp;Simpan Pengeluaran</button>
          </form>
        </div>
      </div>

      <!-- TABLE -->
      <div class="card">
        <div class="tbl-toolbar">
          <div class="card-title">📋 Riwayat Pengeluaran</div>
          <div class="search-wrap">
            <input type="text" class="search-input" id="searchInput"
                   placeholder="Cari pengeluaran..." oninput="filterTbl()">
          </div>
        </div>

        <div class="tbl-wrap">
          {% if expenses %}
          <table id="expTbl">
            <thead>
              <tr>
                <th>Pengeluaran</th>
                <th>Kategori</th>
                <th>Nominal</th>
                <th>Aksi</th>
              </tr>
            </thead>
            <tbody>
              {% for e in expenses %}
              <tr>
                <td>
                  <div class="t-title">{{ e.title }}</div>
                  <div class="t-date">{{ e.created_at.strftime('%d %b %Y, %H:%M') }}</div>
                  {% if e.note %}
                  <div class="t-note">💬 {{ e.note }}</div>
                  {% endif %}
                </td>
                <td>
                  <span class="badge"
                    style="background:{{ category_colors.get(e.category,'#6b7280') }}1a;
                           color:{{ category_colors.get(e.category,'#6b7280') }};">
                    {{ category_icons.get(e.category,'📦') }} {{ e.category }}
                  </span>
                </td>
                <td class="t-amount">Rp {{ "{:,}".format(e.amount).replace(",",".") }}</td>
                <td>
                  <form action="/delete/{{ e.id }}" method="POST"
                        onsubmit="return confirm('Hapus pengeluaran ini?')">
                    <button type="submit" class="btn-del">🗑️ Hapus</button>
                  </form>
                </td>
              </tr>
              {% endfor %}
            </tbody>
          </table>
          {% else %}
          <div class="empty-state">
            <div class="ei">📭</div>
            <p>Belum ada pengeluaran tercatat.<br>Tambahkan pengeluaran pertamamu!</p>
          </div>
          {% endif %}
        </div>
      </div>
    </div>

    <!-- BOTTOM -->
    <div class="bottom-grid">

      <!-- CATEGORY SUMMARY -->
      <div class="card">
        <div class="card-head">
          <div class="card-title">📊 Ringkasan per Kategori</div>
        </div>
        <div class="card-body">
          {% if category_totals %}
          <div class="cat-list">
            {% for cat, amt in category_totals.items()|sort(attribute='1', reverse=True) %}
            <div class="cat-row">
              <span class="cat-emoji">{{ category_icons.get(cat,'📦') }}</span>
              <div class="cat-info">
                <div class="cat-name">{{ cat }}</div>
                <div class="cat-bar-bg">
                  <div class="cat-bar"
                       style="width:{{ ((amt/total)*100)|int }}%;
                              background:{{ category_colors.get(cat,'#6b7280') }};"></div>
                </div>
              </div>
              <span class="cat-amt">Rp {{ "{:,}".format(amt).replace(",",".") }}</span>
            </div>
            {% endfor %}
          </div>
          {% else %}
          <p style="color:var(--sub);font-size:13.5px;">Belum ada data.</p>
          {% endif %}
        </div>
      </div>

      <!-- API ENDPOINTS -->
      <div class="card">
        <div class="card-head">
          <div class="card-title">🔌 API Endpoints</div>
        </div>
        <div class="card-body">
          <p style="color:var(--sub);font-size:13px;margin-bottom:14px;">
            Semua endpoint tersedia untuk integrasi eksternal.
          </p>
          <div class="api-list">
            <div class="api-item">
              <span class="method m-get">GET</span>
              <span class="api-path">/health</span>
            </div>
            <div class="api-item">
              <span class="method m-get">GET</span>
              <span class="api-path">/expenses</span>
            </div>
            <div class="api-item">
              <span class="method m-post">POST</span>
              <span class="api-path">/expenses</span>
            </div>
            <div class="api-item">
              <span class="method m-get">GET</span>
              <span class="api-path">/summary</span>
            </div>
            <div class="api-item">
              <span class="method m-post">POST</span>
              <span class="api-path">/add</span>
            </div>
            <div class="api-item">
              <span class="method m-delete">DEL</span>
              <span class="api-path">/delete/&lt;id&gt;</span>
            </div>
          </div>
        </div>
      </div>

    </div>
  </main>
</div>

<div class="toast" id="toast">✅ Pengeluaran berhasil disimpan!</div>

<script>
  function pickCat(name, el) {
    document.querySelectorAll('.cat-opt').forEach(b => b.classList.remove('sel'));
    el.classList.add('sel');
    document.getElementById('cat-val').value = name;
  }

  document.getElementById('addForm').addEventListener('submit', function(e) {
    if (!document.getElementById('cat-val').value) {
      e.preventDefault();
      alert('⚠️ Pilih kategori terlebih dahulu!');
    }
  });

  function filterTbl() {
    const q = document.getElementById('searchInput').value.toLowerCase();
    document.querySelectorAll('#expTbl tbody tr').forEach(r => {
      r.style.display = r.textContent.toLowerCase().includes(q) ? '' : 'none';
    });
  }

  if (location.search.includes('added=1')) {
    const t = document.getElementById('toast');
    t.classList.add('show');
    setTimeout(() => t.classList.remove('show'), 3000);
    history.replaceState({}, '', '/');
  }
</script>
</body>
</html>"""


@app.route("/")
def home():
    expenses = Expense.query.order_by(Expense.created_at.desc()).all()
    total    = sum(e.amount for e in expenses)
    category_totals = {}
    for e in expenses:
        category_totals[e.category] = category_totals.get(e.category, 0) + e.amount

    return render_template_string(
        HTML_TEMPLATE,
        expenses=expenses,
        total=total,
        category_totals=category_totals,
        category_icons=CATEGORY_ICONS,
        category_colors=CATEGORY_COLORS,
    )


@app.route("/add", methods=["POST"])
def add_from_form():
    title    = request.form.get("title", "").strip()
    amount   = request.form.get("amount", "0")
    category = request.form.get("category", "Lainnya").strip() or "Lainnya"
    note     = request.form.get("note", "").strip() or None

    expense = Expense(title=title, amount=int(amount), category=category, note=note)
    db.session.add(expense)
    db.session.commit()
    return redirect(url_for("home") + "?added=1")


@app.route("/delete/<int:id>", methods=["POST"])
def delete_expense(id):
    expense = Expense.query.get_or_404(id)
    db.session.delete(expense)
    db.session.commit()
    return redirect(url_for("home"))


@app.route("/health")
def health():
    return jsonify({
        "status":    "healthy",
        "database":  "connected",
        "service":   "Daily Expense Tracker API",
        "version":   "2.0.0",
        "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
    })


@app.route("/expenses", methods=["GET"])
def get_expenses():
    expenses = Expense.query.order_by(Expense.created_at.desc()).all()
    return jsonify([{
        "id":         e.id,
        "title":      e.title,
        "amount":     e.amount,
        "category":   e.category,
        "note":       e.note,
        "created_at": e.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    } for e in expenses])


@app.route("/expenses", methods=["POST"])
def add_expense_api():
    data = request.get_json()
    if not data or not all(k in data for k in ("title", "amount", "category")):
        return jsonify({"error": "Data tidak lengkap. Wajib ada title, amount, dan category."}), 400

    expense = Expense(
        title=data["title"],
        amount=int(data["amount"]),
        category=data["category"],
        note=data.get("note"),
    )
    db.session.add(expense)
    db.session.commit()
    return jsonify({
        "message": "Expense added successfully",
        "expense": {
            "id":       expense.id,
            "title":    expense.title,
            "amount":   expense.amount,
            "category": expense.category,
            "note":     expense.note,
        },
    }), 201


@app.route("/summary")
def summary():
    expenses = Expense.query.all()
    total    = sum(e.amount for e in expenses)
    category_totals = {}
    for e in expenses:
        category_totals[e.category] = category_totals.get(e.category, 0) + e.amount

    return jsonify({
        "total_expenses":   len(expenses),
        "total_amount":     total,
        "average_amount":   round(total / len(expenses)) if expenses else 0,
        "category_summary": category_totals,
    })


if __name__ == "__main__":
    print("=" * 50)
    print("  DompetKu – Daily Expense Tracker v2.0")
    print("  http://localhost:5000")
    print("=" * 50)
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)