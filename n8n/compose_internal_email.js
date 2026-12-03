const row = $json || {};
const sales = String(row.authenticated_sender || '').toLowerCase();
const customer = String(row.original_customer_sender || '').toLowerCase();
const status = row.state || row.status || row.classification;
const original = String(row.subject || 'RFQ').slice(0, 120);
const prefixes = {
  ready_for_review: 'QuoteGround review: ',
  cannot_quote: 'QuoteGround cannot quote: ',
  not_rfq: 'QuoteGround not an RFQ: ',
  unclear: 'QuoteGround manual review required: ',
  technical_failure: 'QuoteGround technical failure: ',
};
let mapped = status;
if (row.classification === 'not_rfq') mapped = 'not_rfq';
if (row.classification === 'unclear') mapped = 'unclear';
if (row.classification === 'rfq' && row.retrieved_count === 0 && row.query_bc) mapped = 'cannot_quote';
if (row.classification === 'rfq' && row.retrieved_count > 0 && row.agent && row.agent.status) mapped = 'ready_for_review';
const subject = (prefixes[mapped] || 'QuoteGround review: ') + original;
const to = sales ? [sales] : [];
const cc = [];
const bcc = [];
if (customer && to.includes(customer)) {
  return [{ json: { ...row, state: 'technical_failure', internal_email: null, send_to_customer: false } }];
}
try {
  const staticData = $getWorkflowStaticData('global');
  staticData.processedIds = staticData.processedIds || [];
  const key = String(row.mailbox_message_id || row.internet_message_id || '');
  if (key && !staticData.processedIds.includes(key)) staticData.processedIds.push(key);
} catch (e) {}
const body = [
  'NON-PRODUCTION NODE. Operational quoting is Python (poc/mailbox_service.py or POST /process-forward).',
  'Status: ' + mapped,
  '',
  'This message is internal. It has not been sent to the customer.',
  'CSV was not used.',
  'To: sales rep only.',
].join('\n');
return [
  {
    json: {
      ...row,
      csv_used: false,
      send_to_customer: false,
      internal_email: {
        to,
        cc,
        bcc,
        subject,
        body,
        headers: { 'X-QuoteGround-Internal': 'true' },
      },
    },
  },
];
