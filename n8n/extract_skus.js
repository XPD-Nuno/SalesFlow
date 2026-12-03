function readRfq() {
  const j = $json || {};
  return String(j.body || j.rfq_text || j.text || '');
}

const rfqText = readRfq();
const numbers = [];
const add = (sku) => {
  if (!numbers.includes(sku)) numbers.push(sku);
};
const matches = rfqText.match(/\b\d{4}-S\b/gi) || [];
for (const m of matches) add(m.toUpperCase());
if (/\b1000\b/.test(rfqText)) add('1000');
if (/\b1001\b/.test(rfqText)) add('1001');
if (/\b1100\b/.test(rfqText)) add('1100');
const filter =
  numbers.map((n) => `number eq '${n.replace(/'/g, "''")}'`).join(' or ') || "number eq '__none__'";
return [{ json: { ...$json, rfq_text: rfqText, item_numbers: numbers, odata_filter: filter } }];
