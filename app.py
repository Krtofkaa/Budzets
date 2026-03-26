from flask import Flask, render_template, request, redirect, url_for
import csv
import os
from datetime import datetime

app = Flask(__name__)

# Fails, kurā tiks saglabāti visi ieraksti
DATU_FAILS = "budzets.csv"

# -------------------------------------------------------
# Palīgfunkcija: ielādē datus no CSV faila
# -------------------------------------------------------
def ielaadet_datus():
    ieraksti = []
    if os.path.exists(DATU_FAILS):
        with open(DATU_FAILS, newline='', encoding='utf-8') as f:
            lasitajs = csv.DictReader(f)
            for rinda in lasitajs:
                # Pārvēršam summu par skaitli, lai varētu rēķināt
                rinda['summa'] = float(rinda['summa'])
                ieraksti.append(rinda)
    return ieraksti


# -------------------------------------------------------
# Palīgfunkcija: saglabā vienu ierakstu CSV failā
# -------------------------------------------------------
def saglaadet_ierakstu(ieraksts):
    fails_ir_jauns = not os.path.exists(DATU_FAILS)
    with open(DATU_FAILS, 'a', newline='', encoding='utf-8') as f:
        lauki = ['id', 'tips', 'summa', 'apraksts', 'datums']
        rakstitajs = csv.DictWriter(f, fieldnames=lauki)
        # Uzrakstām galveni tikai tad, ja fails ir jauns
        if fails_ir_jauns:
            rakstitajs.writeheader()
        rakstitajs.writerow(ieraksts)


# -------------------------------------------------------
# Palīgfunkcija: saglabā VISUS ierakstus no jauna (vajag dzēšanai)
# -------------------------------------------------------
def saglaadet_visus(ieraksti):
    with open(DATU_FAILS, 'w', newline='', encoding='utf-8') as f:
        lauki = ['id', 'tips', 'summa', 'apraksts', 'datums']
        rakstitajs = csv.DictWriter(f, fieldnames=lauki)
        rakstitajs.writeheader()
        for r in ieraksti:
            rakstitajs.writerow(r)


# -------------------------------------------------------
# Palīgfunkcija: aprēķina bilanci, ienākumus, izdevumus
# -------------------------------------------------------
def apreklinat_statistiku(ieraksti):
    ienaakumi = sum(r['summa'] for r in ieraksti if r['tips'] == 'Ienākums')
    izdevumi  = sum(r['summa'] for r in ieraksti if r['tips'] == 'Izdevums')
    bilance   = ienaakumi - izdevumi
    return round(ienaakumi, 2), round(izdevumi, 2), round(bilance, 2)


# -------------------------------------------------------
# Galvenā lapa — rāda visus ierakstus un bilanci
# -------------------------------------------------------
@app.route('/')
def index():
    ieraksti = ielaadet_datus()

    # Filtrēšana pēc tipa (ja lietotājs izvēlējās filtru)
    filtrs = request.args.get('filtrs', 'Visi')
    if filtrs in ('Ienakums', 'Izdevums'):
        filtreti = [r for r in ieraksti if r['tips'] == filtrs]
    else:
        filtreti = ieraksti

    ienaakumi, izdevumi, bilance = apreklinat_statistiku(ieraksti)

    return render_template(
        'index.html',
        dati=filtreti,
        ienaakumi=ienaakumi,
        izdevumi=izdevumi,
        bilance=bilance,
        filtrs=filtrs
    )


# -------------------------------------------------------
# Maršruts: pievieno jaunu ierakstu
# -------------------------------------------------------
@app.route('/pievienot', methods=['POST'])
def pievienot():
    tips     = request.form.get('tips', '').strip()
    apraksts = request.form.get('apraksts', '').strip()
    summa_teksts = request.form.get('summa', '').strip()

    # Validācija — pārbaudām, vai summa ir derīgs skaitlis
    try:
        summa = float(summa_teksts)
        if summa <= 0:
            raise ValueError("Summai jābūt pozitīvai")
    except ValueError:
        # Ja kļūda — atgriežamies uz sākumu ar kļūdas ziņu
        return redirect(url_for('index') + '?kludas=1')

    # Ģenerējam unikālu ID no laika zīmoga
    jauns_id = str(int(datetime.now().timestamp() * 1000))

    ieraksts = {
        'id':       jauns_id,
        'tips':     tips,
        'summa':    round(summa, 2),
        'apraksts': apraksts,
        'datums':   datetime.now().strftime('%d.%m.%Y %H:%M')
    }

    saglaadet_ierakstu(ieraksts)
    return redirect(url_for('index'))


# -------------------------------------------------------
# Maršruts: dzēš ierakstu pēc ID
# -------------------------------------------------------
@app.route('/dzest/<string:ieraksta_id>')
def dzest(ieraksta_id):
    ieraksti = ielaadet_datus()
    # Atstājam visus ierakstus, izņemot to, ko dzēš
    atlikušie = [r for r in ieraksti if r['id'] != ieraksta_id]
    saglaadet_visus(atlikušie)
    return redirect(url_for('index'))


# -------------------------------------------------------
# Maršruts: atsevišķa bilances lapa (/bilance)
# -------------------------------------------------------
@app.route('/bilance')
def bilance_lapa():
    ieraksti = ielaadet_datus()
    ienaakumi, izdevumi, bilance = apreklinat_statistiku(ieraksti)

    # Aprēķinām procentu šeit (Python pusē), nevis template iekšā,
    # jo Jinja2 nevar apstrādāt sarežģītas izteiksmes inline CSS stilos
    procenti = round(min(izdevumi / ienaakumi * 100, 100), 1) if ienaakumi > 0 else 0

    return render_template(
        'bilance.html',
        ienaakumi=ienaakumi,
        izdevumi=izdevumi,
        bilance=bilance,
        skaits=len(ieraksti),
        procenti=procenti
    )


# -------------------------------------------------------
# Palaiž serveri (debug režīms izstrādei)
# -------------------------------------------------------
if __name__ == '__main__':
    app.run(debug=True)