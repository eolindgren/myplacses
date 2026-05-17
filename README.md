# myplacses

Mobilvanlig Flask-app for att spara plats och anteckning.

## Krav

- Python 3.10+

## Kom igang

1. Skapa virtual environment:
   - Windows PowerShell: `python -m venv .venv`
2. Aktivera environment:
   - Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
3. Installera beroenden:
   - `pip install -r requirements.txt`

## Funktioner

- Mobilvanligt grannssnitt (fungerar i mobilens webblasare)
- Hamta aktuell GPS-position via webblasaren
- Spara platsnamn + anteckning
- Visa senaste plats och historik
- Inloggning kravs for att anvanda appen

## Kor appen

- `python run.py`
- Oppna sedan https://127.0.0.1:5000

## Inloggning

- Anvandarnamn: `erik`
- Losenord: `erik123`

## Anvand i mobil

1. Starta appen pa datorn.
2. Ta reda pa datorns lokala IP-adress (t.ex. `ipconfig`).
3. I mobilen (pa samma wifi), oppna:
   - `https://DIN-IP-ADRESS:5000`
4. Tillat platsatkomst i mobilens webblasare och spara plats + anteckning.
5. Forsta gangen far du en certifikatvarning (sjalvsignerat certifikat). Valj att fortsatta till sidan.

Notera: Flask dev-servern i `run.py` ar for utveckling.

## Kor tester

- `pytest -v`
