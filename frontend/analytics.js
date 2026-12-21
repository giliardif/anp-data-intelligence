(function(root){
'use strict';
const DAY=86400000;
const date=n=>new Date(n+'T00:00:00Z');
const iso=d=>d.toISOString().slice(0,10);
const mean=rows=>rows.length?rows.reduce((sum,r)=>sum+r.price,0)/rows.length:null;
function monday(day){const d=date(day);d.setUTCDate(d.getUTCDate()-(d.getUTCDay()+6)%7);return iso(d);}
function metadata(demo){return {produtos:demo.products, data_inicio:demo.rows.reduce((m,r)=>r[0]<m?r[0]:m,demo.rows[0]?.[0]||''), data_fim:demo.rows.reduce((m,r)=>r[0]>m?r[0]:m,''), municipios:[...new Map(demo.rows.map(r=>[r[1]+"|"+r[3],{nome:r[3],estado:r[1]}])).values()], bandeiras:[...new Set(demo.rows.map(r=>r[7]).filter(Boolean))].sort(), localidades:[...new Map(demo.rows.map(r=>[r[1],{estado:r[1],regiao:r[2]}])).values()]};}
function aggregate(demo,filter,page=1,pageSize=20){
 if(!filter.start||!filter.end||filter.start>filter.end)throw new Error('Informe um período válido.');
 const product=demo.products[filter.productIndex];
 const rows=demo.rows.map((r,i)=>({date:r[0],uf:r[1],region:r[2],city:r[3],product:demo.products[r[4]].nome,station:r[5],price:r[6],brand:r[7],unit:demo.products[r[4]].unidade,index:i}));
 const all=rows.filter(r=>r.product===product.nome&&r.unit===product.unidade&&(!filter.brand||r.brand===filter.brand));
 const scope=all.filter(r=>(!filter.state||r.uf===filter.state)&&(!filter.region||r.region===filter.region)&&(!filter.city||r.city===filter.city));
 const current=scope.filter(r=>r.date>=filter.start&&r.date<=filter.end);
 const length=(date(filter.end)-date(filter.start))/DAY+1;
 const prevStart=iso(new Date(date(filter.start)-length*DAY));
 const prev=scope.filter(r=>r.date>=prevStart&&r.date<filter.start);
 const avg=mean(current),prior=mean(prev);
 const byWeek=new Map(),byState=new Map();
 for(const row of current){const week=monday(row.date);if(!byWeek.has(week))byWeek.set(week,[]);byWeek.get(week).push(row);if(!byState.has(row.uf))byState.set(row.uf,[]);byState.get(row.uf).push(row);}
 return {produto:product.nome,unidade:product.unidade,data_inicio:filter.start,data_fim:filter.end,
 summary:{mean:avg,min:current.length?Math.min(...current.map(r=>r.price)):null,max:current.length?Math.max(...current.map(r=>r.price)):null,count:current.length,stations:new Set(current.map(r=>r.station)).size,variation:avg!==null&&prior>0?(avg/prior-1)*100:null,national:mean(all.filter(r=>r.date>=filter.start&&r.date<=filter.end))},
 series:[...byWeek].sort(([a],[b])=>a.localeCompare(b)).map(([d,rs])=>({date:d,value:mean(rs)})),
 states:[...byState].sort(([a],[b])=>a.localeCompare(b)).map(([uf,rs])=>({uf,mean:mean(rs),count:rs.length,stations:new Set(rs.map(r=>r.station)).size})),
 records:current.sort((a,b)=>b.date.localeCompare(a.date)||a.index-b.index).slice((page-1)*pageSize,page*pageSize),page,page_size:pageSize};
}
function csv(records){const cell=value=>{let s=String(value??'');if(/^[\s]*[=+\-@]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};return '\uFEFF'+[['Data','UF','Município','Produto','Bandeira','Preço','Unidade'],...records.map(r=>[r.date,r.uf,r.city,r.product,r.brand,r.price,r.unit])].map(row=>row.map(cell).join(';')).join('\r\n');}
const api={aggregate,metadata,monday,csv};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.ANPAnalytics=Object.freeze(api);
})(typeof window!=='undefined'?window:globalThis);

