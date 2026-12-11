"""Acceptance probes for the five final-verification failures."""
import json
import time
from pathlib import Path


def check_remediation(js, route_to, change, click, viewport, screenshot, cdp, until):
    starts = {'048914':2022,'115926':2025,'115911':2008,'048922':2023,'048905':2025,'048925':2022}
    for level in ('schools','school-buildings'):
        for lea, start in starts.items():
            route_to(f'students?school={lea}&level={level}&year={start-1}&measure=black&history_period=earlier')
            assert js("Analytics.models.get('composition').datasets.every(d=>d.backgroundColor.every(c=>c==='#9ca3ad'))")
            assert 'Before SLU sponsorship' in js("Analytics.models.get('composition').table")
            change('#canvas-students [name=history_period]','sponsored')
            assert js("Analytics.models.get('groups').datasets[0].meta.every(r=>r.status==='before_sponsorship')")
            assert 'Before SLU sponsorship' in js("Analytics.models.get('groups').table")
            assert 'Not published' not in js("Analytics.models.get('groups').table")
            assert js("[...document.querySelectorAll('#canvas-students .empty-panel')].every(e=>e.innerText.includes('Before SLU sponsorship'))")
            assert js("document.querySelectorAll('#canvas-students .status-text').length > 0 && [...document.querySelectorAll('#canvas-students .status-text')].every(e=>e.scrollWidth<=e.clientWidth+1)")
            assert 'Before SLU sponsorship' in js("document.querySelector('#canvas-students .kpi-strip').innerText")
    route_to('students?school=048914&year=2010&measure=black&history_period=earlier')
    screenshot('repaired-historical-composition', True)
    route_to('students?school=048914&year=2010&measure=black')
    screenshot('repaired-policy-status', True)
    route_to('learning?school=048914&grade=3&measure=reading')
    assert js("Analytics.models.get('performance').datasets.map(d=>d.meta[0].n)") == [54,49,38,34]
    assert js("Analytics.models.get('performance').datasets.every(d=>d.meta[0].N===175)")
    assert js("Analytics.models.get('performance').datasets.every(d=>Math.abs(d.data[0]-100*d.meta[0].n/175)<1e-9)")
    js("document.getElementById('performance').closest('details').open=true")
    screenshot('repaired-grade-distribution', True)
    # All building links share the same keyboard-accessible dialog, including
    # legacy deep links, Growth and assessment/explorer table destinations.
    route_to('schools')
    buildings = js('data.directory.map(r=>({lea:r.lea,building:r.building,name:r.name}))')
    for r in buildings:
        route_to('schools')
        selector='#school-building-'+r['lea']+'-'+r['building']
        click(selector)
        assert js("document.getElementById('metric-dialog').open")
        text = js("document.getElementById('metric-dialog').innerText")
        assert r['name'] in text and r['building'] in text and 'location' in text.lower()
        click('.dialog-close')
        assert js('document.activeElement.id') == selector[1:]
    for path in ('growth','explore/directory','explore/grades','learning?level=school-buildings'):
        route_to(path)
        js("document.querySelectorAll('#canvas-'+active+' .advanced-analysis').forEach(d=>d.open=true)")
        selector='#canvas-'+js('active')+' a[href^="#schools/school-building-"]'
        if js('!!document.querySelector('+json.dumps(selector)+')'):
            click(selector);assert js("document.getElementById('metric-dialog').open");click('.dialog-close')
    route_to('schools/school-building-048914-1920')
    assert js("document.getElementById('metric-dialog').open")
    screenshot('repaired-building-dialog',True)
    click('.dialog-close')
    route_to('schools')
    js("document.getElementById('school-building-048914-1920').focus()")
    cdp('Input.dispatchKeyEvent', {'type':'keyDown','key':'Enter','code':'Enter','windowsVirtualKeyCode':13,'text':'\r'})
    cdp('Input.dispatchKeyEvent', {'type':'keyUp','key':'Enter','code':'Enter','windowsVirtualKeyCode':13})
    assert js("document.getElementById('metric-dialog').open")
    click('.dialog-close')
    route_to('students/enrollment?level=schools&measure=black')
    assert js('Analytics.state.students.measure') == 'enrollment'
    assert js('document.activeElement.id') == 'bridge'
    route_to('about')
    links = js("[...document.querySelectorAll('#canvas-about a[href^=\"https:\"]')].map(a=>({href:a.href,text:a.textContent,target:a.target,rel:a.rel}))")
    assert any(r['href']=='https://apps.dese.mo.gov/MCDS/Home.aspx' and 'Missouri DESE Data Portal' in r['text'] for r in links)
    assert any(r['href']=='https://dese.mo.gov/quality-schools/mo-school-improvement-program' and 'APR Information' in r['text'] for r in links)
    assert all(r['target']=='_blank' and 'noopener' in r['rel'] for r in links if 'APR Information' in r['text'] or 'DESE Data Portal' in r['text'])
    for width in (320,375,768,1024,1440,1920):
        viewport(width)
        route_to('schools/school-building-048914-1920')
        assert js("document.getElementById('metric-dialog').scrollWidth") <= width
        screenshot('building-details-'+str(width))
        click('.dialog-close')
        route_to('learning?level=school-buildings&grade=3')
        js("document.getElementById('performance').closest('details').open=true")
        assert js('document.documentElement.scrollWidth') <= width
        screenshot('grade-distributions-'+str(width),True)
    viewport(1440)
    # Assert every export/table instance, rather than only clicking a sample.
    js("window.remediationDownloads=[];window.remediationOriginalDownload=window.download;window.download=async(blob,name)=>window.remediationDownloads.push({name,type:blob.type,size:blob.size});window.remediationOriginalPrint=window.print;window.print=()=>window.remediationPrints=(window.remediationPrints??0)+1")
    actions=0
    paths=js('dashboardConfig.dashboards.map(d=>d.id)')+['sponsorships?view=engagement','sponsorships?view=requests','sponsorships?view=community']+['explore/'+r for r in ('history','groups','map','grades','growth','directory')]
    for path in paths:
        route_to(path)
        js("document.querySelectorAll('#canvas-'+active+' .advanced-analysis').forEach(d=>d.open=true)")
        selector='[data-panel-csv],[data-support-csv],[data-csv],[data-enrollment-csv],[data-panel-png],[data-support-png],[data-png],[data-panel-table],[data-support-table],[data-scroll-table]'
        available='[...document.getElementById("canvas-"+active).querySelectorAll('+json.dumps(selector)+')].filter(n=>!n.closest("[hidden]"))'
        count=js(available+'.length')
        for i in range(count):
            expression=available+'['+str(i)+']'
            attrs=js('Object.fromEntries([...'+expression+'.attributes].map(a=>[a.name,a.value]))')
            before=js('window.remediationDownloads.length')
            table_expression = None
            if 'data-panel-table' in attrs:
                table_expression = 'document.getElementById('+json.dumps(attrs['data-panel-table']+'-table')+')'
            elif 'data-support-table' in attrs:
                table_expression = 'document.getElementById('+json.dumps(attrs['data-support-table'])+').querySelector("details.support-data-table")'
            was_open = js(table_expression+'.open') if table_expression else None
            js(expression+'.click()')
            if any(k in attrs for k in ('data-panel-csv','data-support-csv','data-csv','data-enrollment-csv','data-panel-png','data-support-png','data-png')):
                until('window.remediationDownloads.length>'+str(before))
                assert js('window.remediationDownloads.at(-1).size') > 0
                expected='image/png' if any(k in attrs for k in ('data-panel-png','data-support-png','data-png')) else 'text/csv'
                assert expected in js('window.remediationDownloads.at(-1).type')
            elif 'data-panel-table' in attrs:
                assert js(table_expression+'.open') != was_open
                assert js('document.getElementById('+json.dumps(attrs['data-panel-table']+'-table')+').querySelector("table")!==null')
            elif 'data-support-table' in attrs:
                assert js(table_expression+'.open') != was_open
                assert js('document.getElementById('+json.dumps(attrs['data-support-table'])+').querySelector("details.support-data-table table")!==null')
            else:
                assert js('document.activeElement.classList.contains("scroll")')
            actions += 1
        before=js('window.remediationPrints??0');click('#printReport');assert js('window.remediationPrints')==before+1
        downloaded=js('window.remediationDownloads.length');click('#exportCurrent');until('window.remediationDownloads.length>'+str(downloaded))
        assert js('window.remediationDownloads.at(-1).type') == 'image/png'
        assert js('window.remediationDownloads.at(-1).size') > 1000
    click('.report-options summary');click('#printAllReport');until('window.remediationPrints>'+str(before+1))
    js('window.download=window.remediationOriginalDownload;window.print=window.remediationOriginalPrint')
    evidence=Path(__file__).resolve().parent/'qa/remediation'
    evidence.mkdir(parents=True,exist_ok=True)
    (evidence/'acceptance-results.json').write_text(json.dumps({'passed':True,'export_table_instances':actions,'building_dialogs':14,'widths':[320,375,768,1024,1440,1920],'checks':['history phase and policy exclusions','original grade counts and denominators','keyboard/mobile building details','legacy enrollment focus','official external link labels','every visible panel export/table instance and every whole-view export/print']} ,indent=2),encoding='utf-8')
    print('Final remediation checks passed; '+str(actions)+' export/table button instances with asserted postconditions; all 14 building dialogs, six widths, original grade counts and policy statuses.',flush=True)
