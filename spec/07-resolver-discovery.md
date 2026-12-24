# Backend Composition Is Private

A resolver may, for example, implement:

```text
resolve()
    ├── REST lookup
    ├── vendor SDK
    └── local CLI conversion
```

Resolver Protocol 1 sees only:

```text
resolve(request)
      ↓
result or error
```

No generic "backend reconciliation" stage is defined.

If an implementation needs consistency checks between its own backend calls, those checks are ordinary resolver implementation logic.

They are not a separate `pdfannex` architectural concept.

---

# Resolver Discovery

Default convention:

For:

```text
pdfannex://paperless/...
```

look for:

```text
pdfannex-resolver-paperless
```

on `PATH`.

For:

```text
pdfannex://zotero/...
```

look for:

```text
pdfannex-resolver-zotero
```

This convention says nothing about the resolver's internal backend.

A more elaborate resolver registry or routing system is deferred until demonstrated necessary.

---
