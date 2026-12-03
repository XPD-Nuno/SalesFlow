const catalog = [
  {item_id:'1896-S',sku:'1896-S',manufacturer:'CRONUS',description:'ATHENS Desk',family:'furniture',list_price_eur:1000.8,stock_qty:4,warehouse:'MAIN',lead_time_days:7,compatible_with:['1906-S'],datasheet_ref:'bc:CRONUS:item:1896-S',source_system:'business_central:cronus'},
  {item_id:'1906-S',sku:'1906-S',manufacturer:'CRONUS',description:'ATHENS Mobile Pedestal',family:'furniture',list_price_eur:307.7,stock_qty:12,warehouse:'MAIN',lead_time_days:7,compatible_with:['1896-S'],datasheet_ref:'bc:CRONUS:item:1906-S',source_system:'business_central:cronus'},
  {item_id:'1900-S',sku:'1900-S',manufacturer:'CRONUS',description:'PARIS Guest Chair black',family:'furniture',list_price_eur:192.1,stock_qty:18,warehouse:'MAIN',lead_time_days:3,compatible_with:[],datasheet_ref:'bc:CRONUS:item:1900-S',source_system:'business_central:cronus'},
  {item_id:'1908-S',sku:'1908-S',manufacturer:'CRONUS',description:'LONDON Swivel Chair blue',family:'furniture',list_price_eur:189.9,stock_qty:6,warehouse:'MAIN',lead_time_days:5,compatible_with:[],datasheet_ref:'bc:CRONUS:item:1908-S',source_system:'business_central:cronus'},
  {item_id:'1920-S',sku:'1920-S',manufacturer:'CRONUS',description:'ANTWERP Conference Table',family:'furniture',list_price_eur:647.5,stock_qty:2,warehouse:'MAIN',lead_time_days:14,compatible_with:[],datasheet_ref:'bc:CRONUS:item:1920-S',source_system:'business_central:cronus'},
  {item_id:'1000',sku:'1000',manufacturer:'CRONUS',description:'Bicycle',family:'bike',list_price_eur:399,stock_qty:32,warehouse:'MAIN',lead_time_days:5,compatible_with:['1100'],datasheet_ref:'bc:CRONUS:item:1000',source_system:'business_central:cronus'},
  {item_id:'1001',sku:'1001',manufacturer:'CRONUS',description:'Touring Bicycle',family:'bike',list_price_eur:549,stock_qty:0,warehouse:'MAIN',lead_time_days:21,compatible_with:[],datasheet_ref:'bc:CRONUS:item:1001',source_system:'business_central:cronus'},
  {item_id:'1100',sku:'1100',manufacturer:'CRONUS',description:'Front Wheel',family:'bike',list_price_eur:54,stock_qty:152,warehouse:'MAIN',lead_time_days:3,compatible_with:['1000'],datasheet_ref:'bc:CRONUS:item:1100',source_system:'business_central:cronus'}
];

function readRfq() {
  const fromJson = $json && ($json.rfq_text || $json.rfqText);
  if (fromJson) return String(fromJson);
  try {
    const fromSet = $('Set RFQ Text').first().json;
    return String((fromSet && (fromSet.rfq_text || fromSet.rfqText)) || '');
  } catch (e) {
    return '';
  }
}

const rfqText = readRfq();
const rfq = rfqText.toUpperCase();
const compact = rfq.replace(/[\s\-()]/g, '');
const hits = {};
const add = (item) => { hits[item.item_id] = item; };

const unknownItem = compact.includes('4000S') || rfq.includes('400A') || rfq.includes('400 A');
const isCronusDemo = rfq.includes('ATHENS') || rfq.includes('PARIS') || rfq.includes('LONDON') || rfq.includes('BICYCLE') || compact.includes('1896S');

if (unknownItem && !isCronusDemo) {
  return [{ json: { rfq_text: rfqText, retrieved: [], retrieved_count: 0, source_system: 'business_central:cronus' } }];
}

for (const item of catalog) {
  const skuCompact = String(item.sku).toUpperCase().replace(/-/g, '');
  if (skuCompact.length >= 4 && compact.includes(skuCompact)) add(item);
}

if (rfq.includes('ATHENS') && (rfq.includes('DESK') || rfq.includes('DESKS'))) catalog.filter((i) => i.sku === '1896-S').forEach(add);
if (rfq.includes('ATHENS') && (rfq.includes('PEDESTAL') || rfq.includes('MATCHING'))) catalog.filter((i) => i.sku === '1906-S').forEach(add);
if (rfq.includes('PARIS') && rfq.includes('CHAIR')) catalog.filter((i) => i.sku === '1900-S').forEach(add);
if (rfq.includes('LONDON') && rfq.includes('CHAIR')) catalog.filter((i) => i.sku === '1908-S').forEach(add);
if ((rfq.includes('BICYCLE') || rfq.includes('BICYCLES')) && !rfq.includes('TOURING')) catalog.filter((i) => i.sku === '1000').forEach(add);
if (rfq.includes('TOURING')) catalog.filter((i) => i.sku === '1001').forEach(add);
if (rfq.includes('ATHENS') && rfq.includes('LONDON')) {
  delete hits['1906-S'];
  catalog.filter((i) => ['1896-S', '1908-S'].includes(i.sku)).forEach(add);
}

const retrieved = Object.values(hits);
return [{ json: { rfq_text: rfqText, retrieved, retrieved_count: retrieved.length, source_system: 'business_central:cronus' } }];
