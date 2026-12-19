import assert from 'node:assert/strict'
import {createHash, randomBytes} from 'node:crypto'
import {lstatSync, mkdirSync, readdirSync, readFileSync, renameSync, unlinkSync, writeFileSync} from 'node:fs'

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

const expected = '70aa9b26e485411ed403855fc18cfdf326fb323276c4916e5f8f3c0a2f8041a7'
const stores = ['primary', 'backup']
const write = (name, bytes) => writeFileSync(name, bytes, {flag: 'wx', mode: 0o600})
const image = (role, version) => readFileSync(role + '/' + version + '.gcm')
const algorithm = (iv, version) => ({
  name: 'AES-GCM', iv, tagLength: 128,
  additionalData: Buffer.from('synthetic-ustar/record-0/' + version)
})
const importKey = (key, use) => crypto.subtle.importKey('raw', key, 'AES-GCM', false, [use])

async function issue(version, sites, raw) {
  assert.ok(digest(raw) === expected, 'unexpected archive')
  const key = Uint8Array.from(randomBytes(32))
  const shares = await split(key.slice(), 3, 2)
  assert.equal(new Set(shares.map(p => p.at(-1))).size, 3)
  const custody = new Map(), inventory = new Map()
  for (const [i, site] of sites.entries()) {
    assert.equal(shares[i].length, 33)
    custody.set(site, shares[i])
    inventory.set(site, digest(shares[i]))
  }
  const iv = randomBytes(12)
  const sealed = await crypto.subtle.encrypt(algorithm(iv, version), await importKey(key, 'encrypt'), raw)
  const bytes = Buffer.concat([iv, Buffer.from(sealed)])
  for (const store of stores) write(store + '/' + version + '.gcm', bytes)
  const check = digest(key)
  key.fill(0)
  return {version, custody, inventory, check}
}

async function recover(record, pair) {
  assert.equal(pair.length, 2)
  assert.notEqual(pair[0], pair[1])
  const shares = pair.map(site => {
    const share = record.custody.get(site)
    assert.ok(share && digest(share) === record.inventory.get(site), 'missing or unverified site')
    return share.slice()
  })
  const key = await combine(shares)
  assert.ok(digest(key) === record.check, 'reconstructed key mismatch')
  return importKey(key, 'decrypt')
}

async function open(bytes, key, version) {
  const plain = await crypto.subtle.decrypt(algorithm(bytes.subarray(0, 12), version), key, bytes.subarray(12))
  const raw = Buffer.from(plain)
  assert.ok(digest(raw) === expected, 'unrecognized plaintext')
  return raw
}

async function restore(record, pair, requested, store) {
  assert.equal(requested, record.version, 'wrong generation')
  const key = await recover(record, pair)
  const raw = await open(image(store, requested), key, requested)
  return {raw, key}
}

assert.deepEqual(readdirSync('.'), ['input.tar'])
assert.ok(lstatSync('input.tar').isFile())
for (const store of stores) mkdirSync(store)
const source = readFileSync('input.tar')
const first = await issue('G1', ['A', 'B', 'C'], source)
source.fill(0)
unlinkSync('input.tar')
assert.ok(first.custody.delete('A'))
await assert.rejects(recover(first, ['A', 'B']), /missing or unverified site/)
renameSync('primary', 'offline')
const one = await restore(first, ['B', 'C'], 'G1', 'backup')
renameSync('offline', 'primary')
await restore(first, ['B', 'C'], 'G1', 'primary')
write('G1.tar', one.raw)
console.log('G1 A absent. B+C restored from backup and verified primary.')

const second = await issue('G2', ['D', 'B', 'C'], one.raw)
assert.ok(first.check !== second.check, 'rotation reused a key')
for (const pair of [['D', 'B'], ['D', 'C'], ['B', 'C']]) {
  for (const store of stores) await restore(second, pair, 'G2', store)
}
const two = await restore(second, ['B', 'C'], 'G2', 'backup')
write('G2.tar', two.raw)
console.log('G2 fresh key. All three pairs restored both images.')

for (const store of stores) {
  await assert.rejects(restore(second, ['B', 'C'], 'G1', store), /wrong generation/)
  const prior = image(store, 'G1'), current = image(store, 'G2')
  await assert.rejects(open(current, one.key, 'G2'), {name: 'OperationError'})
  await assert.rejects(open(prior, two.key, 'G1'), {name: 'OperationError'})
  await assert.rejects(open(prior, one.key, 'G2'), {name: 'OperationError'})
  await open(prior, one.key, 'G1')
  current[current.length - 1] ^= 1
  await assert.rejects(open(current, two.key, 'G2'), {name: 'OperationError'})
}
console.log('Wrong generation, old and new cross-keys, wrong binding and edited tags refused.')
console.log('Retained G1 key and G1 image still match. G2 ready for independent content checks.')
