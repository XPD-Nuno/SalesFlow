function readPayload() {
  const j = $json || {};
  return j;
}

const j = readPayload();
const sender = String(j.authenticated_sender || j.from || '').toLowerCase();
const subject = String(j.subject || '');
const approved = []
  .concat(j.approved_senders || [])
  .concat(String((typeof $env !== 'undefined' && $env.QUOTEGROUND_APPROVED_SENDERS) || '').split(','))
  .map((s) => String(s).trim().toLowerCase())
  .filter(Boolean);
if (!approved.length) approved.push('sales.rep@example.test');
const domains = String(
  (typeof $env !== 'undefined' && $env.QUOTEGROUND_INTERNAL_DOMAINS) || j.internal_domains || 'example.test'
)
  .split(',')
  .map((s) => s.trim().toLowerCase().replace(/^@/, ''))
  .filter(Boolean);
const mailboxExpected = String(
  (typeof $env !== 'undefined' && $env.QUOTEGROUND_MAILBOX_ADDRESS) || j.mailbox_expected || ''
).toLowerCase();
const mailbox = String(j.mailbox || mailboxExpected).toLowerCase();
const prefixes = [
  'QuoteGround review:',
  'QuoteGround cannot quote:',
  'QuoteGround manual review required:',
  'QuoteGround technical failure:',
  'QuoteGround not an RFQ:',
];
const auto = /out of office|automatic reply|delivery status|undeliverable/i.test(subject);
const loop =
  j.is_quoteground_generated === true ||
  prefixes.some((p) => subject.startsWith(p)) ||
  String(j.headers && j.headers['X-QuoteGround-Internal']).toLowerCase() === 'true';
const domain = sender.includes('@') ? sender.split('@').pop() : '';
let state = 'received';
let reason = null;
let ok = true;
if (mailboxExpected && mailbox && mailbox !== mailboxExpected) {
  ok = false;
  state = 'sender_rejected';
  reason = 'wrong_mailbox';
} else if (loop) {
  ok = false;
  state = 'duplicate_skipped';
  reason = 'quoteground_loop';
} else if (auto) {
  ok = false;
  state = 'sender_rejected';
  reason = 'auto_reply';
} else if (!domains.includes(domain)) {
  ok = false;
  state = 'sender_rejected';
  reason = 'external_sender';
} else if (!approved.includes(sender)) {
  ok = false;
  state = 'sender_rejected';
  reason = 'unauthorised_internal_sender';
}

try {
  const staticData = $getWorkflowStaticData('global');
  staticData.processedIds = staticData.processedIds || [];
  const key = String(j.mailbox_message_id || j.internet_message_id || '');
  if (ok && key && staticData.processedIds.includes(key)) {
    ok = false;
    state = 'duplicate_skipped';
    reason = 'duplicate';
  }
} catch (e) {
  /* static data unavailable in some test runners */
}

return [
  {
    json: {
      ...j,
      authenticated_sender: sender,
      intake_ok: ok,
      state,
      reason,
      query_bc: false,
      csv_used: false,
      send_to_customer: false,
    },
  },
];
