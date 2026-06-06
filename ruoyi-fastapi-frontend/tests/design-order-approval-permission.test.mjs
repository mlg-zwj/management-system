import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'

const pageSource = readFileSync(
  resolve('src/views/design/order/index.vue'),
  'utf8'
)

assert.match(
  pageSource,
  /v-if="canShowDesignApproveButton"/,
  'design order transfer button should use the explicit computed visibility guard'
)

assert.match(
  pageSource,
  /const canOperateDesignOrder = computed\(\(\) => \{/,
  'design order item actions should share one operation permission guard'
)

assert.match(
  pageSource,
  /v-if="canOperateDesignOrder && row\.scrapMatchAvailable/,
  'idle material decision popover should only be visible to users allowed to call the backend action'
)

assert.match(
  pageSource,
  /v-if="canOperateDesignOrder && row\.scrapDecisionStatus === 'active'"/,
  'idle material release action should only be visible to users allowed to call the backend action'
)

assert.match(
  pageSource,
  /checkRole\(\["design_manager", "design_supervisor", "design_director", "entrust_design_manager"\]\)/,
  'design order transfer button should accept common design supervisor role keys'
)

assert.match(
  pageSource,
  /userStore\.nickName[\s\S]*?includes\("设计主管"\)/,
  'design order transfer button should tolerate existing accounts displayed as design supervisor'
)

assert.doesNotMatch(
  pageSource,
  /v-hasPermi="\['design:order:approve', 'design:order:edit'\]"/,
  'design order transfer button should not be hidden by menu permission alone'
)
