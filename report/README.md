# Ciorna raportului de incident NIS2 (și CER)

Din fișa verdictului TrueSignal (`dashboard/verdict.py`), `report/nis2.py` face ciorna raportului pe care operatorul îl trimite la DNSC: avertizarea timpurie (24 h), notificarea incidentului (72 h) sau raportul final (o lună). Câmpurile care se pot completa din date sunt deja completate, iar dovezile tehnice sunt atașate. Ce poate ști doar operatorul rămâne marcat **[DE COMPLETAT DE OPERATOR]**.

Ciorna poartă mereu antetul **„DRAFT: de verificat de operator înainte de trimitere”**. Dacă vreo sursă e simulată, apare un al doilea antet care spune că e material de exercițiu. TrueSignal nu raportează singur și nu decide dacă incidentul e „semnificativ”.

**Nu e formularul oficial DNSC/PNRISC.** Formularul nu l-am putut citi (vezi „Surse”). Ciorna urmează conținutul cerut de Directiva NIS2, art. 23 alin. (4), și de OUG 155/2024, art. 15 alin. (7). Câmpurile ei nu imită câmpurile unui formular oficial.

## Rulare

Folosește mediul din `dashboard/.venv` (are nevoie doar de pandas). `dashboard/` e importat prin `sys.path`, numai pentru citire.

```bash
dashboard/.venv/bin/python report/nis2.py --mode drill --site constanta-terminal --stage early_warning --lang en
dashboard/.venv/bin/python report/nis2.py --mode drill --site dobrogea-wind --stage final --lang ro --fmt json --out raport.json
dashboard/.venv/bin/python -m unittest report/test_nis2.py
```

Opțiuni: `--mode live|drill|mock` (aceleași directoare și același „acum” ca dashboard-ul), `--site constanta-terminal|dobrogea-wind`, `--stage early_warning|notification|final`, `--lang en|ro`, `--fmt md|json`, `--window` (fereastra corelării, în minute, implicit 30) și `--out` (implicit stdout).

Din Python: `build_report(sheet, events, stage, lang, correlations=None, plans=None) -> dict`, `to_markdown(report) -> str` și `from_dashboard(mode, site, stage, lang)`, care pregătește fișa, evenimentele și corelarea cu codul din `dashboard/`.

## Ce se completează și de unde

Fiecare câmp are `by`: `data` (din evenimente), `proposal` (propus de TrueSignal, de confirmat) sau `operator` (de completat). În JSON, `to_fill` dă lista câmpurilor de completat.

| Câmp | Sursa |
| --- | --- |
| entitatea: denumirea, înregistrarea la DNSC, persoana de contact | **operator** |
| sectorul (NIS2 anexa I: 2(c) port; 1(a) producător de energie electrică) | propunere |
| locul și coordonatele | `SITE_INFO` |
| ora detectării: prima degradare (`alert` sau `warning`) din ultimele 24 h, la loc sau globală | evenimentele |
| prima alertă și termenul orientativ (prima alertă plus 24 h sau 72 h, plus regula de 6 h pentru impactul transfrontalier) | evenimentele, propunere |
| ora luării la cunoștință; dacă incidentul e semnificativ | **operator** |
| sursele afectate: starea acum, intervalul degradării, numărul de evenimente, dacă sunt simulate | evenimentele și fișa |
| corelarea și încrederea | `correlate()` |
| suspiciunea de act rău-intenționat (da/nu/nedeterminat, cu motivul) | regula de mai jos, propunere |
| impactul transfrontalier | **operator**, cu context pe loc |
| gravitatea și impactul asupra serviciilor | **operator**; gravitatea tehnică și durata vin din date |
| indicatorii tehnici: sateliții OSNMA eșuați, tag-urile, PKID, produsul și fișierele modificate, BLAKE3, mesajele Kineis brute și contoarele, GEO-urile EGNOS cu MT0 sau UDREI 15, navele fără AIS, lumina față de CAMS | evenimentele |
| cronologia schimbărilor de stare; descrierea; cauza probabilă | evenimentele, propunere |
| măsurile prevăzute în planul de răspuns | `docs/response-plan*.md`, propunere |
| măsurile aplicate, cu ora | **operator** |
| CER: dacă se aplică, autoritatea și parametrii de semnificație | **operator**; termenele și conținutul sunt date |
| dovezile: fișier și linie din JSONL, motiv, câmpurile de dovadă | evenimentele (cel mult 6 pe sursă: primele 4 și ultimele 2) |
| ce nu vede TrueSignal | `LIMITS` din fișă |

**Suspiciunea de act rău-intenționat** e o propunere:

- **da**: există o corelare `gnss_interference`, sau o verificare criptografică a eșuat (alertă Galileo OSNMA, Copernicus sau Kineis). Motivul enumeră cauzele nevinovate pe care operatorul trebuie să le excludă.
- **nedeterminat**: sunt degradate doar verificări de plauzibilitate sau de disponibilitate (CAMS, EGNOS, nave fără AIS, avertizări).
- **nu**: nicio sursă nu e degradată în fereastră.

**Etapele.** Avertizarea timpurie nu are indicatorii. Notificarea adaugă evaluarea inițială și indicatorii. Raportul final adaugă descrierea cu cronologia, cauza și, dacă locul nu e `ok` la evaluare, nota despre raportul de progres (art. 23 alin. 4 lit. e). Toate etapele au secțiunea CER și dovezile atașate.

## Surse verificate (28 noiembrie 2026)

- **NIS2, Directiva (UE) 2022/2555, art. 23**, citit în textul oficial EN (Jurnalul Oficial, prin Cellar, `publications.europa.eu/resource/cellar/9b84d482-85bd-11ed-9887-01aa75ed71a1`; [EUR-Lex](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022L2555) nu a răspuns automat). Am verificat:
  - definiția incidentului semnificativ (alin. 3);
  - lit. a: avertizare timpurie în 24 h, cu suspiciunea de acte ilicite sau rău-intenționate și impactul transfrontalier;
  - lit. b: notificare în 72 h, cu evaluarea inițială, gravitatea, impactul și indicatorii de compromitere;
  - lit. c: raport intermediar la cerere;
  - lit. d: raport final în cel mult o lună, cu descrierea, tipul amenințării sau cauza, măsurile și impactul transfrontalier;
  - lit. e: raport de progres dacă incidentul e în desfășurare;
  - alin. 10: CSIRT-ul transmite autorităților CER;
  - alin. 11: actele de punere în aplicare sunt obligatorii doar pentru furnizorii digitali; pentru celelalte entități sunt opționale.
- **NIS2, anexa I**, din același text: pct. 1 lit. a (producători de energie electrică) și pct. 2 lit. c (instalații portuare și entitățile care operează în port).
- **CER, Directiva (UE) 2022/2557, art. 15**, din textul oficial EN, prin Cellar (`publications.europa.eu/resource/celex/32022L2557`). Am verificat:
  - notificarea inițială în cel mult 24 h și raportul detaliat în cel mult o lună (alin. 1);
  - parametrii de semnificație: utilizatorii afectați, durata și zona geografică;
  - conținutul (alin. 2): natura, cauza, consecințele posibile și impactul transfrontalier.
- **OUG 155/2024**, [forma consolidată pe legislatie.just.ro](https://legislatie.just.ro/Public/DetaliiDocument/293121), cu modificările din Legea 124/2025 și Legea 123/2026. Am verificat:
  - art. 15 alin. 1–3 și 6–9, inclusiv alin. 7 lit. a–e (aceleași termene ca directiva), alin. 2 (platforma PNRISC) și alin. 3 (6 h pentru informațiile despre impactul transfrontalier);
  - art. 15 alin. 17: normele metodologice de raportare se stabilesc prin ordin al directorului DNSC;
  - art. 24: DNSC e autoritatea competentă și CSIRT-ul național;
  - art. 2 alin. 1 lit. c–d.

**Neverificat:**

- **Formularul DNSC/PNRISC și ordinul directorului DNSC** despre raportare (art. 15 alin. 17): dnsc.ro a refuzat accesul automat (403). Nu le cunoaștem numărul și nici câmpurile. Înainte de un pilot, un om le citește și le potrivește cu ciorna.
- **Anexele OUG 155/2024**: nu le-am citit. Pentru sector am folosit anexa I a directivei.
- **Autoritățile sectoriale române pentru energie și transport** (art. 37 OUG): textul citit nu le numește. Rămân de completat.
- **Legea 294/2024 (CER)**: autoritatea competentă și termenele din legea română nu le-am citit în text. Ciorna dă termenele din directivă și lasă autoritatea de completat.

## Limite

- Termenul orientativ presupune că operatorul a luat cunoștință la prima alertă TrueSignal. Ora reală o decide operatorul.
- Fereastra incidentului e de 24 h înainte de evaluare. Navele fără AIS (o sursă întârziată) contează dacă ultima trecere e degradată și are cel mult 7 zile. Ora lor e ora trecerii, nu ora detectării.
- Indicatorii tehnici sunt ai anomaliei (sateliți, sume, contoare), nu indicatori de compromitere de rețea (IP, domenii). Textul lor tehnic e în engleză în ambele limbi; motivele evenimentelor sunt în limba aleasă.
- Pe date `mock` și `drill`, totul e marcat simulat, după `details.simulated`.

## De integrat în dashboard (lead; `dashboard/` nu e atins aici)

**`dashboard/server.py`**, în `Handler.do_GET`, lângă ramura `/api/sheet`:

```python
            elif url.path == "/api/report" and q.get("site") in SITES and q.get("stage") in REPORT_STAGES:
                body, ctype, name = build_report_file(mode, lang, q["site"], q["stage"], q.get("fmt", "md"))
```

La nivel de modul:

```python
sys.path.insert(0, str(REPO / "report"))
import nis2  # report/nis2.py

REPORT_STAGES = nis2.STAGES  # early_warning, notification, final


def build_report_file(mode: str, lang: str, site: str, stage: str, fmt: str) -> tuple[str, str, str]:
    rep = nis2.from_dashboard(mode, site, stage, norm_lang(lang))
    name = f"nis2-{stage}-{site}-{rep['evaluated_at'].replace(':', '').replace('-', '')}-{rep['lang']}"
    if fmt == "json":
        return json.dumps(rep, ensure_ascii=False, indent=1), "application/json", name + ".json"
    return nis2.to_markdown(rep), "text/markdown", name + ".md"
```

`nis2.from_dashboard` apelează `server.load(mode)` cu `import server`. Când rulează în procesul serverului pornit ca script, modulul se încarcă a doua oară, sub numele `server`. Nu pornește alt server (`main()` stă sub `if __name__ == "__main__"`), dar recitește `TRUESIGNAL_STALE_MIN` din mediu, deci rezultatul e același. Docstring-ul din `server.py` primește linia `GET /api/report?mode=drill&lang=en&site=...&stage=early_warning|notification|final&fmt=md|json`.

**`dashboard/web/app.js`**, în `site-foot` (lângă butoanele fișei, rândurile 193–194):

```js
const reportUrl = (site, stage, fmt) => `/api/report?${new URLSearchParams({ mode: S.mode, lang: S.lang, site, stage, fmt })}`;
// ...
        <a class="btn" href="${reportUrl(site.id, 'early_warning', 'md')}" download>${ICON.down}${esc(t('btn_report_nis2'))}</a>
```

Afișează butonul doar când `site.status !== 'ok'`, ca să nu pară că fiecare stare cere un raport. Opțional, un meniu cu cele trei etape.

**`dashboard/i18n.py`**: cheia `btn_report_nis2` în ambele limbi (testele dashboard-ului verifică cheile din `app.js`). EN: „NIS2 report draft (24 h)”; RO: „Ciornă raport NIS2 (24 h)”.

**Test**: un apel `GET /api/report?mode=mock&site=dobrogea-wind&stage=final` care întoarce 200 și începe cu antetul DRAFT.
