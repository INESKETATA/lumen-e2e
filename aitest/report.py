"""Génération du tableau de bord HTML autonome, du résumé Markdown et du journal de prompts lisible."""
from __future__ import annotations

import html
import json
import time
from pathlib import Path

from . import __version__

E = html.escape


def _fmt(v, suffix="%", nd=1):
    if v is None:
        return "—"
    if isinstance(v, float):
        v = round(v, nd)
    return f"{v}{suffix}".replace(".", ",")


# ----------------------------------------------------------------------------- composants
def _tile(label, value, sub="", tone=""):
    return (f'<div class="tile {tone}"><div class="t-label">{E(label)}</div>'
            f'<div class="t-value">{value}</div><div class="t-sub">{sub}</div></div>')


def _bars(rows, series, max_v=100.0, unit="%"):
    """Barres horizontales groupées. rows=[(libellé, [v1, v2...])], series=[(nom, var css)]."""
    legend = "".join(f'<span class="lg"><i style="background:var({c})"></i>{E(n)}</span>' for n, c in series)
    out = [f'<div class="legend">{legend}</div><div class="bars">']
    for label, vals in rows:
        out.append(f'<div class="b-row"><div class="b-label">{E(label)}</div><div class="b-tracks">')
        for (name, color), v in zip(series, vals):
            w = 0 if v is None else max(0.0, min(100.0, 100 * v / max_v))
            txt = _fmt(v, unit)
            out.append(f'<div class="b-track" data-tip="{E(name)} — {E(label)} : {E(txt)}">'
                       f'<div class="b-fill" style="width:{w:.1f}%;background:var({color})"></div>'
                       f'<span class="b-val">{txt}</span></div>')
        out.append("</div></div>")
    out.append("</div>")
    return "".join(out)


def _status(label, kind):
    icon = {"good": "✓", "critical": "✕", "warning": "!", "serious": "▲", "neutral": "–"}[kind]
    return f'<span class="st st-{kind}"><b>{icon}</b>{E(label)}</span>'


OUTCOME_KIND = {"réparé": "good", "bug détecté": "good", "sans changement": "neutral",
                "fausse réparation": "critical", "échec de réparation": "serious"}


# ----------------------------------------------------------------------------- rapport
def build_report(cfg: dict, run_dir: Path, m: dict, base: dict | None, journeys: list[dict]) -> Path:
    g, s, h = m.get("generation", {}), m.get("stability", {}), m.get("healing", {})
    bg = (base or {}).get("generation", {})
    bs = (base or {}).get("stability", {})
    demo = g.get("model") == "demo-cassettes" or g.get("provider") == "replay"
    titles = {j["id"]: j["title"] for j in journeys}

    tiles = "".join([
        _tile("Scripts exécutables", _fmt(g.get("executable_final_pct")),
              f"{_fmt(g.get('executable_first_pct'))} dès le 1er essai"),
        _tile("Tests instables", _fmt(s.get("flaky_pct")), f"sur {s.get('runs', '—')} exécutions répétées",
              "good" if s.get("flaky_pct") == 0 else "warn"),
        _tile("Couverture des parcours", _fmt(s.get("journey_coverage_pct")),
              f"{len(s.get('journeys_covered', []))}/{len(journeys)} parcours verts et stables"),
        _tile("Couverture des routes", _fmt(s.get("route_coverage_pct")), "routes de l'application visitées"),
        _tile("Robustesse des sélecteurs", _fmt((g.get("robustness_avg") or 0) * 100, "/100", 0),
              f"{g.get('selector_count', 0)} sélecteurs analysés"),
        _tile("Réparations valides v1→v2", _fmt(h.get("repair_valid_pct")),
              f"{h.get('to_heal', 0)} tests cassés par l'évolution"),
        _tile("Fausses réparations", str(h.get("false_repairs", "—")),
              f"bugs détectés : {h.get('bug_detected', '—')}/{h.get('bug_sensitive_tests', '—')}",
              "good" if h.get("false_repairs") == 0 else "bad"),
        _tile("Coût IA estimé", f"{g.get('cost', {}).get('cost_usd', 0) + h.get('cost', {}).get('cost_usd', 0):.2f} $".replace('.', ','),
              f"{g.get('cost', {}).get('calls', 0) + h.get('cost', {}).get('calls', 0)} appels LLM"),
    ])

    comp = ""
    if bg:
        rows = [
            ("Sortie JSON conforme", [g.get("format_ok_first_pct"), bg.get("format_ok_first_pct")]),
            ("Validation statique OK", [g.get("static_ok_first_pct"), bg.get("static_ok_first_pct")]),
            ("Exécutable au 1er essai", [g.get("executable_first_pct"), bg.get("executable_first_pct")]),
            ("Exécutable final", [g.get("executable_final_pct"), bg.get("executable_final_pct")]),
            ("Robustesse des sélecteurs (/100)",
             [(g.get("robustness_avg") or 0) * 100, (bg.get("robustness_avg") or 0) * 100]),
            ("Tests stables et verts", [s.get("stable_pass_pct"), bs.get("stable_pass_pct")]),
        ]
        comp = f"""
<section class="card">
  <h2>Étude d'ablation : prompt ancré vs prompt naïf</h2>
  <p class="lead">Même modèle, mêmes parcours. La variante <b>ancrée</b> reçoit les captures réelles de l'interface
  (arbre ARIA + attributs de test), des règles de robustesse et un exemple ; elle bénéficie d'une boucle de correction
  guidée par l'exécution. La variante <b>naïve</b> ne reçoit que le texte du parcours, sans rétroaction.</p>
  {_bars(rows, [("Ancré (DOM + règles + rétroaction)", "--series-1"), ("Naïf (texte seul)", "--series-2")])}
</section>"""

    # ------------------------------------------------ tableau par parcours
    heal_map = {t["journey"]: t for t in h.get("per_test", [])}
    outc = s.get("outcomes", {})
    trs = []
    for r in g.get("per_journey", []):
        runs = outc.get(f"test_{r['journey']}.py", [])
        dots = "".join(f'<i class="dot {"ok" if o == "passed" else "ko"}" data-tip="Exécution {i + 1} : {o}"></i>'
                       for i, o in enumerate(runs))
        ht = heal_map.get(r["journey"], {})
        heal_cell = _status(ht["outcome"], OUTCOME_KIND.get(ht["outcome"], "neutral")) if ht else "—"
        verdict = ht.get("ai_verdict") or ""
        first = _status("oui", "good") if r["first_try"] else _status("non", "serious")
        final = _status("oui", "good") if r["final"] else _status("non", "critical")
        errs = ", ".join(sorted(set(r["error_kinds"]))) or "—"
        trs.append(f"<tr><td><b>{r['journey']}</b></td><td>{E(r['title'])}</td><td>{E(r['priority'] or '')}</td>"
                   f"<td>{first}</td><td>{final}</td><td class='num'>{r['rounds']}</td><td>{E(errs)}</td>"
                   f"<td class='num'>{_fmt((r['robustness'] or 0) * 100, '', 0)}</td><td>{dots}</td>"
                   f"<td>{heal_cell}</td><td><code>{E(verdict)}</code></td></tr>")
    table = f"""
<section class="card">
  <h2>Détail par parcours</h2>
  <div class="scroll"><table>
    <thead><tr><th>ID</th><th>Parcours</th><th>Priorité</th><th>1er essai</th><th>Final</th><th>Tours</th>
    <th>Erreurs IA</th><th>Robustesse</th><th>Stabilité</th><th>Évolution v2</th><th>Diagnostic IA</th></tr></thead>
    <tbody>{''.join(trs)}</tbody></table></div>
</section>"""

    # ------------------------------------------------ sélecteurs
    strat = g.get("selector_strategies", {})
    total_sel = sum(strat.values()) or 1
    names = {"test_id": "data-testid", "role": "rôle + nom accessible", "label": "libellé",
             "placeholder": "placeholder", "text": "texte", "css_id": "CSS #id", "css_attr": "CSS [attribut]",
             "css_class": "CSS .classe", "css_structural": "CSS structurel", "xpath": "XPath", "other": "autre"}
    order = sorted(strat, key=lambda k: -strat[k])
    sel_rows = [(names.get(k, k), [100 * strat.get(k, 0) / total_sel, 100 * bg.get("selector_strategies", {}).get(k, 0)
                                   / (sum(bg.get("selector_strategies", {}).values()) or 1) if bg else None])
                for k in sorted(set(strat) | set(bg.get("selector_strategies", {}) if bg else []),
                                key=lambda k: -(strat.get(k, 0)))]
    if not bg:
        sel_rows = [(l, [v[0]]) for l, v in sel_rows]
    sel_series = [("Ancré", "--series-1")] + ([("Naïf", "--series-2")] if bg else [])
    surv = h.get("selector_survival", {})
    surv_rows = [(names.get(k, k), [v["pct"]]) for k, v in sorted(surv.items(), key=lambda kv: -kv[1]["total"])]
    selectors = f"""
<section class="grid2">
  <div class="card">
    <h2>Stratégies de sélection utilisées</h2>
    <p class="lead">Part de chaque stratégie parmi les sélecteurs des tests (score pondéré : data-testid = 1,
    rôle = 0,9, libellé = 0,85, texte = 0,5, classe CSS = 0,15, XPath = 0).</p>
    {_bars(sel_rows, sel_series)}
  </div>
  <div class="card">
    <h2>Survie des sélecteurs à l'évolution v1 → v2</h2>
    <p class="lead">Part des sélecteurs v1 conservés tels quels après réparation. Un <code>data-testid</code> ne
    survit que si l'équipe le maintient (contrat de testabilité) ; un rôle survit tant que le libellé est stable.</p>
    {_bars(surv_rows, [("Sélecteurs conservés", "--series-3")]) if surv_rows else "<p>—</p>"}
  </div>
</section>"""

    # ------------------------------------------------ auto-réparation
    hc = h.get("outcomes", {})
    heal_sec = ""
    if h:
        steps = "".join(f'<div class="funnel-item">{_status(k, OUTCOME_KIND.get(k, "neutral"))}'
                        f'<span class="f-num">{v}</span></div>' for k, v in hc.items())
        heal_sec = f"""
<section class="card">
  <h2>Auto-réparation face à l'évolution de l'interface</h2>
  <p class="lead">La release candidate v2 combine 10 changements d'interface et une régression réelle
  (le total du panier ignore les quantités). L'IA doit adapter les tests obsolètes <b>sans masquer la régression</b>.
  Vérité terrain automatique : un test est « sensible au bug » s'il échoue sur v1 + bug injecté.</p>
  <div class="kpis">
    <div><span>{_fmt(h.get('survival_pct'))}</span>des tests v1 passent sur v2 sans modification</div>
    <div><span>{_fmt(h.get('repair_valid_pct'))}</span>de réparations valides (vertes sur v2 sans bug)</div>
    <div><span>{h.get('bug_detected')}/{h.get('bug_sensitive_tests')}</span>régressions toujours détectées après réparation</div>
    <div><span>{_fmt(h.get('verdict_accuracy_pct'))}</span>de diagnostics justes (TEST_OBSOLETE / APP_BUG)</div>
  </div>
  <div class="funnel">{steps}</div>
</section>"""

    # ------------------------------------------------ erreurs & coûts
    def kv_table(d, k_title, v_title):
        if not d:
            return "<p class='muted'>Aucune.</p>"
        return ("<table class='mini'><thead><tr><th>" + E(k_title) + "</th><th class='num'>" + E(v_title) +
                "</th></tr></thead><tbody>" + "".join(f"<tr><td>{E(str(k))}</td><td class='num'>{v}</td></tr>"
                                                   for k, v in sorted(d.items(), key=lambda kv: -kv[1])) +
                "</tbody></table>")
    err_names = {"runtime": "échec à l'exécution", "static": "rejet par l'analyse statique",
                 "format": "sortie non conforme", "collection": "erreur d'import / collecte", "llm": "appel LLM"}
    errs = f"""
<section class="grid2">
  <div class="card"><h2>Erreurs de l'IA (variante ancrée)</h2>
    {kv_table({err_names.get(k, k): v for k, v in g.get('error_kinds', {}).items()}, "Type d'erreur", "Occurrences")}
    {"<h3>Ligne de base naïve</h3>" + kv_table({err_names.get(k, k): v for k, v in bg.get('error_kinds', {}).items()}, "Type d'erreur", "Occurrences") if bg else ""}
    {"<h3>Avertissements (naïf)</h3>" + kv_table(bg.get('warnings', {}), "Anti-pattern détecté", "Tests") if bg and bg.get('warnings') else ""}
  </div>
  <div class="card"><h2>Coûts et effort</h2>
    <table class='mini'><tbody>
      <tr><td>Appels LLM (génération + corrections)</td><td class='num'>{g.get('cost', {}).get('calls', 0)}</td></tr>
      <tr><td>Appels LLM (auto-réparation)</td><td class='num'>{h.get('cost', {}).get('calls', 0)}</td></tr>
      <tr><td>Tokens en entrée</td><td class='num'>{g.get('cost', {}).get('input_tokens', 0) + h.get('cost', {}).get('input_tokens', 0):,}</td></tr>
      <tr><td>Tokens en sortie</td><td class='num'>{g.get('cost', {}).get('output_tokens', 0) + h.get('cost', {}).get('output_tokens', 0):,}</td></tr>
      <tr><td>Tours de correction moyens par parcours</td><td class='num'>{_fmt(g.get('avg_rounds_used'), '')}</td></tr>
      <tr><td>Assertions <code>expect</code> par test</td><td class='num'>{_fmt(g.get('expects_per_test'), '')}</td></tr>
      <tr><td>Durée moyenne d'un test</td><td class='num'>{_fmt(s.get('avg_test_duration_s'), ' s')}</td></tr>
      {f"<tr><td>Écriture manuelle estimée</td><td class='num'>{m['effort']['manual_minutes_estimated']} min</td></tr><tr><td>Pipeline IA (génération + exécution)</td><td class='num'>{m['effort']['ai_minutes']} min</td></tr><tr><td>Relecture / correction humaine</td><td class='num'>{m['effort']['correction_minutes'] or '—'} min</td></tr>" if m.get('effort') else ""}
    </tbody></table>
    <p class="muted small">Coût estimé à partir de la grille de prix de <code>config.yaml</code>.{' Tokens estimés (≈ 4 caractères/token) en mode manuel/démo.' if demo else ''}</p>
  </div>
</section>"""

    banner = ""
    if demo:
        banner = """<div class="banner"><b>Données de démonstration.</b> Ce rapport a été produit avec les réponses
        enregistrées dans <code>cache/llm</code> (mode <code>replay</code>). Pour vos résultats, relancez le pipeline
        avec votre modèle (<code>--provider</code> / <code>--model</code>) : les chiffres de votre rapport final
        doivent provenir de votre propre exécution.</div>"""

    page = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lumen E2E — rapport d'évaluation</title>
<style>{CSS}</style></head>
<body><div class="viz-root">
<header class="hero">
  <div><p class="eyebrow">Projet 4 · Tests end-to-end d'interface web générés par IA</p>
  <h1>Lumen E2E — rapport d'évaluation</h1>
  <p class="meta">Application : NovaShop v1 → v2 · Modèle : <b>{E(str(g.get('model', '—')))}</b> ({E(str(g.get('provider', '—')))})
   · Variante : {E(str(g.get('variant', '—')))} · Run : {E(run_dir.name)} · {time.strftime('%d/%m/%Y %H:%M')} · v{__version__}</p></div>
</header>
{banner}
<section class="tiles">{tiles}</section>
{comp}
{heal_sec}
{selectors}
{table}
{errs}
<section class="card">
  <h2>Limites et regard critique</h2>
  <ul class="crit">
    <li><b>Ancrage indispensable :</b> sans captures de l'interface, le modèle invente des sélecteurs
    (classes CSS, identifiants supposés) et des attentes fixes ; c'est la première cause d'échec de la ligne de base.</li>
    <li><b>Les informations absentes des captures restent devinées</b> (ex. le texte d'une notification masquée
    au moment de la capture) : les hypothèses déclarées par l'IA sont consignées dans le journal de prompts.</li>
    <li><b>Correspondance partielle des noms accessibles :</b> <code>get_by_role(name=…)</code> est par défaut une
    recherche de sous-chaîne, source d'ambiguïtés (« Mes commandes » / « Voir mes commandes ») corrigées par la boucle de rétroaction.</li>
    <li><b>Risque de fausse réparation :</b> une IA qui « répare » en alignant l'assertion sur la valeur observée masque
    les régressions ; la règle d'or du prompt et l'oracle v1 + bug permettent de le mesurer.</li>
    <li><b>Validité externe :</b> une seule application, 13 parcours, un bug injecté ; les résultats doivent être
    confirmés sur d'autres modèles (variabilité) et d'autres applications.</li>
  </ul>
</section>
<footer class="foot">Artefacts : <code>generation.json</code>, <code>stability.json</code>, <code>healing.json</code>,
<code>metrics.json</code>, <code>prompt_log.jsonl</code> / <code>prompt_log.md</code>, traces Playwright
(<code>playwright show-trace</code>).</footer>
<div id="tip" class="tip" hidden></div>
</div>
<script>
const tip = document.getElementById('tip');
document.addEventListener('mouseover', e => {{
  const t = e.target.closest('[data-tip]'); if (!t) {{ tip.hidden = true; return; }}
  tip.textContent = t.dataset.tip; tip.hidden = false;
}});
document.addEventListener('mousemove', e => {{ tip.style.left = (e.clientX + 14) + 'px'; tip.style.top = (e.clientY + 14) + 'px'; }});
</script>
</body></html>"""
    out = run_dir / "report.html"
    out.write_text(page, encoding="utf-8")
    _write_markdown(run_dir, m, base, titles)
    _write_prompt_log(run_dir)
    return out


def _write_markdown(run_dir: Path, m: dict, base: dict | None, titles: dict) -> None:
    g, s, h = m.get("generation", {}), m.get("stability", {}), m.get("healing", {})
    bg = (base or {}).get("generation", {})
    bs = (base or {}).get("stability", {})
    L = ["# Résultats — Lumen E2E", "", f"Modèle : `{g.get('model')}` ({g.get('provider')}) — run `{run_dir.name}`", "",
         "| Métrique | Ancré | Naïf |", "|---|---:|---:|"]
    for lab, k in [("Sortie JSON conforme (1er essai)", "format_ok_first_pct"),
                   ("Validation statique OK (1er essai)", "static_ok_first_pct"),
                   ("Exécutable au 1er essai", "executable_first_pct"), ("Exécutable final", "executable_final_pct")]:
        L.append(f"| {lab} | {_fmt(g.get(k))} | {_fmt(bg.get(k)) if bg else '—'} |")
    L.append(f"| Robustesse des sélecteurs (/100) | {_fmt((g.get('robustness_avg') or 0) * 100, '', 0)} | "
             f"{_fmt((bg.get('robustness_avg') or 0) * 100, '', 0) if bg else '—'} |")
    L.append(f"| Tests instables | {_fmt(s.get('flaky_pct'))} | {_fmt(bs.get('flaky_pct')) if bs else '—'} |")
    L.append(f"| Couverture des parcours | {_fmt(s.get('journey_coverage_pct'))} | {_fmt(bs.get('journey_coverage_pct')) if bs else '—'} |")
    L.append(f"| Couverture des routes | {_fmt(s.get('route_coverage_pct'))} | {_fmt(bs.get('route_coverage_pct')) if bs else '—'} |")
    if h:
        L += ["", "## Auto-réparation v1 → v2", "",
              f"- Survie sans modification : {_fmt(h['survival_pct'])}",
              f"- Réparations valides : {_fmt(h['repair_valid_pct'])} ({h['to_heal']} tests à réparer)",
              f"- Régressions détectées après réparation : {h['bug_detected']}/{h['bug_sensitive_tests']}",
              f"- Fausses réparations : {h['false_repairs']}",
              f"- Exactitude du diagnostic : {_fmt(h['verdict_accuracy_pct'])}", "",
              "| Parcours | Sensible au bug | Diagnostic IA | Résultat |", "|---|---|---|---|"]
        for t in h["per_test"]:
            L.append(f"| {t['journey']} — {titles.get(t['journey'], '')} | {'oui' if t['bug_sensitive'] else 'non'} | "
                     f"{t.get('ai_verdict') or '—'} | {t['outcome']} |")
    (run_dir / "results.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def _write_prompt_log(run_dir: Path) -> None:
    src = run_dir / "prompt_log.jsonl"
    if not src.exists():
        return
    L = ["# Journal de prompts", "",
         "Chaque appel au modèle : étape, parcours, version du prompt, tokens, latence, réponse.", ""]
    for i, line in enumerate(src.read_text(encoding="utf-8").splitlines(), 1):
        e = json.loads(line)
        L += [f"## {i}. {e['step']} — {e['journey']} (tentative {e['attempt']})", "",
              f"- Prompt : `{e['prompt_id']}` · Modèle : `{e['model']}` · Cache : {'oui' if e['cached'] else 'non'}",
              f"- Tokens : {e['input_tokens']} entrée / {e['output_tokens']} sortie · Latence : {e['latency_s']} s · "
              f"Coût estimé : {e['cost_usd']} $", "",
              "<details><summary>Prompt utilisateur</summary>", "", "```markdown", e["user_prompt"], "```", "</details>", "",
              "<details><summary>Réponse</summary>", "", "```json", e["response"], "```", "</details>", ""]
    (run_dir / "prompt_log.md").write_text("\n".join(L), encoding="utf-8")


CSS = """
.viz-root { color-scheme: light; --surface-0:#f4f4f1; --surface-1:#fcfcfb; --line:#e4e3dd; --text-primary:#0b0b0b;
  --text-secondary:#52514e; --muted:#7a7972; --series-1:#2a78d6; --series-2:#eb6834; --series-3:#1baf7a;
  --good:#0ca30c; --warning:#fab219; --serious:#ec835a; --critical:#d03b3b; --accent:#2a78d6; }
@media (prefers-color-scheme: dark) { .viz-root { color-scheme: dark; --surface-0:#121211; --surface-1:#1a1a19;
  --line:#2e2e2c; --text-primary:#f0efec; --text-secondary:#c3c2b7; --muted:#9a998f; --series-1:#3987e5;
  --series-2:#d95926; --series-3:#199e70; --accent:#3987e5; } }
* { box-sizing: border-box; }
body { margin:0; }
.viz-root { min-height:100vh; background:var(--surface-0); color:var(--text-primary);
  font:14px/1.55 Inter, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; padding:0 0 40px; }
.hero { padding:44px 48px 28px; border-bottom:1px solid var(--line); background:var(--surface-1); }
.eyebrow { text-transform:uppercase; letter-spacing:.12em; font-size:12px; color:var(--accent); margin:0 0 6px; font-weight:600; }
h1 { font-size:30px; letter-spacing:-.02em; margin:0 0 8px; }
h2 { font-size:17px; margin:0 0 6px; letter-spacing:-.01em; }
h3 { font-size:13px; margin:18px 0 6px; color:var(--text-secondary); }
.meta, .lead, .muted { color:var(--text-secondary); }
.lead { margin:0 0 16px; max-width:900px; }
.small { font-size:12px; }
section, .banner, .foot { margin:22px 48px 0; }
.banner { background:var(--surface-1); border:1px solid var(--line); border-left:4px solid var(--warning); padding:12px 16px; border-radius:10px; color:var(--text-secondary); }
.card { background:var(--surface-1); border:1px solid var(--line); border-radius:14px; padding:22px 24px; }
.grid2 { display:grid; grid-template-columns:1fr 1fr; gap:22px; }
.grid2 > .card { margin:0; }
@media (max-width:1000px) { .grid2 { grid-template-columns:1fr; } }
.tiles { display:grid; grid-template-columns:repeat(4, 1fr); gap:14px; }
@media (max-width:1000px) { .tiles { grid-template-columns:repeat(2, 1fr); } }
.tile { background:var(--surface-1); border:1px solid var(--line); border-radius:14px; padding:16px 18px; }
.tile.good { border-top:3px solid var(--good); } .tile.bad { border-top:3px solid var(--critical); } .tile.warn { border-top:3px solid var(--warning); }
.t-label { color:var(--text-secondary); font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:.05em; }
.t-value { font-size:30px; font-weight:700; letter-spacing:-.02em; margin:4px 0 2px; font-variant-numeric:tabular-nums; }
.t-sub { color:var(--muted); font-size:12px; }
.legend { display:flex; gap:18px; margin:0 0 12px; color:var(--text-secondary); font-size:13px; }
.lg i { display:inline-block; width:10px; height:10px; border-radius:3px; margin-right:6px; vertical-align:-1px; }
.b-row { display:grid; grid-template-columns:230px 1fr; gap:14px; align-items:center; padding:6px 0; border-top:1px solid var(--line); }
.b-row:first-child { border-top:none; }
.b-label { color:var(--text-secondary); }
.b-tracks { display:grid; gap:4px; }
.b-track { position:relative; height:18px; display:flex; align-items:center; }
.b-fill { height:12px; border-radius:0 4px 4px 0; min-width:2px; }
.b-val { margin-left:8px; font-size:12px; color:var(--text-primary); font-variant-numeric:tabular-nums; white-space:nowrap; }
.kpis { display:grid; grid-template-columns:repeat(4, 1fr); gap:14px; margin:6px 0 16px; }
.kpis div { color:var(--text-secondary); font-size:13px; }
.kpis span { display:block; font-size:26px; font-weight:700; color:var(--text-primary); font-variant-numeric:tabular-nums; }
.funnel { display:flex; gap:12px; flex-wrap:wrap; }
.funnel-item { display:flex; align-items:center; gap:10px; border:1px solid var(--line); border-radius:10px; padding:8px 12px; }
.f-num { font-weight:700; font-size:18px; }
.st { display:inline-flex; align-items:center; gap:6px; font-size:12px; color:var(--text-primary); white-space:nowrap; }
.st b { display:inline-grid; place-items:center; width:16px; height:16px; border-radius:50%; font-size:10px; color:#fff; }
.st-good b { background:var(--good); } .st-critical b { background:var(--critical); } .st-serious b { background:var(--serious); }
.st-warning b { background:var(--warning); color:#000; } .st-neutral b { background:var(--muted); }
.scroll { overflow-x:auto; }
table { width:100%; border-collapse:collapse; }
th { text-align:left; font-size:11px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); font-weight:600; padding:8px 10px; border-bottom:1px solid var(--line); }
td { padding:9px 10px; border-bottom:1px solid var(--line); vertical-align:middle; }
td.num, th.num { text-align:right; font-variant-numeric:tabular-nums; }
table.mini td { padding:7px 8px; }
.dot { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:4px; border:2px solid var(--surface-1); }
.dot.ok { background:var(--good); } .dot.ko { background:var(--critical); }
code { font-family:"JetBrains Mono", ui-monospace, Menlo, monospace; font-size:12px; background:var(--surface-0); padding:1px 5px; border-radius:4px; }
.crit li { margin:6px 0; color:var(--text-secondary); } .crit b { color:var(--text-primary); }
.foot { color:var(--muted); font-size:12px; }
.tip { position:fixed; z-index:10; background:var(--text-primary); color:var(--surface-1); padding:6px 10px; border-radius:6px; font-size:12px; pointer-events:none; }
"""
