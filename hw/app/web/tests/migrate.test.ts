import { describe, expect, it } from 'vitest';
import { migrate } from '../lib/db';
import { pgliteDb } from './helpers/pglite';
describe('migrate', () => {
 it('creates the ER tables and is safe to run repeatedly', async () => {
  const db = await pgliteDb({ schema: false });
  await migrate(db); await migrate(db); await migrate(db);
  const tables = (await db.query<{ name: string }>("SELECT table_name AS name FROM information_schema.tables WHERE table_schema='public'")).rows.map(x => x.name);
  expect(tables).toEqual(expect.arrayContaining(['users','batches','items','overrides','dispatcher_state','upstream_stats']));
  expect((await db.query('SELECT id FROM dispatcher_state')).rows).toEqual([{id:1}]);
  await db.close();
 });
});
