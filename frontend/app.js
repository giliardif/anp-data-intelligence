'use strict';
(() => {
const $=id=>document.getElementById(id);
const mobileLayout=window.matchMedia('(max-width:650px)');
if(mobileLayout.matches)$('filter-details').open=false;
mobileLayout.addEventListener('change',event=>{if(!event.matches)$('filter-details').open=true;});
const navigationMobile=window.matchMedia('(max-width:950px)');
let desktopMenuCollapsed=false;
function setMenu(collapsed){
 $('workspace-layout').classList.toggle('nav-collapsed',collapsed);
 $('nav-toggle').setAttribute('aria-expanded',String(!collapsed));
 $('nav-toggle').setAttribute('aria-label',collapsed?'Abrir menu de páginas':'Recolher menu de páginas');
 $('nav-toggle').querySelector('.nav-toggle-label').textContent=navigationMobile.matches?'Menu':collapsed?'Abrir menu':'Recolher menu';
}
setMenu(navigationMobile.matches);
$('nav-toggle').onclick=()=>{const collapsed=!$('workspace-layout').classList.contains('nav-collapsed');if(!navigationMobile.matches)desktopMenuCollapsed=collapsed;setMenu(collapsed);};
navigationMobile.addEventListener('change',()=>{const restoreFocus=$('report-navigation').contains(document.activeElement);setMenu(navigationMobile.matches||desktopMenuCollapsed);if(restoreFocus)$('nav-toggle').focus();});
$('report-navigation').addEventListener('keydown',event=>{if(event.key==='Escape'&&navigationMobile.matches){setMenu(true);$('nav-toggle').focus();}});
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>n==null?'—':n.toLocaleString('pt-BR',{style:'currency',currency:'BRL',minimumFractionDigits:2,maximumFractionDigits:2});
const number=n=>Number(n||0).toLocaleString('pt-BR');
const shortDate=d=>new Date(d+'T12:00:00Z').toLocaleDateString('pt-BR',{day:'2-digit',month:'short',timeZone:'UTC'});
const fullDate=d=>new Date(d+'T12:00:00Z').toLocaleDateString('pt-BR',{timeZone:'UTC'});
const base=(window.ANP_CONFIG?.apiBase||'').replace(/\/$/,'');
const real=Boolean(base);
const views={overview:['Visão geral','Explore preços, diferenças regionais e tendências.'],prices:['Preços','Consulte os preços e compare os estados da seleção.'],regional:['Análise regional','Compare estados no mesmo contexto de produto e período.'],history:['Histórico','Acompanhe as médias semanais e compare períodos equivalentes.'],data:['Dados detalhados','Consulte as observações que compõem a sua análise.'],architecture:['Arquitetura do pipeline','Conheça a arquitetura e as escolhas técnicas deste projeto.']};
let demo,meta,mapData,current,requestId=0,controller,page=1,active='overview',ready=false;
const regionNames={NE:'Nordeste',N:'Norte',SE:'Sudeste',S:'Sul',CO:'Centro-Oeste'};
const unitLabel=u=>({'R$/litro':'R$/L','R$/L':'R$/L','R$/m3':'R$/m³','R$/13kg':'R$/13 kg'}[u]||u||'Unidade não informada');
const getFilter=()=>({city:$('city').value?JSON.parse($('city').value).nome:'',brand:$('brand').value,productIndex:Number($('product').value),region:$('region').value,state:$('state').value,start:$('start').value,end:$('end').value});
const nameUF=uf=>mapData?.find(s=>s.uf===uf)?.name||uf;
async function json(url,signal){const r=await fetch(url,{signal,headers:{Accept:'application/json'}});if(!r.ok){if(r.status===422){const error=await r.json();throw new Error(typeof error.detail==='string'?error.detail:'Confira os filtros informados.');}throw new Error(`Não foi possível consultar os dados (HTTP ${r.status}).`);}return r.json();}
function setOptions(){
 $('product').innerHTML=meta.produtos.map((p,i)=>`<option value="${i}">${esc(p.nome)} · ${esc(unitLabel(p.unidade))}</option>`).join('');
 const preferred=meta.produtos.findIndex(p=>/gasolina.*comum/i.test(p.nome));if(preferred>=0)$('product').value=preferred;
 const regions=[...new Set(meta.localidades.map(l=>l.regiao).filter(Boolean))].sort();
 $('region').innerHTML='<option value="">Brasil</option>'+regions.map(r=>`<option value="${esc(r)}">${esc(regionNames[r]||r)}</option>`).join('');
 $('brand').innerHTML='<option value="">Todas</option>'+(meta.bandeiras||[]).map(b=>`<option value="${esc(b)}">${esc(b)}</option>`).join('');
 updateStates();updateCities();resetPeriod();
}
function updateStates(){const previous=$('state').value;const list=meta.localidades.filter(l=>!$('region').value||l.regiao===$('region').value).sort((a,b)=>a.estado.localeCompare(b.estado));$('state').innerHTML='<option value="">Todos</option>'+list.map(l=>`<option value="${esc(l.estado)}">${esc(l.estado)} · ${esc(nameUF(l.estado))}</option>`).join('');if(list.some(l=>l.estado===previous))$('state').value=previous;}
function updateCities(){
 const previous=$('city').value;
 const allowed=new Set(meta.localidades.filter(l=>!$('region').value||l.regiao===$('region').value).map(l=>l.estado));
 const cities=(meta.municipios||[]).filter(c=>allowed.has(c.estado)&&(!$('state').value||c.estado===$('state').value)).sort((a,b)=>a.nome.localeCompare(b.nome,'pt-BR')||a.estado.localeCompare(b.estado));
 $('city').innerHTML='<option value="">Todos</option>'+cities.map(c=>`<option value="${esc(JSON.stringify(c))}">${esc(c.nome)} (${esc(c.estado)})</option>`).join('');
 if([...$('city').options].some(o=>o.value===previous))$('city').value=previous;
 $('city').disabled=!cities.length;
}
function renderSelection(){
 const f=getFilter(),prod=meta.produtos[f.productIndex];if(!prod)return;
 const area=f.city?`${f.city} · ${f.state}`:f.state?nameUF(f.state):regionNames[f.region]||f.region||'Brasil';
 $('selection-context').textContent=`${prod.nome} | ${area} | ${fullDate(f.start)} a ${fullDate(f.end)}`;
 $('filter-product').textContent=prod.nome;$('filter-unit').textContent='Unidade: '+unitLabel(prod.unidade);
}
function resetPeriod(){if(!meta.data_fim)return;const last=new Date(meta.data_fim+'T12:00:00Z');last.setUTCDate(last.getUTCDate()-27);$('start').value=last.toISOString().slice(0,10);$('end').value=meta.data_fim;}
async function refresh(resetPage=true){
 if(!ready)return;if(resetPage)page=1;
 renderSelection();
 const f=getFilter(),id=++requestId;controller?.abort();controller=new AbortController();
 $('analytics').setAttribute('aria-busy','true');$('export').disabled=true;$('notice').className='notice';$('notice').textContent='Atualizando a análise…';
 try{
  if(!f.start||!f.end||f.start>f.end)throw new Error('Informe datas válidas. A data inicial deve ser anterior ou igual à final.');
  let response;
  if(real){const prod=meta.produtos[f.productIndex];const params=new URLSearchParams({produto:prod.nome,data_inicio:f.start,data_fim:f.end,page:String(page),page_size:'20'});if(prod.unidade!=null)params.set('unidade',prod.unidade);if(f.state)params.set('estado',f.state);if(f.region)params.set('regiao',f.region);if(f.city)params.set('municipio',f.city);if(f.brand)params.set('bandeira',f.brand);response=await json(`${base}/dashboard?${params}`,controller.signal);}
  else response=ANPAnalytics.aggregate(demo,f,page);
  if(id!==requestId)return;current=response;render();
 }catch(error){if(error.name==='AbortError'||id!==requestId)return;current=null;clearVisuals();$('notice').className='notice error';$('notice').textContent=error.message+(real?' Verifique a disponibilidade da API.':'');}
 finally{if(id===requestId)$('analytics').setAttribute('aria-busy','false');}
}
function clearVisuals(){['kpi-mean','kpi-min','kpi-max','kpi-stations','kpi-change'].forEach(id=>$(id).textContent='—');$('comparison-label').textContent='';$('national').textContent='Brasil: —';$('insight-main').textContent='Não há análise disponível.';$('insight-body').textContent='Ajuste os filtros ou tente novamente.';$('state-bars').replaceChildren();$('line-chart').innerHTML='<div class="empty">Sem dados para exibir.</div>';$('records').replaceChildren();$('table-count').textContent='Sem dados';$('previous').disabled=true;$('next').disabled=true;renderMap([]);}
function render(){
 const s=current.summary,f=getFilter(),context=`${current.produto} · ${unitLabel(current.unidade)}`;
 document.querySelectorAll('.context-label').forEach(el=>el.textContent=context);
 $('kpi-mean').textContent=money(s.mean);$('kpi-min').textContent=money(s.min);$('kpi-max').textContent=money(s.max);$('kpi-stations').textContent=number(s.stations);
 const change=$('kpi-change');change.className=s.variation>0?'up':s.variation<0?'down':'';
 change.textContent=s.variation==null?'Sem comparação':`${s.variation>0?'↑':s.variation<0?'↓':'='} ${Math.abs(s.variation).toLocaleString('pt-BR',{maximumFractionDigits:1})}%`;
 $('comparison-label').textContent=s.variation==null?'histórico anterior insuficiente':'vs. período anterior';
 $('national').textContent=`Brasil: ${money(s.national)}`;
 const prefix=real?'Base consultada pela API':'Dados simulados para demonstração';
 $('notice').textContent=s.count?`${prefix} · ${number(s.count)} observações · ${context} · ${fullDate(f.start)} a ${fullDate(f.end)}`:'Nenhuma observação encontrada. Experimente ampliar o período ou limpar os filtros.';
 $('notice').className='notice';
 lineChart(current.series);renderMap(current.states);renderBars();renderInsight();renderTable();
 $('export').disabled=!current.records.length;
 $('source-note').textContent=real?'Fonte: base de preços consultada pela API do projeto':'Demonstração do projeto · dados sintéticos, sem consulta à ANP';
}
function lineChart(points){
 if(!points.length){$('line-chart').innerHTML='<div class="empty">Nenhuma observação neste período.</div>';return;}
 const width=620,height=230,left=48,right=28,top=28,bottom=42;
 const values=points.map(p=>p.value),low=Math.min(...values),high=Math.max(...values),padding=Math.max((high-low)*.3,.04);
 const min=Math.floor((low-padding)*20)/20,max=Math.ceil((high+padding)*20)/20,innerW=width-left-right,innerH=height-top-bottom;
 const x=i=>left+(points.length===1?innerW/2:i*innerW/(points.length-1)),y=v=>top+(max-v)/(max-min)*innerH;
 const path=points.map((p,i)=>`${i?'L':'M'}${x(i)},${y(p.value)}`).join(' ');
 const ticks=Array.from({length:4},(_,i)=>min+(max-min)*i/3);
 const grid=ticks.map(v=>`<line class="grid" x1="${left}" x2="${width-right}" y1="${y(v)}" y2="${y(v)}"/><text x="${left-10}" y="${y(v)+4}" text-anchor="end">${v.toFixed(2).replace('.',',')}</text>`).join('');
 const every=Math.max(1,Math.ceil(points.length/5));
 const labels=points.map((p,i)=>i%every===0||i===points.length-1?`<text x="${x(i)}" y="${height-15}" text-anchor="middle">${esc(shortDate(p.date))}</text>`:'').join('');
 const ref=current?.summary.mean;
 $('line-chart').innerHTML=`<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Evolução semanal do preço médio em ${esc(unitLabel(current.unidade))}"><title>${esc(points.map(p=>`${shortDate(p.date)}: ${money(p.value)}`).join('; '))}</title><defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#00539b" stop-opacity=".03"/><stop offset="1" stop-color="#00539b" stop-opacity="0"/></linearGradient></defs>${grid}<path d="${path} L${x(points.length-1)},${height-bottom} L${x(0)},${height-bottom}Z" fill="url(#area)"/>${ref!=null?`<line class="reference" x1="${left}" x2="${width-right}" y1="${y(ref)}" y2="${y(ref)}"/>`:''}<path class="curve" d="${path}"/>${points.map((p,i)=>`<circle class="dot" cx="${x(i)}" cy="${y(p.value)}" r="4"><title>${esc(shortDate(p.date))}: ${money(p.value)}</title></circle>${(i%every===0||i===points.length-1)?`<text class="value" x="${x(i)}" y="${y(p.value)-12}" text-anchor="middle">${p.value.toFixed(2).replace('.',',')}</text>`:''}`).join('')}${labels}</svg>`;
}
function renderMap(states){
 if(!mapData)return;
 const vals=states.map(s=>s.mean),lo=vals.length?Math.min(...vals):null,hi=vals.length?Math.max(...vals):null;
 $('map-low').textContent=money(lo);$('map-high').textContent=money(hi);
 const byUF=new Map(states.map(s=>[s.uf,s]));
 $('map').innerHTML=`<svg viewBox="0 0 540 520" role="group" aria-label="Mapa de preços por estado">${mapData.map(feature=>{const s=byUF.get(feature.uf);const t=s?(hi === lo ? .5 :(s.mean-lo)/(hi-lo)):0;const fill=s?`rgb(${Math.round(217-217*t)},${Math.round(237-114*t)},${Math.round(221-154*t)})`:'#e8eeeb';return `<path class="map-state ${$('state').value===feature.uf?'selected':''}" data-uf="${feature.uf}" tabindex="0" role="button" aria-pressed="${$('state').value===feature.uf}" aria-label="${esc(feature.name)}: ${s?money(s.mean):'sem dados na seleção'}. Filtrar estado." d="${feature.d}" fill="${fill}"><title>${esc(feature.name)} · ${s?money(s.mean):'Sem dados'}</title></path>`;}).join('')}</svg>`;
 $('map-caption').textContent=$('state').value?`${nameUF($('state').value)} selecionado. Use “Todos os estados” para remover o filtro.`:'Selecione um estado no mapa para filtrar.';
 $('map').querySelectorAll('[data-uf]').forEach(path=>{const select=()=>{const uf=path.dataset.uf;$('region').value='';$('city').value='';updateStates();$('state').value=$('state').value===uf?'':uf;updateCities();refresh();};path.addEventListener('click',select);path.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select();}});});
}
function renderBars(){
 const states=[...current.states].sort((a,b)=>b.mean-a.mean);
 if(!states.length){$('state-bars').innerHTML='<div class="empty">Sem dados para comparar.</div>';return;}
 const featured=['PE','PB','RN','SP'].map(uf=>states.find(s=>s.uf===uf)).filter(Boolean);
 const list=active==='regional'?states:active==='prices'?states.slice(0,10):featured.length>=2?featured:states.slice(0,4),max=Math.max(...states.map(s=>s.mean),current.summary.national||0)*1.08;
 $('ranking-note').textContent=active==='regional'?'Estados da seleção · do maior ao menor preço':active==='prices'?'Até 10 maiores médias da seleção':'Estados em destaque · médias do período';
 $('state-bars').innerHTML=list.map(s=>`<button class="bar-row ${$('state').value===s.uf?'selected':''}" data-state="${s.uf}" aria-label="Filtrar ${esc(nameUF(s.uf))}, ${money(s.mean)}"><span>${esc(nameUF(s.uf))}</span><span class="bar-track">${current.summary.national!=null?`<span class="bar-national" style="left:${current.summary.national/max*100}%" aria-hidden="true"></span>`:''}<span class="bar-fill" style="display:block;width:${s.mean/max*100}%"></span></span><strong>${money(s.mean)}</strong></button>`).join('');
 $('state-bars').querySelectorAll('[data-state]').forEach(b=>b.onclick=()=>{$('state').value=b.dataset.state;updateCities();refresh();});
}
function renderInsight(){
 const s=current.summary;
 if(!s.count){$('insight-main').textContent='Ainda não há dados nesta seleção.';$('insight-body').textContent='Amplie o período ou remova os filtros de região e estado.';return;}
 if($('state').value&&s.national>0){const delta=(s.mean/s.national-1)*100;const equal=Math.abs(delta)<.05;$('insight-main').textContent=equal?`${nameUF($('state').value)} acompanha a média nacional.`:`${nameUF($('state').value)} está ${Math.abs(delta).toLocaleString('pt-BR',{maximumFractionDigits:1})}% ${delta>=0?'acima':'abaixo'} da média nacional.`;}
 else{const sorted=[...current.states].sort((a,b)=>a.mean-b.mean);const low=sorted[0],high=sorted.at(-1);$('insight-main').textContent=sorted.length>1?`${nameUF(low.uf)} tem a menor média entre os estados da seleção.`:`A média na seleção é ${money(s.mean)}.`;}
 $('insight-body').textContent=`${current.produto}: ${number(s.count)} observações em ${number(s.stations)} postos distintos. A comparação usa o mesmo produto e unidade.`;
 $('insight-foot').textContent=(real?'Amostra da base consultada.':'Dados simulados para apresentação.')+' O período anterior tem a mesma duração do selecionado.';
}
function renderTable(){const r=current.records;$('records').innerHTML=r.length?r.map(row=>`<tr><td>${esc(fullDate(row.date))}</td><td>${esc(row.uf)}</td><td>${esc(row.city)}</td><td>${esc(row.product)}</td><td>${esc(row.brand||'Não informada')}</td><td>${money(row.price)} <small>${esc(unitLabel(row.unit))}</small></td></tr>`).join(''):'<tr><td colspan="6">Nenhuma observação encontrada.</td></tr>';$('table-count').textContent=`${number(current.summary.count)} observações encontradas · exportação desta página`;$('page-label').textContent=`Página ${page} de ${Math.max(1,Math.ceil(current.summary.count/20))}`;$('previous').disabled=page<=1;$('next').disabled=page*20>=current.summary.count;}
const stages=[
 ['Fonte ANP','Dados abertos','Arquivos públicos da pesquisa de preços de combustíveis. A URL do CSV é configurada pelo responsável pela coleta.','CSV público → arquivo bruto em data/raw/','i-data'],
 ['Ingestão','Python · requests','O coletor baixa o arquivo configurado, verifica a resposta HTTP e registra a execução.','src/extract.py → download_csv()','i-code'],
 ['Tratamento','pandas · Parquet','Normaliza tipos e textos, valida campos obrigatórios, UF, data e preços positivos. Grava o conjunto tratado em Parquet.','src/transform.py → clean() → save_processed()','i-layers'],
 ['Armazenamento','PostgreSQL · SQLAlchemy','Relaciona cada observação às dimensões de tempo, localidade, produto e revenda. Uma chave única evita duplicação.','src/models.py + src/load.py','i-data'],
 ['Disponibilização','FastAPI','Consultas agregadas calculam indicadores sobre toda a seleção. A tabela usa paginação; o tamanho da página não altera as médias.','GET /dashboard/metadata\nGET /dashboard?produto=…&data_inicio=…&data_fim=…','i-code'],
 ['Análise','HTML · CSS · JavaScript','O dashboard apresenta preços, tendências e comparações. A demonstração usa dados sintéticos; a API pode ser configurada para consultar a base real.','frontend/config.js → apiBase\nPower BI também pode consultar o PostgreSQL.','i-chart']];
function stage(index){document.querySelectorAll('.stage').forEach((b,i)=>b.setAttribute('aria-pressed',i===index));const s=stages[index];$('stage-detail').innerHTML=`<h3>${esc(s[0])} · ${esc(s[1])}</h3><p>${esc(s[2])}</p><code>${esc(s[3])}</code>`;}
$('pipeline').innerHTML=stages.map((s,i)=>`<button class="stage" data-stage="${i}" aria-pressed="${i===0}" aria-controls="stage-detail"><svg><use href="#${s[4]}"/></svg><strong>${esc(s[0])}</strong><small>${esc(s[1])}</small></button>`).join('');document.querySelectorAll('[data-stage]').forEach(b=>b.onclick=()=>stage(Number(b.dataset.stage)));stage(0);
function navigate(view){if(!views[view])view='overview';active=view;$('main').dataset.view=view;$('page-title').textContent=views[view][0];$('page-description').textContent=views[view][1];document.querySelectorAll('.nav-item').forEach(b=>{b.classList.toggle('active',b.dataset.view===view);if(b.dataset.view===view)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');});$('analytics').hidden=['data','architecture'].includes(view);$('data-view').hidden=view!=='data';$('architecture-view').hidden=view!=='architecture';$('filters').hidden=view==='architecture';$('filter-panel').hidden=view==='architecture';$('notice').hidden=view==='architecture';$('export').hidden=view==='architecture';if(current)renderBars();}
document.querySelectorAll('.nav-item').forEach(b=>b.onclick=()=>{location.hash=b.dataset.view;if(navigationMobile.matches){setMenu(true);$('nav-toggle').focus();}});window.addEventListener('hashchange',()=>navigate(location.hash.slice(1)));navigate(location.hash.slice(1));
['product','start','end','brand'].forEach(id=>$(id).addEventListener('change',()=>refresh()));$('region').addEventListener('change',()=>{updateStates();updateCities();refresh();});$('state').addEventListener('change',()=>{updateCities();refresh();});$('city').addEventListener('change',()=>{if($('city').value){$('state').value=JSON.parse($('city').value).estado;updateCities();}refresh();});$('clear').onclick=()=>{$('state').value='';$('city').value='';setOptions();refresh();};$('reset-map').onclick=()=>{$('state').value='';$('city').value='';updateCities();refresh();};$('previous').onclick=()=>{if(page>1){page--;refresh(false);}};$('next').onclick=()=>{if(current&&page*20<current.summary.count){page++;refresh(false);}};
$('export').onclick=()=>{if(!current?.records.length)return;const blob=new Blob([ANPAnalytics.csv(current.records)],{type:'text/csv;charset=utf-8'}),url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download=`anp-${real?'base':'demo'}-pagina-${page}.csv`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);$('notice').textContent=`${current.records.length} registros desta página exportados em CSV.`;};
async function init(){try{const [map,source]=await Promise.all([json('assets/map.json'),json(real?`${base}/dashboard/metadata`:'assets/demo.json')]);mapData=map;if(real)meta=source;else{demo=source;meta=ANPAnalytics.metadata(demo);}if(!meta.produtos.length)throw new Error('A base ainda não contém produtos. Execute a coleta e a carga antes de consultar.');setOptions();ready=true;$('source-badge').textContent=real?'DADOS DA API DO PROJETO':'DEMONSTRAÇÃO · DADOS SIMULADOS';$('source-badge').classList.toggle('real',real);await refresh();}catch(error){$('notice').className='notice error';$('notice').textContent=error.message;$('source-badge').textContent='DADOS INDISPONÍVEIS';$('analytics').setAttribute('aria-busy','false');clearVisuals();}}
init();
})();


