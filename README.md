# ASVZ → eigener Kalender

Liest die ASVZ-Angebote aus (ohne Anmeldung) und macht daraus einen Kalender-Feed (`asvz.ics`).

## Variante A: am Computer laufen lassen
Python 3.9+ reicht, nichts installieren.

```bash
python3 asvz_ics.py                # schreibt asvz.ics
python3 asvz_ics.py --list         # zeigt dazu die nächsten 7 Tage im Terminal
python3 asvz_ics.py --list 14 --free   # 14 Tage, nur Termine mit freien Plätzen
```
`asvz.ics` per AirDrop/Mail aufs iPhone schicken und öffnen. Dann wird sie einmal importiert, ohne automatisches Update.

## Variante B: Kalender-Abo, das sich selbst aktualisiert (empfohlen)
1. Auf github.com ein neues **öffentliches** Repo anlegen und diese Dateien hochladen (inkl. Ordner `.github`).
2. Repo → Settings → Pages → Source: **GitHub Actions**.
3. Repo → Actions → „ASVZ-Kalender aktualisieren“ → **Run workflow**.
4. Danach liegt der Feed unter `https://<dein-username>.github.io/<repo>/asvz.ics`.
5. iPhone: Einstellungen → Kalender → Accounts → Account hinzufügen → Andere → **Kalenderabo hinzufügen** → URL einfügen.

Der Feed wird 2× täglich neu erzeugt. Die „Plätze frei“-Angabe in den Terminen ist eine Momentaufnahme.

## Konfiguration & Geheimnisse
- Es braucht **keine Zugangsdaten**. Der Feed nutzt nur öffentliche ASVZ-Daten, und der Workflow braucht keine Secrets.
- `.env.example` ist eine Vorlage für optionale Einstellungen (`cp .env.example .env`). `.env` ist in `.gitignore`.
- Für den automatischen Feed die Anlagen lieber als **Repo-Variable** setzen statt im Code:
  Settings → Secrets and variables → Actions → Variables → `ASVZ_FACILITIES` = `Polyterrasse,Irchel`
- Hinweis: Die Feed-URL auf GitHub Pages ist öffentlich. Jeder mit dem Link sieht, welche Angebote du filterst,
  aber nichts über dich persönlich.

## Anpassen
Alles steht oben in `asvz_ics.py` unter `--- Einstellungen ---`:
- `FACILITIES = ["Irchel", "Hönggerberg"]` – nur deine Sport Center (gegen Kalender-Flut)
- `CYCLING_CLASS`, `FPT`, `YOGA_REGULAR`, `MEDITATION_GUIDED` – auf `True` setzen zum Einschalten
- `SPECIAL_KEYWORDS` – Stichworte, ab denen Kurse/Lager/Events aller Sportarten reinkommen (z.B. „surf“)
- In `SPORT_RULES` steht pro Sportart, welche Lektionen aufgenommen werden.

Hinweis: Der Endpoint ist inoffiziell und kann sich ändern. Bitte nicht öfter als ein paar Mal pro Tag abfragen.
