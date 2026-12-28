// #62 regression: USDC daily/per-recipient caps must compare in atomic units, not IEEE-754 float dollars.
// Float drift (49 x $0.02 + $0.02 > $1.00, 3 x $0.10 > $0.30) falsely refused exact-cap payments before the fix.
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Keypair } from '@solana/web3.js';
import { describe, expect, it } from 'vitest';
import type { PaymentRequirements } from '@x402/core/types';
import { jsonlHistory, type HistoryEntry } from '@bondprobe/pay-mcp/history';
import { evaluate, NETWORKS, policyFromEnv, type PolicyEnv } from '@bondprobe/pay-mcp/policy';
import { spendingReport } from '@bondprobe/pay-mcp/report';

const TRUSTED = Keypair.generate().publicKey.toBase58();
const HOST = 'api.good.test';
const BASE: PolicyEnv = { X402_NETWORK: 'devnet', X402_ALLOWED_DOMAINS: HOST, X402_TRUSTED_PAY_TO: TRUSTED };

const req = (o: Partial<PaymentRequirements> = {}): PaymentRequirements => ({
  scheme: 'exact', network: NETWORKS.devnet as never, asset: '', amount: '20000', payTo: TRUSTED,
  maxTimeoutSeconds: 60, extra: { feePayer: 'FEE', name: 'USDC', decimals: 6 }, ...o,
});

function freshHistory(env: PolicyEnv) {
  const policy = policyFromEnv(env);
  const dir = mkdtempSync(join(tmpdir(), 'paymcp-cap-'));
  const h = jsonlHistory(join(dir, 'h.jsonl'), () => policy.mints);
  const entry = (amount: string, payTo: string, o: Partial<HistoryEntry> = {}): HistoryEntry => ({
    at: new Date().toISOString(), url: `https://${HOST}/paid`, host: HOST,
    result: 'paid', signed: true, mint: policy.mints.USDC, amount, payTo, ...o,
  });
  return { policy, h, entry };
}

describe('#62 cap precision (atomic-unit accounting)', () => {
  it('allows a payment that lands exactly on the $1.00 daily cap (49 x $0.02 + $0.02)', () => {
    const env: PolicyEnv = { ...BASE, X402_MAX_USD_PER_DAY: '1', X402_MAX_PAYMENTS_PER_DAY: '100' };
    const { policy, h, entry } = freshHistory(env);
    for (let i = 0; i < 49; i++) h.add(entry('20000', TRUSTED));
    const t = h.today();
    expect(t.usdAtomic).toBe(980000n);
    const r = req({ asset: policy.mints.USDC, amount: '20000' });
    expect(evaluate(policy, r, t).ok).toBe(true);
  });

  it('refuses one atomic unit over the daily cap', () => {
    const env: PolicyEnv = { ...BASE, X402_MAX_USD_PER_DAY: '1', X402_MAX_PAYMENTS_PER_DAY: '100' };
    const { policy, h, entry } = freshHistory(env);
    for (let i = 0; i < 49; i++) h.add(entry('20000', TRUSTED));
    const t = h.today();
    const r = req({ asset: policy.mints.USDC, amount: '20001' });
    expect(evaluate(policy, r, t).ok).toBe(false);
  });

  it('allows the 3rd of 3 x $0.10 against a $0.30 per-recipient cap', () => {
    const env: PolicyEnv = { ...BASE, X402_MAX_USD: '1', X402_MAX_USD_PER_RECIPIENT_PER_DAY: '0.30', X402_MAX_PAYMENTS_PER_DAY: '100' };
    const { policy, h, entry } = freshHistory(env);
    h.add(entry('100000', TRUSTED));
    h.add(entry('100000', TRUSTED));
    const rec = h.recipientToday(TRUSTED);
    expect(rec.usdAtomic).toBe(200000n);
    const t = h.today();
    const r = req({ asset: policy.mints.USDC, amount: '100000' });
    expect(evaluate(policy, r, t, rec).ok).toBe(true);
  });

  it('spending_report excludes signed-but-unsent entries', () => {
    const { policy, entry } = freshHistory(BASE);
    const now = new Date();
    const log: HistoryEntry[] = [
      entry('50000', TRUSTED, { at: now.toISOString(), signed: true, sent: false }),
    ];
    const r = spendingReport(log, policy, { from: new Date(now.getTime() - 864e5).toISOString(), to: new Date(now.getTime() + 864e5).toISOString() }, now);
    expect(r.totals.payments).toBe(0);
  });
});
