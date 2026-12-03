const intake = $('Validate Intake').first().json || {};
if (intake.intake_ok === false) {
  return [{ json: { ...intake, retrieved: [], retrieved_count: 0, source_system: null, csv_used: false } }];
}
const classified = $('Classify RFQ').first().json || {};
if (classified.classification !== 'rfq' || classified.should_query_bc === false) {
  return [
    {
      json: {
        ...classified,
        retrieved: [],
        retrieved_count: 0,
        source_system: null,
        csv_used: false,
        query_bc: false,
      },
    },
  ];
}

const itemsRaw = $json || {};
const status = itemsRaw.statusCode || itemsRaw.status || 200;
const err = itemsRaw.error || itemsRaw.errorCode;
if (status >= 400 || err) {
  return [
    {
      json: {
        ...classified,
        state: 'technical_failure',
        retrieved: [],
        retrieved_count: 0,
        csv_used: false,
        query_bc: true,
        bc_outcome: 'unavailable',
      },
    },
  ];
}

let body = itemsRaw;
try {
  body = $('GET BC Items').first().json || itemsRaw;
} catch (e) {
  body = itemsRaw;
}
const values = body.value || body.data || [];
if (!Array.isArray(values)) {
  return [
    {
      json: {
        ...classified,
        state: 'technical_failure',
        retrieved: [],
        csv_used: false,
        query_bc: true,
        bc_outcome: 'invalid',
      },
    },
  ];
}

let currency = null;
try {
  const glRaw = $('GET BC Currency').first().json || {};
  const gl = (glRaw.value && glRaw.value[0]) || glRaw;
  currency = gl.localCurrencyCode || null;
} catch (e) {
  currency = null;
}

const retrieved = values.map((item) => ({
  item_id: item.number,
  sku: item.number,
  description: item.displayName,
  unit_price: item.unitPrice,
  list_price: item.unitPrice,
  currency_code: currency,
  stock_qty: item.inventory,
  lead_time_days: null,
  compatible_with: [],
  datasheet_ref: 'bc:item:' + item.number,
  source_system: 'business_central:cronus',
  source_id: item.id || item.number,
}));

return [
  {
    json: {
      ...classified,
      rfq_text: classified.rfq_text || classified.body,
      retrieved,
      retrieved_count: retrieved.length,
      source_system: 'live_bc',
      csv_used: false,
      query_bc: true,
      state: retrieved.length ? 'querying_bc' : 'cannot_quote',
    },
  },
];
