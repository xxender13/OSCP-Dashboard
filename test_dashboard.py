"""Real Chrome checks for static loading, filters, responsive layout and CDN failure.

Requires an installed Chrome plus requests and websocket-client (test-only).
"""
import base64
import io
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time
import requests
import websocket
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def run():
    (ROOT/'qa'/'ui-redesign').mkdir(parents=True,exist_ok=True)
    (ROOT/'qa'/'demographics-explorer').mkdir(parents=True,exist_ok=True)
    chrome = Path(os.environ.get('PROGRAMFILES', 'C:/Program Files')) / 'Google/Chrome/Application/chrome.exe'
    if not chrome.exists():
        raise RuntimeError('Chrome is required for browser tests; update the executable path for your system.')
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(QuietHandler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/dist/'
    assert requests.get(url, timeout=10).status_code == 200
    with tempfile.TemporaryDirectory(prefix='oscp-browser-') as profile:
        process = subprocess.Popen([str(chrome), '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
            '--remote-debugging-port=0', f'--user-data-dir={profile}', 'about:blank'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        connection = None
        try:
            port_file = Path(profile) / 'DevToolsActivePort'
            for _ in range(100):
                if port_file.exists():
                    break
                time.sleep(.1)
            port = int(port_file.read_text().splitlines()[0])
            for attempt in range(30):
                targets = requests.get(f'http://127.0.0.1:{port}/json', timeout=10).json()
                target = next((t for t in targets if t.get('type') == 'page'), None)
                if target:
                    try:
                        connection = websocket.create_connection(target['webSocketDebuggerUrl'], timeout=20, suppress_origin=True)
                        break
                    except websocket.WebSocketBadStatusException:
                        pass
                time.sleep(.2)
            assert connection, 'Unable to attach to a Chrome page'
            message_id = 0
            errors = []
            requested=[]

            def cdp(method, params=None):
                nonlocal message_id
                message_id += 1
                connection.send(json.dumps({'id': message_id, 'method': method, 'params': params or {}}))
                while True:
                    result = json.loads(connection.recv())
                    if result.get('method')=='Network.requestWillBeSent':requested.append(result['params']['request']['url'])
                    if result.get('method') == 'Runtime.exceptionThrown':
                        errors.append(result['params'])
                    if result.get('id') == message_id:
                        assert 'error' not in result, result
                        return result.get('result', {})

            def js(expression):
                result = cdp('Runtime.evaluate', {'expression': expression, 'returnByValue': True, 'awaitPromise': True})
                assert 'exceptionDetails' not in result, result
                return result['result'].get('value')

            def wait_loaded():
                for _ in range(100):
                    if js("!document.getElementById('dashboard')?.hidden"):
                        return
                    time.sleep(.1)
                raise AssertionError(js('document.body.innerText'))

            cdp('Runtime.enable');cdp('Page.enable');cdp('Network.enable')
            cdp('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
            shots=ROOT/'qa'/'configured-dashboards';shots.mkdir(parents=True,exist_ok=True)
            def until(expression):
                for _ in range(160):
                    if js(expression):return
                    time.sleep(.05)
                raise AssertionError((expression,js("document.getElementById('loadStatus').textContent"),errors))
            def viewport(w,h=900):cdp('Emulation.setDeviceMetricsOverride',{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False})
            def navigate(path=''):
                cdp('Page.navigate',{'url':url+path});time.sleep(.2);until("!!window.Dashboard && typeof active!=='undefined' && !!document.getElementById('canvas-'+active) && document.getElementById('loadStatus').hidden")
            def route_to(path):
                js('location.hash='+json.dumps(path));time.sleep(.18);until("document.getElementById('loadStatus').hidden && !!document.getElementById('canvas-'+active)")
            def change(selector,value,event='change'):
                js('(()=>{const n=document.querySelector('+json.dumps(selector)+');n.value='+json.dumps(value)+';n.dispatchEvent(new Event('+json.dumps(event)+',{bubbles:true}));})()');time.sleep(.18)
            def click(selector):js('document.querySelector('+json.dumps(selector)+').click()');time.sleep(.18)
            def screenshot(name,full=False):
                params={'format':'png'}
                if full:
                    size=cdp('Page.getLayoutMetrics')['cssContentSize'];params.update({'captureBeyondViewport':True,'clip':{'x':0,'y':0,'width':size['width'],'height':size['height'],'scale':1}})
                (shots/(name+'.png')).write_bytes(base64.b64decode(cdp('Page.captureScreenshot',params)['data']))
            def geometry(topic,width):
                report=js("""(()=>{const frame=document.getElementById('canvas-'+active);const nodes=[document.querySelector('.tabs'),frame.querySelector('.filter-dock')??frame.querySelector('.canvas-filters'),frame.querySelector('.kpi-strip,.home-kpis'),...frame.querySelectorAll('[data-panel]'),frame.querySelector('.definitions-band')].filter(n=>n&&getComputedStyle(n).display!=='none'&&!n.closest('.advanced-analysis:not([open])'));let overlaps=[];for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){let a=nodes[i].getBoundingClientRect(),b=nodes[j].getBoundingClientRect();if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>2&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>2)overlaps.push([nodes[i].className,nodes[j].className]);}return {overlaps,canvas:[...frame.querySelectorAll('canvas')].filter(c=>c.offsetWidth&&c.offsetHeight).map(c=>{let a=c.getBoundingClientRect(),b=c.parentElement.getBoundingClientRect();return a.left>=b.left-1&&a.right<=b.right+1&&a.top>=b.top-1&&a.bottom<=b.bottom+1}),labels:[...frame.querySelectorAll('.filter-field')].filter(n=>n.getBoundingClientRect().width>0).map(n=>{let r=n.getBoundingClientRect();return r.width>=100&&r.right<=innerWidth+1&&r.left>=-1}),panels:[...frame.querySelectorAll('[data-panel]')].map(n=>Math.round(n.getBoundingClientRect().height))}})()""")
                assert not report['overlaps'],(topic,width,report)
                assert all(report['canvas']),(topic,width,'canvas edges')
                assert all(report['labels']),(topic,width,'filter labels')
                if topic in ['students','learning','growth']: assert all(h==0 or h>=200 for h in report['panels']),(topic,width,report['panels'])
                assert js('document.documentElement.scrollWidth')<=width,(topic,width,js('document.documentElement.scrollWidth'))
            viewport(1440);navigate()
            assert js('active')=='home'
            assert js("document.getElementById('home-intro').innerText")==js('dashboardConfig.intro')
            assert len(js('dashboardConfig.intro').split())<=60
            assert js("document.querySelectorAll('#canvas-home [data-portal-dashboard]').length")==4
            assert js("document.querySelectorAll('#canvas-home .portal-glance article').length")==4
            assert js("document.querySelectorAll('#canvas-home canvas,#canvas-home table').length")==0
            assert '3,953' in js("document.getElementById('canvas-home').innerText")
            assert not any('explorer-' in r or 'canvas-' in r for r in requested if r.split('?')[0].endswith('.json'))
            from stakeholder_browser_checks import check_stakeholder
            check_stakeholder(js, route_to, change, click, viewport, screenshot, geometry, cdp)
            from remediation_browser_checks import check_remediation
            check_remediation(js, route_to, change, click, viewport, screenshot, cdp, until)
            from candi_browser_checks import check_candi
            check_candi(js, route_to, click, viewport, screenshot, cdp)
            from feedback_review_browser_checks import check_feedback_review
            check_feedback_review(js, route_to, change, viewport, screenshot)
            route_to('home')
            for group,target in [('enrollment-schools','enrollment-updates'),('student-demographics','students'),('academic-outcomes','learning'),('community-impact','sponsorships')]:
                route_to('home');click('#canvas-home [data-portal-dashboard='+group+']');assert js('active')==target
                if group=='community-impact':assert not js("document.querySelector('[data-support-view=engagement]').hidden")
            for index,target in enumerate(['#schools','#schools/directory','#baseline-overview','#sponsorships?view=community']):
                route_to('home');click('.portal-glance article:nth-child('+str(index+1)+') .metric-detail-trigger')
                assert js("document.querySelector('[data-dialog-dashboard]').getAttribute('href')")==target
                click('.dialog-close')
            route_to('home/home-scorecard');assert js('active')=='baseline-overview'
            route_to('baseline-overview')
            assert js("document.querySelectorAll('#canvas-baseline-overview .home-kpi').length")==6
            assert js("document.querySelectorAll('#home-scorecard tbody tr').length")==7
            assert js("document.querySelector('#home-scorecard tbody tr:last-child').className")=='state-row'
            for value in ['3,953','61.06%','32.07%','46.95%','49.69%','7 of 13','5 of 13']:
                assert value in js("document.getElementById('canvas-baseline-overview').innerText"),value
            # Reusable detail dialog: native semantics, focus cycle and dismissal.
            route_to('learning')
            click('#canvas-learning .mini-kpi')
            assert js("document.getElementById('metric-dialog').open")
            assert '46.95%' in js("document.getElementById('metric-dialog').innerText")
            assert 'numerator' in js("document.getElementById('metric-dialog').innerText").lower()
            assert js("document.activeElement.className")=='dialog-close'
            cdp('Input.dispatchKeyEvent',{'type':'keyDown','key':'Tab','code':'Tab','modifiers':8})
            assert js("document.activeElement.className")=='dialog-methodology'
            cdp('Input.dispatchKeyEvent',{'type':'keyDown','key':'Tab','code':'Tab'})
            assert js("document.activeElement.className")=='dialog-close'
            cdp('Input.dispatchKeyEvent',{'type':'keyDown','key':'Escape','code':'Escape'});time.sleep(.2)
            assert not js("document.getElementById('metric-dialog').open")
            assert js("document.activeElement.matches('#canvas-learning .mini-kpi')")
            click('#canvas-learning .mini-kpi');click('.dialog-close')
            assert not js("document.getElementById('metric-dialog').open")
            click('#canvas-learning .mini-kpi')
            cdp('Input.dispatchMouseEvent',{'type':'mousePressed','x':1,'y':1,'button':'left','clickCount':1})
            cdp('Input.dispatchMouseEvent',{'type':'mouseReleased','x':1,'y':1,'button':'left','clickCount':1});time.sleep(.2)
            assert not js("document.getElementById('metric-dialog').open")
            until("[...document.querySelectorAll('.portal-brand img')].every(n=>n.complete&&n.naturalWidth>0)")
            assert js("document.querySelector('.portal-brand img').getAttribute('src')").endswith('slu-soe-primary-blue.svg')
            assert requests.get(url+'branding/social-preview.png',timeout=10).status_code==200
            route_to('baseline-overview')
            expected_coverage=js("Object.keys(data.kpi_metrics.map).map(subject=>Dashboard.coverage(subject))")
            assert expected_coverage==['3 of 6 schools published (about 88% of tested students)']*2
            assert expected_coverage[0] in js("document.querySelector('[data-home-tile=map]').innerText")
            assert expected_coverage[0] in js("document.getElementById('home-scorecard').innerText")
            # Numeric text must be traceable to a published payload value, its
            # displayed rounding, source collection size, or fixed scale endpoint.
            import re
            from decimal import Decimal, ROUND_HALF_UP
            source_numbers={Decimal(0),Decimal(100)}  # documented percent-axis endpoints
            def collect_numbers(value):
                if isinstance(value,dict):
                    for item in value.values():collect_numbers(item)
                elif isinstance(value,list):
                    source_numbers.add(Decimal(len(value)))
                    for item in value:collect_numbers(item)
                elif isinstance(value,(int,float)) and not isinstance(value,bool):
                    n=Decimal(str(value));source_numbers.update([n,n.quantize(Decimal('.01'),rounding=ROUND_HALF_UP),n.quantize(Decimal('1'),rounding=ROUND_HALF_UP)])
                elif isinstance(value,str):
                    for n in re.findall(r'\d[\d,]*(?:\.\d+)?',value):source_numbers.add(Decimal(n.replace(',','')))
            for packet in (ROOT/'dist').glob('*.json'):collect_numbers(json.loads(packet.read_text(encoding='utf-8')))
            # Coverage is a documented count-derived definition, independently recomputed.
            summary=json.loads((ROOT/'summary.json').read_text(encoding='utf-8'))
            for subject,metric in summary['kpi_metrics']['map'].items():
                rows=[r for r in summary['three_levels']['map_rows'] if r['level']=='Charter' and r['subject']==subject]
                total=sum(r.get('REPORTABLE') or 0 for r in rows)
                if total:source_numbers.add(Decimal(metric['denominator']*100/total).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
            destinations=js('dashboardConfig.dashboards.map(d=>d.id)')
            import re
            for topic in destinations:
                route_to(topic);js('scrollTo(0,0)');geometry(topic,1440)
                assert js("document.querySelector('[role=tab][aria-selected=true]').dataset.tab")==topic
                assert js("document.querySelectorAll('#dashboard>[role=tabpanel]:not([hidden])').length")==1
                if topic not in ["home", "dashboards"]: assert js("document.querySelectorAll('#canvas-'+active+' .four-level-key .level').length")>=4
                if topic not in ['home','dashboards','baseline-overview']:
                    assert js("getComputedStyle(document.querySelector('#canvas-'+active+' .canvas-title h2')).color")=='rgb(255, 255, 255)'
                assert js("document.querySelectorAll('body > header').length")==1
                assert js("document.querySelectorAll('body > footer').length")==1
                assert js("document.querySelectorAll('img[src*=branding]').length")==1
                assert js("document.querySelectorAll('[data-canvas-export]').length")==1
                assert js("document.querySelectorAll('[data-canvas-print]').length")==1
                assert js("document.getElementById('printReport').dataset.canvasPrint")==topic
                assert js("document.getElementById('exportCurrent').dataset.canvasExport")==topic
                assert js("document.querySelectorAll('.back-top,.footer-logo').length")==0
                visible=js("document.getElementById('canvas-'+active).innerText")
                unknown={n for n in re.findall(r'\d[\d,]*(?:\.\d+)?',visible) if Decimal(n.replace(',','')) not in source_numbers}
                assert not unknown,(topic,'numbers without source or fixed definition',unknown)
                if topic!='explore':
                    for f in js('Dashboard.definition(active).filters'):
                        assert js("!!document.querySelector('#canvas-'+active+' [data-config-filter='+"+json.dumps(f['id'])+"+']')"),(topic,f['id'])
                    for panel in js('Dashboard.definition(active).panels'):
                        assert js('!!document.getElementById('+json.dumps(panel)+')'),(topic,panel)
                visible=js("document.getElementById('panel-'+active).innerText")
                # Preserve the official organization name; this is not an education-level label.
                visible=visible.replace("Caring for Kids Network","Caring for Kids").replace("Sponsored charter networks", "Sponsored charter schools")
                assert not re.search(r'\b(network|LEA|district|record|owner|awaiting(?! updated enrollment)|pending|best|worst|leading|success)\b|campus count|Withheld by DESE|Not applicable',visible,re.I),(topic,[(m.group(),visible[max(0,m.start()-40):m.end()+40]) for m in re.finditer(r'\b(network|LEA|district|record|owner|awaiting(?! updated enrollment)|pending|best|worst|leading|success)\b|campus count|Withheld by DESE|Not applicable',visible,re.I)])
                if topic in ['students','learning','growth']:
                    assert js("document.querySelectorAll('#canvas-'+active+' [data-panel]').length")==4
                    assert js('Analytics.renderMs')<200
                    assert js("[...document.querySelectorAll('#canvas-'+active+' [data-panel]')].every(n=>n.querySelector('.chart-summary')?.textContent&&n.querySelector('[data-panel-table]')&&n.querySelector('.panel-table table'))")
                    assert js("[...document.querySelectorAll('#canvas-'+active+' .panel-caption')].every(n=>/20[0-9][0-9]/.test(n.textContent)&&/Schools|School buildings/.test(n.textContent))")
                screenshot(topic+'-1440',full=True)
                if topic=='sponsorships':
                    click('[data-support-view-tab=community]');screenshot('community-sponsorships-1440')
                    assert '~$100,000' in js("document.querySelector('[data-support-view=community]').innerText")
                    click('[data-support-view-tab=requests]');screenshot('sponsorship-requests-1440')

                if topic=='sponsorships':
                    click('[data-support-view-tab=engagement]')
                    js("document.getElementById('engagement-heading').scrollIntoView()")
                    screenshot('community-engagement-1440')
                    js('scrollTo(0,0)')
            route_to('sponsorships')
            assert js("document.querySelector('#tab-sponsorships').textContent")=='Community Impact'
            assert js("document.querySelectorAll('.scholarship-card').length")==3
            assert js("document.querySelectorAll('[role=tab][data-support-view-tab]').length")==3
            assert js("document.querySelectorAll('[data-support-view]:not([hidden])').length")==1
            assert js("document.querySelector('[data-support-view=scholarships]').hidden")==False
            click('[data-support-view-tab=requests]')
            assert not js("document.querySelector('[data-support-view=requests]').hidden")
            click('[data-support-view-tab=scholarships]')
            cdp('Input.dispatchKeyEvent',{'type':'keyDown','key':'ArrowRight','code':'ArrowRight'});time.sleep(.3)
            assert not js("document.querySelector('[data-support-view=community]').hidden")
            js('history.back()');time.sleep(.3)
            assert not js("document.querySelector('[data-support-view=scholarships]').hidden")
            click('[data-support-view-tab=scholarships]')

            scholarship_text=js("document.querySelector('#scholarships-summary').textContent + document.querySelector('#community-funding-summary').textContent")
            for text in ['~$25,000','$5,000','~$100,000','10 undergraduate and graduate students','20 sponsored charter school students','Approximately 15 community organizations','Academic year 2026\u201327','Per fiscal year','not confirmed disbursements','have not been reconciled']:
                assert text in scholarship_text,text
            assert '$115,000' not in scholarship_text
            for stale in ['$85,000','$110,000','~$5,000']:
                assert stale not in scholarship_text,stale
            iscore_card=js("document.getElementById('iscore-support').textContent")
            assert '$5,000' in iscore_card and '~$5,000' not in iscore_card
            assert js("document.querySelector('#funding-overview tbody').rows.length")==2
            assert js("Support.packet.sponsorships.summary.unique_entries")==26
            assert js("Support.packet.engagement.summary.activities")==23
            assert '16,860' in js("document.getElementById('engagement-instances').innerText")
            assert js("document.querySelector('[name=fiscal_year]').disabled")
            click('[data-support-view-tab=engagement]')
            assert js("document.querySelector('[data-support-view=engagement]').hidden")==False
            change('#canvas-sponsorships [name=engagement_status]','Planned')
            assert len(js('Support.filtered().engagement'))==3
            assert js("document.querySelector('#scholarships-summary').textContent + document.querySelector('#community-funding-summary').textContent")==scholarship_text
            assert 'Not available' in js("document.getElementById('engagement-instances').innerText")
            assert all(r['status']=='Planned' for r in js('Support.filtered().engagement'))
            click('#canvas-sponsorships button[type=reset]')
            change('#canvas-sponsorships [name=size]','small')
            assert len(js('Support.filtered().engagement'))==20
            assert not any(r['participants_max']>1000 for r in js('Support.filtered().engagement'))
            click('#canvas-sponsorships button[type=reset]')
            change('#canvas-sponsorships [name=search]','SLPS')
            assert len(js('Support.filtered().engagement'))==1
            assert js('Support.filtered().engagement[0].participants_min')==700
            assert js('Support.filtered().engagement[0].participants_max')==900
            js("window.originalSupportDownload=window.download;window.supportDownload=null;window.download=async(blob,name)=>{window.supportDownload={name,text:await blob.text()}};Support.exportCsv('engagement-details')")
            until('!!window.supportDownload')
            assert '700' in js('window.supportDownload.text') and '900' in js('window.supportDownload.text')
            assert 'SLPS College Fair' in js('window.supportDownload.text')
            assert 'Basketball' not in js('window.supportDownload.text')
            js('window.download=window.originalSupportDownload')
            click('#canvas-sponsorships button[type=reset]')
            click('[data-support-view-tab=requests]')
            change('#canvas-sponsorships [name=organization]','Cardinal Ritter')
            assert all(r['organization']=='Cardinal Ritter' for r in js('Support.filtered().sponsorships'))
            assert js("document.querySelector('#support-approvals strong').textContent")=='Not available'
            click('#canvas-sponsorships button[type=reset]')
            route_to('enrollment-updates')
            assert js('EnrollmentUpdates.packet.partial_k12')==1629
            assert js("document.querySelectorAll('#canvas-enrollment-updates table').length")==0
            assert js("document.querySelectorAll('#canvas-enrollment-updates canvas').length")==4
            assert js("EnrollmentUpdates.models.get('enrollment-coverage').datasets[0].data")==[2,4]
            assert js("EnrollmentUpdates.models.get('enrollment-submissions').datasets[0].data")==[1453,176]
            assert all(not str(g).startswith('PK') for g in js("EnrollmentUpdates.models.get('enrollment-grades').labels"))

            assert js('EnrollmentUpdates.packet.reporting_schools')==2
            assert js('EnrollmentUpdates.packet.baseline.k12')==3953
            assert js("document.querySelectorAll('[data-enrollment-school]').length")==6
            assert js("document.querySelector('.enrollment-status').textContent.match(/Awaiting updated enrollment/g).length")>=4
            change('#canvas-enrollment-updates [name=school]','048905')
            assert js("document.querySelector('.enrollment-status').textContent.includes('176')")
            assert '14' in js("document.querySelector('.enrollment-status').textContent")
            assert 'state aid' in js("document.querySelector('#enrollment-sources').textContent")
            change('#canvas-enrollment-updates [name=school]','048925')
            assert 'Awaiting updated enrollment' in js("document.querySelector('.enrollment-status').textContent")
            assert not js("EnrollmentUpdates.models.get('enrollment-submissions').datasets.length")
            assert js('EnrollmentUpdates.packet.schools.find(r=>r.school_id===\"048925\").submission') is None
            click('#canvas-enrollment-updates button[type=reset]')
            js("window.enrollmentDownload=null;window.enrollmentOriginalDownload=window.download;window.download=async(blob,name)=>{window.enrollmentDownload={name,text:await blob.text()}}")
            click('[data-enrollment-csv]');until('!!window.enrollmentDownload')
            assert 'Genesis' in js('window.enrollmentDownload.text') and '1,453' in js('window.enrollmentDownload.text')
            assert 'Awaiting updated enrollment' in js('window.enrollmentDownload.text')
            js('window.download=window.enrollmentOriginalDownload')
            # Every Home tile and directory link reaches the specified dashboard.
            for tile,topic,measure in [('enrollment','students',None),('schools','schools',None),('lunch','students','frl'),('black','students','black'),('map','learning',None),('growth','growth',None)]:
                route_to('baseline-overview');click('[data-home-tile='+tile+']');assert js("document.getElementById('metric-dialog').open");click('[data-dialog-dashboard]');assert js('active')==topic
                if measure:assert js('Analytics.state.students.measure')==measure
            for topic in [t for t in destinations if t not in ['home','dashboards','baseline-overview']]:
                route_to('baseline-overview');click('#baseline-directory a[href="#'+topic+'"]');assert js('active')==topic
            # Real school, city and directory search filters.
            route_to('schools');change('#canvas-schools [name=city]','St. Louis')
            assert js("[...document.querySelectorAll('#profiles>.card')].filter(n=>!n.hidden).length")==2
            assert js("document.querySelectorAll('#directoryTable tbody tr').length")==3
            click('#canvas-schools button[type=reset]');change('#canvas-schools [name=search]','frontier excellence')
            assert js("document.querySelectorAll('#directoryTable tbody tr').length")==2
            click('#canvas-schools button[type=reset]')
            # Demographic pooling, all-source categories and state references.
            route_to('students')
            assert js("document.querySelector('#canvas-students .kpi-strip').innerText.includes('32.07%')")
            assert js("document.querySelector('#canvas-students .kpi-strip').innerText.includes('1,255 of 3,913')")
            assert js("Analytics.models.get('bridge').datasets[0].data")==[3953,197,4150]
            for category in ['asian','american_indian','pacific_islander']:
                assert js("!!document.querySelector('#canvas-students [name=measure] option[value="+category+"]')")
            change('#canvas-students [name=school]','academie')
            assert js('Analytics.state.students.school')=='048914'
            click('#canvas-students [data-canvas-level=school-buildings]')
            assert js("Analytics.models.get('groups').labels.length")==4
            saved_hash=js('location.hash');navigate(saved_hash)
            assert js('Analytics.state.students.school')=='048914'
            assert js('Analytics.state.students.level')=='school-buildings'
            change('#canvas-students [name=year]','2024')
            assert js("Analytics.models.get('groups').year")=='2024'
            assert js("Analytics.models.get('needs-history').labels.at(-1)")==2024
            before=js("JSON.stringify(Analytics.models.get('groups').datasets[0].data)")
            click('#canvas-students [name=reference]');assert js("Analytics.models.get('groups').refs.length")==0
            assert js("JSON.stringify(Analytics.models.get('groups').datasets[0].data)")==before
            click('#canvas-students button[type=reset]');assert js('Analytics.state.students.school')=='all'
            js("Analytics.chartMap.get('needs-history').options.plugins.legend.onClick(null,{datasetIndex:0})");time.sleep(.2)
            assert js('Analytics.state.students.school')!='all'
            click('#canvas-students [data-remove-filter=school]');assert js('Analytics.state.students.school')=='all'
            # Fourteen school-record layouts: readable rows, complete names and bounded legends.
            for width in [320,375,768,1024,1440,1920]:
                viewport(width);route_to('learning?level=school-buildings')
                assert js("Analytics.models.get('reading').labels.length")==14
                if width>=600:assert js("Analytics.chartMap.get('reading').chartArea.height/14")>=42
                else:
                    assert js("document.querySelectorAll('#reading .mobile-chart-row').length")==14
                    assert js("[...document.querySelectorAll('#reading .mobile-chart-row h4')].map(n=>n.textContent)")==js("Analytics.models.get('reading').labels")
                assert js("Analytics.chartMap.get('reading').data.datasets.length")==2
                assert js("new Set(Analytics.models.get('reading').labels).size")==14
                assert js("Analytics.models.get('reading').datasets.flatMap(d=>d.data).some(v=>v===null)")
                assert not js("Analytics.models.get('reading').datasets.flatMap(d=>d.data).some(v=>v===0)")
                assert js("Analytics.chartMap.get('reading').options.plugins.tooltip.callbacks.title([{dataIndex:0}])")==js("Analytics.models.get('reading').labels[0]")
                assert js("document.documentElement.scrollWidth")<=width
                js("document.getElementById('performance').closest('details').open=true");time.sleep(.2)
                assert js("Analytics.models.get('performance').datasets.length")==4
                assert js("Analytics.chartMap.get('performance').legend.legendItems.length")==4
                assert js("[...document.querySelectorAll('#canvas-learning .analytic-plot canvas')].every(c=>c.getBoundingClientRect().right<=innerWidth+1)")
                screenshot('academic-buildings-'+str(width),full=True)
                click('#canvas-learning .mini-kpi')
                assert js("document.getElementById('metric-dialog').getBoundingClientRect().width")<=width
                assert js("document.getElementById('metric-dialog').scrollWidth")<=width
                screenshot('metric-dialog-'+str(width));click('.dialog-close')
                if width<600:
                    click('#reading [data-mobile-school]');assert js('Analytics.state.learning.school')=='048914'
            viewport(1440);route_to('learning')
            js("document.getElementById('performance').closest('details').open=true")
            change('[data-performance-subject]','math')
            assert js('Analytics.state.learning.distribution')=='math'
            assert js("Analytics.models.get('performance').datasets.length")==4
            assert all('Math' in label for label in [js("Analytics.models.get('performance').title")])
            route_to('learning?distribution=reading')
            # Searchable, sortable table view is independent of source calculations.
            click('#reading [data-panel-table]')
            change('#reading-table .table-tools input','Lafayette','input')
            assert js("[...document.querySelectorAll('#reading-table tbody tr')].filter(n=>!n.hidden).length")==1
            click('#reading-table .table-sort')
            assert js("document.querySelector('#reading-table th').getAttribute('aria-sort')")=='ascending'
            change('#reading-table .table-tools input','no matching school','input')
            assert 'No matching results' in js("document.querySelector('#reading-table .table-tools').innerText")
            route_to('learning')
            # Exact-grade and student-group controls use only published source values.
            route_to('learning')
            assert js("document.querySelectorAll('#canvas-learning [data-pooled-map]').length")==2
            for node in js("[...document.querySelectorAll('#canvas-learning [data-pooled-map]')].map(n=>n.innerText)"):assert expected_coverage[0] in node
            assert js("document.querySelector('#canvas-learning [name=group]')!==null")
            assert js("document.querySelector('#canvas-learning [name=grade]')!==null")
            assert js("[...document.querySelectorAll('#canvas-learning option:disabled')].every(n=>n.title==='Not published')")
            assert not js("document.querySelector('#canvas-learning [name=grade]').closest('.advanced-filters')")
            assert js("Analytics.models.get('reading').datasets[0].data.filter(v=>v===null).length")==3
            assert js("Analytics.models.get('performance').datasets.every(d=>d.data.filter(v=>v!==null).length===3)")
            published_group=js("[...document.querySelector('#canvas-learning [name=group]').options].find(o=>!o.disabled&&o.value!=='Total').value")
            change('#canvas-learning [name=group]',published_group)
            assert js('Analytics.state.learning.group')==published_group
            assert js("Analytics.models.get('reading').datasets[0].meta.every(r=>!r.category||Dashboard.matchesGroup(r,Analytics.state.learning.group))")
            change('#canvas-learning [name=group]','Total');click('#canvas-learning [data-canvas-level=school-buildings]')
            change('#canvas-learning [name=grade]','3')
            assert js("Analytics.models.get('grade-comparison').datasets[0].data.filter(v=>v!==null).length")==4
            change('#canvas-learning [name=school]','hope')
            assert js("Analytics.models.get('reading').datasets[0].data")==[None]
            assert js("document.querySelector('#reading .empty-panel').textContent")=='No published results for this selection'
            click('#canvas-learning button[type=reset]')
            for model_id in ['reading','math','grade-comparison','performance']:
                js("document.getElementById("+json.dumps(model_id)+").closest('.advanced-analysis')?.setAttribute('open','')")
                labels=js('Analytics.models.get('+json.dumps(model_id)+').labels');assert not any('Missouri' in label for label in labels)
                tips=js("(()=>{const m=Analytics.models.get("+json.dumps(model_id)+"),c=Analytics.chartMap.get(m.id);return m.datasets.flatMap((d,di)=>d.data.flatMap((v,i)=>v===null?[]:[c.options.plugins.tooltip.callbacks.label({dataset:d,datasetIndex:di,dataIndex:i,raw:v})]))})()")
                assert all('2025' in tip and ' of ' in tip and ('Schools' in tip or 'School buildings' in tip) for tip in tips)
            # Both menu and chart fit their frame; explicit anchors remain below sticky navigation.
            route_to('learning/reading');js("document.getElementById('reading').scrollIntoView({block:'start'})");time.sleep(.2)
            assert js("document.getElementById('reading').getBoundingClientRect().top")>=js("document.querySelector('.tabs').getBoundingClientRect().bottom")-1
            click('#reading .panel-menu summary')
            assert js("(()=>{let n=document.querySelector('#reading .panel-menu>div'),r=n.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&getComputedStyle(n.closest('.analytic-canvas')).overflow!=='hidden'})()")
            click('#reading [data-panel-table]');assert js("document.getElementById('reading-table').open")
            click('#reading [data-panel-table]')
            # Capture actual files produced by panel and complete-view exports.
            js("window.testBlob=null;window.oldURL=URL.createObjectURL;window.oldClick=HTMLAnchorElement.prototype.click;URL.createObjectURL=b=>{window.testBlob=b;return 'blob:test'};HTMLAnchorElement.prototype.click=function(){}")
            click('#reading [data-panel-csv]');assert 'Reading' in js('window.testBlob.text()')
            js('window.testBlob=null');click('#reading [data-panel-png]');until("window.testBlob?.type==='image/png'");assert js('window.testBlob.size')>10000
            js('window.testBlob=null');click('#exportCurrent');until("window.testBlob?.type==='image/png'");assert js('window.testBlob.size')>30000
            (shots/'learning-export.png').write_bytes(base64.b64decode(js("new Promise(resolve=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.readAsDataURL(window.testBlob)})")))
            route_to('sponsorships')
            click('[data-support-view-tab=engagement]')
            assert not js("document.querySelector('[data-support-view=engagement]').hidden")
            js('window.testBlob=null');click('#engagement-categories [data-support-png]');until("window.testBlob?.type==='image/png'");assert js('window.testBlob.size')>10000
            js('window.testBlob=null');SupportCSV=js("Support.exportCsv('support-details');true")
            assert 'Requested amount' in js('window.testBlob.text()') and 'General sheet' not in js('window.testBlob.text()')
            assert 'Funding Source' not in js('window.testBlob.text()')
            js('URL.createObjectURL=window.oldURL;HTMLAnchorElement.prototype.click=window.oldClick')
            # Current-view printing is distinct from the optional all-dashboard action.
            route_to('enrollment-updates')
            js("window.originalPrint=window.print;window.print=()=>{window.printedTarget=document.body.dataset.printCanvas}")
            click('#printReport');assert js('window.printedTarget')=='enrollment-updates'
            js('window.print=window.originalPrint;delete document.body.dataset.printCanvas')
            # Each configured Explorer filter appears in its applicable report.
            found=set()
            for report in ['history','groups','map','grades','growth','directory']:
                route_to('explore/'+report)
                found.update(js("[...document.querySelectorAll('#reportFilters [data-config-filter]')].map(n=>n.dataset.configFilter)"))
                assert js("document.querySelectorAll('#reportOutput .panel-menu button').length")==3
                assert js("document.querySelector('#reportOutput .panel-table table')!==null")
            assert set(js("Dashboard.definition('explore').filters.map(f=>f.id)"))<=found
            # Every required search spelling and old route is supported.
            for query in ['Academie','Acad\u00e9mie','city garden','hope','frontier excellence']:
                change('#search',query,'input');assert js("document.querySelectorAll('#matches li').length")>0
                js("document.getElementById('search').focus()")
                cdp('Input.dispatchKeyEvent',{'type':'keyDown','key':'ArrowDown','code':'ArrowDown'});cdp('Input.dispatchKeyEvent',{'type':'keyDown','key':'Enter','code':'Enter'});time.sleep(.2)
                assert js('active')=='schools'
            change('#search','','input')
            for legacy,target in [('overview','home'),('programs','sponsorships'),('Programs','sponsorships'),('academic-performance','learning'),('academic-growth','growth')]:
                route_to(legacy);assert js('active')==target
            route_to('students');route_to('growth');js('history.back()');time.sleep(.2);assert js('active')=='students'
            route_to('home');js("document.querySelector('[data-primary-nav=schools]').focus()")
            cdp('Input.dispatchKeyEvent',{'type':'keyDown','key':'Enter','code':'Enter'});time.sleep(.2);assert js('active')=='schools'
            assert js("getComputedStyle(document.activeElement).outlineStyle")!='none'
            for width,height in [(320,900),(375,900),(390,900),(768,900),(1024,900),(1440,900),(1920,1080)]:
                viewport(width,height)
                for topic in destinations:
                    route_to(topic);js('scrollTo(0,0)');time.sleep(.05);geometry(topic,width)
                    if topic=='sponsorships':
                        assert js("[...document.querySelectorAll('.scholarship-card > strong')].map(n=>n.textContent.trim())")==['~$25,000','$5,000','~$100,000']
                    if topic in ['students','learning','growth']:
                        assert js("getComputedStyle(document.querySelector('#canvas-'+active+' .analytic-grid')).gridTemplateColumns.split(' ').length")==(1 if width<900 or topic in ['learning','growth'] else 2)
                    if width==390:screenshot(topic+'-390',full=True)
                    if width==390 and topic=='sponsorships':
                        click('[data-support-view-tab=community]');screenshot('community-sponsorships-390',full=True)
                        click('[data-support-view-tab=requests]');screenshot('sponsorship-requests-390',full=True)
                        click('[data-support-view-tab=engagement]')
                        js("document.getElementById('engagement-heading').scrollIntoView()")
                        screenshot('community-engagement-390')
                        js('scrollTo(0,0)')
            viewport(1920,1080);navigate('?present=1');until("presenting&&document.querySelector('.deck-active')?.id==='canvas-home'")
            assert js('deck.length')==len(destinations)
            for topic in destinations:
                js("deckIndex=deck.indexOf(document.getElementById("+json.dumps('canvas-'+topic)+"));showSlide()");time.sleep(.2)
                assert js("document.querySelectorAll('.deck-active').length")==1
                if topic=='sponsorships':
                    click('[data-support-view-tab=requests]');assert js("document.querySelectorAll('.deck-active').length")==1
                screenshot(topic+'-presentation')
            cdp('Input.dispatchKeyEvent',{'type':'keyDown','key':'Escape','code':'Escape'});time.sleep(.2);assert not js('presenting')
            # Landscape PDFs contain one complete dashboard per page.
            viewport(1440);js('Analytics.preparePresentation()')
            cdp('Emulation.setEmulatedMedia',{'media':'print'})
            from pdf_visual_checks import install_print_probe, validate_rendered_pdf, verify_raster_negative_control
            install_print_probe(js)
            for topic in destinations:
                js('document.body.dataset.printCanvas='+json.dumps(topic))
                if topic=='sponsorships':
                    from feedback_review_browser_checks import check_feedback_print
                    check_feedback_print(js)
                output=base64.b64decode(cdp('Page.printToPDF',{'landscape':True,'printBackground':True,'preferCSSPageSize':True})['data'])
                (shots/(topic+'-print.pdf')).write_bytes(output);document=PdfReader(io.BytesIO(output));assert len(document.pages)==(4 if topic=='sponsorships' else 2 if topic=='home' else 1),(topic,len(document.pages))
                if topic=='learning':
                    probe=js('window.oscpPdfProbe')
                    (shots/'learning-print-glyphs.json').write_text(json.dumps(probe,ensure_ascii=False,indent=2),encoding='utf-8')
                    validate_rendered_pdf(shots/'learning-print.pdf',probe,shots/'learning-print-raster')
                    negative=verify_raster_negative_control(shots/'learning-print.pdf',probe,shots/'learning-print-negative-control')
                    (shots/'learning-print-negative-control.json').write_text(json.dumps(negative,indent=2))
                printed=' '.join(p.extract_text() for p in document.pages)
                assert len(printed)>100,(topic,'blank or incomplete PDF')
                if topic=='home':
                    assert 'Supporting Schools.' in printed
                    assert 'ABOUT THE DATA' in printed
                if topic=='sponsorships':
                    assert 'Community Engagement & Student Participation' in printed
                    assert '16,860' in printed and 'Undated' in printed
                    assert '~$25,000' in printed and '~$100,000' in printed
                    assert 'Per fiscal year' in printed
                if topic=='enrollment-updates':
                    assert '1,629' in printed and '3,953' in printed
                    assert 'Awaiting updated enrollment' in printed
                    assert '176' in printed and '14 grade-level' in printed
                if topic=='schools':
                    assert '3,247' in printed and '706' in printed,(topic,'city totals clipped')
                if topic not in ['home','dashboards']:assert js('(Dashboard.definition('+json.dumps(topic)+').title??Dashboard.definition('+json.dumps(topic)+').nav_label)') in printed,(topic,printed[:150])
            from candi_browser_checks import check_candi_pdfs
            check_candi_pdfs(shots)
            # Full names and wrapped long building names must survive real PDF
            # painting, including after the presentation/print sequence above.
            for level,grade in [('schools','3'),('school-buildings','all'),('school-buildings','3')]:
                cdp('Emulation.setEmulatedMedia',{'media':'screen'})
                route_to('learning?level='+level+'&grade='+grade)
                js("window.originalPrintOptions=[...Analytics.chartMap.values()].map(c=>({c,responsive:c.options.responsive,x:c.options.scales.x.ticks.font.size,y:c.options.scales.y.ticks.font.size,skip:c.options.scales.y.ticks.autoSkip,limit:c.options.scales.y.ticks.maxTicksLimit,callback:c.options.scales.y.ticks.callback}));true")
                cdp('Emulation.setEmulatedMedia',{'media':'print'})
                js("document.body.dataset.printCanvas='learning'")
                output=base64.b64decode(cdp('Page.printToPDF',{'landscape':True,'printBackground':True,'preferCSSPageSize':True})['data'])
                name='learning-'+level+'-'+grade+'-print'
                (shots/(name+'.pdf')).write_bytes(output)
                probe=js('window.oscpPdfProbe')
                validate_rendered_pdf(shots/(name+'.pdf'),probe,shots/(name+'-raster'))
                assert js("originalPrintOptions.every(({c,responsive,x,y,skip,limit,callback})=>c.options.responsive===responsive&&c.options.scales.x.ticks.font.size===x&&c.options.scales.y.ticks.font.size===y&&c.options.scales.y.ticks.autoSkip===skip&&c.options.scales.y.ticks.maxTicksLimit===limit&&c.options.scales.y.ticks.callback===callback)"), 'Print changed interactive chart options'
            print('Rendered Academic Outcomes PDFs passed: six full network names, all 14 full building names, grade 3 and aggregate; glyph pixels, bounds, row/bar alignment and print-option restoration; raster negative control rejected')
            js('delete document.body.dataset.printCanvas');cdp('Emulation.setEmulatedMedia',{'media':'screen'})
            navigate('?embed=1');assert js("getComputedStyle(document.querySelector('header')).display")=='none'
            message=js("new Promise(resolve=>{let f=document.createElement('iframe');f.id='embed-test';window.addEventListener('message',function receive(e){if(e.source===f.contentWindow){window.removeEventListener('message',receive);resolve(e.data)}});f.src=location.origin+location.pathname+'?embed=1';document.body.appendChild(f);setTimeout(()=>resolve(null),5000)})")
            assert message and message['type']=='oscp-dashboard-height' and message['height']>0
            js("document.getElementById('embed-test').remove()")
            cdp('Network.setBlockedURLs',{'urls':['*cdn.jsdelivr.net*','*unpkg.com*']});navigate('?fallback=cdn#learning');assert js('!!window.Chart')
            cdp('Network.setBlockedURLs',{'urls':['*vendor/chart.umd.min.js*']});cdp('Network.setCacheDisabled',{'cacheDisabled':True});navigate('?fallback=chart#learning')
            assert not js('!!window.Chart');assert js("document.getElementById('reading-table').open")
            navigate('?fallback=chart#enrollment-updates')
            assert not js('!!window.Chart')
            assert js("[...document.querySelectorAll('#canvas-enrollment-updates .chart-values')].every(n=>n.open)")
            assert js("document.querySelectorAll('#canvas-enrollment-updates table').length")==0
            navigate('explorer.html#explore/map');assert js('active')=='explore'
            assert not errors,errors
            result={'passed':True,'widths':[320,375,390,768,1024,1440,1920],'presentation':[1920,1080],'checks':['stakeholder history: six networks, both periods and levels', 'visible grade selector: 12 codes, four subjects, every student group, exact Missouri matching', 'Growth keyboard filters and local Community Impact scrolling', 'configured dashboards including enrollment updates','metric dialogs: Escape, backdrop, focus trap and restoration', 'logo loading and lossless asset packaging', '14-row academic charts and four-category legends', 'searchable sortable table alternatives', 'support sub-tabs and keyboard/history','readable KPI rows and larger charts','reviewed partial enrollment, missing submissions and CSV','public sponsorship data and filters', 'one header/footer and one whole-view print/export action', 'clean public JSON and PDF views','engagement ranges, plans and CSV','SLU homepage, four dashboard cards, grouped navigation and legacy scorecard','config filter/panel parity','MAP coverage labels','student group and course choices','source suppression','shared URL filters','school search and legacy routes','geometry and chart containment','dropdowns and anchors','CSV/PNG exports','one-dashboard presentation','landscape PDFs; separate scholarship and support sections','embed height','self-hosted fallback']}
            (shots/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
        finally:
            if connection:connection.close()
            process.terminate();process.wait(timeout=20);server.shutdown()

if __name__=='__main__':run()
