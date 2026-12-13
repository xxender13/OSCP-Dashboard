"""Real-browser stakeholder checks, shared by the complete browser suite."""
import json
import time


def check_stakeholder(js, route_to, change, click, viewport, screenshot, geometry, cdp):
    starts = {'048914':2022,'115926':2025,'115911':2008,'048922':2023,'048905':2025,'048925':2022}
    for level in ('schools','school-buildings'):
        for lea, start in starts.items():
            route_to(f'students?school={lea}&level={level}&measure=enrollment')
            assert js("Analytics.state.students.history_period") == 'sponsored'
            assert js("Analytics.models.get('needs-history').datasets.every(d=>d.meta.every((r,i)=>d.data[i]===null||r.year>=SponsorshipHistory.start(r.lea)))")
            change('#canvas-students [name=history_period]', 'earlier')
            assert js("Analytics.state.students.history_period") == 'earlier'
            assert js("Analytics.models.get('needs-history').datasets.every(d=>typeof d.segment.borderDash==='function')")
            assert 'Before SLU sponsorship' in js("Analytics.models.get('needs-history').summary")
    route_to('students?measure=multiracial&history_period=earlier&scale=focused')
    assert js("Analytics.chartMap.get('needs-history').options.scales.y.max >= Math.max(...Analytics.models.get('needs-history').datasets.flatMap(d=>d.data).filter(v=>v!==null),...Analytics.models.get('needs-history').refs.map(r=>r.value))")
    assert 'focused' in js("Analytics.chartMap.get('needs-history').options.scales.y.title.text")
    screenshot('stakeholder-focused-history', True)

    for level in ('schools','school-buildings'):
        route_to('learning?level='+level)
        grades = js("[...document.querySelector('#canvas-learning [name=grade]').options].map(o=>o.value)")
        assert set(grades) == {'all','3','4','5','6','7','8','A1','A2','B1','E1','E2','GV'}
        assert not js("document.querySelector('#canvas-learning [name=grade]').closest('.advanced-filters')")
        for subject in ('reading','math','science','social-studies'):
            for grade in grades:
                route_to(f'learning?level={level}&measure={subject}&grade={grade}')
                assert js('Analytics.state.learning.grade') == grade
                assert js("Analytics.models.get('reading').datasets.length") == 1
                if grade != 'all':
                    assert js("Analytics.models.get('reading').datasets.every(d=>d.meta.every(r=>{const source=Analytics.cache.get('learning').grades.find(a=>a.lea===r.lea&&a.building===r.building&&a.subject===({reading:'Eng. Language Arts',math:'Mathematics',science:'Science','social-studies':'Social Studies'})[Analytics.state.learning.measure]&&a.grade===Analytics.state.learning.grade&&Dashboard.matchesGroup(a,Analytics.state.learning.group));return (r.value??null)===(source?.school_pct??null)&&(r.state??null)===(source?.state_pct??null)}))")
                    assert js("Analytics.models.get('reading').refs.every(r=>r.label.includes('grade '+Analytics.state.learning.grade))")
                    assert js("Analytics.models.get('grade-comparison').datasets.every((d,i)=>d.meta.every((r,j)=>r.status===Analytics.models.get('reading').datasets[i].meta[j].status))")
                    assert js("Analytics.models.get('performance').datasets.every((d,i)=>d.data.every((v,j)=>{const r=d.meta[j];return v===null || (r.REPORTABLE>0&&Math.abs(v-100*r[['BELOW_BASIC','BASIC','PROFICIENT','ADVANCED'][i]]/r.REPORTABLE)<1e-9)}))")
        # Every actual student group, including completely withheld combinations.
        groups = js("[...document.querySelector('#canvas-learning [name=group]').options].map(o=>o.value)")
        for group in groups:
            route_to('learning?level='+level+'&grade=4&group='+__import__('urllib.parse',fromlist=['quote']).quote(group))
            assert js('Analytics.state.learning.group') == group
            assert js("Analytics.models.get('reading').refs.every(r=>r.label.includes(Dashboard.groupLabel(Analytics.state.learning.group)))")
            assert js("Analytics.models.get('reading').datasets.every(d=>d.meta.every(r=>{const source=Analytics.cache.get('learning').grades.find(a=>a.lea===r.lea&&a.building===r.building&&a.subject===({Reading:'Eng. Language Arts',Math:'Mathematics'})[d.label]&&a.grade==='4'&&Dashboard.matchesGroup(a,Analytics.state.learning.group));return (r.value??null)===(source?.school_pct??null)&&(r.state??null)===(source?.state_pct??null)}))")
    route_to('learning?grade=5&measure=math')
    change('#canvas-learning [name=school]', 'frontier')
    assert js('Analytics.state.learning.grade') == '5'
    change('#canvas-learning [name=measure]', 'science')
    assert js('Analytics.state.learning.grade') == '5'

    route_to('growth')
    summary = '#canvas-growth .advanced-filters summary'
    js("document.querySelector("+json.dumps(summary)+").focus()")
    cdp('Input.dispatchKeyEvent', {'type':'keyDown','key':'Enter','code':'Enter','windowsVirtualKeyCode':13,'text':'\r'})
    cdp('Input.dispatchKeyEvent', {'type':'keyUp','key':'Enter','code':'Enter','windowsVirtualKeyCode':13})
    time.sleep(.1)
    assert js("document.querySelector('#canvas-growth .advanced-filters').open")
    change('#canvas-growth [name=sort]', 'value')
    assert js('Analytics.state.growth.sort') == 'value'
    values = js("Analytics.models.get('points').datasets[0].data.filter(v=>v!==null)")
    assert values == sorted(values, reverse=True)
    click('#canvas-growth button[type=reset]')
    assert js('Analytics.state.growth.sort') == 'name'

    route_to('sponsorships?view=scholarships')
    assert 'SLU SOE Tuition Scholarships' in js("document.getElementById('tuition-scholarships').innerText")
    assert 'Outreach Program Scholarships' in js("document.getElementById('iscore-support').innerText")
    assert 'iSCORE' in js("document.getElementById('iscore-support').innerText")
    click('#iscore-support .metric-detail-trigger')
    assert 'Outreach Program Scholarships' in js("document.getElementById('metric-dialog-title').innerText")
    click('.dialog-close')

    for view, panel in [('engagement','engagement-participation'),('requests','support-organizations')]:
        route_to('sponsorships?view='+view)
        assert js("[...document.querySelectorAll('[data-support-view]:not([hidden]) .support-panel')].every(n=>[...n.children].every(c=>!c.offsetHeight||c.getBoundingClientRect().bottom<=n.getBoundingClientRect().bottom+1))")
        assert js(f"(()=>{{const n=document.querySelector('#{panel} .support-plot');n.scrollTop=10000;return n.scrollHeight<=n.clientHeight+1 || (n.scrollTop>0&&getComputedStyle(n).overflowY==='auto')}})()")
        screenshot('stakeholder-scroll-'+view, True)
    for report in ('history','groups'):
        route_to('explore/'+report)
        assert js("[...document.querySelectorAll('#reportOutput tbody tr')].every(r=>!r.textContent.includes('Before SLU sponsorship'))")
        change('#reportFilters [name=history_period]','earlier')
        assert 'Before SLU sponsorship' in js("document.getElementById('reportOutput').innerText")
    route_to('about')
    assert js("(()=>{const terms=[...document.querySelectorAll('#glossary dt')].map(n=>n.textContent);return terms.length===new Set(terms).size})()")
    assert js("[...document.querySelectorAll('#glossary dt')].some(n=>n.textContent==='Growth target')")

    for width in (320,375,768,1024,1440,1920):
        viewport(width)
        for topic in ('students?measure=el&scale=focused','learning?level=school-buildings&grade=4&group=race/ethnicity::Hispanic','growth','sponsorships?view=engagement'):
            route_to(topic)
            geometry(topic.split('?')[0],width)
            screenshot('stakeholder-'+topic.split('?')[0]+'-'+str(width),True)
    viewport(1440)
    print('Stakeholder browser checks passed: six networks, both periods/levels, all 12 grade/course codes, four subjects, every student group, keyboard filters, local scrolling and six responsive widths.', flush=True)
