import assert from "node:assert/strict";

import {
  PURCHASE_GROUP_STATUS,
  isDecisionConfirmed,
  isDecisionFinalized,
} from "../src/utils/purchaseFlow.js";

assert.equal(
  isDecisionConfirmed(PURCHASE_GROUP_STATUS.DECISION_CONFIRMED),
  true,
  "decision-confirmed groups should be treated as confirmed",
);

assert.equal(
  isDecisionFinalized(PURCHASE_GROUP_STATUS.ORDERED),
  true,
  "ordered groups have already passed decision and must be view-only",
);

assert.equal(
  isDecisionConfirmed(PURCHASE_GROUP_STATUS.ORDERED),
  false,
  "ordered groups should not be treated as order-creatable decision-confirmed groups",
);

assert.equal(
  isDecisionFinalized(PURCHASE_GROUP_STATUS.PENDING_PRICING_CONFIRM),
  false,
  "pending decision groups should remain editable",
);
