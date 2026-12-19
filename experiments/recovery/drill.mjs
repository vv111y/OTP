import assert from 'node:assert/strict'
import {createHash, timingSafeEqual} from 'node:crypto'
import {lstatSync, readFileSync} from 'node:fs'

const digest = bytes => createHash('sha256').update(bytes).digest('hex')
assert.ok(lstatSync(new URL('./src', import.meta.url)).isDirectory())
for (const [file, pin] of [
  ['index.ts', 'f5096daf3155502c27d0b7a703fa61e0bf26fda348f2a2f216872bf49498e050'],
  ['csprng.ts', 'dd5a6ad19d75c5ba0fa34bb7ab606e6e2d06784caa69eb78be2dc4a755966be3']
]) {
  const path = new URL('./src/' + file, import.meta.url)
  assert.ok(lstatSync(path).isFile())
  assert.equal(digest(readFileSync(path)), pin, file)
}
assert.equal(import.meta.resolve('shamir-secret-sharing/csprng'),
             new URL('./src/csprng.ts', import.meta.url).href)
assert.equal(typeof globalThis.crypto.getRandomValues, 'function')
const {getRandomBytes} = await import('shamir-secret-sharing/csprng')
assert.equal(getRandomBytes(1).byteLength, 1)
const {split, combine} = await import('./src/index.ts')
console.log(process.version, 'pins and local Web Crypto adapter verified')

async function issue(version, sites, expected) {
  const shares = await split(expected.slice(), 3, 2)
  assert.equal(new Set(shares.map(s => s.at(-1))).size, 3)
  const inventory = new Map()
  const custody = new Map()
  for (const [i, site] of sites.entries()) {
    const bytes = shares[i]
    assert.equal(bytes.length, 33)
    inventory.set(site, digest(bytes))
    custody.set(site, {site, version, bytes})
  }
  return {version, expected, inventory, custody}
}

async function check(record, pair) {
  assert.equal(pair.length, 2, 'two sites required')
  for (const {site, version, bytes} of pair) {
    assert.equal(version, record.version, 'wrong generation')
    assert.ok(record.custody.has(site), 'site unavailable')
    assert.ok(record.inventory.get(site) === digest(bytes), 'inventory mismatch')
  }
  assert.notEqual(pair[0].site, pair[1].site, 'duplicate site')
  const result = await combine(pair.map(p => p.bytes.slice()))
  assert.ok(timingSafeEqual(result, record.expected), 'wrong dummy value')
}

const old = Uint8Array.from({length: 32}, (_, i) => i)
const next = Uint8Array.from({length: 32}, (_, i) => 255 - i)
let current = await issue('G1', ['A', 'B', 'C'], old)
const recover = pair => check(current, pair)
const retained = ['A', 'B'].map(site => structuredClone(current.custody.get(site)))
assert.ok(current.custody.delete('A'))
const survivors = [...current.custody.values()]
await recover(survivors)
await assert.rejects(recover(retained), /site unavailable/)
const [b, c] = survivors
await assert.rejects(recover([c]), /two sites required/)
await assert.rejects(recover([b, b]), /duplicate site/)
const damaged = structuredClone(b)
damaged.bytes[0] ^= 1
await assert.rejects(recover([damaged, c]), /inventory mismatch/)
console.log('G1 A absent, B+C matched. Lost site, single, duplicate and damaged inputs refused.')

const candidate = await issue('G2', ['D', 'B', 'C'], next)
const [d2, b2, c2] = candidate.custody.values()
await assert.rejects(recover([d2, b2]), /wrong generation/)
for (const pair of [[d2, b2], [d2, c2], [b2, c2]]) await check(candidate, pair)
await assert.rejects(check({...candidate, expected: old}, [d2, b2]), /wrong dummy value/)
console.log('G2 D+B with matching inventory and wrong expected value failed the final comparison.')
current = candidate
await recover([b2, c2])
await assert.rejects(recover([b, c2]), /wrong generation/)
await assert.rejects(recover(survivors), /wrong generation/)
await assert.rejects(recover([{...b, version: 'G2'}, c2]), /inventory mismatch/)
console.log('G2 all three pairs matched. Early, mixed, retired and relabelled inputs refused.')

const stale = await combine(retained.map(p => p.bytes))
assert.ok(timingSafeEqual(stale, old))
assert.ok(!timingSafeEqual(stale, next))
console.log('Retained G1 A+B still recovered G1 after retirement. G2 comparison failed as expected.')
