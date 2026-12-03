const subject = String($json.subject || '');
if ($json.intake_ok === false) {
  return [{ json: { ...$json, classification: null, should_query_bc: false, query_bc: false } }];
}
const body = String($json.body || $json.rfq_text || '');
const attach = String($json.attachment_text || '');
const blob = `${subject}\n${body}\n${attach}`;
const commercial =
  /\b(please\s+quote|request\s+for\s+quot|rfq|can\s+you\s+(provide|send|confirm|offer)|need\s+pricing|price\s+and\s+availability|best\s+price|quotation|please\s+offer|\bquotes?\b)\b/i.test(
    blob
  );
const product =
  /\b(\d{4}-S|\b1000\b|\b1001\b|\b1100\b|item\s+\d+|sku\s+\S+|desks?|pedestals?|chairs?|tables?|bicycles?|breakers?|contactors?|handles?)\b/i.test(
    blob
  );
const social = /\b(thanks for lunch|see you (at|tomorrow)|catch up|how was your weekend|fyi\b|team drinks|birthday cake)\b/i.test(
  blob
);
let classification = 'unclear';
let short_reason = 'Possible commercial intent but the request cannot be isolated with certainty.';
let manual_review_required = true;
if (!commercial && social && !product) {
  classification = 'not_rfq';
  short_reason = 'Social or operational message with no quotation request.';
  manual_review_required = false;
} else if (!commercial && !product) {
  classification = 'not_rfq';
  short_reason = 'No request for price, availability, or a commercial offer.';
  manual_review_required = false;
} else if (commercial && product && !social) {
  classification = 'rfq';
  short_reason = 'Customer asks for price or availability of identifiable products.';
  manual_review_required = false;
}
const query_bc = classification === 'rfq' && $json.intake_ok !== false;
return [
  {
    json: {
      ...$json,
      classification,
      short_reason,
      manual_review_required,
      query_bc,
      should_query_bc: query_bc,
    },
  },
];
