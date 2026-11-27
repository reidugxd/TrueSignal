# SEC: scanări de securitate

```bash
./security/scan.sh            # toate verificările (aprox. 15 s)
./security/scan.sh --offline  # fără semgrep (regulile se descarcă de pe semgrep.dev)
```

Cere `git`, `gitleaks` ≥ 8.19, `semgrep` și `python3` (pe Mac: `brew install gitleaks semgrep`, deja în `scripts/setup-mac.sh`). Codul de ieșire e 1 dacă apare un secret sau un fișier secret în git. Rapoartele JSON complete ajung în `security/reports/`, care e ignorat de git. Valorile secretelor sunt mereu redactate (`--redact`).

Fișiere:
- [`scan.sh`](scan.sh): scanările.
- [`.gitleaks.toml`](.gitleaks.toml): regulile implicite gitleaks, cu excluderi pentru `.venv`, `galileo/vendor`, `copernicus/downloads`, `cams/cache`, `data/`, `.env`, `secrets.h`.
- [`findings.md`](findings.md): problemele din alte foldere, pe proprietar.
- [`../docs/threat-model.md`](../docs/threat-model.md): modelul de amenințări (SPARTA v4.0.1 și SPACE-SHIELD).

## Ce rulează

| Pas | Comandă | Ce acoperă |
| --- | --- | --- |
| 1 | `git check-ignore`, `git ls-files`, `git log --all --name-only` | `.env` și `secrets.h` sunt ignorate, nu sunt urmărite și nu apar în istoric. **Fișierele nu sunt citite.** |
| 2a | `gitleaks git . --config security/.gitleaks.toml --redact` | tot istoricul git, toate ramurile |
| 2b | `gitleaks dir . --config security/.gitleaks.toml --redact` | fișierele curente, inclusiv cele neurmărite, fără folderele excluse |
| 3a | `semgrep scan --metrics=off --config p/python --config p/secrets --config p/c` | Python, secrete și C (`firmware/**/*.c`, `firmware/test`), cu excluderile de mai sus |
| 3b | același semgrep, cu `p/c` și `p/secrets`, pe o copie `.cpp` a `firmware/*/*.ino` | sketch-ul Arduino (semgrep nu recunoaște `.ino`) |
| 4 | `pip-audit -r <folder>/requirements.txt` | CVE în dependențe, **doar dacă pip-audit e instalat** |

## Rezultate (vineri, 27 noiembrie 2026, commit `a87d775`, gitleaks 8.30.1, semgrep 1.187.0)

| Scanare | Rezultat |
| --- | --- |
| Secrete locale | `.env` ignorat, cu permisiunile 600; `firmware/TrueSignal/secrets.h` ignorat (nu există încă local); niciun `.env`, `secrets.h`, `.pem` sau `.key` urmărit sau în istoric (7 commit-uri) |
| `gitleaks git` | **0 secrete** în istoric |
| `gitleaks dir` | **0 secrete** în fișierele curente |
| semgrep (51 de fișiere, 0 erori) | 1 rezultat: `insecure-hash-algorithm-md5` în `copernicus/cop_verify.py:100`. E fals pozitiv în context: MD5 e doar a doua comparație cu catalogul, iar BLAKE3 și urma semnată sunt verificarea principală (vezi `findings.md` C8). După C8 (`usedforsecurity=False`): 0 rezultate. |
| semgrep `.ino` | 0 rezultate |
| pip-audit | **nu a rulat** (nu e instalat) |

Configurația a fost verificată: același `.gitleaks.toml` găsește un token GitHub fals pus într-un folder temporar. Excluderile nu opresc deci regulile.

Concluzie: **nu sunt secrete în repo și nici în istoric.** Riscurile rămase sunt în `docs/threat-model.md` §2, iar problemele de cod în `findings.md`.

## Ce nu acoperă scanările

- Logica de securitate: semgrep nu vede R1–R5 din modelul de amenințări (cheia în flash, resetarea contorului, sursa tăcută, lanțul de certificate). Acestea au fost găsite citind codul.
- Codul de terți: `galileo/vendor/` (OSNMAlib) și biblioteca KIM1, dacă e descărcată.
- Textul issue-urilor GitHub, care nu e în git.
- CVE în dependențe, cât timp `pip-audit` lipsește.
