#!/usr/bin/env python3
"""Writes the store page of every module, the README and the website: tools/pages.py SITE_DIR [UMAMI_ID]"""
import json
import shutil
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = Path(sys.argv[1])
UMAMI = sys.argv[2] if len(sys.argv) > 2 else ''
URL = 'https://odoo-suomi.marginnotes.me/'
REPO = 'https://github.com/wiks-sq/odoo-finland'

MODULES = {
    'l10n_fi_ytj_lookup': {
        'en': ("Finnish company lookup (Y-tunnus / YTJ)",
               "Type a Finnish business ID on a new contact and the name, address, VAT number and website fill in by themselves. Or search by name.",
               ["Data comes straight from the official Finnish register (PRH open data). No API key and no fee.",
                "Shows whether the company is VAT registered and in the prepayment register, and warns if it is bankrupt, in liquidation or closed.",
                "Finds the existing customer instead of creating a duplicate.",
                "Never overwrites a contact that already has a name unless you choose the company yourself.",
                "Rejects mistyped business IDs with the official check digit."]),
        'fi': ("Yrityshaku Y-tunnuksella (YTJ)",
               "Kirjoita uuden kontaktin ALV-kenttään Y-tunnus, niin nimi, osoite, ALV-tunnus ja verkkosivu täyttyvät itsestään. Voit hakea myös nimellä.",
               ["Tiedot tulevat suoraan PRH:n avoimesta datasta. Ei API-avainta eikä maksuja.",
                "Näyttää, onko yritys ALV-rekisterissä ja ennakkoperintärekisterissä, ja varoittaa konkurssista, selvitystilasta ja lakanneesta yrityksestä.",
                "Löytää jo olemassa olevan asiakkaan eikä luo kaksoiskappaletta.",
                "Ei korvaa nimettyä kontaktia, ellet itse valitse yritystä.",
                "Tunnistaa väärin kirjoitetun Y-tunnuksen tarkistusnumerosta."]),
        'pics': {'lookup': ("Search the register by name or business ID", "Haku nimellä tai Y-tunnuksella"),
                 'partner': ("The finished contact", "Valmis kontakti")},
        'use': ["Open Contacts and choose Finnish company lookup, or type FI and the business ID in the VAT field of a new contact.",
                "On an existing contact, press Company register at the top."]},
    'l10n_fi_quickstart': {
        'en': ("Finnish quick start",
               "One page that takes a new Odoo Community or Enterprise database to a Finnish setup in six steps, and shows what is still missing.",
               ["Company details from the official register.",
                "Finnish language, chart of accounts, taxes and VAT report lines.",
                "Finnish reference numbers (viitenumero) on customer invoices.",
                "Bank account and Peppol e-invoicing registration.",
                "Refuses to replace the accounts of a company that already has journal entries."]),
        'fi': ("Suomi-aloitus",
               "Yksi sivu, joka vie uuden Odoon suomalaisiin asetuksiin kuudessa vaiheessa ja näyttää, mitä vielä puuttuu.",
               ["Yrityksen tiedot virallisesta rekisteristä.",
                "Suomen kieli, suomalainen tilikartta, verot ja ALV-raportin rivit.",
                "Suomalaiset viitenumerot myyntilaskuille.",
                "Pankkitili ja verkkolaskujen Peppol-rekisteröinti.",
                "Ei korvaa tilikarttaa, jos yrityksellä on jo kirjauksia."]),
        'pics': {'quick2': ("Six steps, three already done", "Kuusi vaihetta, kolme jo tehty")},
        'use': ["Open Invoicing > Configuration > Finnish quick start.",
                "E-invoicing uses Odoo's own Peppol service. Customers who only take Finvoice through a bank need a separate operator."]},
    'monthly_health_report': {
        'en': ("Monthly health report",
               "Checks your Odoo on the first of every month and emails the result in plain language, so problems surface before customers call.",
               ["Scheduled jobs that fail, run late or have been switched off by Odoo.",
                "Emails that failed or are stuck in the queue.",
                "Errors in the log, unfinished installations, free disk space and database growth.",
                "Users who have not signed in for 90 days.",
                "Says so plainly when something could not be checked. Nothing leaves your server except the email you ask for."]),
        'fi': ("Kuukausittainen kuntoraportti",
               "Tarkistaa Odoon joka kuukauden ensimmäisenä päivänä ja lähettää tuloksen selkokielisenä sähköpostina, ennen kuin asiakas huomaa vian.",
               ["Ajastetut ajot, jotka epäonnistuvat, myöhästyvät tai jotka Odoo on kytkenyt pois.",
                "Epäonnistuneet ja jonoon jumittuneet sähköpostit.",
                "Lokin virheet, keskeneräiset asennukset, vapaa levytila ja tietokannan kasvu.",
                "Käyttäjät, jotka eivät ole kirjautuneet 90 päivään.",
                "Kertoo suoraan, jos jotain ei voitu tarkistaa. Palvelimelta lähtee vain tilaamasi sähköposti."]),
        'pics': {'health': ("The report", "Raportti")},
        'use': ["Add the recipients in Settings > General Settings > Health report.",
                "To check right away, open Settings > Health report > Check now."]},
}
INSTALL = {
    'en': ["Download the zip for your Odoo version and unpack the folders into your addons folder.", "Restart Odoo, turn on developer mode and choose Apps > Update Apps List.",
           "Search for the module and press Activate."],
    'fi': ["Lataa oman Odoo-versiosi zip ja pura kansiot addons-kansioon.", "Käynnistä Odoo uudelleen, ota kehittäjätila käyttöön ja valitse Sovellukset > Päivitä sovelluslista.",
           "Hae moduuli nimellä ja paina Aktivoi."]}
FAQ = {
    'en': [("Does it work with the free Community edition?", "Yes. All three modules are tested on Odoo Community 19 and 20."),
           ("Does it work on Odoo Online?", "No. Odoo Online does not allow modules like these. You need your own server, a hosting provider or Odoo.sh."),
           ("What does it cost?", "Nothing. The modules are open source under the LGPL-3 licence."),
           ("Where does the company data come from?", "From the open data service of the Finnish Patent and Registration Office (PRH), the same register behind ytj.fi. Odoo sends it only the business ID or name you search for."),
           ("Can I send Finvoice e-invoices?", "The quick start registers you in Peppol, which reaches customers on that network. For Finvoice through banks you need an operator such as Apix or Maventa and its module.")],
    'fi': [("Toimiiko tämä Odoon ilmaisella Community-versiolla?", "Kyllä. Kaikki kolme moduulia on testattu Odoo Communityn versioilla 19 ja 20."),
           ("Toimiiko tämä Odoo Onlinessa?", "Ei. Odoo Online ei salli tällaisia moduuleja. Tarvitset oman palvelimen, hosting-palvelun tai Odoo.sh:n."),
           ("Mitä tämä maksaa?", "Ei mitään. Moduulit ovat avointa lähdekoodia (LGPL-3)."),
           ("Mistä yritystiedot tulevat?", "Patentti- ja rekisterihallituksen (PRH) avoimesta datasta, samasta rekisteristä kuin ytj.fi. Odoo lähettää sinne vain hakemasi Y-tunnuksen tai nimen."),
           ("Voinko lähettää Finvoice-verkkolaskuja?", "Suomi-aloitus rekisteröi yrityksen Peppol-verkkoon, ja laskut tavoittavat sen verkon asiakkaat. Pankkien kautta kulkeviin Finvoice-laskuihin tarvitset operaattorin, kuten Apixin tai Maventan, ja sen moduulin.")]}
NOTE = {'en': "Independent project. Not affiliated with Odoo S.A. or the Finnish Patent and Registration Office.",
        'fi': "Itsenäinen projekti. Ei yhteyttä Odoo S.A:han eikä Patentti- ja rekisterihallitukseen."}


def items(values):
    return ''.join(f'<li>{escape(value)}</li>' for value in values)


for name, module in MODULES.items():
    title, lead, points = module['en']
    fi_title, fi_lead, fi_points = module['fi']
    pictures = ''.join(
        f'<h3 style="margin-top:32px">{escape(caption[0])}</h3><img src="{pic}.png" alt="{escape(caption[0])}" class="img img-fluid" style="border:1px solid #ddd;border-radius:8px"/>'
        for pic, caption in module['pics'].items())
    (ROOT / name / 'static/description/index.html').write_text(f'''<section class="container" style="max-width:960px;padding:32px 16px;font-size:16px;line-height:1.6">
<h1 style="font-weight:700">{escape(title)}</h1>
<p style="font-size:19px">{escape(lead)}</p>
<ul>{items(points)}</ul>{pictures}
<h3 style="margin-top:32px">How to use it</h3><ul>{items(module['use'])}</ul>
<h3 style="margin-top:32px">Good to know</h3>
<ul><li>Works on Community and Enterprise, on your own server or Odoo.sh. Not on Odoo Online.</li><li>In English and Finnish.</li><li>Free and open source (LGPL-3).</li></ul>
<h2 style="margin-top:40px">Suomeksi: {escape(fi_title)}</h2><p>{escape(fi_lead)}</p><ul>{items(fi_points)}</ul>
<p style="color:#666;font-size:14px;margin-top:32px">{escape(NOTE['en'])}</p>
</section>
''')

readme = ["# Odoo Finland: free Finnish modules for Odoo 19 and 20", "",
          "Company lookup by Y-tunnus, a six-step Finnish setup and a monthly health report. Free, open source, tested on Odoo Community.", "",
          f"Suomeksi: [odoo-suomi.marginnotes.me]({URL})", ""]
for name, module in MODULES.items():
    title, lead, points = module['en']
    pic, caption = next(iter(module['pics'].items()))
    readme += [f"## {title}", "", f"`{name}`", "", lead, "", *[f"- {point}" for point in points], "",
               f"![{caption[0]}]({name}/static/description/{pic}.png)", "", *module['use'], ""]
readme += ["## Install", "", f"Downloads: [releases]({REPO}/releases). Pick the zip for your Odoo version, or clone the branch `19.0` or `20.0`.", "",
           *[f"{number}. {step}" for number, step in enumerate(INSTALL['en'], 1)], "",
           "Odoo Online does not allow third-party modules, so you need your own server, a hosting provider or Odoo.sh.", "",
           "## Questions", ""]
for question, answer in FAQ['en']:
    readme += [f"**{question}** {answer}", ""]
readme += ["## Development", "", "The source is the `19.0` branch. `build.py 20.0 TARGET` writes the Odoo 20 version, which only differs in the version number and the access-rights file.",
           "Run the tests with `odoo-bin -d test -i MODULE --test-tags /MODULE --stop-after-init`.", "", NOTE['en'], "", "Licence: LGPL-3.", ""]
(ROOT / 'README.md').write_text('\n'.join(readme))

T = {'en': dict(title="Free Finnish modules for Odoo 19 and 20: Y-tunnus lookup and setup", desc="Fill in Finnish customers by Y-tunnus, set up Finnish accounts in six steps and get a monthly health report. Free, for Odoo Community and Enterprise.",
                h1="Odoo, ready for Finland", lead="Three free modules: customer details by Y-tunnus, a Finnish setup in six steps, and a monthly check that your Odoo is healthy.",
                get="Download for Odoo", code="Source code on GitHub", install="Installation", faq="Questions", other="Suomeksi", help="Problem or wish? Open an issue on GitHub."),
     'fi': dict(title="Odoo suomeksi: Y-tunnushaku ja suomalaiset asetukset ilmaiseksi", desc="Hae asiakkaan tiedot Odoohon Y-tunnuksella, ota suomalainen tilikartta ja viitenumerot käyttöön ja saa kuntoraportti kuukausittain. Ilmainen, Odoo 19 ja 20.",
                h1="Odoo suomalaiselle yritykselle", lead="Kolme ilmaista moduulia: asiakkaan tiedot Y-tunnuksella, suomalaiset asetukset kuudessa vaiheessa ja kuukausittainen tarkistus, että Odoo on kunnossa.",
                get="Lataa: Odoo", code="Lähdekoodi GitHubissa", install="Asennus", faq="Kysymyksiä", other="In English", help="Ongelma tai toive? Kirjoita GitHubiin.")}
CSS = '''*{box-sizing:border-box}body{margin:0;font:17px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1b2430;background:#fff}
main,footer,nav{max-width:1040px;margin:0 auto;padding:0 20px}nav{display:flex;justify-content:space-between;padding-top:20px;font-size:15px}a{color:#17457a}
h1{font-size:clamp(32px,5vw,48px);line-height:1.1;letter-spacing:-.02em;margin:48px 0 14px}h2{font-size:28px;line-height:1.2;margin:0 0 10px}.lead{font-size:20px;max-width:44em;margin:0 0 24px}
.get{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:0 0 56px}.b{background:#17457a;color:#fff;text-decoration:none;padding:12px 20px;border-radius:8px;font-weight:600}.b:hover{background:#0f3159}
article{border-top:1px solid #dde3ea;padding:44px 0}article>p{max-width:44em}li{margin:6px 0}figure{margin:24px 0 0}img{width:100%;height:auto;border:1px solid #dde3ea;border-radius:10px;display:block}figcaption{font-size:14px;color:#556270;margin-top:8px}
section{border-top:1px solid #dde3ea;padding:44px 0}h3{font-size:18px;margin:22px 0 4px}section p{margin:0;max-width:44em}footer{padding-top:24px;padding-bottom:48px;font-size:14px;color:#556270}'''
SITE.mkdir(parents=True, exist_ok=True)
for lang in ('fi', 'en'):
    t, folder = T[lang], SITE if lang == 'fi' else SITE / 'en'
    folder.mkdir(exist_ok=True)
    here = URL if lang == 'fi' else URL + 'en/'
    articles = ''
    for name, module in MODULES.items():
        title, lead, points = module[lang]
        figures = ''
        for pic, caption in module['pics'].items():
            source = {'quick2': 'quick_fi', 'health': 'health_fi'}.get(pic, pic) if lang == 'fi' else pic
            shutil.copy(ROOT / name / f'static/description/{source}.png', SITE / f'{source}.png')
            text = caption[lang == 'fi'] if source != 'quick_fi' else "Kuusi vaihetta samalla sivulla"
            figures += f'<figure><img src="/{source}.png" width="1920" height="1200" loading="lazy" alt="{escape(text)}"><figcaption>{escape(text)}</figcaption></figure>'
        articles += f'<article id="{name}"><h2>{escape(title)}</h2><p>{escape(lead)}</p><ul>{items(points)}</ul>{figures}</article>\n'
    data = [{'@context': 'https://schema.org', '@type': 'SoftwareApplication', 'name': 'Odoo Finland', 'description': t['desc'], 'url': here, 'applicationCategory': 'BusinessApplication',
             'operatingSystem': 'Odoo 19, Odoo 20', 'softwareVersion': '1.0.0', 'license': 'https://www.gnu.org/licenses/lgpl-3.0.html', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'EUR'}},
            {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ[lang]]}]
    buttons = ''.join(f'<a class="b" href="{REPO}/releases/download/v{v}.0-1.0.0/odoo-finland-{v}.0.zip" data-umami-event="download-{v}">{t["get"]} {v}</a>' for v in (19, 20))
    umami = f'<script defer src="https://stats.marginnotes.me/script.js" data-website-id="{UMAMI}"></script>' if UMAMI else ''
    (folder / 'index.html').write_text(f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(t['title'])}</title><meta name="description" content="{escape(t['desc'])}">
<link rel="canonical" href="{here}"><link rel="alternate" hreflang="fi" href="{URL}"><link rel="alternate" hreflang="en" href="{URL}en/"><link rel="alternate" hreflang="x-default" href="{URL}en/">
<meta property="og:title" content="{escape(t['title'])}"><meta property="og:description" content="{escape(t['desc'])}"><meta property="og:type" content="website"><meta property="og:url" content="{here}"><meta property="og:image" content="{URL}cover.png"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="/icon.png"><style>{CSS}</style>
<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>{umami}</head><body>
<nav><strong>Odoo Finland</strong><a href="{'/en/' if lang == 'fi' else '/'}" hreflang="{'en' if lang == 'fi' else 'fi'}">{t['other']}</a></nav>
<main><h1>{t['h1']}</h1><p class="lead">{t['lead']}</p><div class="get">{buttons}<a href="{REPO}">{t['code']}</a></div>
{articles}<section id="install"><h2>{t['install']}</h2><ol>{items(INSTALL[lang])}</ol></section>
<section><h2>{t['faq']}</h2>{''.join(f'<h3>{escape(q)}</h3><p>{escape(a)}</p>' for q, a in FAQ[lang])}</section></main>
<footer><p><a href="{REPO}/issues">{t['help']}</a></p><p>{NOTE[lang]}</p></footer></body></html>
''')
shutil.copy(ROOT / 'l10n_fi_ytj_lookup/static/description/banner.png', SITE / 'cover.png')
shutil.copy(ROOT / 'l10n_fi_ytj_lookup/static/description/icon.png', SITE / 'icon.png')
(SITE / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {URL}sitemap.xml\n')
(SITE / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{u}</loc></url>' for u in (URL, URL + 'en/')) + '</urlset>\n')
