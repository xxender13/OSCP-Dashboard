"""Evidence for the approved Candi identity, directory and homepage corrections."""
import json
from pathlib import Path


def check_candi_pdfs(folder):
    from pypdf import PdfReader
    texts = {topic: '\n'.join(p.extract_text() or '' for p in PdfReader(folder/(topic+'-print.pdf')).pages) for topic in ['home','schools','about','baseline-overview']}
    for topic, text in texts.items():
        assert 'Office of Sponsored Charter Partnerships' not in text, topic
    for phrase in ['~$100,000','Annual Community Sponsorships','15 community organizations','Per fiscal year']:
        assert phrase in texts['home'], phrase
    for phrase in ['City Garden Montessori EAEC','City Garden Montessori ECEC','MO 64113-1205','MO 63110-3715','The Biome School']:
        assert phrase in texts['schools'], phrase
    assert 'Office of School and Community Partnerships' in texts['about']
    assert '06-08' not in texts['schools'] and '09-12' not in texts['schools']
    print('Candi PDF checks passed: funding estimate, fiscal-year note, identity, directory names/ZIPs and grade labels.',flush=True)


def check_candi(js, route_to, click, viewport, screenshot, cdp):
    expected = ['048914','115911','048922','048905','048925','115926']
    office = 'Office of School and Community Partnerships'
    for width in [320,375,768,1024,1440,1920]:
        viewport(width)
        for topic in ['home','schools','baseline-overview','about']:
            route_to(topic)
            assert js('document.documentElement.scrollWidth') <= width
            assert office in js('document.querySelector("header").innerText')
            assert 'Office of Sponsored Charter Partnerships' not in js('document.body.innerText')
            if topic == 'home':
                assert js("document.querySelectorAll('.portal-glance article').length")==4
                text=js("document.querySelector('.portal-glance article:last-child').innerText")
                for value in ['~$100,000','Annual Community Sponsorships','approximately 15 community organizations','Per fiscal year']:assert value in text
                assert js("[...document.querySelectorAll('.portal-glance article')].every(n=>n.scrollWidth<=n.clientWidth+1)")
                if width>=1024:assert js("new Set([...document.querySelectorAll('.portal-glance article')].map(n=>n.offsetTop)).size")==1
                click('.portal-glance article:last-child .metric-detail-trigger')
                assert 'not confirmed payments' in js("document.getElementById('metric-dialog').innerText")
                assert js("document.querySelector('[data-dialog-dashboard]').getAttribute('href')")=='#sponsorships?view=community'
                click('.dialog-close')
            if topic == 'schools':
                assert js("[...document.querySelectorAll('#profiles .card')].map(n=>n.id.replace('profile-',''))")==expected
                labels=js("[...document.querySelectorAll('#profiles .card')].map(n=>[...n.querySelectorAll('dt')].map(d=>d.innerText))")
                assert all(r==['City','Opened','Joined SLU','Grades','School buildings','Students enrolled'] for r in labels)
                rows=js("[...document.querySelectorAll('#directoryTable tbody tr')].map(r=>[...r.cells].map(c=>c.innerText))")
                assert len(rows)==14
                for row in rows:
                    import re
                    assert not re.search(r'\b0\d',row[2]);assert re.search(r', MO \d{5}(?:-\d{4})?$',row[3])
                assert any('City Garden Montessori EAEC' in r for r in rows)
                assert any('City Garden Montessori ECEC' in r for r in rows)
                csv=js("csv(document.getElementById('directoryTable'))")
                assert 'MO 64113-1205' in csv and 'City Garden Montessori EAEC' in csv
                click('#school-building-115911-6955')
                body=js("document.getElementById('metric-dialog').innerText")
                assert 'City Garden Montessori ECEC' in body and ', MO 63110-3715' in body
                click('.dialog-close')
            if topic=='about':
                assert 'Saint Louis University, '+office+'.' in js('document.body.innerText')
                assert 'Rolling 2026–27' in js('document.body.innerText')
            if width in [375,1440]:
                js('scrollTo(0,0)');screenshot('candi-'+topic+'-'+str(width),True)
    viewport(1440);route_to('home')
    cdp('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-color-scheme','value':'dark'},{'name':'prefers-reduced-motion','value':'reduce'}]})
    assert js("getComputedStyle(document.querySelector('.portal-glance article')).backgroundColor")=='rgb(255, 255, 255)'
    screenshot('candi-home-dark-preference',True)
    cdp('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
    (Path(__file__).resolve().parent/'qa/candi-review/browser-evidence.json').write_text(json.dumps({'passed':True,'widths':[320,375,768,1024,1440,1920],'views':['home','schools','baseline-overview','about'],'addresses':14,'dark_preference':'PASS','directory_csv':'PASS','funding_detail':'PASS'},indent=2))
    print('Candi browser checks passed: identity, four homepage cards, school order, grade labels, 14 source-backed ZIPs, directory CSV, mobile dialogs and dark preference.',flush=True)
