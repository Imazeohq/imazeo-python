import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';

const [source, date] = process.argv.slice(2);
assert(
  source && /^\d{4}-\d{2}-\d{2}$/.test(date),
  'Usage: node scripts/sync-contract.mjs <reviewed-openapi> YYYY-MM-DD',
);
const read = (path) => JSON.parse(readFileSync(path, 'utf8'));
const backend = read(source);
const file = 'openapi/backend.json';
const metadata = 'openapi/contract-meta.json';
const meta = read(metadata);
const { info } = read(file);
const apiKey = backend.components.securitySchemes['api-key'];
assert.equal(apiKey.name, 'X-API-Key');
assert.equal(apiKey.in, 'header');
const paths = {};
const schemas = {};
function collect(value) {
  if (!value || typeof value !== 'object') return;
  if (value.$ref) {
    const name = /^#\/components\/schemas\/(\w+)$/.exec(value.$ref)?.[1];
    assert(
      name && backend.components.schemas[name],
      'Unexpected reference ' + value.$ref,
    );
    if (!Object.hasOwn(schemas, name)) {
      schemas[name] = backend.components.schemas[name];
      collect(schemas[name]);
    }
  }
  for (const child of Object.values(value)) collect(child);
}
for (const [path, methods] of Object.entries(backend.paths)) {
  for (const [method, operation] of Object.entries(methods)) {
    if (
      !operation.security?.some(
        (s) => Object.keys(s).length === 1 && s['api-key'],
      )
    )
      continue;
    assert(
      path === '/v1/api-key/context' ||
        path.startsWith('/v1/projects/{projectId}/'),
      path,
    );
    const parameters = (operation.parameters ?? []).filter(
      (param, i, all) =>
        param.in !== 'header' ||
        !all
          .slice(i + 1)
          .some(
            (other) =>
              other.in === 'header' &&
              other.name.toLowerCase() === param.name.toLowerCase(),
          ),
    );
    const reviewed = {
      ...operation,
      parameters,
      security: [{ 'api-key': [] }],
    };
    collect(reviewed);
    (paths[path] ??= {})[method] = reviewed;
  }
}
assert(Object.keys(paths).length, 'No project operations found');
const snapshot =
  JSON.stringify(
    {
      openapi: backend.openapi,
      info,
      paths,
      components: { schemas, securitySchemes: { 'api-key': apiKey } },
    },
    (key, value) =>
      key === 'example' && value === 'https://example.com'
        ? 'https://imazeo.com'
        : value,
    2,
  ) + '\n';
assert(
  !/localhost|127\.0\.0\.1|\/admin\/v1|https?:\/\/[^" ]*\.local\b/i.test(
    snapshot,
  ),
);
meta.generatedFromBackend.date = date;
meta.generatedFromBackend.sha256 = createHash('sha256')
  .update(snapshot)
  .digest('hex');
writeFileSync(file, snapshot);
writeFileSync(metadata, JSON.stringify(meta, null, 2) + '\n');
console.log(
  Object.values(paths).flatMap(Object.keys).length,
  'operations,',
  Object.keys(schemas).length,
  'schemas',
);
