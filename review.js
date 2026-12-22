const $ = id => document.getElementById(id);
const num = x => x.toLocaleString("en-US");
const {audit:a,rows,stock,styles,channels}=RETAIL;
const colors=['#006e68','#5084b7','#e5a05a'];
const e=a.exceptions;
const totals=[['Net sales','¥'+num(a.sales_cny),'31 reporting days'],['Accepted rows',num(a.accepted),'From '+num(a.received)+' input rows'],['Units on hand',num(a.units_on_hand),num(a.inbound)+' units still inbound'],['Under 7 days of cover',a.below_7_days+' / '+stock.length,'Review replenishment needs']];
$('stats').innerHTML=totals.map(([title,v,detail])=>'<div class="stat"><span>'+title+'</span><strong>'+v+'</strong><small>'+detail+'</small></div>').join('');
$('diff').textContent='Daily & weekly gap  ¥'+num(Math.abs(a.daily_difference)+Math.abs(a.weekly_difference));
let n=a.received;
$('steps').innerHTML=[['Input',0],['Exact duplicates',e.duplicates],['Replaced revisions',e.superseded],['Rejected values / keys',e.unknown_channel+e.unknown_style+e.invalid_values],['Ready for reporting',0]].map(([label,count])=>{
 n-=count;return '<tr><td>'+label+'</td><td>'+(count?'−'+count:'—')+'</td><td><b>'+num(n)+'</b></td></tr>'
}).join('');
$('legend').innerHTML=channels.map((c,i)=>'<span><i style="background:'+colors[i]+'"></i>'+c+'</span>').join('');
const weeks=Array.from({length:4},(_,w)=>channels.map(c=>rows.reduce((sum,[date,ch,,,amt])=>{
 const day=Number(date.slice(-2));return sum+(c===ch&&day>=4+w*7&&day<11+w*7?amt:0);
},0)));
$('weeks').innerHTML=weeks.map((values,i)=>{
 const total=values.reduce((x,y)=>x+y,0);
 return '<div style="display:flex;align-items:center;gap:11px;padding:13px 0"><b style="font-size:13px">W'+(19+i)+'</b><div style="flex:1;display:flex;height:22px">'+values.map((amt,j)=>'<span title="'+channels[j]+' ¥'+num(amt)+'" style="background:'+colors[j]+';width:'+amt/34000+'%"></span>').join('')+'</div><b style="font-size:13px">¥'+num(total)+'</b></div>'
}).join('');
function draw(){
 const mode=$('state').value;
 $('inventory').innerHTML=stock.slice().sort((r,s)=>r[6]-s[6]).filter(r=>mode==='all'||(r[6]<7)===(mode==='low')).map(([id,s,w,h,t,u,days])=>'<tr><td><b>'+id+'</b></td><td>'+styles[id][0]+'</td>'+[s,w,h,t,u].map(q=>'<td>'+num(q)+'</td>').join('')+'<td><span class="tag '+(days<7?'warn':'')+'">'+days.toFixed(2)+'</span></td></tr>').join('');
}
$('state').addEventListener('change',draw);draw();
