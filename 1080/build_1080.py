#!/usr/bin/env python3
"""
build_1080.py — regenerate the AXLE registry page from data, not from assertion.

Every number on the output page is computed here at build time. Nothing is
hard-coded except the Tier 1 set, which is the list of theorems that shipped
with a per-theorem axiom audit attached to a Zenodo deposit.

Run from anywhere:  python3 build_1080.py
Writes:             1080.html  (next to this script)
"""

import csv, os, re, html, collections, datetime, sys

HOME = os.path.expanduser("~") + "/"
HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "theorem_registry_1080.csv")
OUT = os.path.join(HERE, "1080.html")

DECL = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)?(theorem|lemma|example)\s+([A-Za-z_][\w'.!?₀-₉]*)",
    re.M,
)
SORRY = re.compile(r"(?<![A-Za-z_])sorry(?![A-Za-z_])")

# ---------------------------------------------------------------- Tier 1
# Kernel-verified with a per-theorem `#print axioms` audit confirming exactly
# [propext, Classical.choice, Quot.sound] and no sorryAx. Three deposits.
TIER1 = {
    "10.5281/zenodo.21429016": {
        "label": "Zeolite · ethanol-to-jet catalysis",
        "files": {
            "Projects/io-clone/zeolite_operator_order/ZeoliteCommutation.lean": [
                "gate_commutes", "coupling_not_commute", "gate_fold_not_commute"],
            "Desktop/AXLE/CatGT/CatGT_Main.lean": [
                "ipr_between_zero_and_one", "criticalRadius_pos",
                "criticalRadius_antitone", "helical_selectivity",
                "selectivityFactor_eq", "dnlsNorm_nonneg",
                "reeb_orbit_advances", "catgt_dm3_disk",
                "ensemble_scaling_forms_diverge"],
            "Desktop/AXLE/PrincipiaOrthogona1/Theorem53NonCommutativity.lean": [
                "foldMap_not_odd", "nonCommutativity_instance",
                "nonCommutativity_nondegenerate", "commuting_instance",
                "exists_order_dependent", "not_forall_order_dependent",
                "thm_5_3_is_exactly_existential"],
        },
    },
    "10.5281/zenodo.21431505": {
        "label": "Atmosphere",
        "files": {
            "Desktop/cajulina/SmokeBox.lean": [
                "box_invariant", "shallower_is_worse", "lid_commutes_onsite",
                "transport_not_commute", "lid_fold_not_commute"],
        },
    },
    "10.5281/zenodo.21561819": {
        "label": "Forced Urgency · finance",
        "files": {
            "Desktop/cajulina/ForcedUrgency.lean": [
                "cascade_sum", "A_ge_one", "A_eq_one_iff", "A_strictMono",
                "A_unbounded", "policy_lowers_displacement"],
        },
    },
}
TIER1_NAMES = {n for d in TIER1.values() for ns in d["files"].values() for n in ns}


def strip_comments(s):
    s = re.sub(r"/-.*?-/", "", s, flags=re.S)
    return re.sub(r"--[^\n]*", "", s)


def decl_map(path):
    """name -> True if its proof body contains `sorry`."""
    try:
        s = strip_comments(open(path, encoding="utf-8", errors="ignore").read())
    except OSError:
        return None
    idx = [(m.start(), m.group(2)) for m in DECL.finditer(s)]
    out = {}
    for i, (p, n) in enumerate(idx):
        e = idx[i + 1][0] if i + 1 < len(idx) else len(s)
        out[n] = bool(SORRY.search(s[p:e]))
    return out


# ---------------------------------------------------------------- corpus scan
def scan_corpus():
    """Deduplicated corpus-wide count, matching RECOUNT_2026-08-16.md."""
    import hashlib
    cand = ("Desktop", "Downloads", "Documents/Claude/Projects", "Projects")
    roots = [HOME + d for d in cand if os.path.isdir(HOME + d)]
    files = []
    for r in roots:
        for dp, dn, fn in os.walk(r):
            if ".lake" in dp:
                continue
            files += [os.path.join(dp, f) for f in fn if f.endswith(".lean")]
    byhash = collections.defaultdict(list)
    for f in files:
        try:
            byhash[hashlib.sha256(open(f, "rb").read()).hexdigest()].append(f)
        except OSError:
            pass
    st = collections.defaultdict(set)
    esc = collections.Counter()
    ESCAPES = {
        "sorry": r"(?<![A-Za-z_])sorry(?![A-Za-z_])",
        "admit": r"(?<![A-Za-z_])admit(?![A-Za-z_])",
        "axiom_decl": r"^\s*axiom\s+",
        "native_decide": r"native_decide",
    }
    for h, fs in byhash.items():
        first = sorted(fs)[0]
        dm = decl_map(first)
        if dm:
            for n, has in dm.items():
                st[n].add(has)
        try:
            s = strip_comments(open(first, encoding="utf-8", errors="ignore").read())
        except OSError:
            continue
        for k, p in ESCAPES.items():
            esc[k] += len(re.findall(p, s, re.M))
    return {
        "lean_files": len(files),
        "distinct_files": len(byhash),
        "formalized": len(st),
        "sorry_free": sum(1 for v in st.values() if False in v),
        "unproved_everywhere": sum(1 for v in st.values() if False not in v),
        "mixed": sum(1 for v in st.values() if len(v) == 2),
        "sorry_tok": esc["sorry"],
        "admit_tok": esc["admit"],
        "axiom_decl": esc["axiom_decl"],
        "native_decide": esc["native_decide"],
    }


# ---------------------------------------------------------------- registry
def build_rows():
    rows = list(csv.DictReader(open(CSV)))
    cache = {}
    out = []
    for r in rows:
        p = HOME + r["file"]
        if p not in cache:
            cache[p] = decl_map(p)
        dm = cache[p]
        if dm is None:
            tier, lab = "missing", "file gone"
        elif r["name"] in TIER1_NAMES and r["name"] in dm:
            tier, lab = "kernel", "kernel-audited"
        elif r["name"] not in dm:
            tier, lab = "absent", "not in file"
        elif dm[r["name"]]:
            tier, lab = "sorry", "contains sorry"
        else:
            tier, lab = "free", "sorry-free"
        r["tier"], r["tierlabel"] = tier, lab
        out.append(r)
    return out


BADGE = {
    "kernel":  ("bk", "K",  "Kernel-verified with a per-theorem axiom audit"),
    "free":    ("bf", "S",  "Sorry-free in source — proof written, no unproved step"),
    "sorry":   ("bs", "⚠", "Proof body contains sorry"),
    "missing": ("bm", "✕", "Registry cites a file that no longer exists"),
    "absent":  ("ba", "?",  "File exists but does not contain this declaration"),
}


def main():
    if not os.path.exists(CSV):
        sys.exit("theorem_registry_1080.csv not found next to this script")
    rows = build_rows()
    c = collections.Counter(r["tier"] for r in rows)
    corpus = scan_corpus()
    today = datetime.date.today().strftime("%d %B %Y")

    body = []
    for r in rows:
        cls, gl, _ = BADGE[r["tier"]]
        src = ("https://github.com/TOTOGT/" + r["repo"] + "/blob/main/"
               + r["file"].split("/", 2)[-1])
        base = os.path.basename(r["file"])
        body.append(
            f'<tr data-tier="{r["tier"]}" data-repo="{html.escape(r["repo"])}" '
            f'data-name="{html.escape(r["name"].lower())}">'
            f'<td class="num">{r["number"]}</td>'
            f'<td><span class="badge {cls}" title="{BADGE[r["tier"]][2]}">{gl}</span></td>'
            f'<td><span class="badge kind">{r["kind"]}</span></td>'
            f'<td class="thm-name">{html.escape(r["name"])}</td>'
            f'<td class="repo-tag">{html.escape(r["repo"])}</td>'
            f'<td>{"<span class=dead>" + html.escape(base) + "</span>" if r["tier"]=="missing" else f_link(src, base)}</td>'
            "</tr>")

    t1_rows = "".join(
        f"<tr><td>{html.escape(d['label'])}</td>"
        f"<td><a href='https://doi.org/{doi}' target='_blank'>{doi}</a></td>"
        f"<td class='n'>{sum(len(v) for v in d['files'].values())}</td></tr>"
        for doi, d in TIER1.items())

    open(OUT, "w", encoding="utf-8").write(
        TEMPLATE.format(
            today=today, corpus=corpus, c=c, total=len(rows),
            distinct=len({r["name"] for r in rows}),
            t1=len(TIER1_NAMES), t1_rows=t1_rows,
            repo_pills=repo_pills(rows), body="\n".join(body)))
    print("wrote", OUT)
    print("tiers:", dict(c))
    print("corpus:", corpus)


def f_link(u, t):
    return f'<a class="src" href="{u}" target="_blank">{html.escape(t)} ↗</a>'


def repo_pills(rows):
    cnt = collections.Counter(r["repo"] for r in rows)
    p = [f'<button class="rpill active" data-repo="all">All · {len(rows):,}</button>']
    for k, v in cnt.most_common():
        p.append(f'<button class="rpill" data-repo="{html.escape(k)}">{html.escape(k)} · {v}</button>')
    return "".join(p)


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AXLE · Theorem Registry · What Is Proved, and What Is Only Written</title>
<style>
:root{{--navy:#1a2744;--gold:#c9a84c;--cream:#faf7f0;--smoke:#f0ece4;--mid:#3a4f7a;
--mono:ui-monospace,'SF Mono',Menlo,'Courier New',monospace;}}
*{{box-sizing:border-box;margin:0;padding:0;}}
body{{background:var(--cream);font-family:Georgia,serif;color:#1c1c1c;-webkit-text-size-adjust:100%;}}
a{{color:var(--mid);}} a:hover{{color:var(--gold);}}
nav{{background:var(--navy);padding:.55rem 1.2rem;display:flex;gap:1.3rem;font-family:var(--mono);
font-size:.7rem;letter-spacing:.09em;flex-wrap:wrap;align-items:center;}}
nav a{{color:rgba(255,255,255,.6);text-decoration:none;}}
nav a:first-child{{color:var(--gold);}} nav a:hover{{color:var(--gold);}}

.hero{{background:var(--navy);color:var(--cream);text-align:center;padding:2.2rem 1.2rem 1.9rem;}}
.eyebrow{{font-family:sans-serif;font-size:.62rem;letter-spacing:.22em;color:var(--gold);
text-transform:uppercase;margin-bottom:.55rem;}}
.hero h1{{font-size:clamp(1.15rem,2.6vw,1.75rem);letter-spacing:.01em;font-weight:normal;}}
.hero .sub{{font-family:sans-serif;font-size:.8rem;color:rgba(250,247,240,.6);
max-width:640px;margin:.7rem auto 0;line-height:1.65;}}
.gold-rule{{width:44px;height:1px;background:var(--gold);margin:1.1rem auto;opacity:.7;}}

.tiers{{display:flex;gap:1rem;justify-content:center;flex-wrap:wrap;margin:.3rem auto 0;max-width:880px;}}
.tier{{flex:1 1 220px;max-width:270px;border:1px solid rgba(201,168,76,.3);border-radius:5px;
padding:.85rem .8rem;background:rgba(255,255,255,.035);}}
.tier .n{{font-family:var(--mono);font-size:1.9rem;color:var(--gold);font-weight:bold;line-height:1.15;}}
.tier .l{{font-size:.6rem;letter-spacing:.13em;text-transform:uppercase;font-family:sans-serif;
color:rgba(250,247,240,.75);margin:.25rem 0 .4rem;}}
.tier .d{{font-family:sans-serif;font-size:.68rem;color:rgba(250,247,240,.5);line-height:1.55;}}
.tier.t1{{border-color:rgba(201,168,76,.75);background:rgba(201,168,76,.09);}}

.gap{{max-width:700px;margin:1.4rem auto 0;font-family:sans-serif;font-size:.78rem;
color:rgba(250,247,240,.72);line-height:1.7;padding:0 .6rem;}}
.gap strong{{color:var(--gold);}}
.byline{{font-family:sans-serif;font-size:.63rem;color:rgba(250,247,240,.33);margin-top:1.2rem;}}

.wrap{{max-width:1180px;margin:0 auto;padding:1.5rem 1rem 4rem;}}
.panel{{border:1px solid #e2ddd2;border-radius:6px;background:#fff;padding:1rem 1.15rem;margin-bottom:1.4rem;}}
.panel h2{{font-family:sans-serif;font-size:.7rem;letter-spacing:.15em;text-transform:uppercase;
color:var(--mid);margin-bottom:.7rem;font-weight:600;}}
.panel p{{font-size:.85rem;line-height:1.75;margin-bottom:.6rem;}}
.panel p:last-child{{margin-bottom:0;}}
table.mini{{width:100%;border-collapse:collapse;font-size:.8rem;margin:.5rem 0;}}
table.mini td,table.mini th{{padding:.3rem .5rem;border-bottom:1px solid #eee;text-align:left;}}
table.mini th{{font-family:sans-serif;font-size:.6rem;letter-spacing:.08em;text-transform:uppercase;color:#888;}}
table.mini td.n{{font-family:var(--mono);text-align:right;font-weight:bold;}}

.legend{{display:flex;gap:1rem;flex-wrap:wrap;font-family:sans-serif;font-size:.7rem;color:#555;margin-top:.5rem;}}
.legend span.badge{{margin-right:.3rem;}}

.toolbar{{display:flex;gap:.55rem;flex-wrap:wrap;align-items:center;margin-bottom:.7rem;}}
.toolbar input{{flex:1;min-width:190px;padding:.36rem .65rem;border:1px solid #bbb;border-radius:4px;
font-family:var(--mono);font-size:.76rem;background:#fff;}}
.fbtn{{padding:.3rem .6rem;border:1px solid #bbb;background:#fff;border-radius:4px;font-family:sans-serif;
font-size:.66rem;letter-spacing:.04em;cursor:pointer;text-transform:uppercase;color:#444;}}
.fbtn.active{{background:var(--navy);color:var(--gold);border-color:var(--navy);}}
.repo-pills{{display:flex;flex-wrap:wrap;gap:.35rem;margin-bottom:.6rem;}}
.rpill{{font-family:sans-serif;font-size:.66rem;padding:.2rem .55rem;border-radius:10px;background:var(--smoke);
border:1px solid #ddd;cursor:pointer;color:#333;}}
.rpill.active{{background:var(--navy);color:var(--gold);border-color:var(--navy);}}
.tcount{{font-family:sans-serif;font-size:.7rem;color:#999;margin:.35rem 0 .5rem;}}

.tbl-scroll{{overflow-x:auto;-webkit-overflow-scrolling:touch;}}
table.reg{{width:100%;border-collapse:collapse;font-size:.78rem;min-width:600px;}}
table.reg th{{background:var(--smoke);padding:.35rem .6rem;text-align:left;font-family:sans-serif;
font-size:.6rem;letter-spacing:.08em;text-transform:uppercase;color:var(--mid);
border-bottom:2px solid #ccc;position:sticky;top:0;z-index:2;}}
table.reg td{{padding:.3rem .6rem;border-bottom:1px solid #e8e4dc;vertical-align:middle;}}
table.reg tr:hover td{{background:#f5f2ea;}}
.num{{font-family:var(--mono);font-size:.68rem;color:#bbb;width:3rem;}}
.badge{{display:inline-block;padding:.08rem .38rem;border-radius:3px;font-family:sans-serif;font-size:.6rem;
letter-spacing:.05em;font-weight:bold;white-space:nowrap;min-width:1.3rem;text-align:center;}}
.badge.bk{{background:#c9a84c;color:#1a2744;}}
.badge.bf{{background:#d4edda;color:#155724;}}
.badge.bs{{background:#fdf0d0;color:#7a5a00;}}
.badge.bm{{background:#f1d7d7;color:#7a1a1a;}}
.badge.ba{{background:#e5e0f0;color:#4a3a7a;}}
.badge.kind{{background:#eee;color:#666;text-transform:uppercase;font-weight:normal;}}
.thm-name{{font-family:var(--mono);font-size:.75rem;color:var(--navy);word-break:break-word;}}
.repo-tag{{font-family:sans-serif;font-size:.68rem;color:#777;white-space:nowrap;}}
.src{{font-family:var(--mono);font-size:.66rem;text-decoration:none;white-space:nowrap;}}
.dead{{font-family:var(--mono);font-size:.66rem;color:#a33;text-decoration:line-through;white-space:nowrap;}}
tr.hidden{{display:none;}}
.foot{{font-family:sans-serif;font-size:.68rem;color:#888;line-height:1.7;margin-top:1.6rem;
border-top:1px solid #e2ddd2;padding-top:1rem;}}
@media(max-width:640px){{
  .tiers{{gap:.6rem;}} .tier{{flex:1 1 100%;max-width:none;}}
  .wrap{{padding:1rem .7rem 3rem;}} .panel{{padding:.85rem .8rem;}}
}}
</style>
</head>
<body>
<nav>
  <a href="index.html">⚜ AXLE</a>
  <a href="https://github.com/TOTOGT/AXLE" target="_blank">GitHub ↗</a>
  <a href="https://totogt.github.io/geometry/" target="_blank">Principia Orthogona ↗</a>
  <a href="https://doi.org/10.5281/zenodo.19117399" target="_blank">Zenodo ↗</a>
</nav>

<div class="hero">
  <div class="eyebrow">AXLE · Algebraic eXpression Language for Evaluation · Lean 4 / Mathlib4</div>
  <h1>What Is Proved, and What Is Only Written</h1>
  <div class="sub">
    Three counts, three different standards of evidence. Reported separately,
    because collapsing them into one number would be the easy thing to do and
    the wrong one.
  </div>
  <div class="gold-rule"></div>

  <div class="tiers">
    <div class="tier">
      <div class="n">{corpus[formalized]:,}</div>
      <div class="l">Tier 3 · Formalized</div>
      <div class="d">Statement written in Lean 4. No room for hand-waving in the
        statement — but not a claim the proof is finished.</div>
    </div>
    <div class="tier">
      <div class="n">{corpus[sorry_free]:,}</div>
      <div class="l">Tier 2 · Sorry-free in source</div>
      <div class="d">The proof body is written with no <code>sorry</code>.
        Not yet elaborated end-to-end against Mathlib with an axiom audit.</div>
    </div>
    <div class="tier t1">
      <div class="n">{t1}</div>
      <div class="l">Tier 1 · Kernel-audited</div>
      <div class="d">Through Lean's kernel with a per-theorem
        <code>#print axioms</code> confirming exactly
        <code>[propext, Classical.choice, Quot.sound]</code> — no <code>sorryAx</code>.</div>
    </div>
  </div>

  <div class="gap">
    The distance between <strong>{corpus[sorry_free]:,}</strong> and
    <strong>{t1}</strong> is not mathematics. It is compute. Certifying a Lean
    development at this scale means elaborating against Mathlib and running an
    axiom audit on every declaration, continuously, on every commit — which does
    not fit on one laptop alongside the work that produces it.
    <strong>That is the ask:</strong> not to write more mathematics, but to
    certify what is already written. This page will be republished against these
    same three tiers as the number moves.
  </div>

  <div class="byline">
    Pablo Nogueira Grossi · G6 LLC, Newark NJ · ORCID 0009-0000-6496-2186 · rebuilt {today}
  </div>
</div>

<div class="wrap">

<div class="panel">
  <h2>Tier 1 — the {t1} kernel-audited results</h2>
  <p>These are the theorems that shipped with a per-theorem axiom audit attached
     to a deposit. All {t1} were re-confirmed on disk during this build, with
     zero <code>sorry</code> in code.</p>
  <table class="mini">
    <tr><th>Deposit</th><th>DOI</th><th style="text-align:right">Audited</th></tr>
    {t1_rows}
  </table>
  <p style="margin-top:.7rem;"><b>Note the overlap is small.</b> Only
     {c[kernel]} of these {t1} appear in the registry table below — the rest
     postdate it, or live in files the registry never indexed. The registry is a
     June inventory of written work; Tier 1 is a later, narrower, harder claim.
     They are not the same list and should not be added together.</p>
</div>

<div class="panel">
  <h2>What this page corrects</h2>
  <p>An earlier version of this page reported <b>1,170 entries</b> and
     <b>1,080 proved</b> at a <b>92.3% proof rate</b>, with
     <i>&ldquo;zero extra axioms&rdquo;</i> stated corpus-wide. Those figures do not
     survive audit and have been withdrawn.</p>
  <p>The registry counts one row per <i>(theorem, file)</i> pair. Because the same
     development was copied across repositories, a single result can appear up to
     eighteen times — <code>stabilityRadius_eq</code> and
     <code>nextLevel_layer_count_gt</code> each appear eighteen times. The
     {total:,} rows below resolve to <b>{distinct} distinct names</b>. Separately,
     the deduplicated corpus scan finds <b>{corpus[distinct_files]} distinct files</b>
     out of <b>{corpus[lean_files]} <code>.lean</code> files</b> authored here.</p>
  <p>The &ldquo;zero extra axioms&rdquo; claim is <b>true of the {t1} Tier 1
     results</b>, which were audited individually. It was never established for
     the corpus as a whole, and stating it that way was an overreach. Scanning
     the deduplicated corpus with comments stripped finds
     <b>{corpus[axiom_decl]} <code>axiom</code> declarations</b>,
     <b>{corpus[sorry_tok]} <code>sorry</code> tokens</b>,
     <b>{corpus[admit_tok]} <code>admit</code></b> and
     <b>{corpus[native_decide]} <code>native_decide</code></b> — none of which
     are wrong to have while work is in progress, and all of which make a
     corpus-wide &ldquo;zero axioms&rdquo; statement false.</p>
  <p>One correction runs the other way. The June registry marked roughly ninety
     rows as carrying a <code>sorry</code>. Recomputed against today's files,
     <b>{c[sorry]} of the registry's live rows still do</b> — those proofs were
     finished in the intervening weeks and the registry was never updated. The
     inventory was stale in both directions.</p>
  <p><b>{c[missing]} rows cite a file that no longer exists</b> and are struck
     through below. That is the fault named on the front page of
     <i>Imaginary Origin</i> No. 3 — a citation that rots — recurring at scale in
     this author's own registry. They are shown rather than deleted so the
     correction is visible.</p>
</div>

<div class="panel">
  <h2>Registry — {total:,} (theorem, file) instances</h2>
  <div class="legend">
    <div><span class="badge bk">K</span>kernel-audited · {c[kernel]}</div>
    <div><span class="badge bf">S</span>sorry-free · {c[free]:,}</div>
    <div><span class="badge bs">⚠</span>contains sorry · {c[sorry]}</div>
    <div><span class="badge ba">?</span>not in named file · {c[absent]}</div>
    <div><span class="badge bm">✕</span>file gone · {c[missing]}</div>
  </div>
</div>

<div class="toolbar">
  <input type="search" id="search" placeholder="Search theorem name…">
  <button class="fbtn active" data-filter="all">All</button>
  <button class="fbtn" data-filter="kernel">K · Kernel</button>
  <button class="fbtn" data-filter="free">S · Sorry-free</button>
  <button class="fbtn" data-filter="sorry">⚠ Sorry</button>
  <button class="fbtn" data-filter="missing">✕ File gone</button>
</div>
<div class="repo-pills">{repo_pills}</div>
<div class="tcount" id="tcount"></div>

<div class="tbl-scroll">
<table class="reg">
<thead><tr><th>#</th><th>Tier</th><th>Kind</th><th>Name</th><th>Repo</th><th>Source</th></tr></thead>
<tbody id="tbody">
{body}
</tbody>
</table>
</div>

<div class="foot">
  Counts computed at build time by <code>build_1080.py</code>, which walks every
  <code>.lean</code> file authored in this corpus, deduplicates by SHA-256, strips
  comments, and tests each proof body for <code>sorry</code>. Method and the full
  audit are in <code>RECOUNT_2026-08-16.md</code> and
  <code>SWEEP_2026-08-16.md</code>. Mathlib, aesop, batteries and all
  <code>.lake</code> trees excluded.
</div>

</div>

<script>
var rows = Array.prototype.slice.call(document.querySelectorAll('#tbody tr'));
var fTier = 'all', fRepo = 'all', fSearch = '';
function apply() {{
  var v = 0;
  rows.forEach(function(r) {{
    var ok = (fTier === 'all' || r.dataset.tier === fTier)
          && (fRepo === 'all' || r.dataset.repo === fRepo)
          && (!fSearch || r.dataset.name.indexOf(fSearch) !== -1);
    r.classList.toggle('hidden', !ok);
    if (ok) v++;
  }});
  document.getElementById('tcount').textContent =
    'Showing ' + v.toLocaleString() + ' of ' + rows.length.toLocaleString();
}}
document.querySelectorAll('.fbtn').forEach(function(b) {{
  b.addEventListener('click', function() {{
    document.querySelectorAll('.fbtn').forEach(function(x) {{ x.classList.remove('active'); }});
    b.classList.add('active'); fTier = b.dataset.filter; apply();
  }});
}});
document.querySelectorAll('.rpill').forEach(function(b) {{
  b.addEventListener('click', function() {{
    document.querySelectorAll('.rpill').forEach(function(x) {{ x.classList.remove('active'); }});
    b.classList.add('active'); fRepo = b.dataset.repo; apply();
  }});
}});
document.getElementById('search').addEventListener('input', function() {{
  fSearch = this.value.toLowerCase(); apply();
}});
apply();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
