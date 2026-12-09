// Cost estimates and the per-session spending cap. A call is allowed only if its worst case (the
// prompt at four characters a token, plus all of max_tokens as output, at the listed prices: the
// harness's own worst_case_usd) fits under the cap with what was already spent and reserved.
export class BudgetError extends Error {}

/** pst.run.worst_case_usd: all of max_tokens as output and the prompt at four characters a token. */
export function worstCaseUsd(prices, promptChars, maxTokens) {
  const promptTokens = Math.ceil(promptChars / 4);
  return (maxTokens * prices.usd_per_m_out + promptTokens * prices.usd_per_m_in) / 1e6;
}

/** A typical cost from recorded medians of completion tokens for this stage and effort. */
export function typicalUsd(prices, promptChars, typicalCompletion) {
  return (typicalCompletion * prices.usd_per_m_out + Math.ceil(promptChars / 4) * prices.usd_per_m_in) / 1e6;
}

export function fmtUsd(x) {
  if (x == null || !Number.isFinite(x)) return "unknown";
  if (x === 0) return "$0";
  if (x < 0.01) return `$${x.toFixed(4)}`;
  if (x < 1) return `$${x.toFixed(3)}`;
  return `$${x.toFixed(2)}`;
}

export class Budget {
  constructor(capUsd = 0.5) {
    this.cap = capUsd;
    this.spent = 0;
    this.unknown = 0; // calls whose cost could not be known
    this.reservations = new Map();
    this.next = 1;
    this.listeners = new Set();
  }
  setCap(capUsd) {
    const c = Number(capUsd);
    if (!Number.isFinite(c) || c < 0) throw new BudgetError("the cap must be a number of dollars, 0 or more");
    this.cap = c;
    this.emit();
  }
  get reserved() { let s = 0; for (const v of this.reservations.values()) s += v; return s; }
  get remaining() { return this.cap - this.spent - this.reserved; }
  /** Reserve a call's worst case; throws BudgetError when it does not fit under the cap. */
  reserve(worstUsd, what = "this call") {
    if (worstUsd > this.remaining + 1e-12) {
      throw new BudgetError(`${what} could cost up to ${fmtUsd(worstUsd)} (all of its output allowance used). With ${fmtUsd(this.spent)} spent` +
        `${this.reserved ? ` and ${fmtUsd(this.reserved)} reserved for calls in progress` : ""}, that would pass your session cap of ${fmtUsd(this.cap)}. Raise the cap or lower the effort or output allowance.`);
    }
    const id = this.next++;
    this.reservations.set(id, worstUsd);
    this.emit();
    return id;
  }
  /** Replace a reservation by what the call cost (null when unknown: the worst case is then kept as spent). */
  settle(id, actualUsd) {
    const worst = this.reservations.get(id);
    if (worst === undefined) return;
    this.reservations.delete(id);
    if (actualUsd == null) { this.spent += worst; this.unknown += 1; } else this.spent += actualUsd;
    this.emit();
  }
  release(id) { this.reservations.delete(id); this.emit(); }
  onChange(fn) { this.listeners.add(fn); return () => this.listeners.delete(fn); }
  emit() { for (const fn of this.listeners) { try { fn(this); } catch { /* ignore */ } } }
}
