import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

const source = readFileSync(
  resolve('src/api/scheduling/machineSchedule.js'),
  'utf8'
)
const viteConfig = readFileSync(resolve('vite.config.js'), 'utf8')

assert.match(source, /import request from ['"]@\/utils\/request['"]/)
assert.match(source, /function outsourceMachineScheduleTask\(payload, config = \{\}\)/)
assert.match(source, /url:\s*['"]\/scheduling\/api\/machine-schedule\/outsource\/['"]/)
assert.match(source, /\.then\(\(response\) => \(\{ data: response \}\)\)/)

const outsourceFunction = source.slice(source.indexOf('export function outsourceMachineScheduleTask'))
assert.doesNotMatch(outsourceFunction, /http\.post\(['"]\/scheduling\/api\/machine-schedule\/outsource\//)

const outsourceProxyIndex = viteConfig.indexOf("'/scheduling/api/machine-schedule/outsource'")
const schedulingProxyIndex = viteConfig.indexOf("'/scheduling/api'")
const dataLoginProxyIndex = viteConfig.indexOf("'/data/login'")
const dataLogoutProxyIndex = viteConfig.indexOf("'/data/logout'")
assert.ok(outsourceProxyIndex > -1)
assert.ok(schedulingProxyIndex > -1)
assert.ok(dataLoginProxyIndex > -1)
assert.ok(dataLogoutProxyIndex > -1)
assert.ok(outsourceProxyIndex < schedulingProxyIndex)
assert.match(viteConfig.slice(outsourceProxyIndex, schedulingProxyIndex), /target:\s*['"]http:\/\/127\.0\.0\.1:9099['"]/)

const schedulingProxyBlock = viteConfig.slice(schedulingProxyIndex, viteConfig.indexOf("'/api/input'", schedulingProxyIndex))
const apiInputProxyBlock = viteConfig.slice(viteConfig.indexOf("'/api/input'"), dataLoginProxyIndex)
const dataLoginProxyBlock = viteConfig.slice(dataLoginProxyIndex, viteConfig.indexOf('}', dataLoginProxyIndex) + 1)
const dataLogoutProxyBlock = viteConfig.slice(dataLogoutProxyIndex, viteConfig.indexOf('}', dataLogoutProxyIndex) + 1)

assert.match(schedulingProxyBlock, /changeOrigin:\s*false/)
assert.match(apiInputProxyBlock, /changeOrigin:\s*false/)
assert.match(dataLoginProxyBlock, /changeOrigin:\s*false/)
assert.match(dataLogoutProxyBlock, /changeOrigin:\s*false/)
assert.equal(viteConfig.includes("'/data':"), false)
