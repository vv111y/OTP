import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'

for (const [file, pin] of [
  ['index.ts', 'f5096daf3155502c27d0b7a703fa61e0bf26fda348f2a2f216872bf49498e050'],
  ['csprng.ts', 'dd5a6ad19d75c5ba0fa34bb7ab606e6e2d06784caa69eb78be2dc4a755966be3']
]) {
  const source = readFileSync(new URL('./src/' + file, import.meta.url))
  assert.equal(createHash('sha256').update(source).digest('hex'), pin, file)
}
assert.equal(import.meta.resolve('shamir-secret-sharing/csprng'),
             new URL('./src/csprng.ts', import.meta.url).href)
assert.equal(typeof globalThis.crypto.getRandomValues, 'function')
const {getRandomBytes} = await import('shamir-secret-sharing/csprng')
assert.equal(getRandomBytes(1).byteLength, 1)
const {split, combine} = await import('./src/index.ts')
console.log(process.version, 'pins and local Web Crypto adapter verified')

const originals = [Uint8Array.from({length: 32}, (_, i) => i),
                   Uint8Array.from({length: 32}, (_, i) => 255 - i)]
const sets = []
const results = {pairsMatched: 0, singlesRejected: 0, duplicatesRejected: 0,
                 truncatedRejected: 0, corruptMismatch: 0, mixedRejected: 0, mixedMismatch: 0}
const duplicate = /duplicate was found/
for (const original of originals) {
  const shares = await split(original.slice(), 3, 2)
  assert.equal(shares.length, 3)
  sets.push(shares)
  for (const [i, share] of shares.entries()) {
    assert.equal(share.length, 33)
    await assert.rejects(combine([share]), /at least 2 and at most 255 elements/)
    results.singlesRejected++
    await assert.rejects(combine([share, share.slice()]), duplicate)
    results.duplicatesRejected++
    for (const other of shares.slice(i + 1)) {
      assert.deepEqual(await combine([share, other]), original)
      results.pairsMatched++
      await assert.rejects(combine([share.slice(1), other]), /same byte length/)
      results.truncatedRejected++
      const damaged = share.slice()
      damaged[0] ^= 1
      const recovered = await combine([damaged, other])
      assert.equal(recovered.length, original.length)
      assert.notDeepEqual(recovered, original)
      results.corruptMismatch++
    }
  }
}
for (const a of sets[0]) {
  for (const b of sets[1]) {
    if (a.at(-1) === b.at(-1)) {
      await assert.rejects(combine([a, b]), duplicate)
      results.mixedRejected++
    } else {
      const recovered = await combine([a, b])
      assert.equal(recovered.length, 32)
      for (const original of originals) assert.notDeepEqual(recovered, original)
      results.mixedMismatch++
    }
  }
}
console.log(results)
