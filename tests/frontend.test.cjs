const {test}=require('node:test');
const assert=require('node:assert/strict');
const {aggregate,metadata,csv,monday}=require('../frontend/analytics.js');
const data={products:[{nome:'Gasolina',unidade:'R$/litro'},{nome:'GLP',unidade:'R$/13kg'}],rows:[
 ['2026-09-01','PE','NE','Recife',0,'PE-1',6,'Marca'],
 ['2026-09-02','PE','NE','Recife',0,'PE-1',7,'Marca'],
 ['2026-09-03','SP','SE','São Paulo',0,'SP-1',8,'Marca'],
 ['2026-08-29','PE','NE','Recife',0,'PE-1',5,'Marca'],
 ['2026-09-02','PE','NE','Recife',1,'PE-1',100,'Marca']
]};
const filter={productIndex:0,start:'2026-09-01',end:'2026-09-03',region:'',state:''};
test('aggregates product and unit without averaging GLP into liquid fuels',()=>{const result=aggregate(data,filter,1,1);assert.equal(result.summary.mean,7);assert.equal(result.summary.stations,2);assert.equal(result.summary.count,3);assert.equal(result.records.length,1);assert.deepEqual(result.summary,aggregate(data,filter,2,1).summary);});
test('retains national reference with state and region filters',()=>{const result=aggregate(data,{...filter,state:'PE',region:'NE'});assert.equal(result.summary.mean,6.5);assert.equal(result.summary.national,7);assert.equal(result.summary.variation,30.000000000000004);});
test('empty data is represented as null, not a zero price',()=>{const result=aggregate(data,{...filter,state:'PB'});assert.equal(result.summary.mean,null);assert.equal(result.summary.variation,null);assert.deepEqual(result.records,[]);});
test('rejects inverted dates and calculates UTC week boundary',()=>{assert.throws(()=>aggregate(data,{...filter,start:'2026-10-01'}));assert.equal(monday('2026-09-06'),'2026-08-31');});
test('metadata keeps product units and available range',()=>{assert.equal(metadata(data).data_fim,'2026-09-03');assert.equal(metadata(data).produtos[1].unidade,'R$/13kg');});
test('CSV quotes values and neutralizes spreadsheet formulas',()=>{const result=csv([{date:'2026-09-01',uf:'PE',city:'=CMD()',product:'Gasolina',brand:'A;"B',price:6,unit:'R$/litro'}]);assert.ok(result.startsWith('\uFEFF'));assert.ok(result.includes("\"'=CMD()\""));assert.ok(result.includes('"A;""B"'));});

test('city and brand filters retain a comparable national reference',()=>{
 const extended={...data,rows:[...data.rows,['2026-09-02','PE','NE','Olinda',0,'PE-2',9,'Outra marca']]};
 const result=aggregate(extended,{...filter,city:'Recife',brand:'Marca'});
 assert.equal(result.summary.count,2);
 assert.equal(result.summary.mean,6.5);
 assert.equal(result.summary.national,7);
 assert.ok(result.records.every(r=>r.city==='Recife'&&r.brand==='Marca'));
 assert.ok(metadata(extended).municipios.some(c=>c.nome==='Olinda'&&c.estado==='PE'));
 assert.deepEqual(metadata(extended).bandeiras,['Marca','Outra marca']);
});
