// The adapter receives raw inputs, never reference verdicts.
import { createPublicKey, verify } from 'node:crypto';
import { readFileSync } from 'node:fs';

const cases = JSON.parse(readFileSync(0, 'utf8'));
const rows = cases.map(({ id, key, message, signature }) => {
  const publicKey = createPublicKey({
    format: 'jwk',
    key: { kty: 'OKP', crv: 'Ed25519', x: Buffer.from(key, 'hex').toString('base64url') },
  });
  const valid = verify(null, Buffer.from(message, 'hex'), publicKey, Buffer.from(signature, 'hex'));
  return { id, valid };
});
console.log(JSON.stringify({ version: process.version, openssl: process.versions.openssl, rows }));
