from flask import Flask, render_template_string, request, jsonify
import math

app = Flask(__name__)

# ── Erlang B rekursif ──────────────────────────────────────────────────────────
def erlang_b(A, N):
    if A <= 0 or N <= 0:
        return 0.0
    E = 1.0
    for i in range(1, int(N) + 1):
        E = (A * E) / (i + A * E)
    return E

# ── Inverse Erlang B (Newton) ─────────────────────────────────────────────────
def inverse_erlang_b(Y, N, max_iter=50, tol=1e-8):
    A = Y / 0.95
    iterations = []
    for i in range(max_iter):
        E = erlang_b(A, N)
        Y_calc = A * (1 - E)
        err = abs(A - (A + (Y - Y_calc) / (1 - E**2))) if i > 0 else None
        iterations.append({
            "iter": i,
            "A": A,
            "E": E,
            "Y_calc": Y_calc,
            "error": err
        })
        A_new = A + (Y - Y_calc) / (1 - E**2)
        if abs(A_new - A) < tol:
            A = A_new
            break
        A = A_new
    return A, erlang_b(A, N), iterations

# ── Kasus B: Biseksi ──────────────────────────────────────────────────────────
def kasus_b_calc(Y, N, k, max_iter=20):
    G = math.floor(N / k)
    A = Y / 0.95
    iterations = []
    for i in range(max_iter):
        A_grp = A / G
        E_grp = erlang_b(A_grp, k)
        Y_calc = A * (1 - E_grp)
        iterations.append({
            "iter": i, "A": A, "A_grp": A_grp,
            "E_grp": E_grp, "Y_calc": Y_calc,
            "error": abs(Y - Y_calc) if i > 0 else None
        })
        if abs(Y - Y_calc) < 1e-6:
            break
        A = A + (Y - Y_calc) * 0.5
    return A, E_grp, G, iterations

# ── Kasus C: Pratt / Peakedness ───────────────────────────────────────────────
def kasus_c_calc(N, Y, Vd):
    z = Vd / Y
    Vd0 = Y * (1 - Y / N)
    A0 = Y + z * Y * N / (N - Y)
    steps = []
    A = A0
    for i in range(3):
        E = erlang_b(A, N)
        Y_h = A * (1 - E)
        steps.append({"A": A, "E": E, "Y_h": Y_h})
        A = max(A + (Y - Y_h) / (1 - E**2), 0.001)
    E_final = erlang_b(steps[-1]["A"], N)
    return z, Vd0, steps

# ── Tabel Erlang B ────────────────────────────────────────────────────────────
def build_erlang_table():
    A_vals = [0.5,1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6,6.5,7,7.5,8,8.5,9,9.5,10,10.5,11,11.5,12,12.5,13,13.5,14,14.5,15]
    N_vals = list(range(1, 21))
    table = []
    for N in N_vals:
        row = [erlang_b(A, N) for A in A_vals]
        table.append(row)
    return A_vals, N_vals, table

# ── Diagram Pratt ─────────────────────────────────────────────────────────────
def pratt_calc(A1, N1, N2, N3):
    B1 = erlang_b(A1, N1)
    Aov = A1 * B1
    Vov = Aov * (1 - Aov + A1 / (N1 + 1))
    z_ov = Vov / Aov if Aov > 0 else 1
    B2 = erlang_b(Aov, N2)
    B3 = erlang_b(Aov, N3)
    B_tot = B1 + (1 - B1) * B2 * B3
    Y_tot = A1 * (1 - B_tot)
    return {"B1":B1,"Aov":Aov,"Vov":Vov,"z_ov":z_ov,"B2":B2,"B3":B3,"B_tot":B_tot,"Y_tot":Y_tot}

HTML = r"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Optimasi Rekayasa Trafik-Kelompok 2</title>

<!-- CHART.JS INTEGRATION -->
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<!-- MATHJAX FOR MATHEMATICAL EQUATIONS -->
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>

<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=Inter:wght@300;400;600&family=Outfit:wght@400;600;800&display=swap');

  :root {
    /* DARK THEME & PURPLE PALETTE */
    --navy:   #090312;
    --paper:  #10081d;
    --ink:    #1c1031;
    --cream:  #25163f;
    --mist:   #2e1b4d;
    --border: #4a2b7d;
    
    /* ACCENTS */
    --steel:  #8b5cf6;
    --sky:    #c4b5fd;
    --teal:   #d946ef;
    --amber:  #f59e0b;
    
    /* TEXT */
    --text:   #ede9fe;
    --muted:  #a78bfa;
    
    /* STATUS COLORS */
    --ok:     #4ade80;
    --ok-bg:  rgba(74, 222, 128, 0.15);
    --err:    #f87171;
    --err-bg: rgba(248, 113, 113, 0.15);
    --warn:   #fde047;
    --warn-bg:rgba(253, 224, 71, 0.15);

    /* TYPOGRAPHY */
    --mono: 'IBM Plex Mono', monospace;
    --sans: 'Inter', sans-serif;
    --title: 'Outfit', sans-serif;
  }

  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    font-family: var(--sans);
    background: var(--paper);
    color: var(--text);
    min-height: 100vh;
    overflow-x: hidden;
  }

  /* ── HEADER ── */
  header {
    background: var(--navy);
    padding: 0 2rem;
    display: flex;
    align-items: center;
    gap: 1.5rem;
    height: 64px;
    position: sticky;
    top: 0;
    z-index: 100;
    border-bottom: 2px solid var(--border);
    box-shadow: 0 4px 20px rgba(0,0,0,0.4);
  }
  header .brand {
    font-family: var(--title);
    font-size: 1.2rem;
    font-weight: 800;
    color: var(--sky);
    letter-spacing: .05em;
    white-space: nowrap;
    cursor: pointer;
    text-transform: uppercase;
  }
  header .brand span {
    color: var(--teal);
  }
  nav {
    margin-left: auto;
    display: flex;
    gap: .75rem;
  }
  nav button {
    background: var(--ink);
    border: 1px solid var(--border);
    color: var(--sky);
    font-family: var(--title);
    font-size: .85rem;
    font-weight: 600;
    padding: .4rem 1.2rem;
    border-radius: 6px;
    cursor: pointer;
    transition: all .2s ease;
    letter-spacing: .05em;
  }
  nav button:hover { background: var(--steel); color: #fff; border-color: var(--sky); }

  /* ── LAYOUT ── */
  main { max-width: 1200px; margin: 0 auto; padding: 2.5rem 1.5rem 4rem; }
  .page { display: none; animation: fadeIn 0.3s ease; }
  .page.active { display: block; }

  @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

  /* ── PAGE HERO ── */
  .hero {
    background: linear-gradient(135deg, rgba(217, 70, 239, 0.1) 0%, transparent 60%);
    border-radius: 8px; 
    padding: 1.5rem 2rem;
    margin-bottom: 2rem;
  }
  .hero h1 {
    font-size: 1.6rem;
    font-weight: 800;
    font-family: var(--title);
    color: #fff;
    line-height: 1.3;
    letter-spacing: 0.02em;
  }
  .hero p {
    font-size: .9rem;
    color: var(--muted);
    margin-top: .6rem;
    font-family: var(--mono) !important;
    line-height: 1.5;
  }

  /* ── 2-COLUMN APP LAYOUT (MENYAMPING) ── */
  .calc-layout {
    display: flex;
    flex-wrap: wrap;
    gap: 1.5rem;
    align-items: flex-start;
  }
  .calc-left {
    flex: 1 1 350px;
    min-width: 0;
    transition: all 0.4s ease;
  }
  .calc-right {
    flex: 1.5 1 500px;
    min-width: 0;
    animation: fadeIn 0.4s ease;
  }

  /* ── RESULT & CHART LAYOUT ── */
  .result-layout {
    display: grid;
    grid-template-columns: 1fr 220px;
    gap: 1.25rem;
    align-items: stretch;
  }
  .chart-box {
    background: rgba(0,0,0,0.25);
    border: 1px solid rgba(74, 43, 125, 0.5);
    border-radius: 8px;
    padding: 1rem;
    display: flex;
    justify-content: center;
    align-items: center;
    height: 100%;
    min-height: 200px;
    position: relative;
  }

  /* ── SECTION ── */
  .section {
    background: var(--ink);
    border: 1px solid var(--border);
    border-radius: 8px;
    margin-bottom: 1.5rem;
    overflow: hidden;
    box-shadow: 0 4px 15px rgba(0,0,0,0.2);
  }
  .section-head {
    background: var(--navy);
    color: var(--sky);
    font-family: var(--title);
    font-weight: 600;
    font-size: .85rem;
    letter-spacing: .1em;
    padding: .75rem 1rem;
    text-transform: uppercase;
    border-bottom: 1px solid var(--border);
  }
  .section-head.teal { border-top: 3px solid var(--teal); }
  .section-head.steel { border-top: 3px solid var(--steel); }
  .section-body { padding: 1.25rem; }

  /* ── HORIZONTAL INPUT LIST STYLE ── */
  .input-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 1rem;
    background: rgba(0,0,0,0.2);
    border-radius: 8px;
    padding: 1rem;
    border: 1px solid rgba(74, 43, 125, 0.5);
  }
  .field {
    display: flex;
    flex-direction: column; 
    align-items: flex-start;
    justify-content: center;
    padding: 0.75rem 1rem;
    background: var(--cream);
    border-radius: 6px;
    border: 1px solid transparent;
    transition: all 0.2s;
    gap: 0.5rem;
  }
  .field:hover { border-color: rgba(139, 92, 246, 0.4); }
  .field label {
    font-size: .85rem;
    font-family: var(--sans);
    font-weight: 600;
    color: var(--sky);
    letter-spacing: .02em;
  }
  .field input {
    width: 100%;
    padding: .5rem .8rem;
    border: 1px solid var(--border);
    border-radius: 6px;
    font-family: var(--mono);
    font-size: .95rem;
    color: #fff;
    background: var(--navy);
    text-align: left; 
    transition: all .2s;
  }
  .field input:focus { outline: none; border-color: var(--teal); box-shadow: 0 0 0 3px rgba(217, 70, 239, 0.2); }

  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: .5rem;
    background: linear-gradient(135deg, var(--steel), #6d28d9);
    color: #fff;
    border: none;
    padding: .75rem 1.5rem;
    border-radius: 6px;
    font-family: var(--title);
    font-weight: 600;
    font-size: .95rem;
    cursor: pointer;
    transition: all .2s;
    margin-top: 1.25rem;
    letter-spacing: .05em;
    box-shadow: 0 4px 10px rgba(139, 92, 246, 0.3);
    width: 100%;
  }
  .btn:hover { background: linear-gradient(135deg, #a855f7, var(--steel)); transform: translateY(-2px); }
  .btn.teal { background: linear-gradient(135deg, var(--teal), #be185d); box-shadow: 0 4px 10px rgba(217, 70, 239, 0.3); }
  .btn.teal:hover { background: linear-gradient(135deg, #f472b6, var(--teal)); }

  /* ── NAVIGATION BUTTONS (PREV/NEXT) ── */
  .page-nav {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 2rem;
    padding-top: 1.5rem;
    border-top: 1px solid var(--border);
    width: 100%;
  }
  .btn-nav {
    background: var(--ink);
    border: 1px solid var(--border);
    color: var(--sky);
    font-family: var(--title);
    font-size: .85rem;
    font-weight: 600;
    padding: .6rem 1.2rem;
    border-radius: 6px;
    cursor: pointer;
    transition: all .2s ease;
  }
  .btn-nav:hover { background: var(--steel); color: #fff; border-color: var(--sky); }
  .btn-nav.right { margin-left: auto; }
  .btn-nav.left { margin-right: auto; }

  /* ── NEW RESULT LIST STYLE ── */
  .result-grid {
    display: flex;
    flex-direction: column;
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow: hidden;
    background: var(--navy);
    height: 100%;
  }
  .rcard {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 1rem 1.25rem;
    border-bottom: 1px solid rgba(74, 43, 125, 0.4);
    background: transparent;
    flex: 1;
  }
  .rcard:last-child { border-bottom: none; }
  .rcard .rlabel {
    font-size: .85rem;
    font-family: var(--sans);
    font-weight: 600;
    color: var(--sky);
    letter-spacing: .02em;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .rcard .rdata {
    display: flex;
    align-items: baseline;
    gap: 0.5rem;
  }
  .rcard .rval {
    font-size: 1.25rem;
    font-family: var(--mono);
    font-weight: 600;
    color: #fff;
  }
  .rcard .runit {
    font-size: .75rem;
    color: var(--muted);
  }
  .rcard.ok { border-left: 4px solid var(--ok); background: linear-gradient(90deg, rgba(74, 222, 128, 0.1) 0%, transparent 50%); }
  .rcard.ok .rval { color: var(--ok); }
  .rcard.warn { border-left: 4px solid var(--warn); background: linear-gradient(90deg, rgba(253, 224, 71, 0.1) 0%, transparent 50%); }
  .rcard.warn .rval { color: var(--warn); }

  /* ── TABLE ── */
  .tbl-wrap { overflow-x: auto; border-radius: 6px; border: 1px solid var(--border); }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: .85rem;
    background: var(--ink);
  }
  th {
    background: #150a24;
    color: var(--sky);
    font-family: var(--title);
    font-size: .75rem;
    letter-spacing: .06em;
    padding: .7rem .75rem;
    text-align: center;
    white-space: nowrap;
    border-bottom: 2px solid var(--border);
  }
  td {
    padding: .6rem .75rem;
    border-bottom: 1px solid rgba(74, 43, 125, 0.4);
    font-family: var(--mono);
    font-size: .8rem;
    text-align: center;
    color: var(--text);
  }
  tr:nth-child(even) td { background: rgba(0,0,0,0.15); }
  tr:hover td { background: rgba(139, 92, 246, 0.15); }
  .row-optimal td { background: rgba(217, 70, 239, 0.15) !important; font-weight: 600; color: #fff; }
  .row-optimal td:last-child { color: var(--teal); }
  
  .badge {
    display: inline-block;
    padding: .2rem .6rem;
    border-radius: 999px;
    font-size: .7rem;
    font-family: var(--title);
    font-weight: 600;
  }
  .badge-ok { background: var(--ok-bg); color: var(--ok); border: 1px solid rgba(74,222,128,0.3); }
  .badge-err { background: var(--err-bg); color: var(--err); border: 1px solid rgba(248,113,113,0.3); }
  .badge-gold { background: var(--warn-bg); color: var(--warn); border: 1px solid rgba(253,224,71,0.3); }

  /* ── THEORY BOX ── */
  .theory {
    background: rgba(139, 92, 246, 0.05);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 1.2rem 1.5rem;
    font-family: var(--sans);
    font-size: .9rem;
    color: var(--sky);
    line-height: 1.8;
  }
  .theory .MathJax_Display {
    margin: 0.8rem 0 !important;
  }
  .theory-label {
    font-family: var(--title);
    font-weight: 600;
    color: var(--teal);
    font-size: 0.85rem;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    margin-top: 1rem;
    display: block;
  }
  .theory-label:first-child { margin-top: 0; }

  /* ── MENU CARDS (GRID 2x4) ── */
  .menu-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 1.25rem;
    margin-top: 1.5rem;
  }
  .menu-card {
    background: linear-gradient(145deg, #4c1d95, #3b0764);
    border: 1px solid #6d28d9;
    border-radius: 10px;
    padding: 1.25rem;
    cursor: pointer;
    transition: all .3s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 4px 15px rgba(0,0,0,0.3);
    position: relative;
    overflow: hidden;
    display: flex;
    flex-direction: row; 
    justify-content: space-between;
    align-items: center;
    width: 100%;
  }
  .menu-card-content {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    text-align: left;
  }
  .menu-card::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3px;
    background: linear-gradient(90deg, var(--teal), var(--sky));
    opacity: 0; transition: opacity .3s;
  }
  .menu-card:hover { 
    transform: translateY(-5px); 
    box-shadow: 0 8px 25px rgba(139, 92, 246, 0.4);
    border-color: var(--sky);
  }
  .menu-card:hover::before { opacity: 1; }
  
  .menu-card .mc-tag {
    font-family: var(--title);
    font-size: .7rem;
    font-weight: 800;
    color: var(--teal);
    background: rgba(0,0,0,0.3);
    padding: 0.3rem 0.6rem;
    border-radius: 4px;
    letter-spacing: .05em;
    text-transform: uppercase;
    margin-bottom: .5rem;
    display: inline-block;
  }
  .menu-card h3 { 
    font-size: 1rem; 
    color: #fff; 
    margin: 0; 
    font-family: var(--title); 
    font-weight: 600;
    line-height: 1.3;
  }

  /* ── COMPARISON TABLE ── */
  .cmp-improve { color: var(--ok); font-weight: 600; }
  .cmp-cost { color: var(--err); font-weight: 600; }
  .cmp-same { color: var(--muted); }

  /* ── RESPONSIVE ── */
  @media (max-width: 1024px) {
    .menu-grid { grid-template-columns: repeat(2, 1fr); }
  }
  @media (max-width: 900px) {
    .calc-layout { flex-direction: column; }
    .calc-left, .calc-right { width: 100%; flex: none; }
    .result-layout { grid-template-columns: 1fr; }
  }
  @media (max-width: 640px) {
    header { padding: 0 1rem; }
    .brand { font-size: 1rem; }
    main { padding: 1.5rem 1rem 3rem; }
    .menu-grid { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>

<header>
  <div class="brand" onclick="show('menu')">Optimasi Rekayasa Trafik <span>Kel. 2</span></div>
  <nav id="nav">
    <button onclick="show('menu')">Menu</button>
    <button onclick="show('tabel')">Tabel Erlang B</button>
    <button onclick="show('about')">About</button>
  </nav>
</header>

<main>

<div id="page-menu" class="page active">
  <div class="hero" style="background: #4c1d95; display: flex; justify-content: space-between; align-items: center; padding: 1.5rem 2rem; position: relative; overflow: hidden; gap: 1rem;">
    <div style="position: relative; z-index: 2;">
      <h1>Simulasi Telekomunikasi Trafik</h1>
      <p style="color: var(--sky); font-weight: 600; margin-bottom: 0.5rem; font-family: var(--sans) !important; letter-spacing: 0.03em;">S1 Teknik Elektro | Mata Kuliah Rekayasa Trafik</p>
      <p style="color: #e2e8f0; font-family: var(--sans) !important;">Aplikasi Konversi Trafik, Analisis Overflow, dan Optimasi Jaringan</p>
    </div>
    <div style="position: relative; z-index: 1; display: flex; justify-content: flex-end; align-items: center; opacity: 0.85;">
      <svg viewBox="0 0 100 100" width="90" height="90" style="filter: drop-shadow(0 0 10px rgba(245, 158, 11, 0.4));">
        <defs>
          <linearGradient id="netGrad1" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#f59e0b" />
            <stop offset="100%" stop-color="#10b981" />
          </linearGradient>
          <linearGradient id="netGrad2" x1="100%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#d946ef" />
            <stop offset="100%" stop-color="#f59e0b" />
          </linearGradient>
        </defs>
        <g stroke="url(#netGrad1)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
          <line x1="20" y1="50" x2="50" y2="20" />
          <line x1="20" y1="50" x2="50" y2="80" />
          <line x1="50" y1="20" x2="80" y2="50" />
          <line x1="50" y1="80" x2="80" y2="50" />
          <line x1="50" y1="20" x2="50" y2="80" />
        </g>
        <g fill="url(#netGrad2)">
          <circle cx="20" cy="50" r="8" />
          <circle cx="50" cy="20" r="10" />
          <circle cx="50" cy="80" r="10" />
          <circle cx="80" cy="50" r="8" />
        </g>
        <path d="M60 10 Q75 0 90 10" fill="none" stroke="#f59e0b" stroke-width="2" />
        <path d="M65 5 Q80 -5 95 5" fill="none" stroke="#10b981" stroke-width="2" />
      </svg>
    </div>
  </div>
  <div class="menu-grid">
    <div class="menu-card" onclick="show('flow')">
      <div class="menu-card-content">
        <div class="mc-tag">Soal 1</div>
        <h3>Trafik Flow Multi-Rute</h3>
      </div>
    </div>
    <div class="menu-card" onclick="show('kasusA')">
      <div class="menu-card-content">
        <div class="mc-tag">Soal 2.A</div>
        <h3>Berkas Sempurna</h3>
      </div>
    </div>
    <div class="menu-card" onclick="show('kasusB')">
      <div class="menu-card-content">
        <div class="mc-tag">Soal 2.B</div>
        <h3>Berkas Grading (k)</h3>
      </div>
    </div>
    <div class="menu-card" onclick="show('kasusC')">
      <div class="menu-card-content">
        <div class="mc-tag">Soal 2.C</div>
        <h3>Peakedness Pratt</h3>
      </div>
    </div>
    <div class="menu-card" onclick="show('soal3')">
      <div class="menu-card-content">
        <div class="mc-tag">Soal 3</div>
        <h3>Optimasi N1/N2/N3 (Pratt)</h3>
      </div>
    </div>
    <div class="menu-card" onclick="show('soal4a')">
      <div class="menu-card-content">
        <div class="mc-tag">Soal 4.A</div>
        <h3>Prinsip MOE — Tahap Awal</h3>
      </div>
    </div>
    <div class="menu-card" onclick="show('soal4b')">
      <div class="menu-card-content">
        <div class="mc-tag">Soal 4.B</div>
        <h3>Iterasi Otomatis MOE</h3>
      </div>
    </div>
    <div class="menu-card" onclick="show('soal4c')">
      <div class="menu-card-content">
        <div class="mc-tag">Soal 4.C</div>
        <h3>Review Komparatif MOE</h3>
      </div>
    </div>
  </div>
  <div style="text-align: center; margin-top: 2rem; color: var(--muted); font-size: 0.85rem; font-family: var(--sans); letter-spacing: 0.05em;">
    Fakultas Teknik | Universitas Garut 2026
  </div>
</div>

<div id="page-about" class="page">
  <div class="hero">
    <h1>Tentang Aplikasi & Tim Penyusun</h1>
    <p>Informasi Kelompok 2 Rekayasa Trafik Universitas Garut</p>
  </div>
  <div class="calc-layout">
    <div class="calc-left" style="flex: 1 1 100%;">
      <div class="section">
        <div class="section-head teal">Identitas Tim dan Akademik</div>
        <div class="section-body">
          <div class="theory" style="font-size: 1.05rem; line-height: 2.2; background: rgba(0,0,0,0.2);">
            <strong style="color: #fff;">Nama Kelompok:</strong> Kelompok 2<br><br>
            <strong style="color: #fff;">Anggota Kelompok:</strong><br>
            <span style="color: var(--sky);">1.</span> Raza Agnia Fauzan<br>
            <span style="color: var(--sky);">2.</span> Parhan Abdalah<br>
            <span style="color: var(--sky);">3.</span> Alam Sunandar H<br><br>
            <hr style="border-color: var(--border); margin: 1rem 0;">
            <strong style="color: #fff;">Dosen Pengampu:</strong> Akhmad Fauzi Ikhsan, S.T., M.T.<br>
            <strong style="color: #fff;">Mata Kuliah:</strong> Rekayasa Trafik<br><br>
            <strong style="color: #fff;">Program Studi:</strong> S1 Teknik Elektro<br>
            <strong style="color: #fff;">Fakultas Teknik Universitas Garut 2026</strong>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<div id="page-flow" class="page">
  <div class="hero">
    <h1>⟩ Soal 1</h1>
    <p>Trafik Flow Multi-Rute [A,T] | Analisis rute kolektor tandem &amp; rekapitulasi limbah luapan trafik.</p>
  </div>
  
  <div class="calc-layout">
    <div class="calc-left">
      <div class="section">
        <div class="section-head">Parameter Jaringan & Visualisasi Rute</div>
        <div class="section-body">
          <div style="background: rgba(0,0,0,0.3); border: 1px solid var(--border); border-radius: 8px; padding: 1.5rem 1rem; margin-bottom: 1.5rem; display: flex; justify-content: center; box-shadow: inset 0 2px 10px rgba(0,0,0,0.5);">
            <svg viewBox="0 0 500 280" style="width: 100%; max-width: 450px; height: auto; filter: drop-shadow(0 4px 6px rgba(0,0,0,0.6));">
              <defs>
                <marker id="arrow-blue" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
                  <path d="M 0 0 L 10 5 L 0 10 z" fill="#3b82f6" />
                </marker>
                <marker id="arrow-sky" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                  <path d="M 0 0 L 10 5 L 0 10 z" fill="#c4b5fd" />
                </marker>
                <marker id="arrow-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
                  <path d="M 0 0 L 10 5 L 0 10 z" fill="#ef4444" />
                </marker>
                <marker id="arrow-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
                  <path d="M 0 0 L 10 5 L 0 10 z" fill="#10b981" />
                </marker>
              </defs>

              <line x1="100" y1="230" x2="270" y2="230" stroke="#c4b5fd" stroke-width="1.5" marker-end="url(#arrow-sky)" />
              <path d="M 90 245 Q 260 295 430 245" fill="none" stroke="#c4b5fd" stroke-width="1.5" marker-end="url(#arrow-sky)" />
              <line x1="230" y1="80" x2="115" y2="105" stroke="#c4b5fd" stroke-width="1.5" marker-end="url(#arrow-sky)" />
              <line x1="260" y1="105" x2="280" y2="205" stroke="#c4b5fd" stroke-width="1.5" marker-end="url(#arrow-sky)" />
              <line x1="275" y1="95" x2="425" y2="210" stroke="#c4b5fd" stroke-width="1.5" marker-end="url(#arrow-sky)" />
              
              <line x1="95" y1="215" x2="240" y2="105" stroke="#3b82f6" stroke-width="4" marker-end="url(#arrow-blue)" />
              
              <line x1="130" y1="240" x2="120" y2="180" stroke="#ef4444" stroke-width="1.5" marker-end="url(#arrow-red)" />
              <line x1="165" y1="215" x2="145" y2="155" stroke="#10b981" stroke-width="1.5" marker-end="url(#arrow-green)" />

              <circle cx="85" cy="115" r="18" fill="#1c1031" stroke="#f43f5e" stroke-width="2" />
              <text x="85" y="121" fill="#fff" font-family="sans-serif" font-weight="bold" font-size="16" text-anchor="middle">D</text>
              
              <circle cx="85" cy="230" r="18" fill="#1c1031" stroke="#f43f5e" stroke-width="2" />
              <text x="85" y="236" fill="#fff" font-family="sans-serif" font-weight="bold" font-size="16" text-anchor="middle">A</text>
              
              <circle cx="285" cy="230" r="18" fill="#1c1031" stroke="#f43f5e" stroke-width="2" />
              <text x="285" y="236" fill="#fff" font-family="sans-serif" font-weight="bold" font-size="16" text-anchor="middle">B</text>
              
              <circle cx="445" cy="230" r="18" fill="#1c1031" stroke="#f43f5e" stroke-width="2" />
              <text x="445" y="236" fill="#fff" font-family="sans-serif" font-weight="bold" font-size="16" text-anchor="middle">C</text>
              
              <rect x="235" y="60" width="36" height="36" fill="#1c1031" stroke="#f43f5e" stroke-width="2" />
              <text x="253" y="85" fill="#fff" font-family="sans-serif" font-weight="bold" font-size="16" text-anchor="middle">T</text>
            </svg>
          </div>

          <div class="tbl-wrap">
            <table style="width:100%;font-size:.9rem; background: var(--cream);">
              <thead><tr><th style="text-align:left">ID Segmen Rute</th><th>Trafik A(E)</th><th>Saluran (N)</th></tr></thead>
              <tbody>
                <tr>
                  <td style="text-align:left;font-family:var(--title); padding-left:1rem;">Link Akses A → B</td>
                  <td><input type="number" id="f-A1" value="5" style="width:80px; text-align:center; border-radius:4px; border:1px solid var(--border); background:var(--navy); color:#fff; padding:0.25rem;"></td>
                  <td><input type="number" id="f-N1" value="6" style="width:80px; text-align:center; border-radius:4px; border:1px solid var(--border); background:var(--navy); color:#fff; padding:0.25rem;"></td>
                </tr>
                <tr>
                  <td style="text-align:left;font-family:var(--title); padding-left:1rem;">Link Akses A → C</td>
                  <td><input type="number" id="f-A2" value="4" style="width:80px; text-align:center; border-radius:4px; border:1px solid var(--border); background:var(--navy); color:#fff; padding:0.25rem;"></td>
                  <td><input type="number" id="f-N2" value="4" style="width:80px; text-align:center; border-radius:4px; border:1px solid var(--border); background:var(--navy); color:#fff; padding:0.25rem;"></td>
                </tr>
                <tr>
                  <td style="text-align:left;font-family:var(--title); padding-left:1rem;">Link Murni A → D</td>
                  <td><input type="number" id="f-A3" value="3" style="width:80px; text-align:center; border-radius:4px; border:1px solid var(--border); background:var(--navy); color:#fff; padding:0.25rem;"></td>
                  <td><input type="number" id="f-N3" value="4" style="width:80px; text-align:center; border-radius:4px; border:1px solid var(--border); background:var(--navy); color:#fff; padding:0.25rem;"></td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="input-grid" style="margin-top:1.25rem;">
            <div class="field" style="flex-direction:row; align-items:center;">
              <label>Batas GOS Maksimum (%)</label>
              <input type="number" id="f-target" value="1" step="0.1" style="width:100px;">
            </div>
          </div>
          <button class="btn" onclick="calcFlow()">Jalankan</button>
        </div>
      </div>
    </div>
    
    <div class="calc-right" id="flow-result" style="display:none">
      <div class="section">
        <div class="section-head teal">Degradasi Kualitas Per Rute</div>
        <div class="section-body">
          <div class="tbl-wrap">
            <table>
              <thead><tr><th>Segmen Rute</th><th>Volume Trafik (E)</th><th>Kapasitas N</th><th>Rasio Blocking (%)</th><th>Loss / Overflow (E)</th><th>Status Mutu</th></tr></thead>
              <tbody id="flow-rute-body"></tbody>
            </table>
          </div>
        </div>
      </div>
      <div class="section">
        <div class="section-head steel">Dimensi Berkas Kolektor / Tandem Node [A,T]</div>
        <div class="section-body">
          <div class="result-grid">
            <div class="rcard"><div class="rlabel">Tolak Limpahan A→B</div><div class="rdata"><span class="rval" id="f-ov1">—</span><span class="runit">Erlang</span></div></div>
            <div class="rcard"><div class="rlabel">Tolak Limpahan A→C</div><div class="rdata"><span class="rval" id="f-ov2">—</span><span class="runit">Erlang</span></div></div>
            <div class="rcard"><div class="rlabel">Akses Dasar A→D</div><div class="rdata"><span class="rval" id="f-ov3">—</span><span class="runit">Erlang</span></div></div>
            <div class="rcard warn">
              <div class="rlabel">Beban Total Akumulasi (A_AT)</div>
              <div class="rdata"><span class="rval" id="f-total">—</span><span class="runit">Erlang</span></div>
            </div>
          </div>
        </div>
      </div>
      <div class="section">
        <div class="section-head">Laporan Dimensi Final</div>
        <div class="section-body"><div id="flow-summary" class="theory"></div></div>
      </div>
    </div>
  </div>

  <div class="page-nav">
    <div></div>
    <button class="btn-nav right" onclick="show('kasusA')">Soal 2.A Selanjutnya ❯</button>
  </div>
</div>

<div id="page-kasusA" class="page">
  <div class="hero">
    <h1>⟩ Soal 2.A</h1>
    <p>Kasus A: Berkas Sempurna (Inverse Erlang B) | Trafik acak + berkas full availability &nbsp;|&nbsp; Metode iterasi Newton</p>
  </div>

  <div class="calc-layout">
    <div class="calc-left">
      <div class="section">
        <div class="section-head">Landasan Teori</div>
        <div class="section-body">
          <div class="theory">
            <span class="theory-label">Persamaan Erlang B</span>
            $$E(A,N) = \frac{\frac{A^N}{N!}}{\sum_{k=0}^{N} \frac{A^k}{k!}}$$
            
            <span class="theory-label">Trafik Termuat</span>
            $$Y = A \times (1 - E(A,N))$$
            
            <span class="theory-label">Koreksi Newton Iteratif</span>
            $$A_{baru} = A_{lama} + \frac{Y - Y_{hitung}}{1 - E^2}$$
            
            <div style="font-size: 0.8rem; color: var(--muted); margin-top: 1rem; border-top: 1px dashed rgba(255,255,255,0.1); padding-top: 0.5rem;">
              * Invers Erlang B mencari nilai A sehingga $A \times (1-E(A,N)) = Y$. Konvergensi biasanya dicapai dalam &lt; 10 iterasi dengan toleransi 1E-8.
            </div>
          </div>
        </div>
      </div>

      <div class="section">
        <div class="section-head">Input Parameter</div>
        <div class="section-body">
          <div class="input-grid">
            <div class="field">
              <label>Trafik Termuat Y (Erlang)</label>
              <input type="number" id="a-Y" value="11.3" step="0.1" min="0">
            </div>
            <div class="field">
              <label>Jumlah Saluran N</label>
              <input type="number" id="a-N" value="20" min="1">
            </div>
          </div>
          <button class="btn" onclick="calcA()">Jalankan</button>
        </div>
      </div>
    </div>

    <div class="calc-right" id="a-result" style="display:none">
      <div class="section">
        <div class="section-head teal">Hasil Akhir</div>
        <div class="section-body">
          <div class="result-layout">
            <div class="result-grid">
              <div class="rcard"><div class="rlabel">Trafik Ditawarkan A</div><div class="rdata"><span class="rval" id="a-res-A">—</span><span class="runit">Erlang</span></div></div>
              <div class="rcard warn">
                <div class="rlabel">Grade of Service B</div>
                <div class="rdata"><span class="rval" id="a-res-B">—</span><span class="runit">Blocking</span></div>
              </div>
              <div class="rcard"><div class="rlabel">Trafik Termuat Y (verif)</div><div class="rdata"><span class="rval" id="a-res-Y">—</span><span class="runit">Erlang</span></div></div>
              <div class="rcard"><div class="rlabel">Utilisasi ρ = Y/N</div><div class="rdata"><span class="rval" id="a-res-rho">—</span></div></div>
            </div>
            <div class="chart-box">
              <canvas id="chart-a"></canvas>
            </div>
          </div>
        </div>
      </div>
      <div class="section">
        <div class="section-head steel">Tabel Iterasi Newton</div>
        <div class="section-body">
          <div class="tbl-wrap">
            <table class="iter-tbl">
              <thead><tr><th>Iter</th><th>A (tebakan)</th><th>E(A,N)</th><th>Y = A(1−E)</th><th>Error |ΔA|</th></tr></thead>
              <tbody id="a-iter-body"></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>
  
  <div class="page-nav">
    <button class="btn-nav left" onclick="show('flow')">❮ Soal 1 Sebelumnya</button>
    <button class="btn-nav right" onclick="show('kasusB')">Soal 2.B Selanjutnya ❯</button>
  </div>
</div>

<div id="page-kasusB" class="page">
  <div class="hero">
    <h1>⟩ Soal 2.B</h1>
    <p>Kasus B: Berkas Tidak Sempurna (Daya Sambung k) | Trafik acak + berkas dibagi sub-grup ukuran k &nbsp;|&nbsp; Metode biseksi</p>
  </div>
  
  <div class="calc-layout">
    <div class="calc-left">
      <div class="section">
        <div class="section-head">Landasan Teori</div>
        <div class="section-body">
          <div class="theory">
            <span class="theory-label">Kalkulasi Sub-Grup</span>
            $$G = \lfloor \frac{N}{k} \rfloor$$
            
            <span class="theory-label">Trafik & GOS per Grup</span>
            $$A_{grup} = \frac{A_{total}}{G}$$
            $$B_k = E(A_{grup}, k)$$
            
            <span class="theory-label">Koreksi Biseksi Iteratif</span>
            $$Y_{hitung} = A_{total} \times (1 - B_k)$$
            $$A_{baru} = A_{lama} + (Y - Y_{hitung}) \times 0.5$$
          </div>
        </div>
      </div>
      <div class="section">
        <div class="section-head">Input Parameter</div>
        <div class="section-body">
          <div class="input-grid">
            <div class="field"><label>Trafik Termuat Y (Erlang)</label><input type="number" id="b-Y" value="12.7" step="0.1"></div>
            <div class="field"><label>Jumlah Saluran N</label><input type="number" id="b-N" value="25" min="1"></div>
            <div class="field"><label>Daya Sambung k</label><input type="number" id="b-k" value="5" min="1"></div>
          </div>
          <button class="btn" onclick="calcB()">Jalankan</button>
        </div>
      </div>
    </div>

    <div class="calc-right" id="b-result" style="display:none">
      <div class="section">
        <div class="section-head teal">Hasil Akhir</div>
        <div class="section-body">
          <div class="result-layout">
            <div class="result-grid">
              <div class="rcard"><div class="rlabel">Jumlah Sub-Grup</div><div class="rdata"><span class="rval" id="b-res-G">—</span><span class="runit">grup</span></div></div>
              <div class="rcard"><div class="rlabel">Trafik Ditawarkan A</div><div class="rdata"><span class="rval" id="b-res-A">—</span><span class="runit">Erlang</span></div></div>
              <div class="rcard"><div class="rlabel">Trafik per Sub-Grup</div><div class="rdata"><span class="rval" id="b-res-Agrp">—</span><span class="runit">Erlang</span></div></div>
              <div class="rcard warn">
                <div class="rlabel">GOS per Sub-Grup Bk</div>
                <div class="rdata"><span class="rval" id="b-res-Bk">—</span></div>
              </div>
              <div class="rcard"><div class="rlabel">Trafik Termuat Y (verif)</div><div class="rdata"><span class="rval" id="b-res-Y">—</span><span class="runit">Erlang</span></div></div>
              <div class="rcard"><div class="rlabel">Utilisasi ρ = Y/N</div><div class="rdata"><span class="rval" id="b-res-rho">—</span></div></div>
            </div>
            <div class="chart-box">
              <canvas id="chart-b"></canvas>
            </div>
          </div>
        </div>
      </div>
      <div class="section">
        <div class="section-head steel">Tabel Iterasi Biseksi</div>
        <div class="section-body">
          <div class="tbl-wrap">
            <table class="iter-tbl">
              <thead><tr><th>Iter</th><th>A_total</th><th>A per Grup</th><th>E(A_grp,k)</th><th>Y_hitung</th><th>Error |Y−Y_h|</th></tr></thead>
              <tbody id="b-iter-body"></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>

  <div class="page-nav">
    <button class="btn-nav left" onclick="show('kasusA')">❮ Soal 2.A Sebelumnya</button>
    <button class="btn-nav right" onclick="show('kasusC')">Soal 2.C Selanjutnya ❯</button>
  </div>
</div>

<div id="page-kasusC" class="page">
  <div class="hero">
    <h1>⟩ Soal 2.C</h1>
    <p>Kasus C: Input dari Statistik (Peakedness Pratt) | Metode Pratt menggunakan variansi trafik Vd untuk estimasi A</p>
  </div>
  
  <div class="calc-layout">
    <div class="calc-left">
      <div class="section">
        <div class="section-head">Landasan Teori</div>
        <div class="section-body">
          <div class="theory">
            <span class="theory-label">Peakedness Factor & Poisson Ref</span>
            $$z = \frac{V_d}{Y}$$
            $$V_{d0} = Y \times \left(1 - \frac{Y}{N}\right)$$
            
            <span class="theory-label">Estimasi A Metode Pratt</span>
            $$A_0 = Y + z \cdot Y \cdot \frac{N}{N - Y}$$
            
            <span class="theory-label">Koreksi Newton Iteratif</span>
            $$A_{baru} = A_{lama} + \frac{Y - Y_{hitung}}{1 - E^2}$$
          </div>
        </div>
      </div>
      <div class="section">
        <div class="section-head">Input Parameter</div>
        <div class="section-body">
          <div class="input-grid">
            <div class="field"><label>Jumlah Saluran N</label><input type="number" id="c-N" value="10" min="1"></div>
            <div class="field"><label>Trafik Termuat Y (Erlang)</label><input type="number" id="c-Y" value="7.62" step="0.01"></div>
            <div class="field"><label>Variansi Trafik Vd (Erlang²)</label><input type="number" id="c-Vd" value="4.7" step="0.1"></div>
          </div>
          <button class="btn" onclick="calcC()">Jalankan</button>
        </div>
      </div>
    </div>

    <div class="calc-right" id="c-result" style="display:none">
      <div class="section">
        <div class="section-head teal">Hasil Akhir & Kalkulasi Bertahap</div>
        <div class="section-body">
          <div class="result-layout">
            <div class="result-grid">
              <div class="rcard"><div class="rlabel">Peakedness z</div><div class="rdata"><span class="rval" id="c-res-z">—</span></div></div>
              <div class="rcard"><div class="rlabel">Vd Referensi Poisson</div><div class="rdata"><span class="rval" id="c-res-Vd0">—</span><span class="runit">Erlang²</span></div></div>
              <div class="rcard"><div class="rlabel">Trafik Ditawarkan A</div><div class="rdata"><span class="rval" id="c-res-A">—</span><span class="runit">Erlang</span></div></div>
              <div class="rcard warn">
                <div class="rlabel">Grade of Service B</div>
                <div class="rdata"><span class="rval" id="c-res-B">—</span></div>
              </div>
              <div class="rcard"><div class="rlabel">Y Termuat (verif)</div><div class="rdata"><span class="rval" id="c-res-Y">—</span><span class="runit">Erlang</span></div></div>
              <div class="rcard"><div class="rlabel">Utilisasi ρ = Y/N</div><div class="rdata"><span class="rval" id="c-res-rho">—</span></div></div>
            </div>
            <div class="chart-box">
              <canvas id="chart-c"></canvas>
            </div>
          </div>
          
          <div class="tbl-wrap" style="margin-top:1.5rem">
            <table class="iter-tbl">
              <thead><tr><th>Step</th><th>A</th><th>E(A,N)</th><th>Y_hitung</th><th>Keterangan</th></tr></thead>
              <tbody id="c-iter-body"></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>

  <div class="page-nav">
    <button class="btn-nav left" onclick="show('kasusB')">❮ Soal 2.B Sebelumnya</button>
    <button class="btn-nav right" onclick="show('soal3')">Soal 3 Selanjutnya ❯</button>
  </div>
</div>

<div id="page-tabel" class="page">
  <div class="hero">
    <h1>⟩ Tabel Erlang B</h1>
    <p>Nilai E(A, N) | N = 1..20 &nbsp;|&nbsp; A = 0.5..15 &nbsp;|&nbsp; Nilai GOS / Blocking Probability</p>
  </div>
  
  <div class="calc-layout">
    <div class="calc-left">
      <div class="section">
        <div class="section-head steel">Lookup Interaktif</div>
        <div class="section-body">
          <div class="input-grid">
            <div class="field"><label>Nilai A</label><input type="number" id="lu-A" value="10" step="0.5"></div>
            <div class="field"><label>Saluran N</label><input type="number" id="lu-N" value="10" min="1" max="20"></div>
          </div>
          <button class="btn teal" onclick="doLookup()">Cari E(A,N)</button>
          <div style="font-family: var(--mono); font-size: 1.2rem; font-weight: 600; color: var(--teal); margin-top: 1.5rem; text-align: center; background: rgba(0,0,0,0.2); padding: 1rem; border-radius: 8px;">
            E(A,N) = <span id="lu-result">—</span>
          </div>
        </div>
      </div>
    </div>
    <div class="calc-right">
      <div class="section">
        <div class="section-head">Tabel Referensi Lengkap</div>
        <div class="section-body" style="padding:.5rem">
          <div class="tbl-wrap" id="erlang-table-container"></div>
        </div>
      </div>
    </div>
  </div>
</div>

<div id="page-soal3" class="page">
  <div class="hero">
    <h1>⟩ Soal 3</h1>
    <p>Optimasi N1/N2/N3 Menurut Metode Pratt | Minimasi biaya total rute langsung + transit &nbsp;|&nbsp; Input bebas, iterasi otomatis</p>
  </div>
  
  <div class="calc-layout">
    <div class="calc-left">
      <div class="section">
        <div class="section-head">Parameter Input</div>
        <div class="section-body">
          <div class="input-grid">
            <div class="field"><label>AAB — Total Trafik A→B (Erlang)</label><input type="number" id="s3-AAB" value="18" step="0.5" min="0.1"></div>
            <div class="field"><label>B_target N2 &amp; N3 (%)</label><input type="number" id="s3-Btarget" value="1" step="0.1" min="0.01" max="10"></div>
            <div class="field"><label>C1 — Biaya per circuit A→B</label><input type="number" id="s3-C1" value="20" min="1"></div>
            <div class="field"><label>C2 — Biaya per circuit A→T</label><input type="number" id="s3-C2" value="15" min="1"></div>
            <div class="field"><label>C3 — Biaya per circuit T→B</label><input type="number" id="s3-C3" value="12" min="1"></div>
            <div class="field"><label>N1 spesifik (opsional, 0=auto)</label><input type="number" id="s3-N1fix" value="0" min="0"></div>
          </div>
          <button class="btn" onclick="calcSoal3()">Jalankan</button>
        </div>
      </div>
    </div>

    <div class="calc-right" id="s3-result" style="display:none">
      <div class="section">
        <div class="section-head teal">Hasil Optimal Terpilih</div>
        <div class="section-body">
          <div class="result-grid">
            <div class="rcard ok"><div class="rlabel">N1 Optimal</div><div class="rdata"><span class="rval" id="s3-opt-N1">—</span><span class="runit">saluran langsung</span></div></div>
            <div class="rcard"><div class="rlabel">N2 Optimal</div><div class="rdata"><span class="rval" id="s3-opt-N2">—</span><span class="runit">A→T</span></div></div>
            <div class="rcard"><div class="rlabel">N3 Optimal</div><div class="rdata"><span class="rval" id="s3-opt-N3">—</span><span class="runit">T→B</span></div></div>
            <div class="rcard warn">
              <div class="rlabel">Biaya Total Minimum</div>
              <div class="rdata"><span class="rval" id="s3-opt-cost">—</span></div>
            </div>
            <div class="rcard"><div class="rlabel">B_e2e pada Titik Optimal</div><div class="rdata"><span class="rval" id="s3-opt-Be2e">—</span><span class="runit">%</span></div></div>
            <div class="rcard"><div class="rlabel">GOS N1 (Blocking A→B)</div><div class="rdata"><span class="rval" id="s3-opt-B1">—</span><span class="runit">%</span></div></div>
          </div>
        </div>
      </div>
      <div class="section">
        <div class="section-head steel">Tabel Pengujian Matriks</div>
        <div class="section-body">
          <div class="tbl-wrap">
            <table>
              <thead><tr><th>N1</th><th>B(N1)%</th><th>A_ov</th><th>N2</th><th>B(N2)%</th><th>A→N3</th><th>N3</th><th>B(N3)%</th><th>B_e2e%</th><th>Total Cost</th><th>Status</th></tr></thead>
              <tbody id="soal3-body"></tbody>
            </table>
          </div>
        </div>
      </div>
      <div class="section">
        <div class="section-head teal">Kesimpulan Simulasi</div>
        <div class="section-body"><div class="theory" id="s3-kesimpulan"></div></div>
      </div>
    </div>
  </div>

  <div class="page-nav">
    <button class="btn-nav left" onclick="show('kasusC')">❮ Soal 2.C Sebelumnya</button>
    <button class="btn-nav right" onclick="show('soal4a')">Soal 4.A Selanjutnya ❯</button>
  </div>
</div>

<div id="page-soal4a" class="page">
  <div class="hero">
    <h1>⟩ Soal 4.A</h1>
    <p>Optimasi Prinsip MOE | Tahap Awal &nbsp;|&nbsp; Input data topologi &amp; ekstraksi hᵢ baseline</p>
  </div>
  
  <div class="calc-layout">
    <div class="calc-left">
      <div class="section">
        <div class="section-head">Input Data Sistem (5 Link Hierarki)</div>
        <div class="section-body">
          <p style="font-size:.8rem;color:var(--muted);margin-bottom:.75rem;font-family:var(--mono)">mᵢ = multiplicity, cᵢ = cost per circuit, aᵢ = offered traffic (Erlang), Nᵢ = jumlah circuit awal.</p>
          <div class="tbl-wrap">
            <table>
              <thead><tr><th>Link i</th><th>mᵢ</th><th>cᵢ (cost)</th><th>aᵢ (Erlang)</th><th>Nᵢ awal</th><th>Deskripsi/Arah</th></tr></thead>
              <tbody>
                <tr>
                  <td>1</td>
                  <td><input type="number" id="m4-m1" value="50" style="width:55px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-c1" value="100" style="width:65px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-a1" value="3" step="0.1" style="width:65px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-n1" value="7" style="width:55px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="text" id="m4-k1" value="Link A→n1" style="width:120px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                </tr>
                <tr>
                  <td>2</td>
                  <td><input type="number" id="m4-m2" value="5" style="width:55px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-c2" value="200" style="width:65px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-a2" value="25" step="0.1" style="width:65px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-n2" value="33" style="width:55px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="text" id="m4-k2" value="Link n1→n2" style="width:120px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                </tr>
                <tr>
                  <td>3</td>
                  <td><input type="number" id="m4-m3" value="1" style="width:55px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-c3" value="300" style="width:65px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-a3" value="100" step="0.1" style="width:65px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-n3" value="110" style="width:55px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="text" id="m4-k3" value="Link n2→n3" style="width:120px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                </tr>
                <tr>
                  <td>4</td>
                  <td><input type="number" id="m4-m4" value="10" style="width:55px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-c4" value="200" style="width:65px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-a4" value="12" step="0.1" style="width:65px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-n4" value="18" style="width:55px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="text" id="m4-k4" value="Link n3→n4" style="width:120px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                </tr>
                <tr>
                  <td>5</td>
                  <td><input type="number" id="m4-m5" value="100" style="width:55px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-c5" value="100" style="width:65px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-a5" value="2" step="0.1" style="width:65px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="number" id="m4-n5" value="6" style="width:55px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                  <td><input type="text" id="m4-k5" value="Link n4→B" style="width:120px; background: var(--cream); color:#fff; border: 1px solid var(--border); padding:.25rem; text-align:center;"></td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="input-grid" style="margin-top:1.25rem;">
            <div class="field" style="flex-direction:row; align-items:center;">
              <label>Target B_e2e Threshold (%)</label>
              <input type="number" id="m4-target" value="3" step="0.1" min="0.1" style="width:100px;">
            </div>
          </div>
          <button class="btn" onclick="calcMOE()">Jalankan</button>
        </div>
      </div>
    </div>

    <div class="calc-right" id="moe-result" style="display:none">
      <div class="section">
        <div class="section-head steel">Konstruksi Baseline — Status hᵢ</div>
        <div class="section-body">
          <div class="tbl-wrap">
            <table>
              <thead><tr><th>i</th><th>Link ID</th><th>Nᵢ</th><th>B(Nᵢ)%</th><th>B(Nᵢ+1)%</th><th>Biaya Marginal</th><th>Efisiensi hᵢ</th></tr></thead>
              <tbody id="moe-init-body"></tbody>
            </table>
          </div>
          <div style="margin-top:1rem;display:flex;gap:1rem;flex-wrap:wrap;align-items:center">
            <span class="badge badge-err" id="moe-init-be2e-badge">E2E = —%</span>
            <span style="font-size:.9rem;color:var(--sky);font-family:var(--title);font-weight:600;" id="moe-init-cost-label">Total Cost = —</span>
            <span style="font-size:.85rem;font-family:var(--mono); color:#fff;" id="moe-init-verdict"></span>
          </div>
        </div>
      </div>
      <div class="section">
        <div class="section-head teal">Interpretasi Matematis</div>
        <div class="section-body"><div class="theory" id="moe-hi-interp"></div></div>
      </div>
    </div>
  </div>

  <div class="page-nav">
    <button class="btn-nav left" onclick="show('soal3')">❮ Soal 3 Sebelumnya</button>
    <button class="btn-nav right" onclick="show('soal4b')">Soal 4.B Selanjutnya ❯</button>
  </div>
</div>

<div id="page-soal4b" class="page">
  <div class="hero">
    <h1>⟩ Soal 4.B</h1>
    <p>Engine Iterasi Prinsip MOE | Penambahan sirkuit dinamis pada link dengan profil efisiensi (hᵢ) paling optimal secara berulang.</p>
  </div>
  
  <div class="calc-layout">
    <div class="calc-left" style="flex: 1 1 100%;">
      <div class="section">
        <div class="section-head steel">Log Matriks Iterasi MOE</div>
        <div class="section-body">
          <div id="s4b-empty" style="font-family:var(--mono);font-size:.9rem;color:var(--muted);padding:1rem">
            ⚠️ Memerlukan parameter *baseline*. Harap tekan tombol <strong>Jalankan</strong> pada <a href="#" onclick="show('soal4a')" style="color:var(--sky)">Soal 4.A</a> terlebih dahulu.
          </div>
          <div class="tbl-wrap" id="s4b-tbl-wrap" style="display:none">
            <table id="soal4b-tbl">
              <thead><tr><th>#</th><th>N1</th><th>N2</th><th>N3</th><th>N4</th><th>N5</th><th>B1%</th><th>B2%</th><th>B3%</th><th>B4%</th><th>B5%</th><th>E2E %</th><th>Σ Cost</th><th>Action</th></tr></thead>
              <tbody id="soal4b-body"></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>

  <div class="page-nav">
    <button class="btn-nav left" onclick="show('soal4a')">❮ Soal 4.A Sebelumnya</button>
    <button class="btn-nav right" onclick="show('soal4c')">Soal 4.C Selanjutnya ❯</button>
  </div>
</div>

<div id="page-soal4c" class="page">
  <div class="hero">
    <h1>⟩ Soal 4.C</h1>
    <p>Review Komparatif & Kesimpulan Evaluasi | Data dikompilasi secara real-time dari hasil eksekusi engine simulasi Soal 4.A.</p>
  </div>
  
  <div id="s4c-empty" class="section">
    <div class="section-head">Menunggu Komputasi...</div>
    <div class="section-body" style="font-family:var(--mono);font-size:.9rem;color:var(--muted)">⚠️ Harap tekan tombol <strong>Jalankan</strong> pada <a href="#" onclick="show('soal4a')" style="color:var(--sky)">Soal 4.A</a>.</div>
  </div>
  
  <div class="calc-layout" id="s4c-content" style="display:none">
    <div class="calc-left">
      <div class="section">
        <div class="section-head steel">Tabel Delta (Sebelum vs Sesudah)</div>
        <div class="section-body">
          <div class="tbl-wrap">
            <table>
              <thead><tr><th style="text-align:left">Komponen Parameter</th><th>State Baseline</th><th>State Final (MOE)</th><th>Nilai Delta</th><th style="text-align:left">Review</th></tr></thead>
              <tbody id="s4c-body"></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
    <div class="calc-right">
      <div class="section">
        <div class="section-head teal">Diagnosis Analitik Akhir</div>
        <div class="section-body"><div class="theory" id="s4c-analisis"></div></div>
      </div>
    </div>
  </div>

  <div class="page-nav">
    <button class="btn-nav left" onclick="show('soal4b')">❮ Soal 4.B Sebelumnya</button>
    <div></div>
  </div>
</div>

</main>

<script>
// ── Plugin Custom Chart.js (Angka di Tengah Donat) ───────────────────────────
const centerTextPlugin = {
  id: 'centerText',
  beforeDraw: function(chart) {
    if (chart.config.options.plugins.centerText && chart.config.options.plugins.centerText.text) {
      const ctx = chart.ctx;
      const width = chart.width;
      const height = chart.height;
      
      ctx.restore();
      // Ukuran font disesuaikan proporsional dengan tinggi canvas (diperkecil agar tidak terpotong)
      const fontSize = (height / 200).toFixed(2); // Angka pembagi dinaikkan agar font lebih kecil
      ctx.font = "bold " + fontSize + "em 'IBM Plex Mono', monospace";
      ctx.textBaseline = "middle";
      ctx.fillStyle = "#f87171"; // Warna merah senada dengan potongan "Terblokir"
      
      const text = chart.config.options.plugins.centerText.text;
      const textX = Math.round((width - ctx.measureText(text).width) / 2);
      const textY = height / 2;
      
      ctx.fillText(text, textX, textY);
      ctx.save();
    }
  }
};

Chart.register(centerTextPlugin);

// ── Fungsi Global Chart.js ───────────────────────────────────────────────────
let chartA_obj = null, chartB_obj = null, chartC_obj = null;

function renderDonutChart(canvasId, chartInst, blockingPct) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return chartInst;
  
  const bPct = Math.min(Math.max(blockingPct, 0), 100);
  const sPct = 100 - bPct;
  
  // Format angka ke 2 desimal
  const centerTextStr = bPct.toFixed(2) + '%';

  if (chartInst) {
    chartInst.data.datasets[0].data = [sPct, bPct];
    chartInst.config.options.plugins.centerText.text = centerTextStr;
    chartInst.update();
    return chartInst;
  }

  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['Berhasil (%)', 'Terblokir (%)'],
      datasets: [{
        data: [sPct, bPct],
        backgroundColor: ['#4ade80', '#f87171'],
        borderColor: ['#1c1031', '#1c1031'],
        borderWidth: 2
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '78%', // Memperbesar lubang tengah donat
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: '#ede9fe', font: { family: "'IBM Plex Mono', monospace", size: 11 } }
        },
        centerText: {
          text: centerTextStr
        }
      }
    }
  });
}

// ── Erlang B JS ──────────────────────────────────────────────────────────────
function erlangB(A, N) {
  if (A <= 0 || N <= 0) return 0;
  let E = 1.0;
  for (let i = 1; i <= Math.floor(N); i++) E = (A * E) / (i + A * E);
  return E;
}

function fmt(v, dec=4) {
  if (v === null || v === undefined || isNaN(v)) return "—";
  return Number(v).toFixed(dec);
}

// ── Nav ──────────────────────────────────────────────────────────────────────
function show(page) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.getElementById('page-' + page).classList.add('active');
  window.scrollTo(0,0);
}

// ── Kasus A ──────────────────────────────────────────────────────────────────
function calcA() {
  const Y = parseFloat(document.getElementById('a-Y').value);
  const N = parseFloat(document.getElementById('a-N').value);
  let A = Y / 0.95;
  const rows = [];
  const maxIter = 15, tol = 1e-8;
  for (let i = 0; i <= 10; i++) {
    const E = erlangB(A, N);
    const Yc = A * (1 - E);
    rows.push({i, A, E, Yc, err: i === 0 ? null : Math.abs(A - rows[rows.length-1].A_prev)});
    rows[rows.length-1].A_prev = A;
    const An = A + (Y - Yc) / (1 - E * E);
    if (Math.abs(An - A) < tol) { A = An; break; }
    A = An;
  }
  const E_final = erlangB(A, N);
  const Yf = A * (1 - E_final);
  document.getElementById('a-res-A').textContent = fmt(A);
  document.getElementById('a-res-B').textContent = fmt(E_final, 6);
  document.getElementById('a-res-Y').textContent = fmt(Yf);
  document.getElementById('a-res-rho').textContent = fmt(Yf / N);
  const tbody = document.getElementById('a-iter-body');
  tbody.innerHTML = '';
  rows.forEach((r, idx) => {
    const A_this = r.A_prev || r.A;
    const E_this = erlangB(A_this, N);
    const Yc_this = A_this * (1 - E_this);
    const err = idx === 0 ? '—' : fmt(Math.abs(A_this - (rows[idx-1].A_prev || rows[idx-1].A)), 8);
    tbody.innerHTML += `<tr><td>${r.i}</td><td>${fmt(A_this,8)}</td><td>${fmt(E_this,8)}</td><td>${fmt(Yc_this,8)}</td><td>${err}</td></tr>`;
  });
  
  // Set block dulu agar canvas mendapat size dari browser sebelum render chart
  document.getElementById('a-result').style.display = 'block';
  chartA_obj = renderDonutChart('chart-a', chartA_obj, E_final * 100);
}

// ── Kasus B ──────────────────────────────────────────────────────────────────
function calcB() {
  const Y = parseFloat(document.getElementById('b-Y').value);
  const N = parseFloat(document.getElementById('b-N').value);
  const k = parseFloat(document.getElementById('b-k').value);
  const G = Math.floor(N / k);
  let A = Y / 0.95;
  const rows = [];
  for (let i = 0; i <= 15; i++) {
    const Ag = A / G;
    const Eg = erlangB(Ag, k);
    const Yc = A * (1 - Eg);
    rows.push({i, A, Ag, Eg, Yc, err: i === 0 ? null : Math.abs(Y - Yc)});
    if (Math.abs(Y - Yc) < 1e-6) break;
    A = A + (Y - Yc) * 0.5;
  }
  const last = rows[rows.length - 1];
  document.getElementById('b-res-G').textContent = G;
  document.getElementById('b-res-A').textContent = fmt(last.A);
  document.getElementById('b-res-Agrp').textContent = fmt(last.Ag);
  document.getElementById('b-res-Bk').textContent = fmt(last.Eg, 6);
  document.getElementById('b-res-Y').textContent = fmt(last.Yc);
  document.getElementById('b-res-rho').textContent = fmt(last.Yc / N);
  const tbody = document.getElementById('b-iter-body');
  tbody.innerHTML = rows.map(r =>
    `<tr><td>${r.i}</td><td>${fmt(r.A,6)}</td><td>${fmt(r.Ag,6)}</td><td>${fmt(r.Eg,6)}</td><td>${fmt(r.Yc,6)}</td><td>${r.err === null ? '—' : fmt(r.err,6)}</td></tr>`
  ).join('');
  
  document.getElementById('b-result').style.display = 'block';
  chartB_obj = renderDonutChart('chart-b', chartB_obj, last.Eg * 100);
}

// ── Kasus C ──────────────────────────────────────────────────────────────────
function calcC() {
  const N = parseFloat(document.getElementById('c-N').value);
  const Y = parseFloat(document.getElementById('c-Y').value);
  const Vd = parseFloat(document.getElementById('c-Vd').value);
  const z = Vd / Y;
  const Vd0 = Y * (1 - Y / N);
  let A = Y + z * Y * N / (N - Y);
  const steps = [];
  for (let i = 0; i < 3; i++) {
    const E = erlangB(A, N);
    const Yh = A * (1 - E);
    steps.push({A, E, Yh, label: i === 0 ? 'Estimasi Pratt' : `Iterasi Puncak ${i}`});
    A = Math.max(A + (Y - Yh) / (1 - E * E), 0.001);
  }
  const last = steps[steps.length - 1];
  const E_f = erlangB(last.A, N);
  document.getElementById('c-res-z').textContent = fmt(z, 6);
  document.getElementById('c-res-Vd0').textContent = fmt(Vd0, 4);
  document.getElementById('c-res-A').textContent = fmt(last.A);
  document.getElementById('c-res-B').textContent = fmt(E_f, 6);
  document.getElementById('c-res-Y').textContent = fmt(last.Yh);
  document.getElementById('c-res-rho').textContent = fmt(last.Yh / N);
  document.getElementById('c-iter-body').innerHTML = steps.map(s =>
    `<tr><td style="font-family:var(--mono);font-size:.75rem">${s.label}</td><td>${fmt(s.A)}</td><td>${fmt(s.E,6)}</td><td>${fmt(s.Yh)}</td><td style="text-align:left;color:var(--muted);font-size:.72rem">Evaluasi Kalkulasi Lanjutan</td></tr>`
  ).join('');
  
  document.getElementById('c-result').style.display = 'block';
  chartC_obj = renderDonutChart('chart-c', chartC_obj, E_f * 100);
}

// ── Tabel Erlang B ───────────────────────────────────────────────────────────
function buildTable() {
  const A_vals = [.5,1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6,6.5,7,7.5,8,8.5,9,9.5,10,10.5,11,11.5,12,12.5,13,13.5,14,14.5,15];
  const N_vals = Array.from({length:20},(_,i)=>i+1);
  let html = '<table><thead><tr><th>N / A</th>';
  A_vals.forEach(a => html += `<th>${a}</th>`);
  html += '</tr></thead><tbody>';
  N_vals.forEach(N => {
    html += `<tr><td style="background:var(--navy); color:var(--sky); font-weight:bold;">${N}</td>`;
    A_vals.forEach(A => {
      const v = erlangB(A, N);
      html += `<td>${v < 0.001 ? v.toExponential(2) : v.toFixed(4)}</td>`;
    });
    html += '</tr>';
  });
  html += '</tbody></table>';
  document.getElementById('erlang-table-container').innerHTML = html;
}

function doLookup() {
  const A = parseFloat(document.getElementById('lu-A').value);
  const N = parseFloat(document.getElementById('lu-N').value);
  document.getElementById('lu-result').textContent = erlangB(A, N).toFixed(6);
}

// ── Soal 3: Optimasi Pratt (simulasi penuh) ──────────────────────────────────
function inverseErlangN(A, Btarget) {
  for (let N = 1; N <= 200; N++) {
    if (erlangB(A, N) <= Btarget) return N;
  }
  return 200;
}

function calcSoal3() {
  const AAB     = parseFloat(document.getElementById('s3-AAB').value);
  const Btarget = parseFloat(document.getElementById('s3-Btarget').value) / 100;
  const C1      = parseFloat(document.getElementById('s3-C1').value);
  const C2      = parseFloat(document.getElementById('s3-C2').value);
  const C3      = parseFloat(document.getElementById('s3-C3').value);
  const N1fix   = parseInt(document.getElementById('s3-N1fix').value) || 0;

  const rows = [];
  let bestRow = null;

  const N1_max = Math.ceil(AAB * 2.5);
  const N1_range = N1fix > 0 ? [N1fix] : Array.from({length: N1_max}, (_, i) => i + 1);

  for (const N1 of N1_range) {
    const B1   = erlangB(AAB, N1);
    const B1pct = B1 * 100;
    const Aov  = AAB * B1;

    const N2   = inverseErlangN(Aov, Btarget);
    const B2   = erlangB(Aov, N2);
    const B2pct = B2 * 100;
    const Aov2 = Aov * B2; 

    const N3   = Aov2 > 0.0001 ? inverseErlangN(Aov2, Btarget) : 1;
    const B3   = erlangB(Aov2, N3);
    const B3pct = B3 * 100;

    const Be2e = (B1 + (1-B1)*B2 + (1-B1)*(1-B2)*B3) * 100;
    const cost = N1*C1 + N2*C2 + N3*C3;

    const row = {N1, B1pct, Aov, N2, B2pct, Aov2, N3, B3pct, Be2e, cost};
    rows.push(row);

    if (!bestRow || cost < bestRow.cost) bestRow = row;
  }

  const tbody = document.getElementById('soal3-body');
  tbody.innerHTML = rows.map(r => {
    const isOpt = r === bestRow;
    const cls   = isOpt ? 'class="row-optimal"' : '';
    const ket   = isOpt ? '<span class="badge badge-gold">★ Pilihan Paling Ekonomis</span>' : '';
    return `<tr ${cls}>
      <td>${r.N1}</td>
      <td>${fmt(r.B1pct,4)}</td>
      <td>${fmt(r.Aov,4)}</td>
      <td>${r.N2}</td>
      <td>${fmt(r.B2pct,4)}</td>
      <td>${fmt(r.Aov2,4)}</td>
      <td>${r.N3}</td>
      <td>${fmt(r.B3pct,4)}</td>
      <td>${fmt(r.Be2e,4)}</td>
      <td>${r.cost}</td>
      <td>${ket}</td>
    </tr>`;
  }).join('');

  document.getElementById('s3-opt-N1').textContent   = bestRow.N1;
  document.getElementById('s3-opt-N2').textContent   = bestRow.N2;
  document.getElementById('s3-opt-N3').textContent   = bestRow.N3;
  document.getElementById('s3-opt-cost').textContent = bestRow.cost;
  document.getElementById('s3-opt-Be2e').textContent = fmt(bestRow.Be2e, 4);
  document.getElementById('s3-opt-B1').textContent   = fmt(bestRow.B1pct, 4);
  
  document.getElementById('s3-kesimpulan').innerHTML =
    `<span style="color:#fff;">Nilai N1 teroptimasi:</span> <strong>${bestRow.N1} Channel</strong> &nbsp;|&nbsp; <span style="color:#fff;">N2:</span> <strong>${bestRow.N2} Channel</strong> &nbsp;|&nbsp; <span style="color:#fff;">N3:</span> <strong>${bestRow.N3} Channel</strong><br>` +
    `<span style="color:#fff;">Ekstraksi Biaya Total Minimum:</span> <strong>${bestRow.cost} Unit</strong> &nbsp;|&nbsp; <span style="color:#fff;">Limit E2E Blocking:</span> <strong>${fmt(bestRow.Be2e,4)}%</strong><br>` +
    `<hr style="border-color:var(--border); margin:10px 0;">Profil Input: Ditawarkan A_AB=${AAB} E, Batas Toleransi B=${(Btarget*100).toFixed(2)}%, Matriks Harga: [C1=${C1}, C2=${C2}, C3=${C3}]`;

  document.getElementById('s3-result').style.display = 'block';
}

// ── Soal 4: MOE Simulation ───────────────────────────────────────────────────
function calcMOE() {
  const links = [];
  for (let i = 1; i <= 5; i++) {
    links.push({
      m:    parseFloat(document.getElementById(`m4-m${i}`).value),
      c:    parseFloat(document.getElementById(`m4-c${i}`).value),
      a:    parseFloat(document.getElementById(`m4-a${i}`).value),
      n:    parseInt(document.getElementById(`m4-n${i}`).value),
      ket:  document.getElementById(`m4-k${i}`).value,
    });
  }
  const target = parseFloat(document.getElementById('m4-target').value) / 100;

  const initRows = links.map(lk => {
    const Bn   = erlangB(lk.a, lk.n)   * 100;
    const Bn1  = erlangB(lk.a, lk.n+1) * 100;
    const extraCost = lk.c * lk.m;
    const hi   = extraCost > 0 ? (Bn - Bn1) / extraCost : 0;
    const cost = lk.c * lk.n * lk.m;
    return { ...lk, Bn, Bn1, extraCost, hi, cost };
  });

  const Be2e_init = (1 - initRows.reduce((p, r) => p * (1 - r.Bn/100), 1)) * 100;
  const cost_init = initRows.reduce((s, r) => s + r.cost, 0);

  const maxH = Math.max(...initRows.map(r => r.hi));
  document.getElementById('moe-init-body').innerHTML = initRows.map((r,i) => {
    const isMax = Math.abs(r.hi - maxH) < 0.0001;
    return `<tr ${isMax ? 'class="row-optimal"' : ''}>
      <td>${i+1}</td>
      <td style="text-align:left">${r.ket}</td>
      <td>${r.n}</td>
      <td>${fmt(r.Bn,4)}</td>
      <td>${fmt(r.Bn1,4)}</td>
      <td>${fmt(r.extraCost,1)}</td>
      <td><strong ${isMax ? 'style="color:var(--amber)"' : ''}>${fmt(r.hi,4)}</strong></td>
    </tr>`;
  }).join('') +
  `<tr style="background:rgba(255,255,255,0.05)"><td colspan="2"><strong>Akumulasi Baseline Total</strong></td><td></td>
    <td><strong style="color:var(--teal)">${fmt(Be2e_init,4)}</strong></td><td></td><td></td><td></td></tr>`;

  const initOk = Be2e_init <= target * 100;
  
  document.getElementById('moe-init-be2e-badge').textContent = `E2E = ${fmt(Be2e_init,4)}%`;
  document.getElementById('moe-init-be2e-badge').className   = `badge ${initOk ? 'badge-ok' : 'badge-err'}`;
  document.getElementById('moe-init-cost-label').textContent = `Kalkulasi Total Cost Jaringan = ${cost_init.toFixed(1)} Unit`;
  document.getElementById('moe-init-verdict').textContent    = initOk
    ? '✓ Tidak memerlukan optimasi!' : `⚠️ Mutu sangat rendah, diperlukan ekspansi algoritmik hingga batas ${(target*100).toFixed(1)}%`;

  const sorted = [...initRows].sort((a,b) => b.hi - a.hi);
  document.getElementById('moe-hi-interp').innerHTML =
    `<span style="color:#fff;">Fungsi Objektif:</span> Nilai hᵢ merepresentasikan tingkat efisiensi penurunan <i>blocking</i> per rasio biaya.<br><br>` +
    sorted.map((r,i) => {
      const lbl = i === 0 ? '<strong style="color:var(--amber); font-family:var(--title)">[Prioritas Eskalasi Tertinggi]</strong>' : i === sorted.length-1 ? '<span style="color:var(--muted)">[Efisiensi Marginal Terendah]</span>' : '';
      return `Target Link ${initRows.indexOf(r)+1} (${r.ket}) ⇾ Rasio <strong>h=${fmt(r.hi,4)}</strong> &nbsp; ${lbl}`;
    }).join('<br>') +
    `<br><br><span style="color:#fff;">Catatan Modul:</span> Engine algoritma iteratif akan senantiasa mencari profil <strong>hᵢ</strong> ekstrem pada tiap sirkulasi matematis guna meminimalisir nilai investasi.`;

  document.getElementById('moe-result').style.display = 'block';

  let Nstate = links.map(lk => lk.n);
  const iterRows = [];
  let step = 0;
  const MAX_ITER = 200;

  while (step <= MAX_ITER) {
    const Bs = Nstate.map((n,i) => erlangB(links[i].a, n) * 100);
    const Be2e = (1 - Bs.reduce((p,b) => p * (1 - b/100), 1)) * 100;
    const cost  = Nstate.reduce((s,n,i) => s + links[i].c * n * links[i].m, 0);

    iterRows.push({
      step, N: [...Nstate], B: [...Bs], Be2e, cost,
      addedLink: step === 0 ? '—' : null
    });

    if (Be2e <= target * 100) break;
    if (step >= MAX_ITER) break;

    const his = Nstate.map((n,i) => {
      const Bn  = erlangB(links[i].a, n)   * 100;
      const Bn1 = erlangB(links[i].a, n+1) * 100;
      const ec  = links[i].c * links[i].m;
      return ec > 0 ? (Bn - Bn1) / ec : 0;
    });
    const bestIdx = his.indexOf(Math.max(...his));
    iterRows[iterRows.length-1].addedLink = `Target Link ${bestIdx+1}`;
    Nstate[bestIdx]++;
    step++;
  }

  const tbody4b = document.getElementById('soal4b-body');
  tbody4b.innerHTML = iterRows.map(r => {
    const reached = r.Be2e <= target * 100;
    const cls     = reached ? 'class="row-optimal"' : '';
    const badge   = r.addedLink && r.addedLink !== '—'
      ? `<span class="badge badge-ok">${r.addedLink}</span>`
      : `<span style="color:var(--muted)">—</span>`;
    return `<tr ${cls}>
      <td style="color:var(--sky)">[#${r.step}]</td>
      ${r.N.map(n => `<td>${n}</td>`).join('')}
      ${r.B.map(b => `<td style="color:var(--muted)">${fmt(b,4)}</td>`).join('')}
      <td><strong style="color:var(--teal)">${fmt(r.Be2e,4)}</strong></td>
      <td>${r.cost.toFixed(1)}</td>
      <td>${badge}</td>
    </tr>`;
  }).join('');

  document.getElementById('s4b-empty').style.display   = 'none';
  document.getElementById('s4b-tbl-wrap').style.display = 'block';

  const finalRow   = iterRows[iterRows.length - 1];
  const N_init     = links.map(lk => lk.n);
  const N_final    = finalRow.N;
  const B_init     = N_init.map((n,i)  => erlangB(links[i].a, n)  * 100);
  const B_final    = N_final.map((n,i) => erlangB(links[i].a, n)  * 100);
  const Be2e_final = finalRow.Be2e;
  const cost_final = finalRow.cost;

  let tbody4c = '';
  for (let i = 0; i < 5; i++) {
    const delta = N_final[i] - N_init[i];
    tbody4c += `<tr>
      <td style="text-align:left; color:#fff;">Status N Segmen ${i+1} [${links[i].ket}]</td>
      <td>${N_init[i]}</td><td>${N_final[i]}</td>
      <td>${delta > 0 ? `<span class="cmp-cost" style="color:var(--teal)">+${delta}</span>` : '<span class="cmp-same">+0</span>'}</td>
      <td style="text-align:left">${delta === 0 ? '<span style="color:var(--muted)">Menandakan rute tidak perlu ekspansi.</span>' : 'Sistem mengekspansi rute otomatis.'}</td>
    </tr>`;
  }
  for (let i = 0; i < 5; i++) {
    const dB = B_final[i] - B_init[i];
    const dStr = dB < 0
      ? `<span class="cmp-improve">Turun ${fmt(Math.abs(dB),4)}%</span>`
      : dB === 0 ? '<span class="cmp-same">Ekuivalen</span>'
      : `<span class="cmp-cost">Meningkat ${fmt(dB,4)}%</span>`;
    const signif = Math.abs(dB) > 1 ? 'Distorsi blokade berkurang tajam' : '';
    tbody4c += `<tr>
      <td style="text-align:left; color:#fff;">Profil Blocking Segmen ${i+1}</td>
      <td>${fmt(B_init[i],4)}%</td><td>${fmt(B_final[i],4)}%</td>
      <td>${dStr}</td><td style="text-align:left">${signif}</td>
    </tr>`;
  }
  const dBe2e = Be2e_init - Be2e_final;
  
  tbody4c += `<tr style="background:rgba(217,70,239,0.1)">
    <td style="text-align:left; color:#fff;"><strong>Target Rasio B_e2e (%)</strong></td>
    <td><strong>${fmt(Be2e_init,4)}%</strong></td>
    <td><strong style="color:var(--teal)">${fmt(Be2e_final,4)}%</strong></td>
    <td class="cmp-improve"><strong>Turun Drastis ${fmt(dBe2e,4)}%</strong></td>
    <td style="text-align:left"><strong style="color:var(--ok)">Target ambang ${(target*100).toFixed(1)}% sukses. ✓</strong></td>
  </tr>`;
  const dCost = cost_final - cost_init;
  tbody4c += `<tr>
    <td style="text-align:left; color:#fff;">Agregat Investasi Biaya Jaringan</td>
    <td>${cost_init.toFixed(1)} M</td><td>${cost_final.toFixed(1)} M</td>
    <td class="cmp-cost" style="color:var(--amber)">Ekstra +${dCost.toFixed(1)} M</td>
    <td style="text-align:left">Perolehan harga setelah ekspansi utilitas.</td>
  </tr>`;
  tbody4c += `<tr>
    <td style="text-align:left; color:#fff;">Durasi Total Siklus Putaran Algoritma</td>
    <td>0 (Awal)</td><td>Siklus Ke-${iterRows.length - 1}</td>
    <td>${iterRows.length - 1} Iterasi Aktif</td><td></td>
  </tr>`;

  document.getElementById('s4c-body').innerHTML = tbody4c;

  const addCounts = N_final.map((n,i) => n - N_init[i]);
  const maxAddIdx = addCounts.indexOf(Math.max(...addCounts));
  document.getElementById('s4c-analisis').innerHTML =
    `<strong>Diagnosis Utama:</strong> Fokus eskalasi terbanyak dilakukan terhadap Link ${maxAddIdx+1} (${links[maxAddIdx].ket}) sejumlah total <strong style="color:var(--teal)">+${addCounts[maxAddIdx]} sirkuit baru</strong>, mengingat karakteristik rasio <i>hᵢ</i> nya paling dominan untuk memanipulasi profil <i>blocking</i> sistem secara universal.<br><br>` +
    `<strong>Verifikasi Penyelarasan Mutu:</strong> Probabilitas End-to-End di dalam jaringan (E2E) mengalami fase penurunan masif dari ${fmt(Be2e_init,4)}% menjadi <strong style="color:var(--ok)">${fmt(Be2e_final,4)}%</strong> ` +
    `sehingga sistem kini mematuhi parameter batasan standar mutu < ${(target*100).toFixed(1)}% ` +
    `secara absah, dengan konversi imbal dana (biaya investasi ekstra) bernilai <strong style="color:var(--amber)">${dCost.toFixed(1)} juta satuan</strong>.`;

  document.getElementById('s4c-empty').style.display   = 'none';
  document.getElementById('s4c-content').style.display = 'block';
}

// ── Trafik Flow ───────────────────────────────────────────────────────────────
function calcFlow() {
  const routes = [
    { name: 'Koneksi A → B', A: parseFloat(document.getElementById('f-A1').value), N: parseFloat(document.getElementById('f-N1').value) },
    { name: 'Koneksi A → C', A: parseFloat(document.getElementById('f-A2').value), N: parseFloat(document.getElementById('f-N2').value) },
    { name: 'Koneksi Dasar A → D', A: parseFloat(document.getElementById('f-A3').value), N: parseFloat(document.getElementById('f-N3').value) },
  ];
  const target = parseFloat(document.getElementById('f-target').value);
  const results = routes.map(r => {
    const E = erlangB(r.A, r.N);
    const Bpct = E * 100;
    const Ov = r.A * E;
    const ok = Bpct <= target;
    return { ...r, E, Bpct, Ov, ok };
  });
  const tbody = document.getElementById('flow-rute-body');
  tbody.innerHTML = results.map(r =>
    `<tr><td style="text-align:left;font-family:var(--title); font-weight:600; color:var(--sky)">${r.name}</td><td>${r.A}</td><td>${r.N}</td><td>${fmt(r.Bpct, 4)}</td><td style="color:var(--teal)">${fmt(r.Ov, 4)}</td><td><span class="badge ${r.ok?'badge-ok':'badge-err'}">${r.ok?'✓ Terkendali':'✕ Penolakan Ekstrem'}</span></td></tr>`
  ).join('');
  
  const OvAB = results[0].Ov;
  const OvAC = results[1].Ov;
  const AD_pure = results[2].A;
  
  document.getElementById('f-ov1').textContent = fmt(OvAB);
  document.getElementById('f-ov2').textContent = fmt(OvAC);
  document.getElementById('f-ov3').textContent = fmt(AD_pure);
  const Atotal = OvAB + OvAC + AD_pure;
  document.getElementById('f-total').textContent = fmt(Atotal);
  
  let N_AT = 1;
  while(true) {
    if ((erlangB(Atotal, N_AT) * 100) <= target) break;
    N_AT++;
  }
  
  document.getElementById('flow-summary').innerHTML =
    `<strong>Statistik Perilaku Segmen:</strong><br>` +
    results.map(r => `<span style="color:var(--sky)">${r.name}:</span> ${r.A} E dialirkan pada ${r.N} sirkuit ⇾ Blocking mutlak ${fmt(r.Bpct,3)}% menciptakan limbah trafik ${fmt(r.Ov,4)} Erlang.`).join('<br>') +
    `<br><br><strong>Instruksi Pembangunan Rute Tandem/Kolektor [A,T]:</strong><br>` +
    `Membutuhkan tampungan volumetrik kolektif sejumlah <strong style="color:var(--teal); font-size:1.1rem">${fmt(Atotal,4)} Erlang</strong>. ` +
    `Agar memenuhi jaminan kelancaran rute bypass ini di bawah GOS ${target}%, Anda harus menyiapkan minimum struktur kapasitas sebesar <strong style="color:var(--ok); font-size:1.1rem">${N_AT} Sirkuit Aktif</strong>.`;
    
  document.getElementById('flow-result').style.display = 'block';
}

// ── Init ─────────────────────────────────────────────────────────────────────
buildTable();
// Fungsi kalkulasi awal dimatikan, hanya dieksekusi saat klik "Jalankan".
</script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)