"""December review: complete filter matrix and actual rendered label/legend evidence."""
import json
from pathlib import Path


def check_feedback_print(js):
    assert js("[...document.querySelectorAll('#canvas-sponsorships .support-plot')].every(n=>getComputedStyle(n).display==='none')")
    assert js("(()=>{const blocks=[...document.querySelectorAll('#canvas-sponsorships .support-print-chart')];return blocks.length>0&&blocks.every(n=>getComputedStyle(n).display==='block'&&[...n.querySelectorAll('tbody tr')].every((r,i,rows)=>i===0||r.getBoundingClientRect().top>=rows[i-1].getBoundingClientRect().bottom-1))})()")
    print('Feedback print checks passed: dense charts replaced only in print; source-count rows have no overlap.',flush=True)


def check_feedback_review(js, route_to, change, viewport, screenshot):
    viewport(1440)
    route_to('students?measure=frl')
    painted = js("""(()=>{const out={};for(const id of ['bridge','groups']){const c=Analytics.chartMap.get(id),ctx=c.ctx,original=ctx.fillText,labels=[];ctx.fillText=function(text,x,y,...rest){labels.push({text:String(text),x,y,width:this.measureText(text).width,canvas:c.width});return original.call(this,text,x,y,...rest)};c.update('none');ctx.fillText=original;out[id]=labels}return out})()""")
    bridge = [r for r in painted['bridge'] if r['text']=='4,150']
    assert bridge and all(0<=r['x'] and r['x']+r['width']<=r['canvas'] for r in bridge)
    hundreds = [r for r in painted['groups'] if r['text']=='100%']
    assert len(hundreds)>=2 and all(r['x']+r['width']<=r['canvas'] for r in hundreds)
    assert js("Analytics.models.get('bridge').datasets[0].data")==[3953,197,4150]
    screenshot('review-bridge-labels-1440',True)
    for width in [1440,375]:
        viewport(width)
        route_to('sponsorships?view=requests')
        assert js("(()=>{const c=Chart.getChart(document.getElementById('support-chart-support-organizations'));return c.scales.y.ticks.every((t,i)=>(Array.isArray(t.label)?t.label.join(' '):t.label)===c.data.labels[i]&&Math.abs(c.scales.y.getPixelForTick(i)-c.getDatasetMeta(0).data[i].y)<1)})()")
        assert js("(()=>{const c=Chart.getChart(document.getElementById('support-chart-support-organizations')),ctx=c.ctx,original=ctx.fillText,wanted=new Set(c.scales.y.ticks.flatMap(t=>Array.isArray(t.label)?t.label:[t.label])),bounds=[];ctx.fillText=function(text,x,y,...rest){if(wanted.has(String(text))){const t=this.getTransform(),w=this.measureText(text).width,point=t.e+t.a*x;const left=point-(this.textAlign==='right'||this.textAlign==='end'?w:this.textAlign==='center'?w/2:0);bounds.push(left>=-1&&left+w<=c.width+1)}return original.call(this,text,x,y,...rest)};c.update('none');ctx.fillText=original;return bounds.length>0&&bounds.every(Boolean)})()")
        screenshot('review-full-request-labels-'+str(width),True)
        route_to('sponsorships?view=engagement')
        assert js("document.querySelectorAll('#engagement-participation [data-count-type]').length")==5
        assert js("(()=>{const c=Chart.getChart(document.getElementById('support-chart-engagement-participation'));const actual=new Set(c.data.datasets[0].backgroundColor.map(v=>v.toLowerCase()));return [...document.querySelectorAll('#engagement-participation [data-count-type] span')].every(n=>actual.has(n.style.backgroundColor.startsWith('#')?n.style.backgroundColor:n.getAttribute('style').split(':')[1]))})()")
        assert js("[...document.querySelectorAll('#canvas-sponsorships .mini-kpi small')].every(n=>!n.innerText.endsWith('.'))")
        screenshot('review-participation-legend-'+str(width),True)
        route_to('sponsorships?view=engagement&participation_type=planned')
        assert js("[...document.querySelectorAll('[data-count-type]')].map(n=>n.dataset.countType)")==['planned']
    viewport(1440);route_to('home')
    assert 'School of Education' in js("document.querySelector('.portal-about').innerText")
    assert js("document.querySelector('.portal-about a').getAttribute('href')")=='https://www.slu.edu/education/institutes/office-of-school-and-community-partnerships/'
    route_to('about')
    assert 'sponsored public charter school networks' in js("document.getElementById('glossary').innerText")
    route_to('explore/grades')
    assert js("[...document.querySelector('#reportFilters [name=group]').options].some(o=>o.value==='specialprograms::Gifted'&&!o.disabled)")
    route_to('learning')
    assert js("(()=>{const actual=new Set([...document.querySelector('[name=group]').options].map(o=>o.value));return Analytics.cache.get('learning').grades.filter(r=>r.level==='Charter').every(r=>actual.has(Dashboard.groupKey(r)))})()")
    total=js("""(()=>{const cases=[];for(const level of ['schools','school-buildings']){const state={...Analytics.state.learning,level,school:'all'},grades=Dashboard.options('learning','grade',state).map(o=>o.value).filter(v=>v!=='all'),groups=Dashboard.options('learning','group',state).map(o=>o.value);if(!Analytics.cache.get('learning').grades.filter(r=>r.level===(level==='schools'?'Charter':'Building')).every(r=>groups.includes(Dashboard.groupKey(r))))throw Error('Missing source group '+level);for(const grade of grades)for(const measure of ['reading','math','science','social-studies'])for(const group of groups)cases.push({level,grade,measure,group});}window.feedbackCases=cases;return cases.length})()""")
    for start in range(0,total,12):
        result=js("""(async()=>{const subjects={reading:'Eng. Language Arts',math:'Mathematics',science:'Science','social-studies':'Social Studies'};for(const s of window.feedbackCases.slice(START,START+12)){await Analytics.mount('learning',new URLSearchParams(s));if(Analytics.state.learning.grade!==s.grade||Analytics.state.learning.group!==s.group||document.querySelector('#canvas-learning [name=grade]').value!==s.grade||document.querySelector('#canvas-learning [name=group]').value!==s.group||document.querySelector('#canvas-learning [name=measure]').value!==s.measure)throw Error('Lost selection '+JSON.stringify(s));const m=Analytics.models.get('reading');for(const row of m.datasets[0].meta){const source=Analytics.cache.get('learning').grades.find(r=>r.lea===row.lea&&r.building===row.building&&r.grade===s.grade&&r.subject===subjects[s.measure]&&Dashboard.matchesGroup(r,s.group));if((row.value??null)!==(source?.school_pct??null)||(row.state??null)!==(source?.state_pct??null)||(row.n??null)!==(source?.school_numerator??null)||(row.N??null)!==(source?.school_denominator??null))throw Error('Population mismatch '+JSON.stringify(s));}const p=Analytics.models.get('performance');p.datasets.forEach((d,index)=>d.data.forEach((v,i)=>{const r=d.meta[i];if(v!==null&&Math.abs(v-100*r[['BELOW_BASIC','BASIC','PROFICIENT','ADVANCED'][index]]/r.REPORTABLE)>1e-9)throw Error('Distribution denominator mismatch')}));}return true})()""".replace('START',str(start)))
        assert result
    evidence={'passed':True,'filter_combinations':total,'bridge_full_label':'4,150','visible_100_percent_labels':len(hundreds),'organization_labels':'complete and aligned','legend':'five colors, filtered to displayed types','source_populations':'matched exact school/building/grade/subject/group; no all-grade substitution'}
    evidence_path = Path(__file__).resolve().parent/'qa/stakeholder-20261213/new-browser-evidence.json'
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(json.dumps(evidence,indent=2))
    print('Complete feedback filter matrix passed: '+str(total)+' combinations; rendered 4,150 and 100% labels; full organization labels and accurate legend.',flush=True)
