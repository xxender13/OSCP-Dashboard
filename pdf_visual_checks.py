"""Rendered-PDF checks: canvas glyph geometry plus independent PDF raster pixels."""
import base64
import json
import math
from pathlib import Path
import pymupdf


def install_print_probe(js):
    """Run after application listeners, at the actual Chrome beforeprint event."""
    js(r"""(()=>{
      if(window.oscpPdfProbeInstalled)return;
      window.oscpPdfProbeInstalled=true;
      addEventListener('beforeprint',()=>{
        if(document.body.dataset.printCanvas!=='learning')return;
        const c=Analytics.chartMap.get('reading');
        if(!c)return;
        const ticks=c.scales.y.getLabelItems();
        const wanted=new Set(ticks.flatMap(t=>Array.isArray(t.label)?t.label:[t.label]));
        const glyphs=[],ctx=c.ctx,original=ctx.fillText;
        ctx.fillText=function(text,x,y,...rest){
          if(wanted.has(String(text))){
            const z=this.getTransform(),m=this.measureText(text);
            const px=z.a*x+z.c*y+z.e,py=z.b*x+z.d*y+z.f;
            this.save();this.textBaseline='alphabetic';const alphabetic=this.measureText(text);this.restore();
            const baselineY=(py+z.d*(alphabetic.actualBoundingBoxAscent-m.actualBoundingBoxAscent))/c.currentDevicePixelRatio;
            const advanceLeft=(px-z.a*(this.textAlign==='right'?m.width:this.textAlign==='center'?m.width/2:0))/c.currentDevicePixelRatio;
            const template=document.createElement('canvas');template.width=700;template.height=70;
            const t=template.getContext('2d');t.font=this.font;t.fillStyle=this.fillStyle;t.textBaseline=this.textBaseline;t.textAlign=this.textAlign;
            const tx=this.textAlign==='right'?680:this.textAlign==='center'?350:20,ty=35;
            t.fillText(text,tx,ty);
            glyphs.push({text:String(text),baselineY,advanceLeft,fontSize:parseFloat(this.font),left:(px-z.a*m.actualBoundingBoxLeft)/c.currentDevicePixelRatio,
              right:(px+z.a*m.actualBoundingBoxRight)/c.currentDevicePixelRatio,
              top:(py-z.d*m.actualBoundingBoxAscent)/c.currentDevicePixelRatio,
              bottom:(py+z.d*m.actualBoundingBoxDescent)/c.currentDevicePixelRatio,
              template:template.toDataURL(),templateLeft:tx-m.actualBoundingBoxLeft,
              templateTop:ty-m.actualBoundingBoxAscent,scale:z.a/c.currentDevicePixelRatio});
          }
          return original.call(this,text,x,y,...rest);
        };
        try{c.draw()}finally{ctx.fillText=original}
        const strip=document.querySelector('#canvas-learning .kpi-strip');
        window.oscpPdfProbe={width:c.width,height:c.height,area:c.chartArea,labels:c.data.labels,
          kpiCount:strip.children.length,kpiColumns:getComputedStyle(strip).gridTemplateColumns.split(' ').length,
          rows:ticks.map((t,i)=>({label:t.label,y:t.options.translation[1],barY:c.getSortedVisibleDatasetMetas().reduce((sum,m)=>sum+m.data[i].y,0)/c.getSortedVisibleDatasetMetas().length})),glyphs};
      });
    })()""")


def validate_geometry(probe):
    """Reject missing/partial names, clipped glyphs, collisions and displaced bars."""
    rows=probe['rows'];glyphs=probe['glyphs']
    if 'kpiCount' in probe:
        assert probe['kpiColumns']==probe['kpiCount'], 'Print KPI columns do not fit the selected grade summary'
    assert len(rows)==len(probe['labels']), 'Print skipped school names'
    assert [' '.join(r['label']) if isinstance(r['label'],list) else r['label'] for r in rows]==probe['labels'], 'Print shortened/substituted school names'
    assert glyphs, 'No actual painted school labels recorded'
    for g in glyphs:
        assert 0<=g['left']<g['right']<=probe['width'], ('Clipped label',g['text'],g['left'],g['right'])
        assert 0<=g['top']<g['bottom']<=probe['height'], ('Vertically clipped label',g['text'])
        assert g['right']<probe['area']['left'], ('Label overlaps bar area',g['text'])
    prev_bottom=-math.inf
    for row in rows:
        assert row['barY'] is not None and abs(row['y']-row['barY'])<1, ('Label/bar misalignment',row)
        parts=row['label'] if isinstance(row['label'],list) else [row['label']]
        matches=[g for g in glyphs if g['text'] in parts and min(rows,key=lambda r:abs(r['y']-(g['top']+g['bottom'])/2)) is row]
        assert len(matches)>=len(parts), ('Missing painted name',row)
        top=min(g['top'] for g in matches);bottom=max(g['bottom'] for g in matches)
        assert top>prev_bottom, ('School labels overlap',row)
        prev_bottom=bottom


def pixel_ink(pix,x,y):
    x,y=int(x),int(y)
    if not(0<=x<pix.width and 0<=y<pix.height):return False
    return min(pix.pixel(x,y)[:3])<210


def validate_rendered_pdf(pdf,probe,out):
    """Compare isolated full-glyph stencils with the ACTUAL rasterized PDF page.

    Unlike PDF text extraction, this detects clipping by canvas, card or page.
    PDF font/origin coordinates map canvas glyphs into page coordinates. A two-raster-pixel tolerance allows font hinting at 216 DPI. A glyph's
    opaque interior must survive at that location in the 216-DPI page raster.
    """
    validate_geometry(probe)
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    doc=pymupdf.open(pdf);assert len(doc)==1
    page=doc[0];raster=page.get_pixmap(matrix=pymupdf.Matrix(3,3),alpha=False)
    raster.save(str(out.with_suffix('.png')))
    spans=[s for b in page.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans']]
    unique=[g for g in probe['glyphs'] if sum(other['text']==g['text'] for other in probe['glyphs'])==1]
    anchors=[(g,[span for span in spans if span['text']==g['text']]) for g in unique]
    anchors=[(g,matches[0]) for g,matches in anchors if len(matches)==1]
    assert anchors, 'No unambiguous rendered label coordinate anchor'
    anchor,anchor_span=max(anchors,key=lambda pair:pair[0]['right']-pair[0]['left'])
    sx=sy=anchor_span['size']/anchor['fontSize']
    rect=pymupdf.Rect(anchor_span['origin'][0]-anchor['advanceLeft']*sx,
                     anchor_span['origin'][1]-anchor['baselineY']*sy,0,0)
    rect.x1=rect.x0+probe['width']*sx;rect.y1=rect.y0+probe['height']*sy
    assert page.rect.contains(rect), ('Chart extends outside PDF page',rect)
    results=[]
    for g in probe['glyphs']:
        png=base64.b64decode(g['template'].split(',',1)[1]);template=pymupdf.Pixmap(png)
        samples=hits=0
        for y in range(max(0,math.floor(g['templateTop'])),min(template.height,math.ceil(g['templateTop']+g['bottom']-g['top'])+2)):
            for x in range(max(0,math.floor(g['templateLeft'])),min(template.width,math.ceil(g['templateLeft']+g['right']-g['left'])+2)):
                color=template.pixel(x,y)
                if len(color)<4 or color[3]<220:continue
                cx=g['left']+(x+.5-g['templateLeft'])*g['scale']
                cy=g['top']+(y+.5-g['templateTop'])*g['scale']
                rx=(rect.x0+cx*sx)*3;ry=(rect.y0+cy*sy)*3
                samples+=1
                hits+=any(pixel_ink(raster,rx+dx,ry+dy) for dx in (-2,-1,0,1,2) for dy in (-2,-1,0,1,2))
        assert samples>=5, ('No rendered glyph samples',g['text'])
        ratio=hits/samples
        assert ratio>=.97, ('PDF lost/clipped glyph pixels',g['text'],ratio)
        results.append({'text':g['text'],'opaque_glyph_samples':samples,'matching_pdf_pixels':hits,'ratio':ratio,
                        'canvas_bounds':[g['left'],g['top'],g['right'],g['bottom']]})
    result={'passed':True,'pdf':str(pdf),'page':1,'dpi':216,'label_count':len(probe['labels']),
            'full_names':probe['labels'],'label_and_bar_geometry':'passed','rendered_glyph_checks':results}
    out.with_suffix('.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result


def verify_raster_negative_control(pdf,probe,out):
    """White out part of the longest name; the raster assertion MUST fail."""
    doc=pymupdf.open(pdf);page=doc[0]
    spans=[s for b in page.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans']]
    anchor=probe['glyphs'][0];span=next(s for s in spans if s['text']==anchor['text'])
    sx=sy=span['size']/anchor['fontSize']
    rect=pymupdf.Rect(span['origin'][0]-anchor['advanceLeft']*sx,span['origin'][1]-anchor['baselineY']*sy,0,0)
    glyph=max(probe['glyphs'],key=lambda g:g['right']-g['left'])
    clipped=pymupdf.Rect(rect.x0+glyph['left']*sx-1,rect.y0+glyph['top']*sy-1,
                        rect.x0+(glyph['left']+(glyph['right']-glyph['left'])/3)*sx,rect.y0+glyph['bottom']*sy+1)
    page.draw_rect(clipped,color=(1,1,1),fill=(1,1,1),overlay=True)
    out=Path(out);bad=out.with_suffix('.pdf');doc.save(bad);doc.close()
    with pymupdf.open(bad) as check:
        assert glyph['text'] in check[0].get_text(), 'Negative control unexpectedly removed the source text'
    try:
        validate_rendered_pdf(bad,probe,out)
    except AssertionError as exc:
        assert 'PDF lost/clipped glyph pixels' in str(exc), str(exc)
        return {'passed':True,'expected_failure':str(exc),'negative_control_pdf':str(bad),'text_content_preserved':True}
    raise AssertionError('Raster test accepted a deliberately clipped school name')
