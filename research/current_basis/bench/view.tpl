<!doctype html><html lang="ru"><meta charset="UTF-8"><meta name=viewport content="width=device-width,initial-scale=1"><title>MIC · Два инвертора</title>
<style>
*{box-sizing:border-box}body{background:#0e1826;color:#edf6fd;max-width:1040px;margin:auto;font:16px/1.45 system-ui;padding:18px}header{color:#66e5cb;font-weight:bold;font-size:13px;letter-spacing:2px}h1{font-size:clamp(24px,4vw,38px);line-height:1.1;margin:16px 0 8px}p,small,label{color:#b5c8de}p{margin:8px 0 16px}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(184px,1fr));gap:12px;margin:18px 0}select,button{border:1px solid #3d5770;background:#1b3047;border-radius:8px;font:inherit;color:white;padding:9px;display:block;width:100%;margin-top:4px}select:disabled{opacity:.45}label{font-size:14px}article{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}aside,figure{border:1px solid #293d54;background:#132337;border-radius:11px;padding:12px;margin:0}strong{display:block;color:#66e5cb;font-size:23px}figure{margin-top:13px}canvas{width:100%;height:252px;touch-action:pan-y}button{cursor:pointer;width:auto;background:#66e5cb;color:#102535;font-weight:bold}output{font:14px monospace;color:#fec782}b{color:#fec782}details{margin:18px 0}summary{cursor:pointer} @media(max-width:650px){section,article{grid-template-columns:1fr 1fr}select{min-width:0;font-size:13px;padding:8px 3px}label{min-width:0}body{padding:12px}small{font-size:12px}strong{font-size:20px}}
</style>
<header>MIC &nbsp; / &nbsp; ЧИСЛЕННЫЙ СТЕНД</header><h1>Один двигатель, два инвертора</h1>
<p>208 расчётов пуска за 160 мс. Сравните токи и доступность измерений при одинаковом задании напряжения. Вариант с одним мостом дан для ориентира.</p>
<section id="panel"></section>
<article id="kpi"></article>
<figure><label>Отображаемая величина<select id="metric"><option value="3">Фазные токи U, V, W · А</option><option value="6">Нулевая последовательность · мА</option><option value="1">Скорость · об/мин</option><option value="2">Момент · Н·м</option><option value="7">Потери в меди статора · Дж</option><option value="8">Изменения состояний плеч</option></select></label>
<canvas id="plot"></canvas><output id="cursor"></output></figure><p id="report"></p>
<button id="save">Скачать ряд CSV</button>
<details open><summary>Как читать результаты</summary><p>Пик — наибольший модуль отсчёта среди трёх обмоток в конце такта. RMS вычислен по интегралу потерь всех трёх обмоток за 160 мс с учётом температуры и нулевой последовательности. Это токи обмоток. Сравнивать их напрямую с паспортным линейным током 1,24 А в треугольнике нельзя. Отметка 1,35 А из прежнего опыта с другим регулятором здесь не применяется.</p><p>В 80 мс появляется смещение первого канала тока U на 16 мА и прикладывается выбранная нагрузка. Для сравнения двух каналов нужны 12 пар отсчётов по каждой фазе за 10 мс. Порог разности средних по U равен 8 мА. Отказ от оценки учитывается отдельно. В одиночном варианте второй канал отсутствует.</p>
<p>Условная шина 60 В, шаг команд 50 мкс. Задание 18 В при 5 Гц и 4 В при 0,5 Гц. Нелинейность и гармоники заданы искусственно. Переключения подсчитаны по плечам. Графики прорежены до 0,8 мс, показатели рассчитаны до прореживания. Результаты хранятся в файле. Связи с оборудованием нет.</p></details>
<script>
const runs=__DATA__,el=id=>document.getElementById(id),meta=[
['mode','Алгоритм',[['window','Два · окна АЦП'],['low','Два · нижние'],['balance','Два · баланс'],['single','Один мост']]],
['frequency','Задание',[['5','5 Гц'],['0.5','0,5 Гц']]],
['bus','Звено DC',[['shared','Общее'],['floating','Раздельные']]],
['skew','Запаздывание B',[['0','0 мкс'],['2','2 мкс']]],
['temp','Статор',[['20','20 °C'],['80','80 °C']]],
['load','Нагрузка',[['0.015','0,015 Н·м'],['0','Холостой ход']]],
['nonlin','Магнитная модель',[['1','Нелинейная'],['0','Линейная']]]]
el('panel').innerHTML=meta.map(([k,t,a])=>'<label>'+t+'<select id="'+k+'">'+a.map(([v,n])=>'<option value="'+v+'">'+n+'</option>').join('')+'</select></label>').join('')
let run,idx=199
const cv=el('plot'),fmt=(v,d=3)=>v.toLocaleString('ru',{maximumFractionDigits:d})
function update(){
 let single=el('mode').value==='single'
 for(let k of ['skew','bus'])el(k).disabled=single
 run=runs.find(r=>meta.every(([k])=>el(k).disabled||r[k]==el(k).value))
 el('kpi').innerHTML=[['Пик обмотки, А',fmt(run.peak)],['RMS обмоток, А',fmt(run.winding_rms_pooled_a)],['RMS i₀, мА',fmt(run.rms0*1000)],['Окна АЦП',single?'—':run.valid+'/16']].map(([a,b])=>'<aside><small>'+a+'</small><strong>'+b+'</strong></aside>').join('')
 el('report').innerHTML='Скорость '+fmt(run.rpm,2)+' об/мин. <b>'+run.sw+'</b> изменений состояний плеч. Потери в меди статора составили '+fmt(run.cu_J,5)+' Дж. '+(single?'': 'Ложных тревог — '+run.false+', пропусков в пригодных окнах — '+run.miss+', окон без оценки — '+(16-run.valid)+'.')
 draw()
}
function draw(){
 const c=cv.getContext('2d'),W=cv.clientWidth,H=cv.clientHeight,D=devicePixelRatio
 cv.width=W*D;cv.height=H*D;c.scale(D,D)
 const m=+el('metric').value,a=m===3?[3,4,5]:[m],tr=run.trace,sc=m===6?1000:1,x=i=>58+(W-72)*i/199
 let arr=tr.flatMap(r=>a.map(k=>r[k]*sc)),hi=Math.max(0,...arr),lo=Math.min(0,...arr)
 if(hi==lo){hi=1;lo=-1}
 let y=v=>16+(hi-v)*209/(hi-lo)
 c.font='11px system-ui';c.fillStyle='#afc7dd';c.strokeStyle='#314660'
 for(let i=0;i<=4;i++){let v=lo+(hi-lo)*i/4;c.fillText(fmt(v,4),0,y(v)+3);c.beginPath();c.moveTo(58,y(v));c.lineTo(W-12,y(v));c.stroke()}
 for(let i of [0,49,99,149,199])c.fillText(fmt(tr[i][0]),x(i)-10,244)
 c.fillText('мс',12,244)
 c.strokeStyle='#f8c377';c.setLineDash([3,4]);c.beginPath();c.moveTo(x(99),16);c.lineTo(x(99),225);c.stroke();c.setLineDash([])
 a.forEach((k,j)=>{c.strokeStyle=['#66e5cb','#fec782','#91a7ff'][j];c.beginPath();tr.forEach((r,i)=>c.lineTo(x(i),y(r[k]*sc)));c.lineWidth=1.6;c.stroke()})
 c.strokeStyle='#effaff88';c.beginPath();c.moveTo(x(idx),16);c.lineTo(x(idx),225);c.stroke()
 el('cursor').textContent=fmt(tr[idx][0])+' мс  ·  '+a.map((k,i)=>(a.length>1?'UVW'[i]+' ':'')+fmt(tr[idx][k]*sc,5)).join('  /  ')
}
cv.onpointermove=e=>{idx=Math.max(0,Math.min(199,Math.round((e.clientX-cv.getBoundingClientRect().left-58)*199/(cv.clientWidth-72))));draw()}
el('save').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['ms,rpm,torque_Nm,U_A,V_A,W_A,i0_A,cu_J,changes\n'+run.trace.map(r=>r.join(',')).join('\n')],{type:'text/csv'}));a.download='MIC_'+meta.map(([k])=>run[k]).join('_')+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
document.onchange=update;window.onresize=draw;update()
</script></html>
