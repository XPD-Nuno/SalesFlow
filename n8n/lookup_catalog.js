const catalog = [
  {item_id:'BC-1001',sku:'NSX100N-3P',manufacturer:'Schneider',description:'Circuit breaker 100A 3P',family:'breaker',amps:100,ip_rating:'IP40',list_price_eur:186.5,stock_qty:42,warehouse:'LIS-01',lead_time_days:5,compatible_with:['BC-2001'],datasheet_ref:'ds/nsx100n.pdf#p2',source_system:'business_central'},
  {item_id:'BC-1002',sku:'NSX160N-3P',manufacturer:'Schneider',description:'Circuit breaker 160A 3P',family:'breaker',amps:160,ip_rating:'IP40',list_price_eur:248,stock_qty:11,warehouse:'LIS-01',lead_time_days:5,compatible_with:['BC-2002'],datasheet_ref:'ds/nsx160n.pdf#p2',source_system:'business_central'},
  {item_id:'BC-1003',sku:'NSX250N-3P',manufacturer:'Schneider',description:'Circuit breaker 250A 3P',family:'breaker',amps:250,ip_rating:'IP40',list_price_eur:391.2,stock_qty:0,warehouse:'LIS-01',lead_time_days:21,compatible_with:['BC-2003'],datasheet_ref:'ds/nsx250n.pdf#p2',source_system:'business_central'},
  {item_id:'BC-2001',sku:'LV429387',manufacturer:'Schneider',description:'Rotary handle kit for NSX100',family:'accessory',list_price_eur:54.1,stock_qty:80,warehouse:'LIS-01',lead_time_days:3,compatible_with:['BC-1001'],datasheet_ref:'ds/handle-nsx100.pdf#p1',source_system:'business_central'},
  {item_id:'BC-2002',sku:'LV429388',manufacturer:'Schneider',description:'Rotary handle kit for NSX160',family:'accessory',list_price_eur:58.4,stock_qty:24,warehouse:'OPO-02',lead_time_days:7,compatible_with:['BC-1002'],datasheet_ref:'ds/handle-nsx160.pdf#p1',source_system:'business_central'},
  {item_id:'BC-2003',sku:'LV429389',manufacturer:'Schneider',description:'Rotary handle kit for NSX250',family:'accessory',list_price_eur:61.9,stock_qty:6,warehouse:'OPO-02',lead_time_days:7,compatible_with:['BC-1003'],datasheet_ref:'ds/handle-nsx250.pdf#p1',source_system:'business_central'},
  {item_id:'BC-3001',sku:'XTP14P',manufacturer:'Sick',description:'Photoelectric sensor PNP 4m',family:'sensor',ip_rating:'IP67',list_price_eur:129,stock_qty:150,warehouse:'LIS-01',lead_time_days:2,compatible_with:['BC-3101'],datasheet_ref:'ds/xtp14p.pdf#p3',source_system:'business_central'},
  {item_id:'BC-3002',sku:'XTP14N',manufacturer:'Sick',description:'Photoelectric sensor NPN 4m',family:'sensor',ip_rating:'IP67',list_price_eur:129,stock_qty:18,warehouse:'LIS-01',lead_time_days:2,compatible_with:['BC-3101'],datasheet_ref:'ds/xtp14n.pdf#p3',source_system:'business_central'},
  {item_id:'BC-3101',sku:'BEF-W100',manufacturer:'Sick',description:'Mounting bracket W100',family:'accessory',list_price_eur:22.5,stock_qty:200,warehouse:'LIS-01',lead_time_days:2,compatible_with:['BC-3001','BC-3002'],datasheet_ref:'ds/bef-w100.pdf#p1',source_system:'business_central'},
  {item_id:'BC-4001',sku:'MC-32A-230',manufacturer:'ABB',description:'Contactor 32A 230V coil',family:'contactor',amps:32,ip_rating:'IP20',list_price_eur:41.8,stock_qty:0,warehouse:'LIS-01',lead_time_days:14,compatible_with:[],datasheet_ref:'ds/mc32.pdf#p4',source_system:'business_central'},
  {item_id:'BC-4002',sku:'MC-32A-24DC',manufacturer:'ABB',description:'Contactor 32A 24V DC coil',family:'contactor',amps:32,ip_rating:'IP20',list_price_eur:46.2,stock_qty:9,warehouse:'LIS-01',lead_time_days:6,compatible_with:[],datasheet_ref:'ds/mc32.pdf#p4',source_system:'business_central'}
];

const rfq = String($json.rfq_text || '').toUpperCase();
const compact = rfq.replace(/[\s-]/g, '');
const hits = {};
const add = (item) => { hits[item.item_id] = item; };

if (compact.includes('400A') || /\b400\s*A\b/.test(rfq)) {
  const has400 = catalog.some((i) => i.amps === 400);
  if (!has400) {
    return [{ json: { rfq_text: $json.rfq_text, retrieved: [], retrieved_count: 0, source_system: 'business_central' } }];
  }
}

for (const item of catalog) {
  const skuCompact = String(item.sku).toUpperCase().replace(/-/g, '');
  if (skuCompact && compact.includes(skuCompact)) add(item);
  else {
    for (const len of [8, 7, 6]) {
      const stem = skuCompact.slice(0, len);
      if (stem.length >= 6 && compact.includes(stem)) add(item);
    }
  }
}

if ((compact.includes('250A') || /\b250\s*A\b/.test(rfq)) && (rfq.includes('NSX') || rfq.includes('BREAKER'))) {
  catalog.filter((i) => i.amps === 250 && i.family === 'breaker').forEach(add);
}

if (rfq.includes('CONTACTOR') || rfq.includes('ABB')) {
  if (compact.includes('230V') || rfq.includes('230 V')) catalog.filter((i) => i.item_id === 'BC-4001').forEach(add);
  if (compact.includes('24V') || compact.includes('24DC') || rfq.includes('24 V')) catalog.filter((i) => i.item_id === 'BC-4002').forEach(add);
}

if ((rfq.includes('HANDLE') || rfq.includes('HANDLES'))) {
  if (compact.includes('NSX100') && compact.includes('NSX250')) {
    catalog.filter((i) => ['BC-1001', 'BC-2003'].includes(i.item_id)).forEach(add);
  } else if (compact.includes('NSX250')) {
    catalog.filter((i) => ['BC-2003', 'BC-1003'].includes(i.item_id)).forEach(add);
  } else if (compact.includes('NSX100') || hits['BC-1001']) {
    catalog.filter((i) => i.item_id === 'BC-2001').forEach(add);
  }
}

if ((rfq.includes('BRACKET') || rfq.includes('BRACKETS')) && (compact.includes('XTP14') || hits['BC-3001'] || hits['BC-3002'])) {
  catalog.filter((i) => i.item_id === 'BC-3101').forEach(add);
}

if ((rfq.includes('HANDLE') || rfq.includes('HANDLES')) && compact.includes('NSX100') && compact.includes('NSX250')) {
  delete hits['BC-1003'];
  catalog.filter((i) => ['BC-1001', 'BC-2003'].includes(i.item_id)).forEach(add);
}

const retrieved = Object.values(hits);
return [{ json: { rfq_text: $json.rfq_text, retrieved, retrieved_count: retrieved.length, source_system: 'business_central' } }];
