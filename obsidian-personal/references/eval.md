# Asynchronous eval recipe

For the rare `obsidian eval` that passes the last-resort test in SKILL.md's
access ladder, these mechanics keep it safe.

Obsidian evaluates `eval` code as an ordinary script, not an ES module, so
top-level `await` is rejected (re-verified on 1.13.4, 2026-08-08). Wrap
promise-returning APIs such as `app.vault.read` and `app.vault.modify` in an
async IIFE. Keep the whole `code=` value single-quoted so the shell leaves
JavaScript template literals and inner double quotes unchanged.

Guard mutations with an exact path and expected state, await related writes in
sequence, and read back consequential changes before reporting success:

```bash
obsidian vault=clemux-personal eval code='(async () => {
  const path = "Folder/Note.md";
  const expected = "status: draft";
  const replacement = "status: ready";
  const file = app.vault.getAbstractFileByPath(path);
  if (!file) throw new Error(`Missing file: ${path}`);
  const before = await app.vault.read(file);
  if (!before.includes(expected)) {
    throw new Error(`Missing expected state: ${expected}`);
  }
  const updated = before.replace(expected, replacement);
  await app.vault.modify(file, updated);
  const after = await app.vault.read(file);
  if (after !== updated) throw new Error("Read-back verification failed");
  return JSON.stringify({ path, verified: true });
})()'
```

The file and expected-state checks occur before `modify`, so either mismatch
fails without writing. On 1.12.7 an eval error could still leave the shell exit
status 0 — require the explicit verified result instead of relying on exit
status alone.
